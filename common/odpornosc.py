"""Test odporności rozpoznawania twarzy na zniekształcenia obrazu (Krok 15).

DLA UCZNIÓW: po co stres-test, skoro mamy już accuracy?

Ewaluacja (krok 7) odpowiada na pytanie "jak dobrze jest teraz?". Ten moduł
zadaje trudniejsze pytanie: "jak szybko jakość spada, gdy obraz przestaje być
idealny?". W prawdziwym użyciu kamera bywa ciemna, rozmazana, skompresowana
albo twarz jest obrócona. Model, który działa tylko na czystych zdjęciach,
nie nadaje się do szkoły czy biura.

Co robimy?
  1. Bierzemy zdjęcia testowe z `data/processed/test` - te same, których nie
     użyto do treningu.
  2. Dla każdego wariantu zniekształcenia (jasność, rozmycie, JPEG, szum,
     mała rozdzielczość, obrót, kadr) liczymy embeddingi od nowa.
  3. Porównujemy je z zapisanymi wzorcami (`models/wzorce_osob.json`) i
     liczymy accuracy, FAR, FRR, EER i AUC.
  4. Odejmujemy wynik od wariantu "oryginał", żeby pokazać SPADEK jakości.

Wszystkie zniekształcenia są syntetyczne i odwracalne - to kontrolowany
eksperyment, a nie zbiór zdjęć z prawdziwych trudnych warunków. Dlatego
wyniki trzeba czytać jako "co się psuje i jak bardzo", a nie jako ostateczną
ocenę modelu. Prawdziwe wnioski wymagają zdjęć zebranych w innych warunkach
(krok 9 - test trudny).

Moduł nie wymaga GPU ani nowych bibliotek: wystarczą numpy, Pillow i PyTorch.
"""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageFilter
from torch.utils.data import DataLoader, Dataset

from common.embeddingi import ROZSZERZENIA_OBRAZOW
from common.liveness import DOMYSLNY_PROG, ocen_zycie
from common.metryki import (
    accuracy_zamknieta,
    auc,
    decyzje_prototypy,
    krzywa_i_eer,
    metryki_openset,
    podobienstwa_do_osob,
    przedzial_ufnosci_proporcji,
    przedzialy_ufnosci,
)
from common.model import oblicz_znormalizowane_cechy, przygotuj_przeksztalcenie
from common.rozpoznawanie import NAZWA_NIEZNANEJ

KORZEN_PROJEKTU = Path(__file__).resolve().parent.parent
FOLDER_TESTOWY = KORZEN_PROJEKTU / "data" / "processed" / "test"
FOLDER_ZYCIE = KORZEN_PROJEKTU / "data" / "liveness"
FOLDER_ODPORNOSCI = KORZEN_PROJEKTU / "models" / "odpornosc"
FOLDER_WYKRESOW = FOLDER_ODPORNOSCI / "wykresy"
PLIK_RAPORTU = FOLDER_ODPORNOSCI / "raport_odpornosc.json"

NAZWA_ORYGINALU = "oryginal"

# Opis wariantów trafia do raportu i panelu. Kolejność ma znaczenie:
# "oryginal" jest punktem odniesienia, reszta to pojedyncze zaburzenia.
WARIANTY: tuple[dict[str, str], ...] = (
    {
        "nazwa": "oryginal",
        "etykieta": "Oryginał",
        "opis": "Bez zmian - punkt odniesienia dla wszystkich spadków.",
    },
    {
        "nazwa": "ciemno",
        "etykieta": "Ciemny obraz",
        "opis": "Jasność obniżona do 55% - słabe oświetlenie w klasie.",
    },
    {
        "nazwa": "jasno",
        "etykieta": "Jasny obraz",
        "opis": "Jasność podniesiona do 155% - okno lub lampa w kadrze.",
    },
    {
        "nazwa": "rozmycie",
        "etykieta": "Rozmycie",
        "opis": "Rozmycie Gaussa - poruszenie ręki albo nieostra kamera.",
    },
    {
        "nazwa": "jpeg",
        "etykieta": "Kompresja JPEG",
        "opis": "Zapis JPEG z jakością 25 - typowa kompresja wysyłanych zdjęć.",
    },
    {
        "nazwa": "szum",
        "etykieta": "Szum",
        "opis": "Losowy szum Gaussa - tanie czujniki i słabe światło.",
    },
    {
        "nazwa": "niska_rozdzielczosc",
        "etykieta": "Niska rozdzielczość",
        "opis": "Zdjęcie zmniejszone do 48x48 px i z powrotem - stara kamerka.",
    },
    {
        "nazwa": "obrot",
        "etykieta": "Obrót",
        "opis": "Obrót o 8 stopni - twarz nie jest idealnie prosto.",
    },
    {
        "nazwa": "kadr",
        "etykieta": "Przycięty kadr",
        "opis": "Centralne przycięcie 78% i powiększenie - twarz bliżej krawędzi.",
    },
)

WARIANTY_WG_NAZWY = {wariant["nazwa"]: wariant for wariant in WARIANTY}
NAZWY_WARIANTÓW = tuple(wariant["nazwa"] for wariant in WARIANTY)


# =========================================================================
# Zniekształcenia obrazu
# =========================================================================
def _tablica(obraz: Image.Image) -> np.ndarray:
    return np.asarray(obraz.convert("RGB"), dtype=np.float32)


def _obraz(tablica: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(tablica, 0.0, 255.0).astype(np.uint8), mode="RGB")


def _skala_jasnosci(obraz: Image.Image, wspolczynnik: float) -> Image.Image:
    return _obraz(_tablica(obraz) * wspolczynnik)


def _szum(obraz: Image.Image, seed: int) -> Image.Image:
    """Szum Gaussa z powtarzalnym ziarnem - ten sam plik zawsze tak samo."""
    generator = np.random.default_rng(seed)
    tablica = _tablica(obraz)
    tablica = tablica + generator.normal(0.0, 18.0, tablica.shape)
    return _obraz(tablica)


def _jpeg(obraz: Image.Image, jakosc: int = 25) -> Image.Image:
    bufor = io.BytesIO()
    obraz.save(bufor, format="JPEG", quality=jakosc)
    bufor.seek(0)
    with Image.open(bufor) as wczytany:
        return wczytany.convert("RGB")


def _niska_rozdzielczosc(obraz: Image.Image, bok: int = 48) -> Image.Image:
    maly = obraz.resize((bok, bok), Image.Resampling.BILINEAR)
    return maly.resize(obraz.size, Image.Resampling.BILINEAR)


def _obrot(obraz: Image.Image, kat: float = 8.0) -> Image.Image:
    return obraz.rotate(
        kat,
        resample=Image.Resampling.BILINEAR,
        expand=False,
        fillcolor=(0, 0, 0),
    )


def _kadr(obraz: Image.Image, proporcja: float = 0.78) -> Image.Image:
    szerokosc, wysokosc = obraz.size
    nowa_szerokosc = max(1, int(szerokosc * proporcja))
    nowa_wysokosc = max(1, int(wysokosc * proporcja))
    lewy = (szerokosc - nowa_szerokosc) // 2
    gora = (wysokosc - nowa_wysokosc) // 2
    przyciety = obraz.crop(
        (lewy, gora, lewy + nowa_szerokosc, gora + nowa_wysokosc)
    )
    return przyciety.resize(obraz.size, Image.Resampling.BILINEAR)


def przeksztalc(obraz: Image.Image, wariant: str, seed: int = 0) -> Image.Image:
    """Zwraca kopię obrazu z jednym, kontrolowanym zniekształceniem."""
    if wariant == "oryginal":
        return obraz.copy()
    if wariant == "ciemno":
        return _skala_jasnosci(obraz, 0.55)
    if wariant == "jasno":
        return _skala_jasnosci(obraz, 1.55)
    if wariant == "rozmycie":
        return obraz.filter(ImageFilter.GaussianBlur(radius=2.2))
    if wariant == "jpeg":
        return _jpeg(obraz)
    if wariant == "szum":
        return _szum(obraz, seed)
    if wariant == "niska_rozdzielczosc":
        return _niska_rozdzielczosc(obraz)
    if wariant == "obrot":
        return _obrot(obraz)
    if wariant == "kadr":
        return _kadr(obraz)
    raise ValueError(f"Nieznany wariant odporności: {wariant}")


# =========================================================================
# Dane testowe
# =========================================================================
def wczytaj_probki(
    folder: Path = FOLDER_TESTOWY,
    limit_na_klase: int | None = None,
) -> tuple[list[tuple[Path, int]], list[str]]:
    """Czyta zdjęcia z podfolderów-klas (jak ImageFolder, ale bez transformacji).

    Zwraca listę par (ścieżka, numer klasy) oraz nazwy klas w kolejności
    alfabetycznej. `limit_na_klase` pozwala zrobić szybki test na próbce -
    przydatne w GUI i podczas sprawdzania kodu.
    """
    if not folder.is_dir():
        raise FileNotFoundError(f"Brak folderu testowego: {folder}")

    klasy = sorted(
        podfolder.name
        for podfolder in folder.iterdir()
        if podfolder.is_dir() and not podfolder.name.startswith(".")
    )
    probki: list[tuple[Path, int]] = []
    for indeks, klasa in enumerate(klasy):
        pliki = sorted(
            plik
            for plik in (folder / klasa).iterdir()
            if plik.is_file() and plik.suffix.lower() in ROZSZERZENIA_OBRAZOW
        )
        if limit_na_klase is not None and limit_na_klase > 0:
            pliki = pliki[:limit_na_klase]
        probki.extend((plik, indeks) for plik in pliki)
    return probki, klasy


class ZbiorWariantu(Dataset):
    """Zdjęcia z jednym zniekształceniem, przygotowane do ekstraktora cech."""

    def __init__(
        self,
        probki: list[tuple[Path, int]],
        wariant: str,
        transform,
        seed: int = 0,
    ) -> None:
        self.probki = probki
        self.wariant = wariant
        self.transform = transform
        self.seed = seed

    def __len__(self) -> int:
        return len(self.probki)

    def __getitem__(self, indeks: int):
        sciezka, etykieta = self.probki[indeks]
        with Image.open(sciezka) as obraz:
            obraz = obraz.convert("RGB")
            obraz = przeksztalc(obraz, self.wariant, seed=self.seed + indeks)
        return self.transform(obraz), etykieta


def policz_embeddingi_wariantu(
    ekstraktor: torch.nn.Module,
    probki: list[tuple[Path, int]],
    wariant: str,
    urzadzenie: torch.device,
    rozmiar_batcha: int,
    seed: int = 0,
    postep=None,
) -> tuple[torch.Tensor, list[int]]:
    """Liczy embeddingi wszystkich zdjęć po zastosowaniu jednego wariantu."""
    zbior = ZbiorWariantu(
        probki,
        wariant,
        przygotuj_przeksztalcenie(),
        seed=seed,
    )
    ladowarka = DataLoader(
        zbior,
        batch_size=rozmiar_batcha,
        shuffle=False,
        num_workers=0,
    )
    embeddingi: list[torch.Tensor] = []
    etykiety: list[int] = []
    for obrazy, etykiety_batch in ladowarka:
        embeddingi.append(
            oblicz_znormalizowane_cechy(ekstraktor, obrazy.to(urzadzenie)).cpu()
        )
        etykiety.extend(etykiety_batch.tolist())
        if postep is not None:
            postep.dodaj(obrazy.shape[0])
    if not embeddingi:
        return torch.empty((0, 0)), []
    return torch.cat(embeddingi, dim=0), etykiety


# =========================================================================
# Metryki rozpoznawania
# =========================================================================
def _puste_metryki() -> dict:
    return {
        "accuracy_zamknieta": None,
        "accuracy_otwarta": None,
        "far": None,
        "frr": None,
        "eer": None,
        "auc": None,
        "poprawne": 0,
        "liczba_znanych": 0,
        "zaakceptowani_obcy": 0,
        "liczba_obcych": 0,
        "odrzucone_znane": 0,
        "na_osobe": {},
        "przedzialy_ufnosci": None,
    }


def ocen_embeddingi(
    embeddingi: torch.Tensor,
    etykiety: list[int],
    klasy: list[str],
    wzorce: dict[str, dict],
    osoby: list[str],
    n_bootstrap: int = 300,
    seed: int = 42,
    pelne_przedzialy: bool = False,
) -> dict:
    """Liczy metryki dla jednego wariantu, używając progów z pliku wzorców.

    Progi są zapisane per osoba i NIE są tu zmieniane. Chcemy zmierzyć, jak
    gotowy model zachowuje się na gorszym obrazie, a nie dopasować próg do
    każdego zniekształcenia (to byłoby oszukiwaniem samego siebie).
    """
    if len(embeddingi) == 0 or not osoby:
        return _puste_metryki()

    podobienstwa = podobienstwa_do_osob(embeddingi, wzorce, osoby)
    progi = {osoba: float(wzorce[osoba]["prog"]) for osoba in osoby}
    przewidziane, _ = decyzje_prototypy(podobienstwa, osoby, progi)

    prawdziwe = [klasy[etykieta] for etykieta in etykiety]
    pozycje_znane = [
        numer for numer, prawdziwa in enumerate(prawdziwe) if prawdziwa in osoby
    ]
    pozycje_obce = [
        numer for numer, prawdziwa in enumerate(prawdziwe) if prawdziwa not in osoby
    ]
    if not pozycje_znane:
        return _puste_metryki()

    prawdziwe_znane = [prawdziwe[numer] for numer in pozycje_znane]
    przewidziane_znane = [przewidziane[numer] for numer in pozycje_znane]
    przewidziane_obce = [przewidziane[numer] for numer in pozycje_obce]

    metryki = metryki_openset(
        prawdziwe_znane, przewidziane_znane, przewidziane_obce
    )

    indeksy_prawdziwe = [osoby.index(prawdziwa) for prawdziwa in prawdziwe_znane]
    wlasne = podobienstwa[pozycje_znane, indeksy_prawdziwe]
    obce = (
        podobienstwa[pozycje_obce].max(axis=1)
        if pozycje_obce
        else np.zeros(0, dtype=float)
    )
    krzywa = krzywa_i_eer(wlasne, obce)

    na_osobe: dict[str, dict] = {}
    for osoba in osoby:
        pozycje = [
            numer
            for numer, prawdziwa in enumerate(prawdziwe_znane)
            if prawdziwa == osoba
        ]
        if not pozycje:
            continue
        poprawne = sum(
            przewidziane_znane[numer] == osoba for numer in pozycje
        )
        na_osobe[osoba] = {
            "zdjecia": len(pozycje),
            "poprawne": poprawne,
            "recall": round(poprawne / len(pozycje), 4),
        }

    trafienia = np.array(
        [
            float(prawdziwa == przewidziana)
            for prawdziwa, przewidziana in zip(prawdziwe_znane, przewidziane_znane)
        ],
        dtype=float,
    )
    akceptacje_obcych = np.array(
        [float(przewidziana != NAZWA_NIEZNANEJ) for przewidziana in przewidziane_obce],
        dtype=float,
    )
    odrzucenia_znanych = np.array(
        [float(przewidziana == NAZWA_NIEZNANEJ) for przewidziana in przewidziane_znane],
        dtype=float,
    )
    trafienia_zamknieta = (
        np.array(
            [
                float(int(podobienstwa[pozycje_znane[numer]].argmax()) == prawdziwy)
                for numer, prawdziwy in enumerate(indeksy_prawdziwe)
            ],
            dtype=float,
        )
        if indeksy_prawdziwe
        else np.zeros(0, dtype=float)
    )

    return {
        "accuracy_zamknieta": round(
            accuracy_zamknieta(
                podobienstwa[pozycje_znane], indeksy_prawdziwe
            ),
            4,
        ),
        "accuracy_otwarta": metryki["accuracy"],
        "far": metryki["far"],
        "frr": metryki["frr"],
        "eer": krzywa["eer"] if krzywa else None,
        "auc": auc(wlasne, obce),
        "poprawne": metryki["poprawne"],
        "liczba_znanych": metryki["liczba_znanych"],
        "zaakceptowani_obcy": metryki["zaakceptowani_obcy"],
        "liczba_obcych": metryki["liczba_obcych"],
        "odrzucone_znane": metryki["odrzucone_znane"],
        "na_osobe": na_osobe,
        "przedzialy_ufnosci": przedzialy_ufnosci(
            trafienia,
            akceptacje_obcych,
            odrzucenia_znanych,
            wlasne,
            obce,
            n_bootstrap=n_bootstrap,
            seed=seed,
            pelne=pelne_przedzialy,
            trafienia_zamknieta=trafienia_zamknieta,
        ),
    }


# =========================================================================
# Odporność testu życia (opcjonalna - tylko gdy są próbki)
# =========================================================================
def wczytaj_probki_zycia() -> tuple[dict[str, list[Path]], str | None]:
    """Szuka próbek żywych twarzy i ataków.

    Najpierw prawdziwe próbki (`data/liveness/zywe` i `.../atak`). Jeśli
    którejś klasy brakuje, używamy zestawu demo i wyraźnie oznaczamy go w
    raporcie. Dzięki temu panel pokazuje przykład, ale nikt nie pomyli go
    z wnioskiem z prawdziwych danych.
    """
    for folder, zrodlo in (
        (FOLDER_ZYCIE, "prawdziwe"),
        (FOLDER_ZYCIE / "demo", "demo"),
    ):
        probki = {
            klasa: sorted(
                plik
                for plik in (folder / klasa).iterdir()
                if plik.is_file() and plik.suffix.lower() in ROZSZERZENIA_OBRAZOW
            )
            if (folder / klasa).is_dir()
            else []
            for klasa in ("zywe", "atak")
        }
        if probki["zywe"] and probki["atak"]:
            return probki, zrodlo
    return {"zywe": [], "atak": []}, None


def ocen_zycie_wariantu(
    probki: dict[str, list[Path]],
    wariant: str,
    prog: float = DOMYSLNY_PROG,
    seed: int = 0,
) -> dict:
    """Sprawdza, czy heurystyka życia dalej odróżnia żywe twarze od ataków."""
    wyniki = {"zywe": [], "atak": []}
    for klasa in ("zywe", "atak"):
        for indeks, plik in enumerate(probki.get(klasa, [])):
            with Image.open(plik) as obraz:
                obraz = obraz.convert("RGB")
                obraz = przeksztalc(obraz, wariant, seed=seed + indeks)
            tablica_bgr = np.asarray(obraz)[:, :, ::-1].copy()
            ocena = ocen_zycie(tablica_bgr, prog=prog)
            wyniki[klasa].append(float(ocena["wynik"]))

    liczba_zywych = len(wyniki["zywe"])
    liczba_atakow = len(wyniki["atak"])
    if not liczba_zywych or not liczba_atakow:
        return {"dostepne": False}

    zywe_ok = sum(1 for wynik in wyniki["zywe"] if wynik >= prog)
    atak_ok = sum(1 for wynik in wyniki["atak"] if wynik < prog)
    razem = liczba_zywych + liczba_atakow
    return {
        "dostepne": True,
        "prog": round(float(prog), 4),
        "accuracy": round((zywe_ok + atak_ok) / razem, 4),
        "tpr": round(zywe_ok / liczba_zywych, 4),
        "tnr": round(atak_ok / liczba_atakow, 4),
        "zywe_poprawne": zywe_ok,
        "zywe_razem": liczba_zywych,
        "atak_poprawne": atak_ok,
        "atak_razem": liczba_atakow,
        "wynik_sredni_zywe": round(float(np.mean(wyniki["zywe"])), 4),
        "wynik_sredni_atak": round(float(np.mean(wyniki["atak"])), 4),
        "przedzial_ufnosci": przedzial_ufnosci_proporcji(zywe_ok + atak_ok, razem),
    }


# =========================================================================
# Wnioski
# =========================================================================
def _format_procent(wartosc: float | None) -> str:
    return f"{wartosc:.1%}" if wartosc is not None else "brak"


def zbuduj_wnioski(warianty: list[dict], zycie: dict | None = None) -> list[str]:
    """Buduje krótkie, ostrożne wnioski na podstawie policzonych liczb."""
    bazowy = next(
        (wpis for wpis in warianty if wpis["nazwa"] == NAZWA_ORYGINALU),
        None,
    )
    if bazowy is None:
        return []

    metryki_bazowe = bazowy["metryki"]
    porownywalne = [
        wpis
        for wpis in warianty
        if wpis["nazwa"] != NAZWA_ORYGINALU
        and wpis["metryki"]["accuracy_otwarta"] is not None
    ]
    wnioski: list[str] = []

    if porownywalne:
        najgorszy = min(
            porownywalne,
            key=lambda wpis: wpis["metryki"]["accuracy_otwarta"],
        )
        spadek = (
            (metryki_bazowe["accuracy_otwarta"] or 0.0)
            - (najgorszy["metryki"]["accuracy_otwarta"] or 0.0)
        )
        if spadek > 0.0:
            wnioski.append(
                f"Największy spadek accuracy otwartej dał wariant "
                f"„{najgorszy['etykieta']}”: "
                f"{_format_procent(metryki_bazowe['accuracy_otwarta'])} → "
                f"{_format_procent(najgorszy['metryki']['accuracy_otwarta'])} "
                f"(-{spadek:.1%})."
            )
        else:
            wnioski.append(
                "Żadne z zastosowanych zniekształceń nie obniżyło accuracy "
                "otwartej względem oryginału. To dobry sygnał, ale przy małym "
                "teście może być przypadkiem."
            )

        najgorszy_far = max(
            porownywalne,
            key=lambda wpis: wpis["metryki"]["far"] or 0.0,
        )
        far_bazowy = metryki_bazowe["far"] or 0.0
        far_najgorszy = najgorszy_far["metryki"]["far"] or 0.0
        if far_najgorszy > far_bazowy:
            wnioski.append(
                f"Najwięcej obcych osób zaakceptował wariant "
                f"„{najgorszy_far['etykieta']}” (FAR "
                f"{_format_procent(far_najgorszy)} vs "
                f"{_format_procent(far_bazowy)} w oryginale)."
            )
        else:
            wnioski.append(
                "Żaden wariant nie zwiększył FAR względem oryginału - "
                "zniekształcenia nie otworzyły furtki dla obcych."
            )

        if metryki_bazowe["accuracy_otwarta"] is not None:
            spadki = [
                (metryki_bazowe["accuracy_otwarta"] or 0.0)
                - (wpis["metryki"]["accuracy_otwarta"] or 0.0)
                for wpis in porownywalne
            ]
            if spadki and max(spadki) < 0.05:
                wnioski.append(
                    "Wszystkie spadki accuracy są mniejsze niż 5 punktów "
                    "procentowych. Model wygląda na odporny na te zaburzenia, "
                    "ale test jest mały - nie traktuj tego jak gwarancji."
                )

    if zycie and zycie.get("dostepne"):
        bazowy_zycia = (zycie.get("warianty") or [{}])[0]
        wnioski.append(
            "Test życia również przeszedł przez te same zniekształcenia: "
            f"accuracy {_format_procent(bazowy_zycia.get('accuracy'))}, "
            f"TPR {_format_procent(bazowy_zycia.get('tpr'))}, "
            f"TNR {_format_procent(bazowy_zycia.get('tnr'))}. "
            f"Źródło próbek: {zycie.get('zrodlo', 'brak')}."
        )

    wnioski.append(
        "To test SYMULOWANY: zniekształcenia nakładamy sztucznie na zdjęcia "
        "testowe. Pokazuje wrażliwość modelu, ale nie zastępuje zdjęć z "
        "prawdziwie trudnych warunków (krok 9 - test trudny)."
    )
    wnioski.append(
        "Przy kilkudziesięciu zdjęciach jedna pomyłka zmienia wynik o kilka "
        "punktów procentowych. Różnice 1-2 punktów nie są dowodem na "
        "wyższość jednego wariantu."
    )
    return wnioski


# =========================================================================
# Wykresy
# =========================================================================
def _matplotlib():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def wykres_metryk(warianty: list[dict], sciezka: Path) -> None:
    """Grupowane słupki: accuracy, FAR i FRR dla każdego wariantu."""
    plt = _matplotlib()
    etykiety = [wpis["etykieta"] for wpis in warianty]
    metryki = [
        ("Accuracy (otw.)", "accuracy_otwarta", "#198754"),
        ("FAR", "far", "#dc3545"),
        ("FRR", "frr", "#fd7e14"),
    ]
    x = np.arange(len(warianty))
    szerokosc = 0.8 / len(metryki)

    rysunek, os = plt.subplots(figsize=(10.5, 5.2))
    for numer, (nazwa, klucz, kolor) in enumerate(metryki):
        wartosci = [
            wpis["metryki"].get(klucz) or 0.0 for wpis in warianty
        ]
        przesuniecie = (numer - (len(metryki) - 1) / 2) * szerokosc
        os.bar(x + przesuniecie, wartosci, szerokosc, label=nazwa, color=kolor)
        for indeks, wartosc in enumerate(wartosci):
            os.text(
                indeks + przesuniecie,
                wartosc + 0.02,
                f"{wartosc:.0%}",
                ha="center",
                fontsize=7,
            )
    os.set_xticks(x, etykiety, rotation=20, ha="right")
    os.set_ylim(0.0, 1.1)
    os.set_ylabel("wartość (0-1)")
    os.set_title("Odporność rozpoznawania na zniekształcenia obrazu")
    os.grid(axis="y", alpha=0.25)
    os.legend(fontsize=8)
    rysunek.tight_layout()
    rysunek.savefig(sciezka, dpi=140)
    plt.close(rysunek)


def wykres_spadku(warianty: list[dict], sciezka: Path) -> None:
    """Poziome słupki: zmiana accuracy względem oryginału."""
    plt = _matplotlib()
    porownywalne = [
        wpis for wpis in warianty if wpis["nazwa"] != NAZWA_ORYGINALU
    ]
    etykiety = [wpis["etykieta"] for wpis in porownywalne]
    # Delta jest już policzona w raporcie względem wariantu "oryginał".
    zmiany = [
        wpis.get("delta", {}).get("accuracy_otwarta") or 0.0
        for wpis in porownywalne
    ]
    kolory = ["#198754" if zmiana >= 0 else "#dc3545" for zmiana in zmiany]

    rysunek, os = plt.subplots(figsize=(9.0, 4.8))
    os.barh(etykiety, zmiany, color=kolory)
    os.axvline(0.0, color="#495057", linewidth=1)
    for indeks, zmiana in enumerate(zmiany):
        os.text(
            zmiana + (0.005 if zmiana >= 0 else -0.005),
            indeks,
            f"{zmiana:+.1%}",
            va="center",
            ha="left" if zmiana >= 0 else "right",
            fontsize=8,
        )
    os.set_xlabel("zmiana accuracy otwartej względem oryginału")
    os.set_title("Które zniekształcenie najbardziej szkodzi modelowi?")
    os.grid(axis="x", alpha=0.25)
    rysunek.tight_layout()
    rysunek.savefig(sciezka, dpi=140)
    plt.close(rysunek)


def wykres_zycia(zycie: dict, sciezka: Path) -> None:
    """Słupki TPR/TNR/accuracy dla wariantów testu życia."""
    plt = _matplotlib()
    warianty = zycie.get("warianty", [])
    etykiety = [wpis["etykieta"] for wpis in warianty]
    metryki = [
        ("TPR (żywe)", "tpr", "#198754"),
        ("TNR (ataki)", "tnr", "#0d6efd"),
        ("Accuracy", "accuracy", "#6f42c1"),
    ]
    x = np.arange(len(warianty))
    szerokosc = 0.8 / len(metryki)
    rysunek, os = plt.subplots(figsize=(10.5, 5.0))
    for numer, (nazwa, klucz, kolor) in enumerate(metryki):
        wartosci = [
            wpis.get(klucz) if wpis.get(klucz) is not None else 0.0
            for wpis in warianty
        ]
        przesuniecie = (numer - (len(metryki) - 1) / 2) * szerokosc
        os.bar(x + przesuniecie, wartosci, szerokosc, label=nazwa, color=kolor)
    os.set_xticks(x, etykiety, rotation=20, ha="right")
    os.set_ylim(0.0, 1.1)
    os.set_ylabel("wartość (0-1)")
    os.set_title("Odporność testu życia na zniekształcenia obrazu")
    os.grid(axis="y", alpha=0.25)
    os.legend(fontsize=8)
    rysunek.tight_layout()
    rysunek.savefig(sciezka, dpi=140)
    plt.close(rysunek)
