"""Krok 12: Uczony antyspoofing - od ręcznych cech do modelu.

DLA UCZNIÓW - po co trenować model, skoro mamy już heurystykę z kroku 10?

Heurystyka w ``common/liveness.py`` powstała z naszej wiedzy: "wydruk traci
ostrość, ekran zostawia siatkę". To świetny punkt wyjścia, ale ma dwie wady:

1. Progi i cechy wybraliśmy ręcznie. Nie wiemy, czy np. kontrast jest ważny,
   ani czy nie ma lepszej kombinacji cech.
2. Heurystyka nie uczy się na błędach. Jeśli przepuści jakiś wydruk, dalej
   będzie go przepuszczać.

Uczony model robi coś innego: dostaje **przykłady** obu klas i sam znajduje
wagi cech, które najlepiej je rozdzielają. Tutaj używamy **regresji
logistycznej** - najprostszego klasyfikatora liniowego. Nie jest to czarna
skrzynka: każdą wagę można odczytać i pokazać uczniom.

WAŻNE ZASADY, KTÓRE ĆWICZYMY:

- **Podział z grupowaniem.** Warianty tego samego zdjęcia (np. oryginał,
  wydruk i ekran) muszą trafić do tego samego zbioru. Inaczej model
  "zapamiętuje" konkretną twarz, a nie uczy się różnicy żywa/atak.
- **Trening, walidacja, test.** Próg decyzyjny wybieramy na walidacji,
  a wynik końcowy mierzymy tylko na teście. Testu nie dotykamy podczas
  treningu.
- **Augmentacja tylko na treningu.** Jasność, szum i kompresja JPEG uczą
  odporności, ale nie mogą zmieniać danych walidacyjnych ani testowych.
- **Uczciwe porównanie.** Ten sam zbiór testowy oceniamy heurystyką i
  modelem. Dopiero wtedy widać, czy uczenie naprawdę coś dało.

TRYB DEMO:

W repozytorium nie ma prawdziwych próbek ``data/liveness`` (są danymi
osobowymi). Dlatego ``--demo`` buduje **syntetyczny** zbiór z gotowych zdjęć
twarzy: oryginał to "żywa", a jego wersje po symulacji wydruku i ekranu to
"atak". To wystarcza, żeby przejść cały proces i zobaczyć, jak działa
trening. **Nie traktuj wyniku demo jako dowodu skuteczności** - prawdziwe
wnioski wymagają próbek zebranych kamerą w panelu.

Model zapisujemy jako czytelny JSON (średnie, odchylenia, wagi, bias, próg),
a nie jako binarny plik. Dzięki temu można go otworzyć i sprawdzić, czego
się nauczył.
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from common.imgio import wczytaj_obraz, zapisz_obraz
from common.liveness import (
    DOMYSLNY_PROG,
    FOLDER_PROBEK,
    KLASY,
    ROZSZERZENIA,
    cechy_zycia,
    ocen_zycie,
)

KORZEN = Path(__file__).resolve().parent.parent
FOLDER_MODELU = KORZEN / "models" / "antyspoofing_uczony"
PLIK_MODELU = FOLDER_MODELU / "model.json"
PLIK_RAPORTU = FOLDER_MODELU / "raport_uczony_antyspoofing.json"
FOLDER_DEMO = KORZEN / "data" / "liveness" / "demo"

# Cechy, których uczy się model. Pierwsze sześć liczy już heurystyka z kroku
# 10. Reszta opisuje jasność, detal, kolor i kontrast - rzeczy, które oko
# ucznia widzi, ale heurystyka ich nie używała.
CECHY = (
    "ostrosc",
    "szczegoly",
    "piki",
    "piki_max",
    "nasycenie",
    "kontrast",
    "jasnosc",
    "entropia",
    "gradient",
    "chroma",
    "kanal_b",
    "kanal_g",
    "kanal_r",
    "kolor_std",
)

ROZMIAR_ANALIZY = 224
DOMYSLNY_PROG_UCZONY = 0.5
DOMYSLNE_ITERACJE = 800
DOMYSLNA_ALFA = 0.01
DOMYSLNE_TEMPO = 0.1
DOMYSLNA_AUGMENTACJA = 2
DOMYSLNY_SEED = 42
MAKS_GRUP_DEMO = 120

OPIS_CECH = {
    "ostrosc": "wariancja laplasjanu - drobny detal skóry",
    "szczegoly": "udział energii wysokich częstotliwości",
    "piki": "średnia siła pików widma (siatka ekranu)",
    "piki_max": "najsilniejszy pik widma",
    "nasycenie": "średnie nasycenie kolorów",
    "kontrast": "odchylenie standardowe jasności",
    "jasnosc": "średnia jasność obrazu",
    "entropia": "różnorodność jasności (0-1)",
    "gradient": "średnia siła krawędzi",
    "chroma": "nasycenie barw w przestrzeni Lab",
    "kanal_b": "średnia jasność kanału niebieskiego",
    "kanal_g": "średnia jasność kanału zielonego",
    "kanal_r": "średnia jasność kanału czerwonego",
    "kolor_std": "zróżnicowanie kolorów między kanałami",
}


class BrakDanych(RuntimeError):
    """Za mało próbek albo brakuje jednej z klas."""


class BrakModeluUczonego(RuntimeError):
    """Nie ma zapisanego modelu - trzeba najpierw uruchomić trening."""


# ------------------------------------------------------------------ cechy
def cechy_uczone(twarz_bgr: np.ndarray) -> dict:
    """Liczy wektor cech dla jednej twarzy (14 liczb).

    Pierwsze sześć cech pochodzi z heurystyki z kroku 10. Dokładamy cztery
    proste statystyki obrazu i cztery statystyki koloru. Dzięki temu model
    ma więcej informacji niż ręczna reguła, ale nadal wszystko jest
    policzalne i wytłumaczalne.
    """
    obraz = np.asarray(twarz_bgr)
    if obraz.ndim != 3 or obraz.shape[2] != 3:
        raise ValueError("Twarz musi być obrazem kolorowym (trzy kanały BGR).")
    if obraz.shape[0] < 16 or obraz.shape[1] < 16:
        raise ValueError("Twarz jest za mała, żeby policzyć cechy.")

    obraz = cv2.resize(
        obraz, (ROZMIAR_ANALIZY, ROZMIAR_ANALIZY), interpolation=cv2.INTER_AREA
    )
    szary = cv2.cvtColor(obraz, cv2.COLOR_BGR2GRAY)
    szary_f = szary.astype(np.float32)
    hsv = cv2.cvtColor(obraz, cv2.COLOR_BGR2HSV)
    lab = cv2.cvtColor(obraz, cv2.COLOR_BGR2LAB)

    # Cechy z heurystyki (ostrość, widmo, nasycenie, kontrast).
    bazowe = cechy_zycia(obraz)

    # Jasność i entropia: rozkład jasności mówi, czy obraz jest "płaski"
    # (typowe dla ekranu) czy ma naturalne przejścia.
    jasnosc = float(szary.mean()) / 255.0
    histogram = cv2.calcHist([szary], [0], None, [256], [0, 256]).ravel()
    prawdopodobienstwa = histogram / max(float(histogram.sum()), 1.0)
    niezerowe = prawdopodobienstwa[prawdopodobienstwa > 0]
    entropia = float(-np.sum(niezerowe * np.log2(niezerowe))) / 8.0

    # Gradient: średnia długość wektora Sobela. Wydruk i rozmycie mają
    # mniej wyraźnych krawędzi.
    gx = cv2.Sobel(szary_f, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(szary_f, cv2.CV_32F, 0, 1, ksize=3)
    gradient = float(np.mean(np.hypot(gx, gy))) / 255.0

    # Chroma: odległość od osi szarości w Lab. Ekrany często mają inną
    # charakterystykę barw niż skóra.
    chroma = float(np.mean(np.hypot(lab[:, :, 1] - 128.0, lab[:, :, 2] - 128.0)))
    chroma /= 128.0

    kanaly = [float(obraz[:, :, indeks].mean()) / 255.0 for indeks in range(3)]
    kolor_std = float(np.mean([obraz[:, :, i].std() for i in range(3)])) / 255.0

    return {
        **bazowe,
        "jasnosc": round(jasnosc, 4),
        "entropia": round(entropia, 4),
        "gradient": round(gradient, 4),
        "chroma": round(chroma, 4),
        "kanal_b": round(kanaly[0], 4),
        "kanal_g": round(kanaly[1], 4),
        "kanal_r": round(kanaly[2], 4),
        "kolor_std": round(kolor_std, 4),
    }


# --------------------------------------------------------------- zbiór danych
def grupa_z_nazwy(sciezka: Path | str) -> str:
    """Zwraca grupę próbki, żeby warianty jednego zdjęcia nie rozjechały się.

    Pliki demo nazywamy ``<źródło>__live.jpg``, ``<źródło>__print.jpg`` itd.
    Wszystkie mają tę samą grupę (część przed ``__``). Zwykłe próbki z panelu
    nie mają separatora, więc każda jest osobną grupą.
    """
    return Path(sciezka).stem.split("__")[0]


def _lista_plikow(katalog: Path) -> list[Path]:
    if not katalog.is_dir():
        return []
    return sorted(
        plik
        for plik in katalog.iterdir()
        if plik.is_file() and plik.suffix.lower() in ROZSZERZENIA
    )


def policz_probki(folder: Path | None = None) -> dict:
    """Liczy próbki w podfolderach ``zywe`` i ``atak``."""
    baza = Path(folder or FOLDER_PROBEK)
    liczby = {klasa: len(_lista_plikow(baza / klasa)) for klasa in KLASY}
    return {
        "folder": str(baza),
        "zywe": liczby["zywe"],
        "atak": liczby["atak"],
        "razem": liczby["zywe"] + liczby["atak"],
        "gotowe": liczby["zywe"] > 0 and liczby["atak"] > 0,
    }


def audyt_zbioru(folder: Path | None = None) -> dict:
    """Sprawdza, czy zebrane próbki nadają się do uczciwego treningu.

    Zwraca liczby, listę grup i ostrzeżenia. Najważniejsze pytania:
    - czy są obie klasy,
    - czy jest dość różnych grup (podział idzie całymi grupami),
    - czy próbki mają nazwę grupy (inaczej ten sam atak może przeciec),
    - czy nie ma identycznych plików i dużej przewagi jednej klasy.
    """
    baza = Path(folder or FOLDER_PROBEK)
    try:
        probki = wczytaj_probki(baza)
    except BrakDanych:
        probki = []

    grupy: dict[str, dict[str, int]] = {}
    z_grupami = 0
    for probka in probki:
        if "__" in probka["sciezka"].stem:
            z_grupami += 1
        wpis = grupy.setdefault(probka["grupa"], {"zywe": 0, "atak": 0})
        wpis[probka["klasa"]] += 1

    liczby = {klasa: sum(1 for p in probki if p["klasa"] == klasa) for klasa in KLASY}
    razem = len(probki)
    grupy_mieszane = sum(
        1 for wpis in grupy.values() if wpis["zywe"] > 0 and wpis["atak"] > 0
    )

    # Dokładne duplikaty plików. Nie łapiemy tego samego zdjęcia po innym
    # kodowaniu JPEG, ale najczęstszy błąd (skopiowany plik) wykryjemy.
    skroty: dict[str, list[str]] = {}
    for probka in probki:
        try:
            skrot = hashlib.sha1(probka["sciezka"].read_bytes()).hexdigest()
        except OSError:
            continue
        skroty.setdefault(skrot, []).append(probka["sciezka"].name)
    duplikaty = sum(len(lista) - 1 for lista in skroty.values() if len(lista) > 1)

    ostrzezenia: list[str] = []
    if razem == 0:
        ostrzezenia.append(
            "Brak próbek. Zbierz je w panelu „Żywa twarz” albo uruchom tryb demo."
        )
    else:
        if liczby["zywe"] == 0 or liczby["atak"] == 0:
            brak = "żywych" if liczby["zywe"] == 0 else "ataków"
            ostrzezenia.append(f"Brak próbek klasy: {brak}.")
        if len(grupy) < 5:
            ostrzezenia.append(
                f"Za mało różnych grup ({len(grupy)}). Podział całymi grupami "
                "wymaga co najmniej 5, a najlepiej 10+."
            )
        if z_grupami < razem:
            ostrzezenia.append(
                f"{razem - z_grupami} próbek nie ma nazwy grupy. Każde takie "
                "zdjęcie jest osobną grupą, więc ten sam atak może trafić "
                "jednocześnie do treningu i testu. Zapisuj próbki z polem „Grupa”."
            )
        if duplikaty:
            ostrzezenia.append(
                f"Wykryto {duplikaty} identycznych plików. Usuń duplikaty, "
                "bo zawyżają wynik."
            )
        if liczby["zywe"] and liczby["atak"]:
            wieksza = max(liczby.values())
            mniejsza = min(liczby.values())
            if wieksza >= 2 * mniejsza:
                ostrzezenia.append(
                    f"Klasy są niezbalansowane (żywe={liczby['zywe']}, "
                    f"atak={liczby['atak']}). Model może faworyzować liczniejszą klasę."
                )

    szczegoly = [
        {
            "grupa": nazwa,
            "zywe": wpis["zywe"],
            "atak": wpis["atak"],
            "razem": wpis["zywe"] + wpis["atak"],
        }
        for nazwa, wpis in sorted(grupy.items())
    ]

    return {
        "folder": str(baza),
        "zywe": liczby["zywe"],
        "atak": liczby["atak"],
        "razem": razem,
        "grupy": len(grupy),
        "grupy_mieszane": grupy_mieszane,
        "grupy_zywe": sum(1 for wpis in grupy.values() if wpis["zywe"] > 0),
        "grupy_atak": sum(1 for wpis in grupy.values() if wpis["atak"] > 0),
        "z_grupami": z_grupami,
        "duplikaty": duplikaty,
        "gotowe": liczby["zywe"] > 0 and liczby["atak"] > 0,
        "gotowe_do_treningu": (
            liczby["zywe"] > 0 and liczby["atak"] > 0 and len(grupy) >= 5
        ),
        "ostrzezenia": ostrzezenia,
        "grupy_szczegoly": szczegoly,
    }


def wczytaj_probki(folder: Path | None = None) -> list[dict]:
    """Zwraca listę próbek z klasą i grupą.

    Każda próbka to słownik ``{"sciezka", "klasa", "grupa"}``. Funkcja nie
    wczytuje obrazów - robimy to dopiero przy liczeniu cech, żeby nie trzymać
    w pamięci setek zdjęć.
    """
    baza = Path(folder or FOLDER_PROBEK)
    probki: list[dict] = []
    for klasa in KLASY:
        for sciezka in _lista_plikow(baza / klasa):
            probki.append(
                {
                    "sciezka": sciezka,
                    "klasa": klasa,
                    "grupa": grupa_z_nazwy(sciezka),
                }
            )
    if not probki:
        raise BrakDanych(
            f"Brak próbek w {baza}. Zbierz je w panelu (Żywa twarz) albo "
            "uruchom tryb demo: python 14_uczony_antyspoofing.py --demo"
        )
    return probki


def _ma_obie_klasy(probki: list[dict]) -> bool:
    return {probka["klasa"] for probka in probki} == set(KLASY)


def podziel_probki(
    probki: list[dict],
    seed: int = DOMYSLNY_SEED,
    proporcje: tuple[float, float, float] = (0.6, 0.2, 0.2),
) -> dict[str, list[dict]]:
    """Dzieli próbki na trening/walidację/test **całymi grupami**.

    Losujemy kolejność grup, a nie pojedynczych plików. Dzięki temu
    ``osoba__live`` i ``osoba__print`` zawsze trafiają do tego samego zbioru.
    Jeśli losowanie da zbiór bez jednej z klas, próbujemy ponownie z innym
    ziarnem - to prosty sposób na małe zbiory.
    """
    if len(proporcje) != 3 or abs(sum(proporcje) - 1.0) > 1e-6:
        raise ValueError("Proporcje muszą mieć trzy wartości sumujące się do 1.")

    grupy: dict[str, list[dict]] = {}
    for probka in probki:
        grupy.setdefault(probka["grupa"], []).append(probka)

    nazwy = sorted(grupy)
    if len(nazwy) < 5:
        raise BrakDanych(
            "Za mało różnych grup (źródeł), żeby uczciwie podzielić dane. "
            "Potrzebne są co najmniej 5 grup, a najlepiej kilkadziesiąt."
        )

    for proba in range(200):
        rng = np.random.default_rng(seed + proba)
        rng.shuffle(nazwy)
        n = len(nazwy)
        n_train = max(1, int(round(n * proporcje[0])))
        n_val = max(1, int(round(n * proporcje[1])))
        if n_train + n_val >= n:
            n_train = max(1, n - 2)
            n_val = 1
        czesci = {
            "train": nazwy[:n_train],
            "val": nazwy[n_train : n_train + n_val],
            "test": nazwy[n_train + n_val :],
        }
        podzial = {
            nazwa: [probka for grupa in lista for probka in grupy[grupa]]
            for nazwa, lista in czesci.items()
        }
        if all(podzial[nazwa] and _ma_obie_klasy(podzial[nazwa]) for nazwa in podzial):
            return podzial

    raise BrakDanych(
        "Nie udało się podzielić danych tak, żeby każdy zbiór miał obie klasy. "
        "Dodaj więcej próbek (szczególnie zróżnicowanych grup)."
    )


# ------------------------------------------------------------- augmentacja
def _augmentuj(obraz: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Lekko zmienia jasność, kontrast, szum i kompresję JPEG.

    Nie rozmywamy i nie dodajemy siatki - to są właśnie sygnały ataku.
    Chcemy, żeby model nauczył się ich, a nie żeby augmentacja je zacierała.
    """
    alfa = 1.0 + float(rng.uniform(-0.12, 0.12))
    beta = float(rng.uniform(-18.0, 18.0))
    obraz = cv2.convertScaleAbs(obraz, alpha=alfa, beta=beta)

    szum = rng.normal(0.0, float(rng.uniform(1.5, 6.0)), obraz.shape)
    obraz = np.clip(obraz.astype(np.float32) + szum, 0, 255).astype(np.uint8)

    jakosc = int(rng.integers(55, 96))
    czy_ok, bufor = cv2.imencode(
        ".jpg", obraz, [cv2.IMWRITE_JPEG_QUALITY, jakosc]
    )
    if czy_ok:
        obraz = cv2.imdecode(bufor, cv2.IMREAD_COLOR)
    return obraz


def _macierz_cech(
    probki: list[dict],
    augmentacja: int = 0,
    seed: int = DOMYSLNY_SEED,
    postep=None,
) -> tuple[np.ndarray, np.ndarray, list[dict]]:
    """Zamienia próbki na macierz X (cechy) i wektor y (1=żywa, 0=atak)."""
    rng = np.random.default_rng(seed)
    wiersze: list[list[float]] = []
    etykiety: list[int] = []
    metadane: list[dict] = []

    for numer, probka in enumerate(probki, start=1):
        obraz = wczytaj_obraz(probka["sciezka"])
        if obraz is None:
            continue
        warianty = [obraz]
        for _ in range(max(0, int(augmentacja))):
            warianty.append(_augmentuj(obraz, rng))

        for wariant in warianty:
            try:
                cechy = cechy_uczone(wariant)
            except ValueError:
                continue
            wiersze.append([cechy[nazwa] for nazwa in CECHY])
            etykiety.append(1 if probka["klasa"] == "zywe" else 0)
            metadane.append(probka)

        if postep is not None:
            postep(numer, len(probki))

    if not wiersze:
        raise BrakDanych("Nie udało się policzyć cech żadnej próbki.")
    return (
        np.asarray(wiersze, dtype=float),
        np.asarray(etykiety, dtype=int),
        metadane,
    )


# --------------------------------------------------------------- matematyka
def _sigmoid(z: np.ndarray | float) -> np.ndarray | float:
    """Funkcja logiczna, ale odcinamy skrajne wartości dla stabilności."""
    z = np.clip(z, -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-z))


def standaryzuj(
    X: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Standaryzacja: każda cecha ma średnią 0 i odchylenie 1.

    Bez tego cecha o dużych wartościach (np. ostrość) zdominowałaby
    gradient, a małe cechy (np. nasycenie) prawie by nie działały.
    """
    srednia = X.mean(axis=0)
    odchylenie = X.std(axis=0)
    odchylenie = np.where(odchylenie < 1e-6, 1.0, odchylenie)
    return (X - srednia) / odchylenie, srednia, odchylenie


def trenuj_logreg(
    X: np.ndarray,
    y: np.ndarray,
    alfa: float = DOMYSLNA_ALFA,
    iteracje: int = DOMYSLNE_ITERACJE,
    tempo: float = DOMYSLNE_TEMPO,
    postep=None,
) -> tuple[np.ndarray, float]:
    """Uczy regresję logistyczną metodą gradientu prostego.

    Funkcja straty to log-loss z regularyzacją L2. Klasy są ważone, żeby
    przy niezbalansowanym zbiorze (często więcej "żywych" niż "ataków")
    model nie ignorował mniejszej klasy.

    Zwraca ``(wagi, bias)``.
    """
    if X.ndim != 2 or y.ndim != 1 or len(X) != len(y):
        raise ValueError("X musi być macierzą, a y wektorem tej samej długości.")
    if len(X) < 4:
        raise BrakDanych("Do treningu potrzeba co najmniej 4 próbek.")
    if not 0.0 <= alfa:
        raise ValueError("Regularyzacja alfa nie może być ujemna.")
    if iteracje < 1 or tempo <= 0:
        raise ValueError("Iteracje i tempo muszą być dodatnie.")

    n, liczba_cech = X.shape
    wagi = np.zeros(liczba_cech, dtype=float)
    bias = 0.0

    liczba_pozytywnych = max(1, int(y.sum()))
    liczba_negatywnych = max(1, n - liczba_pozytywnych)
    waga_pozytywnych = n / (2.0 * liczba_pozytywnych)
    waga_negatywnych = n / (2.0 * liczba_negatywnych)
    wagi_probek = np.where(y == 1, waga_pozytywnych, waga_negatywnych)

    for krok in range(1, iteracje + 1):
        prawdopodobienstwa = _sigmoid(X @ wagi + bias)
        blad = (prawdopodobienstwa - y) * wagi_probek
        gradient_wag = X.T @ blad / n + alfa * wagi
        gradient_biasu = float(np.mean(blad))
        wagi -= tempo * gradient_wag
        bias -= tempo * gradient_biasu
        if postep is not None and (krok % 50 == 0 or krok == iteracje):
            postep(krok, iteracje)

    return wagi, bias


def przewiduj(
    X: np.ndarray,
    wagi: np.ndarray,
    bias: float,
    srednia: np.ndarray,
    odchylenie: np.ndarray,
) -> np.ndarray:
    """Zwraca prawdopodobieństwo klasy "żywa" dla każdego wiersza."""
    X_std = (np.asarray(X, dtype=float) - srednia) / odchylenie
    return np.asarray(_sigmoid(X_std @ wagi + bias), dtype=float)


# ------------------------------------------------------------------ metryki
def _bezpieczny_prog(prog: float) -> float:
    prog = float(prog)
    if not 0.0 <= prog <= 1.0:
        raise ValueError("Próg decyzyjny musi być liczbą od 0 do 1.")
    return prog


def metryki_binarne(
    y: np.ndarray,
    wyniki: np.ndarray,
    prog: float,
    n_bootstrap: int = 400,
) -> dict:
    """Liczy accuracy, FAR, FRR, EER, AUC i przedziały ufności.

    ``y`` to etykiety (1=żywa, 0=atak), a ``wyniki`` to prawdopodobieństwa
    "żywa". Próg decyduje, kiedy uznajemy twarz za żywą.
    """
    from common.metryki import (
        auc,
        krzywa_i_eer,
        przedzial_ufnosci_auc,
        przedzial_ufnosci_eer,
        przedzial_ufnosci_proporcji,
    )

    prog = _bezpieczny_prog(prog)
    y = np.asarray(y, dtype=int)
    wyniki = np.asarray(wyniki, dtype=float)
    if len(y) != len(wyniki):
        raise ValueError("Etykiety i wyniki muszą mieć tę samą długość.")

    zywe = wyniki[y == 1]
    ataki = wyniki[y == 0]
    if len(zywe) == 0 or len(ataki) == 0:
        raise BrakDanych("Do oceny potrzebne są próbki obu klas.")

    zaakceptowane_ataki = ataki >= prog
    odrzucone_zywe = zywe < prog
    poprawne = int((~odrzucone_zywe).sum() + (~zaakceptowane_ataki).sum())
    razem = len(zywe) + len(ataki)

    krzywa = krzywa_i_eer(zywe, ataki)
    return {
        "prog": round(prog, 4),
        "accuracy": round(poprawne / razem, 4),
        "poprawne": poprawne,
        "razem": razem,
        "far": round(float(zaakceptowane_ataki.mean()), 4),
        "zaakceptowane_ataki": int(zaakceptowane_ataki.sum()),
        "liczba_atakow": int(len(ataki)),
        "frr": round(float(odrzucone_zywe.mean()), 4),
        "odrzucone_zywe": int(odrzucone_zywe.sum()),
        "liczba_zywych": int(len(zywe)),
        "eer": krzywa["eer"] if krzywa else None,
        "prog_eer": krzywa["prog"] if krzywa else None,
        "auc": auc(zywe, ataki),
        "przedzialy_ufnosci": {
            "accuracy": przedzial_ufnosci_proporcji(poprawne, razem),
            "far": przedzial_ufnosci_proporcji(
                int(zaakceptowane_ataki.sum()), len(ataki)
            ),
            "frr": przedzial_ufnosci_proporcji(
                int(odrzucone_zywe.sum()), len(zywe)
            ),
            "eer": przedzial_ufnosci_eer(
                zywe, ataki, n_bootstrap=max(50, int(n_bootstrap))
            ),
            "auc": przedzial_ufnosci_auc(
                zywe, ataki, n_bootstrap=max(50, int(n_bootstrap))
            ),
        },
    }


def _wybierz_prog(y: np.ndarray, wyniki: np.ndarray) -> float:
    """Szuka progu, przy którym FAR i FRR są najbliżej siebie (EER).

    Przy remisie wybieramy próg, który przepuszcza mniej ataków - w
    zabezpieczeniach wolimy częściej odrzucić swojego niż wpuścić obcego.
    """
    najlepszy = DOMYSLNY_PROG_UCZONY
    najlepszy_klucz = (1.0, 1.0)
    for prog in np.linspace(0.05, 0.95, 91):
        far = float(np.mean(wyniki[y == 0] >= prog))
        frr = float(np.mean(wyniki[y == 1] < prog))
        klucz = (abs(far - frr), far)
        if klucz < najlepszy_klucz:
            najlepszy_klucz = klucz
            najlepszy = float(prog)
    return round(najlepszy, 4)


def _przebieg_progow(y: np.ndarray, wyniki: np.ndarray) -> list[dict]:
    """Tabela "co by było, gdyby próg był inny"."""
    tabela = []
    for prog in [round(0.05 + 0.05 * krok, 2) for krok in range(19)]:
        far = float(np.mean(wyniki[y == 0] >= prog))
        frr = float(np.mean(wyniki[y == 1] < prog))
        accuracy = float(
            np.mean(
                np.where(
                    y == 1,
                    wyniki >= prog,
                    wyniki < prog,
                )
            )
        )
        tabela.append(
            {
                "prog": prog,
                "far": round(far, 4),
                "frr": round(frr, 4),
                "accuracy": round(accuracy, 4),
            }
        )
    return tabela


def _bledy(
    y: np.ndarray, wyniki: np.ndarray, metadane: list[dict], prog: float
) -> list[dict]:
    """Lista pomyłek przy wybranym progu (do panelu i raportu)."""
    lista = []
    for etykieta, wynik, meta in zip(y, wyniki, metadane):
        zywa = bool(wynik >= prog)
        if zywa == bool(etykieta):
            continue
        lista.append(
            {
                "plik": meta["sciezka"].name,
                "klasa": "zywe" if etykieta == 1 else "atak",
                "wynik": round(float(wynik), 4),
                "typ": "atak_przepuszczony" if etykieta == 0 else "zywa_odrzucona",
            }
        )
    return sorted(lista, key=lambda wpis: -wpis["wynik"])[:20]


# --------------------------------------------------------------- trening
def _opis_danych(podzial: dict[str, list[dict]], folder: Path) -> dict:
    return {
        "folder": str(folder),
        "zywe": sum(1 for p in podzial["train"] + podzial["val"] + podzial["test"] if p["klasa"] == "zywe"),
        "atak": sum(1 for p in podzial["train"] + podzial["val"] + podzial["test"] if p["klasa"] == "atak"),
        "grupy": len({p["grupa"] for p in podzial["train"] + podzial["val"] + podzial["test"]}),
        "podzial": {
            nazwa: {
                "probki": len(lista),
                "zywe": sum(1 for p in lista if p["klasa"] == "zywe"),
                "atak": sum(1 for p in lista if p["klasa"] == "atak"),
            }
            for nazwa, lista in podzial.items()
        },
    }


def trenuj(
    folder: Path | None = None,
    seed: int = DOMYSLNY_SEED,
    alfa: float = DOMYSLNA_ALFA,
    iteracje: int = DOMYSLNE_ITERACJE,
    tempo: float = DOMYSLNE_TEMPO,
    augmentacja: int = DOMYSLNA_AUGMENTACJA,
    n_bootstrap: int = 200,
    zapisz: bool = True,
    postep=None,
    zrodlo: str = "real",
    folder_modelu: Path | None = None,
) -> dict:
    """Trenuje model, ocenia go na teście i porównuje z heurystyką.

    ``postep`` to opcjonalna funkcja ``postep(etap, zrobione, wszystkie)``.
    CLI używa jej do wysyłania linii ``[postep]`` dla panelu.
    """
    baza = Path(folder or FOLDER_PROBEK)
    start = time.perf_counter()
    probki = wczytaj_probki(baza)
    podzial = podziel_probki(probki, seed=seed)
    dane = _opis_danych(podzial, baza)

    if postep is not None:
        postep("cechy-trening", 0, len(podzial["train"]))
    X_train, y_train, _ = _macierz_cech(
        podzial["train"],
        augmentacja=augmentacja,
        seed=seed,
        postep=(
            (lambda zrobione, wszystkie: postep("cechy-trening", zrobione, wszystkie))
            if postep is not None
            else None
        ),
    )
    X_val, y_val, _ = _macierz_cech(podzial["val"], augmentacja=0, seed=seed + 1)
    X_test, y_test, meta_test = _macierz_cech(
        podzial["test"], augmentacja=0, seed=seed + 2
    )

    X_train_std, srednia, odchylenie = standaryzuj(X_train)
    wagi, bias = trenuj_logreg(
        X_train_std,
        y_train,
        alfa=alfa,
        iteracje=iteracje,
        tempo=tempo,
        postep=(
            (lambda zrobione, wszystkie: postep("trening", zrobione, wszystkie))
            if postep is not None
            else None
        ),
    )

    wyniki_val = przewiduj(X_val, wagi, bias, srednia, odchylenie)
    prog = _wybierz_prog(y_val, wyniki_val)
    wyniki_test = przewiduj(X_test, wagi, bias, srednia, odchylenie)
    metryki = metryki_binarne(y_test, wyniki_test, prog, n_bootstrap=n_bootstrap)

    # Heurystyka na dokładnie tych samych zdjęciach testowych. Próg
    # kalibrujemy osobno na walidacji - inaczej porównywalibyśmy model
    # przy progu dobranym dla modelu, a heurystykę przy progu przypadkowym.
    wyniki_heur_val = []
    for meta in podzial["val"]:
        obraz = wczytaj_obraz(meta["sciezka"])
        if obraz is None:
            continue
        try:
            wyniki_heur_val.append(ocen_zycie(obraz, DOMYSLNY_PROG)["wynik"])
        except ValueError:
            continue
    prog_heurystyki = (
        _wybierz_prog(y_val, np.asarray(wyniki_heur_val))
        if len(wyniki_heur_val) == len(y_val)
        else DOMYSLNY_PROG
    )

    wyniki_heurystyki = []
    meta_heurystyki = []
    for meta in podzial["test"]:
        obraz = wczytaj_obraz(meta["sciezka"])
        if obraz is None:
            continue
        try:
            wyniki_heurystyki.append(
                ocen_zycie(obraz, prog_heurystyki)["wynik"]
            )
            meta_heurystyki.append(meta)
        except ValueError:
            continue
    metryki_heurystyki = (
        metryki_binarne(
            y_test,
            np.asarray(wyniki_heurystyki),
            prog_heurystyki,
            n_bootstrap=n_bootstrap,
        )
        if len(wyniki_heurystyki) == len(y_test)
        else None
    )

    wspolczynniki = sorted(
        (
            {"cecha": nazwa, "waga": round(float(waga), 4)}
            for nazwa, waga in zip(CECHY, wagi)
        ),
        key=lambda wpis: -abs(wpis["waga"]),
    )

    raport = {
        "wersja_raportu": 1,
        "wygenerowano": datetime.now().isoformat(timespec="seconds"),
        "czas_s": round(time.perf_counter() - start, 1),
        "model": "regresja logistyczna",
        "zrodlo": zrodlo,
        "ustawienia_treningu": {
            "seed": seed,
            "iteracje": iteracje,
            "tempo": tempo,
            "alfa": alfa,
            "augmentacja": augmentacja,
            "n_bootstrap": n_bootstrap,
            "epoki": None,
            "rodzaj": "regresja logistyczna (kroki gradientu, nie epoki sieci)",
            "urzadzenie": "cpu (NumPy)",
        },
        "dane": dane,
        "cechy": list(CECHY),
        "opis_cech": OPIS_CECH,
        "prog": prog,
        "prog_heurystyki": round(float(prog_heurystyki), 4),
        "metryki_test": metryki,
        "metryki_heurystyka_test": metryki_heurystyki,
        "przebieg_progow": _przebieg_progow(y_test, wyniki_test),
        "wspolczynniki": wspolczynniki,
        "bledy": _bledy(y_test, wyniki_test, meta_test, prog),
        "ostrzezenia": _ostrzezenia(dane, metryki, zrodlo),
        "wykresy": {},
    }

    model = {
        "wersja": 1,
        "typ": "regresja_logistyczna",
        "wytrenowano": raport["wygenerowano"],
        "zrodlo": zrodlo,
        "cechy": list(CECHY),
        "srednia": [round(float(x), 6) for x in srednia],
        "odchylenie": [round(float(x), 6) for x in odchylenie],
        "wagi": [round(float(x), 6) for x in wagi],
        "bias": round(float(bias), 6),
        "prog": prog,
        # Próg heurystyki dobrany na tej samej walidacji. Fuzja (krok 13)
        # używa go, żeby porównywać obie metody w tych samych warunkach.
        "prog_heurystyki": round(float(prog_heurystyki), 4),
        "seed": seed,
        "ustawienia_treningu": raport["ustawienia_treningu"],
        # Zapisujemy, które grupy trafiły do treningu, walidacji i testu.
        # Dzięki temu późniejsza kalibracja fuzji (krok 13) użyje DOKŁADNIE
        # tego samego podziału i nie oceni modelu na danych, które widział.
        "podzial_grup": {
            nazwa: sorted({probka["grupa"] for probka in lista})
            for nazwa, lista in podzial.items()
        },
        "dane": dane,
        "metryki_test": metryki,
    }

    if zapisz:
        cel_modelu = Path(folder_modelu or FOLDER_MODELU)
        zapisz_model(model, cel_modelu / PLIK_MODELU.name)
        zapisz_raport(raport, cel_modelu / PLIK_RAPORTU.name)
        raport["wykresy"] = _zapisz_wykresy(
            raport, y_test, wyniki_test, cel_modelu
        )
        if raport["wykresy"]:
            zapisz_raport(raport, cel_modelu / PLIK_RAPORTU.name)

    return raport


def _ostrzezenia(dane: dict, metryki: dict, zrodlo: str) -> list[str]:
    ostrzezenia = []
    if zrodlo == "demo":
        ostrzezenia.append(
            "Dane demo są syntetyczne. Model uczy się sztucznych śladów "
            "wydruku i ekranu, więc wyniku nie można traktować jako "
            "skuteczności w prawdziwym świecie."
        )
    if dane["zywe"] < 40 or dane["atak"] < 40:
        ostrzezenia.append(
            "Mało próbek (mniej niż 40 w klasie). Przedziały ufności będą "
            "szerokie, a wynik może się zmienić po dodaniu kilku zdjęć."
        )
    if metryki.get("auc") is not None and metryki["auc"] < 0.7:
        ostrzezenia.append(
            "AUC poniżej 0,7 oznacza słabą separację klas. Sprawdź, czy "
            "zdjęcia ataków naprawdę różnią się od żywych."
        )
    if dane["grupy"] < 20:
        ostrzezenia.append(
            "Mniej niż 20 grup (źródeł). Model może łatwo zapamiętać osoby "
            "zamiast uczyć się cech ataku."
        )
    return ostrzezenia


# --------------------------------------------------------------- zapis/odczyt
def zapisz_model(model: dict, sciezka: Path | None = None) -> Path:
    cel = Path(sciezka or PLIK_MODELU)
    cel.parent.mkdir(parents=True, exist_ok=True)
    tymczasowy = cel.with_suffix(".json.tmp")
    with open(tymczasowy, "w", encoding="utf-8") as plik:
        json.dump(model, plik, ensure_ascii=False, indent=2)
    tymczasowy.replace(cel)
    return cel


def zapisz_raport(raport: dict, sciezka: Path | None = None) -> Path:
    cel = Path(sciezka or PLIK_RAPORTU)
    cel.parent.mkdir(parents=True, exist_ok=True)
    tymczasowy = cel.with_suffix(".json.tmp")
    with open(tymczasowy, "w", encoding="utf-8") as plik:
        json.dump(raport, plik, ensure_ascii=False, indent=2)
    tymczasowy.replace(cel)
    return cel


_cache_modelu: dict[str, tuple[float, dict]] = {}


def wczytaj_model(
    sciezka: Path | None = None, odswiez: bool = False
) -> dict:
    """Wczytuje model z JSON i trzyma go w pamięci (z kontrolą mtime)."""
    cel = Path(sciezka or PLIK_MODELU)
    if not cel.is_file():
        raise BrakModeluUczonego(
            "Nie ma zapisanego modelu uczonego. Uruchom trening: "
            "python 14_uczony_antyspoofing.py --trening "
            "(albo --demo, jeśli nie masz jeszcze próbek)."
        )
    klucz = str(cel.resolve())
    mtime = cel.stat().st_mtime
    if not odswiez and klucz in _cache_modelu and _cache_modelu[klucz][0] == mtime:
        return _cache_modelu[klucz][1]

    with open(cel, "r", encoding="utf-8") as plik:
        model = json.load(plik)
    _cache_modelu[klucz] = (mtime, model)
    return model


def status_modelu(sciezka: Path | None = None) -> dict:
    """Krótki status dla panelu: czy model jest i jak wypadł na teście."""
    cel = Path(sciezka or PLIK_MODELU)
    if not cel.is_file():
        return {
            "dostepny": False,
            "sciezka": str(cel),
            "komunikat": "Brak modelu - uruchom trening w panelu albo CLI.",
        }
    try:
        model = wczytaj_model(cel)
    except (OSError, ValueError, json.JSONDecodeError) as blad:
        return {
            "dostepny": False,
            "sciezka": str(cel),
            "komunikat": f"Nie można wczytać modelu: {blad}",
        }
    metryki = model.get("metryki_test") or {}
    return {
        "dostepny": True,
        "sciezka": str(cel),
        "wytrenowano": model.get("wytrenowano"),
        "zrodlo": model.get("zrodlo"),
        "prog": model.get("prog"),
        "cechy": model.get("cechy", []),
        "dane": model.get("dane"),
        "metryki_test": metryki,
    }


def ocen_zycie_uczony(
    twarz_bgr: np.ndarray,
    prog: float | None = None,
    model: dict | None = None,
) -> dict:
    """Ocenia jedną twarz zapisanym modelem.

    Zwraca ten sam kształt co ``ocen_zycie`` z kroku 10 (wynik, decyzja,
    cechy), żeby panel i reszta kodu mogły podmienić metodę bez zmian.
    """
    start = time.perf_counter()
    model = model or wczytaj_model()
    cechy = cechy_uczone(twarz_bgr)
    srednia = np.asarray(model["srednia"], dtype=float)
    odchylenie = np.asarray(model["odchylenie"], dtype=float)
    wagi = np.asarray(model["wagi"], dtype=float)
    x = np.asarray([[cechy[nazwa] for nazwa in model["cechy"]]], dtype=float)
    x_std = (x - srednia) / odchylenie
    wynik = float(_sigmoid(x_std @ wagi + float(model["bias"]))[0])
    # Wkład cechy = jej odchylenie od średniej razy waga. Pokazuje, co
    # konkretnie przeważyło w tej decyzji - to prosty odpowiednik XAI.
    wklady = sorted(
        (
            {"cecha": nazwa, "wklad": round(float(x_std[0, indeks] * wagi[indeks]), 4)}
            for indeks, nazwa in enumerate(model["cechy"])
        ),
        key=lambda wpis: -abs(wpis["wklad"]),
    )
    prog = float(model["prog"] if prog is None else prog)
    prog = _bezpieczny_prog(prog)
    zywa = wynik >= prog
    return {
        "wynik": round(wynik, 4),
        "zywa": zywa,
        "decyzja": "zywa" if zywa else "podejrzana",
        "prog": round(prog, 4),
        "cechy": cechy,
        "wklady": wklady[:6],
        "metoda": "uczony",
        "czas_ms": int((time.perf_counter() - start) * 1000),
    }


# --------------------------------------------------------------- dane demo
def _zrodla_demo() -> list[Path]:
    for kandydat in (
        KORZEN / "data" / "processed" / "train",
        KORZEN / "data" / "processed" / "test",
        KORZEN / "data" / "processed",
    ):
        if kandydat.is_dir():
            pliki = sorted(
                plik
                for plik in kandydat.rglob("*")
                if plik.is_file() and plik.suffix.lower() in ROZSZERZENIA
            )
            if pliki:
                return pliki
    raise BrakDanych(
        "Brak zdjęć źródłowych do demo. Potrzebny jest folder data/processed "
        "albo własne zdjęcia twarzy."
    )


def _atak_wydruk(obraz: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Symuluje zdjęcie wydrukowane na papierze i sfotografowane kamerą."""
    skala = float(rng.uniform(0.55, 0.8))
    maly = cv2.resize(obraz, None, fx=skala, fy=skala, interpolation=cv2.INTER_AREA)
    obraz = cv2.resize(maly, obraz.shape[1::-1], interpolation=cv2.INTER_LINEAR)
    obraz = cv2.GaussianBlur(obraz, (0, 0), float(rng.uniform(0.8, 1.8)))

    hsv = cv2.cvtColor(obraz, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] *= float(rng.uniform(0.65, 0.9))
    obraz = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR)

    szum = rng.normal(0.0, 5.0, obraz.shape)
    obraz = np.clip(obraz.astype(np.float32) + szum, 0, 255).astype(np.uint8)
    jakosc = int(rng.integers(35, 60))
    czy_ok, bufor = cv2.imencode(
        ".jpg", obraz, [cv2.IMWRITE_JPEG_QUALITY, jakosc]
    )
    return cv2.imdecode(bufor, cv2.IMREAD_COLOR) if czy_ok else obraz


def _atak_ekran(obraz: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Symuluje zdjęcie pokazane na ekranie (siatka pikseli i moiré)."""
    wysokosc, szerokosc = obraz.shape[:2]
    y, x = np.mgrid[0:wysokosc, 0:szerokosc].astype(np.float32)
    czestosc = float(rng.uniform(0.18, 0.30))
    siatka = np.sin(2.0 * np.pi * (x * czestosc + y * czestosc * 0.35))
    siatka = (siatka * float(rng.uniform(6.0, 14.0))).astype(np.float32)

    obraz_f = obraz.astype(np.float32)
    for kanal in range(3):
        obraz_f[:, :, kanal] += siatka * (1.0 + 0.15 * kanal)

    alfa = float(rng.uniform(0.9, 1.12))
    beta = float(rng.uniform(-15.0, 15.0))
    obraz = np.clip(obraz_f * alfa + beta, 0, 255).astype(np.uint8)
    obraz = cv2.GaussianBlur(obraz, (0, 0), float(rng.uniform(0.4, 0.9)))

    jakosc = int(rng.integers(45, 70))
    czy_ok, bufor = cv2.imencode(
        ".jpg", obraz, [cv2.IMWRITE_JPEG_QUALITY, jakosc]
    )
    return cv2.imdecode(bufor, cv2.IMREAD_COLOR) if czy_ok else obraz


def przygotuj_dane_demo(
    folder: Path | None = None,
    zrodlo: Path | None = None,
    maks_grup: int = MAKS_GRUP_DEMO,
    seed: int = DOMYSLNY_SEED,
    odswiez: bool = False,
    postep=None,
) -> dict:
    """Buduje syntetyczny zbiór demo: oryginał + wydruk + ekran.

    Każde zdjęcie źródłowe daje trzy warianty w jednej grupie. Dzięki temu
    podział grupowany nie przecieka między zbiory.
    """
    cel = Path(folder or FOLDER_DEMO)
    if not odswiez:
        stan = policz_probki(cel)
        if stan["gotowe"]:
            stan["grupy"] = len(
                {
                    grupa_z_nazwy(plik)
                    for klasa in KLASY
                    for plik in _lista_plikow(cel / klasa)
                }
            )
            stan["zrodlo"] = "gotowy zbior demo"
            return stan

    pliki = (
        sorted(
            plik
            for plik in Path(zrodlo).rglob("*")
            if plik.is_file() and plik.suffix.lower() in ROZSZERZENIA
        )
        if zrodlo is not None
        else _zrodla_demo()
    )
    if not pliki:
        raise BrakDanych(f"Brak zdjęć źródłowych w {zrodlo or 'data/processed'}.")

    rng = np.random.default_rng(seed)
    rng.shuffle(pliki)
    pliki = pliki[: max(1, int(maks_grup))]

    (cel / "zywe").mkdir(parents=True, exist_ok=True)
    (cel / "atak").mkdir(parents=True, exist_ok=True)
    if odswiez:
        for klasa in KLASY:
            for plik in _lista_plikow(cel / klasa):
                plik.unlink()

    zapisane = 0
    for numer, plik in enumerate(pliki, start=1):
        obraz = wczytaj_obraz(plik)
        if obraz is None:
            continue
        obraz = cv2.resize(
            obraz, (ROZMIAR_ANALIZY, ROZMIAR_ANALIZY), interpolation=cv2.INTER_AREA
        )
        grupa = grupa_z_nazwy(plik)
        zapisz_obraz(cel / "zywe" / f"{grupa}__live.jpg", obraz)
        zapisz_obraz(cel / "atak" / f"{grupa}__print.jpg", _atak_wydruk(obraz, rng))
        zapisz_obraz(cel / "atak" / f"{grupa}__screen.jpg", _atak_ekran(obraz, rng))
        zapisane += 1
        if postep is not None:
            postep(numer, len(pliki))

    stan = policz_probki(cel)
    stan["zrodlo"] = str(zrodlo or "data/processed")
    stan["grupy"] = zapisane
    return stan


# ------------------------------------------------------------------ wykresy
def _matplotlib():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def _zapisz_wykresy(
    raport: dict,
    y: np.ndarray,
    wyniki: np.ndarray,
    folder_modelu: Path | None = None,
) -> dict[str, str]:
    """Zapisuje cztery wykresy PNG. Brak matplotlib nie blokuje treningu."""
    try:
        plt = _matplotlib()
    except ImportError:
        print("[uwaga] matplotlib niedostępny - pomijam wykresy.")
        return {}

    cel = Path(folder_modelu or FOLDER_MODELU)
    cel.mkdir(parents=True, exist_ok=True)
    wykresy: dict[str, str] = {}
    prog = float(raport["prog"])

    # 1. Rozkład wyników obu klas.
    sciezka = cel / "rozklad_wynikow.png"
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(wyniki[y == 1], bins=20, alpha=0.7, label="żywe", color="#198754")
    ax.hist(wyniki[y == 0], bins=20, alpha=0.7, label="ataki", color="#dc3545")
    ax.axvline(prog, color="#0d6efd", linestyle="--", label=f"próg {prog:.2f}")
    ax.set_xlabel("prawdopodobieństwo „żywa”")
    ax.set_ylabel("liczba próbek")
    ax.set_title("Model uczony: rozkład wyników na teście")
    ax.legend()
    fig.tight_layout()
    fig.savefig(sciezka, dpi=120)
    plt.close(fig)
    wykresy["rozklad_wynikow"] = sciezka.name

    # 2. FAR/FRR w zależności od progu.
    sciezka = cel / "krzywa_progow.png"
    przebieg = raport["przebieg_progow"]
    progi = [wpis["prog"] for wpis in przebieg]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(progi, [wpis["far"] for wpis in przebieg], label="FAR (ataki wpuszczone)")
    ax.plot(progi, [wpis["frr"] for wpis in przebieg], label="FRR (żywe odrzucone)")
    ax.axvline(prog, color="#0d6efd", linestyle="--", label=f"próg {prog:.2f}")
    ax.set_xlabel("próg decyzyjny")
    ax.set_ylabel("odsetek")
    ax.set_title("Kompromis FAR/FRR")
    ax.legend()
    fig.tight_layout()
    fig.savefig(sciezka, dpi=120)
    plt.close(fig)
    wykresy["krzywa_progow"] = sciezka.name

    # 3. Wagi modelu - co model uznał za ważne.
    sciezka = cel / "wspolczynniki.png"
    wspolczynniki = raport["wspolczynniki"]
    fig, ax = plt.subplots(figsize=(7, 5))
    nazwy = [wpis["cecha"] for wpis in reversed(wspolczynniki)]
    wartosci = [wpis["waga"] for wpis in reversed(wspolczynniki)]
    kolory = ["#198754" if wartosc >= 0 else "#dc3545" for wartosc in wartosci]
    ax.barh(nazwy, wartosci, color=kolory)
    ax.axvline(0, color="#495057", linewidth=0.8)
    ax.set_xlabel("waga (dodatnia = „żywa”, ujemna = „atak”)")
    ax.set_title("Czego nauczył się model?")
    fig.tight_layout()
    fig.savefig(sciezka, dpi=120)
    plt.close(fig)
    wykresy["wspolczynniki"] = sciezka.name

    # 4. Porównanie z heurystyką.
    heurystyka = raport.get("metryki_heurystyka_test")
    if heurystyka:
        sciezka = cel / "porownanie.png"
        metryki = ["accuracy", "far", "frr"]
        etykiety = ["accuracy", "FAR", "FRR"]
        model_wartosci = [raport["metryki_test"][nazwa] for nazwa in metryki]
        heur_wartosci = [heurystyka[nazwa] for nazwa in metryki]
        x = np.arange(len(metryki))
        szerokosc = 0.35
        fig, ax = plt.subplots(figsize=(7, 4))
        ax.bar(x - szerokosc / 2, model_wartosci, szerokosc, label="model uczony", color="#0d6efd")
        ax.bar(x + szerokosc / 2, heur_wartosci, szerokosc, label="heurystyka", color="#fd7e14")
        ax.set_xticks(x)
        ax.set_xticklabels(etykiety)
        ax.set_ylim(0, 1)
        ax.set_title("Ten sam zbiór testowy: model vs heurystyka")
        ax.legend()
        fig.tight_layout()
        fig.savefig(sciezka, dpi=120)
        plt.close(fig)
        wykresy["porownanie"] = sciezka.name

    return wykresy
