"""Antyspoofing: czy przed kamerą jest żywa twarz, a nie zdjęcie lub ekran?

DLA UCZNIÓW - po co osobny moduł?

Rozpoznawanie twarzy odpowiada na pytanie "KTO to jest?". Ale model nie wie,
czy patrzy na prawdziwą twarz, czy na zdjęcie tej osoby trzymane przed kamerą.
To właśnie atak prezentacyjny (presentation attack): wydruk, zdjęcie w telefonie
albo film odtworzony na ekranie. System, który tego nie sprawdza, można oszukać
w kilka sekund.

Ten moduł NIE jest wytrenowanym modelem antyspoofingowym. To uczciwa,
przejrzysta heurystyka oparta na dwóch obserwacjach:

1. **Wydruk i rozmyte zdjęcie tracą szczegóły.** Prawdziwa twarz w kamerze ma
   drobne tekstury (skóra, rzęsy, odbicia). Wydruk jest zwykle mniej ostry,
   a zdjęcie zrobione z drugiej ręki bywa poruszone. Mierzymy wariancję
   laplasjanu ("ostrość") i udział energii w wysokich częstotliwościach.

2. **Ekran zostawia regularną siatkę pikseli.** Kiedy kamera patrzy na monitor
   lub telefon, powstają prążki (moiré) i powtarzalne piki w widmie FFT.
   Usuwamy gładkie tło widma i mierzymy, jak wyraźne są pozostałe piki.

Na tej podstawie liczymy "wynik życia" od 0 do 1:
  - 1.0 - nic nie wygląda podejrzanie,
  - 0.0 - cecha wyraźnie typowa dla ataku.
Decyzja: wynik >= próg (domyślnie 0,6) => "żywa", niżej => "podejrzana".

OGRANICZENIA (ważne, przeczytaj z klasą):
  - To heurystyka, a nie zabezpieczenie. Zdjęcie na ekranie przy dobrym świetle
    i ostrym obiektywie potrafi jej umknąć. Prawdziwe systemy używają sieci
    neuronowych (np. MiniFASNet) albo testu aktywnego (mrugnięcie, obrót głowy).
  - Odrzucamy też część prawdziwych, rozmazanych twarzy - to świadomy
    kompromis. Próg można przesunąć suwakiem w panelu.
  - Próbki do oceny zbieraj WŁASNYM sprzętem: wydrukuj zdjęcie, pokaż je
    w telefonie, zrób zdjęcie ekranu. Dopiero na takich danych widać, czy
    heurystyka działa w Waszej sali.
"""

from __future__ import annotations

import json
import math
import re
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from common.dane_osob import nastepny_numer_zdjecia
from common.imgio import wczytaj_obraz, zapisz_obraz

KORZEN = Path(__file__).resolve().parent.parent
FOLDER_PROBEK = KORZEN / "data" / "liveness"
FOLDER_RAPORTU = KORZEN / "models" / "antyspoofing"
PLIK_RAPORTU = FOLDER_RAPORTU / "raport_antyspoofing.json"

KLASY = ("zywe", "atak")
PREFIKSY = {"zywe": "zywa", "atak": "atak"}
ROZSZERZENIA = {".jpg", ".jpeg", ".png"}

# Grupa to nazwa źródła próbek (np. osoba albo jedna sesja ataku).
# Zapisujemy ją w nazwie pliku przed separatorem ``__``, żeby podział na
# trening/walidację/test mógł trzymać całą grupę razem i nie przeciekać.
_POLSKIE_LITERY = str.maketrans(
    "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ",
    "acelnoszzACELNOSZZ",
)

# Rozmiar, na jakim liczymy cechy. Stały rozmiar sprawia, że wynik nie zależy
# od tego, jak blisko kamery stoi osoba (wszystko sprowadzamy do 224x224).
ROZMIAR_ANALIZY = 224

DOMYSLNY_PROG = 0.6
MAKS_PROBEK_OCENY = 3000

# Progi cech dobrane na zdjęciach z data/processed/train (prawdziwe twarze
# z kamer) oraz na symulacjach wydruku i ekranu. Zmiana tych liczb to dobry
# eksperyment dla uczniów - patrz README, krok 10.
PROG_OSTROSCI_MALA = 15.0
PROG_OSTROSCI_DUZA = 65.0
PROG_PIKOW_MALA = 2.30
PROG_PIKOW_DUZA = 2.62
PROG_PIKOW_MAX_MALA = 3.9
PROG_PIKOW_MAX_DUZA = 4.7


def _ogranicz(wartosc: float, dol: float = 0.0, gora: float = 1.0) -> float:
    """Przycina liczbę do przedziału [dol, gora]."""
    return max(dol, min(gora, float(wartosc)))


def _skala(wartosc: float, start: float, koniec: float) -> float:
    """Zamienia wartość cechy na 0..1 (liniowo między start i koniec)."""
    if koniec <= start:
        return 0.0
    return _ogranicz((wartosc - start) / (koniec - start))


def _podejrzenie_rozmycia(ostrosc: float) -> float:
    """1.0 = obraz bardzo rozmyty, 0.0 = wystarczająco ostry.

    Skala logarytmiczna, bo wariancja laplasjanu rośnie bardzo nierówno:
    między zdjęciem ostrym i lekko rozmytym jest duża różnica, a między dwoma
    ostrymi - niewielka.
    """
    ostrosc = max(float(ostrosc), 1e-6)
    return 1.0 - _skala(
        math.log(ostrosc), math.log(PROG_OSTROSCI_MALA), math.log(PROG_OSTROSCI_DUZA)
    )


def _podejrzenie_siatki(piki: float, piki_max: float) -> float:
    """1.0 = w widmie widać regularne piki (typowe dla ekranu/moiré)."""
    return max(
        _skala(piki, PROG_PIKOW_MALA, PROG_PIKOW_DUZA),
        _skala(piki_max, PROG_PIKOW_MAX_MALA, PROG_PIKOW_MAX_DUZA),
    )


def cechy_zycia(twarz_bgr: np.ndarray) -> dict:
    """Liczy cechy obrazu, na których opiera się decyzja o "życiu".

    Zwraca słownik z wartościami, które panel pokazuje jako diagnostykę:
      - ``ostrosc`` - wariancja laplasjanu (wyżej = więcej detalu),
      - ``szczegoly`` - udział energii wysokich częstotliwości w widmie,
      - ``piki`` - średnia jasność najwyższych pików widma (po odjęciu tła),
      - ``piki_max`` - najwyższy pik widma,
      - ``nasycenie`` - średnie nasycenie kolorów (0..1),
      - ``kontrast`` - odchylenie standardowe jasności.
    """
    obraz = np.asarray(twarz_bgr)
    if obraz.ndim != 3 or obraz.shape[2] != 3:
        raise ValueError("Twarz musi być obrazem kolorowym (trzy kanały BGR).")
    if obraz.shape[0] < 16 or obraz.shape[1] < 16:
        raise ValueError("Twarz jest za mała, żeby ocenić jej żywotność.")

    obraz = cv2.resize(
        obraz, (ROZMIAR_ANALIZY, ROZMIAR_ANALIZY), interpolation=cv2.INTER_AREA
    )
    szary = cv2.cvtColor(obraz, cv2.COLOR_BGR2GRAY)
    szary_f = szary.astype(np.float32)

    # 1. Ostrość: laplasjan wykrywa szybkie zmiany jasności (krawędzie, detal).
    laplasjan = cv2.Laplacian(szary, cv2.CV_64F)
    ostrosc = float(laplasjan.var())

    # 2. Widmo: okno Hanna ogranicza "przecieki" krawędzi obrazu. Potem
    # odejmujemy gładkie tło widma, żeby zostały tylko wyraźne piki.
    n = ROZMIAR_ANALIZY
    okno = np.outer(np.hanning(n), np.hanning(n)).astype(np.float32)
    widmo = np.abs(np.fft.fftshift(np.fft.fft2(szary_f * okno)))
    log_widmo = np.log1p(widmo)
    tlo = cv2.GaussianBlur(log_widmo, (0, 0), 4)
    reszta = log_widmo - tlo

    y, x = np.ogrid[:n, :n]
    promien = np.hypot(y - n / 2, x - n / 2)
    pasmo = (promien > 0.10 * n) & (promien < 0.45 * n)
    odchylenie = float(np.std(reszta[promien > 2])) + 1e-6
    wartosci = np.sort(reszta[pasmo])
    ile_pikow = max(1, int(wartosci.size * 0.002))
    piki = float(np.mean(wartosci[-ile_pikow:])) / odchylenie
    piki_max = float(wartosci[-1]) / odchylenie

    energia = widmo**2
    energia_calkowita = float(energia[promien > 3].sum()) + 1e-9
    szczegoly = float(energia[promien > 0.18 * n].sum()) / energia_calkowita

    hsv = cv2.cvtColor(obraz, cv2.COLOR_BGR2HSV)
    nasycenie = float(hsv[:, :, 1].mean()) / 255.0
    kontrast = float(szary.std())

    return {
        "ostrosc": round(ostrosc, 4),
        "szczegoly": round(szczegoly, 4),
        "piki": round(piki, 4),
        "piki_max": round(piki_max, 4),
        "nasycenie": round(nasycenie, 4),
        "kontrast": round(kontrast, 4),
    }


def powody_decyzji(podejrzenia: dict, zywa: bool) -> list[str]:
    """Buduje czytelne wyjaśnienie decyzji na podstawie podejrzeń.

    Wydzielone z ``ocen_zycie``, bo panel wygładza wynik między klatkami
    i po zmianie decyzji musi pokazać powody pasujące do WYGŁADZONEGO wyniku.
    """
    if zywa:
        return [
            "Kamera widzi obraz o naturalnej ostrości i bez regularnej siatki, "
            "typowej dla ekranu. To jeszcze nie gwarancja - heurystyka nie "
            "wykryje każdego ataku."
        ]
    powody = []
    if podejrzenia.get("rozmycie", 0.0) >= 0.5:
        powody.append(
            "Obraz ma zbyt mało szczegółów (jest rozmyty) - tak wygląda "
            "zdjęcie wydrukowane albo poruszone."
        )
    if podejrzenia.get("siatka", 0.0) >= 0.5:
        powody.append(
            "W obrazie widać powtarzalne piki widma, czyli siatkę pikseli "
            "albo prążki (moiré) - typowy ślad ekranu."
        )
    if not powody:
        powody.append("Wynik spadł poniżej progu, choć żaden pojedynczy sygnał nie dominuje.")
    return powody


def ocen_zycie(twarz_bgr: np.ndarray, prog: float = DOMYSLNY_PROG) -> dict:
    """Zwraca wynik życia (0..1), decyzję, powody i cechy obrazu.

    ``wynik = 1 - najsilniejsze podejrzenie``. Bierzemy maksimum, a nie
    średnią, bo JEDEN wyraźny sygnał ataku wystarcza, żeby się nie zgodzić -
    tak samo jak w prawdziwym zabezpieczeniu.
    """
    if not 0.0 <= prog <= 1.0:
        raise ValueError("Próg życia musi być liczbą od 0 do 1.")

    start = time.perf_counter()
    cechy = cechy_zycia(twarz_bgr)
    podejrzenia = {
        "rozmycie": round(_podejrzenie_rozmycia(cechy["ostrosc"]), 4),
        "siatka": round(_podejrzenie_siatki(cechy["piki"], cechy["piki_max"]), 4),
    }
    wynik = 1.0 - max(podejrzenia.values())
    zywa = wynik >= prog

    return {
        "wynik": round(float(wynik), 4),
        "zywa": zywa,
        "decyzja": "zywa" if zywa else "podejrzana",
        "prog": round(float(prog), 4),
        "podejrzenia": podejrzenia,
        "cechy": cechy,
        "powody": powody_decyzji(podejrzenia, zywa),
        "czas_ms": int((time.perf_counter() - start) * 1000),
    }


def _nazwa_grupy(grupa: str | None) -> str | None:
    """Czyści nazwę grupy, żeby była bezpieczna w nazwie pliku.

    Puste pole oznacza brak grupy (stare próbki). Polskie litery zamieniamy
    na ASCII, a spacje i znaki specjalne na podkreślenia.
    """
    if grupa is None:
        return None
    tekst = str(grupa).strip()
    if not tekst:
        return None
    tekst = tekst.translate(_POLSKIE_LITERY).lower()
    tekst = re.sub(r"[^a-z0-9]+", "_", tekst).strip("_")
    tekst = tekst[:40].strip("_")
    if not tekst:
        raise ValueError(
            "Nazwa grupy musi zawierać co najmniej jedną literę lub cyfrę."
        )
    return tekst


def _nastepny_numer_grupy(katalog: Path, grupa: str, prefiks: str) -> int:
    """Numeruje próbki osobno w każdej grupie (np. ``osoba_01__zywa_0003``)."""
    wzorzec = re.compile(
        rf"^{re.escape(grupa)}__{re.escape(prefiks)}_(\d+)\.jpg$",
        re.IGNORECASE,
    )
    numery = [
        int(dopasowanie.group(1))
        for plik in katalog.glob(f"{grupa}__{prefiks}_*.jpg")
        if (dopasowanie := wzorzec.match(plik.name)) is not None
    ]
    return max(numery, default=-1) + 1


def zapisz_probowke(
    twarz_bgr: np.ndarray,
    klasa: str,
    folder: Path | None = None,
    grupa: str | None = None,
) -> dict:
    """Zapisuje wycinek twarzy 224x224 do zbioru próbek.

    ``klasa`` to "zywe" (prawdziwa twarz) albo "atak" (zdjęcie, ekran).
    ``grupa`` to nazwa źródła (np. ``osoba_01``); wszystkie warianty tej samej
    osoby lub tego samego wydruku powinny mieć tę samą grupę. Dzięki temu
    podział na trening/walidację/test nie rozdziela wariantów jednego źródła.
    Numeracja rośnie w obrębie grupy, więc kolejne próbki nie nadpisują się.
    """
    if klasa not in KLASY:
        raise ValueError(f"Klasa próbki musi być jedną z: {', '.join(KLASY)}.")

    obraz = np.asarray(twarz_bgr)
    if obraz.ndim != 3 or obraz.shape[2] != 3:
        raise ValueError("Próbka musi być obrazem kolorowym (trzy kanały BGR).")
    obraz = cv2.resize(obraz, (ROZMIAR_ANALIZY, ROZMIAR_ANALIZY), interpolation=cv2.INTER_AREA)

    grupa = _nazwa_grupy(grupa)
    katalog = (folder or FOLDER_PROBEK) / klasa
    katalog.mkdir(parents=True, exist_ok=True)
    prefiks = PREFIKSY[klasa]
    if grupa:
        numer = _nastepny_numer_grupy(katalog, grupa, prefiks)
        sciezka = katalog / f"{grupa}__{prefiks}_{numer:04d}.jpg"
    else:
        numer = nastepny_numer_zdjecia(katalog, prefiks)
        sciezka = katalog / f"{prefiks}_{numer:04d}.jpg"
    if not zapisz_obraz(sciezka, obraz):
        raise RuntimeError(f"Nie udało się zapisać próbki: {sciezka}")
    return {
        "klasa": klasa,
        "plik": sciezka.relative_to(KORZEN).as_posix()
        if _wewnatrz(sciezka, KORZEN)
        else str(sciezka),
        "numer": numer,
        "grupa": grupa or sciezka.stem,
    }


def policz_zbior(folder: Path | None = None) -> dict:
    """Liczy próbki i grupy w podfolderach ``zywe`` i ``atak``.

    Liczba grup jest ważna dla treningu: podział idzie całymi grupami, więc
    zbyt mało grup oznacza, że nie da się uczciwie wydzielić testu.
    """
    baza = folder or FOLDER_PROBEK
    pliki = {klasa: _lista_plikow(baza / klasa) for klasa in KLASY}
    grupy: dict[str, set[str]] = {}
    bez_grup = 0
    for klasa, lista in pliki.items():
        for plik in lista:
            if "__" not in plik.stem:
                bez_grup += 1
            grupa = plik.stem.split("__")[0]
            grupy.setdefault(grupa, set()).add(klasa)
    liczby = {klasa: len(lista) for klasa, lista in pliki.items()}
    return {
        "folder": baza.relative_to(KORZEN).as_posix()
        if _wewnatrz(baza, KORZEN)
        else str(baza),
        "zywe": liczby["zywe"],
        "atak": liczby["atak"],
        "razem": liczby["zywe"] + liczby["atak"],
        "gotowe": liczby["zywe"] > 0 and liczby["atak"] > 0,
        "grupy": len(grupy),
        "grupy_mieszane": sum(
            1 for klasy in grupy.values() if klasy == set(KLASY)
        ),
        "grupy_zywe": sum(1 for klasy in grupy.values() if "zywe" in klasy),
        "grupy_atak": sum(1 for klasy in grupy.values() if "atak" in klasy),
        "bez_grup": bez_grup,
    }


def _wewnatrz(sciezka: Path, katalog: Path) -> bool:
    try:
        sciezka.resolve().relative_to(katalog.resolve())
        return True
    except ValueError:
        return False


def _lista_plikow(katalog: Path) -> list[Path]:
    if not katalog.is_dir():
        return []
    return sorted(
        plik
        for plik in katalog.iterdir()
        if plik.is_file() and plik.suffix.lower() in ROZSZERZENIA
    )


def wycinek_twarzy(obraz: np.ndarray, detektor=None) -> np.ndarray:
    """Wycina największą twarz, jeśli zdjęcie jest duże; inaczej zwraca całość.

    Próbki z panelu mają już 224x224 i są wyciętą twarzą. Dla dowolnego zdjęcia
    z dysku (np. zdjęcia z telefonu) warto najpierw znaleźć twarz, żeby tło
    nie zaburzało cech.
    """
    wysokosc, szerokosc = obraz.shape[:2]
    if max(wysokosc, szerokosc) <= 320 or detektor is None:
        return obraz

    twarze = detektor.wykryj(obraz)
    if not twarze:
        return obraz
    najwieksza = max(twarze, key=lambda twarz: twarz.w * twarz.h)
    wycinek = najwieksza.wytnij(obraz)
    return wycinek if wycinek.size > 0 else obraz


def _wczytaj_detektor():
    """Tworzy detektor tylko wtedy, gdy jest naprawdę potrzebny."""
    try:
        from common.face_detector import DetektorTwarzy

        return DetektorTwarzy()
    except Exception:  # noqa: BLE001 - brak detektora nie blokuje oceny
        return None


def _statystyki(wartosci: list[float]) -> dict:
    if not wartosci:
        return {"srednia": None, "mediana": None, "min": None, "max": None}
    tablica = np.asarray(wartosci, dtype=float)
    return {
        "srednia": round(float(tablica.mean()), 4),
        "mediana": round(float(np.median(tablica)), 4),
        "min": round(float(tablica.min()), 4),
        "max": round(float(tablica.max()), 4),
    }


def _metryki(
    wyniki_zywe: list[dict],
    wyniki_atak: list[dict],
    prog: float,
    n_bootstrap: int,
) -> dict:
    """Liczby, które trafiają do raportu (FAR, FRR, accuracy, EER, AUC, CI)."""
    from common.metryki import (
        auc,
        krzywa_i_eer,
        przedzialy_ufnosci,
    )

    wlasne = np.array([wpis["wynik"] for wpis in wyniki_zywe], dtype=float)
    obce = np.array([wpis["wynik"] for wpis in wyniki_atak], dtype=float)

    if len(wlasne) == 0 or len(obce) == 0:
        raise ValueError(
            "Do oceny potrzebne są próbki obu klas: 'zywe' i 'atak'. "
            "Zbierz je w panelu (zakładka Żywa twarz)."
        )

    zaakceptowane_ataki = obce >= prog
    odrzucone_zywe = wlasne < prog
    trafienia = np.concatenate(
        [
            (~odrzucone_zywe).astype(int),
            (~zaakceptowane_ataki).astype(int),
        ]
    )

    krzywa = krzywa_i_eer(wlasne, obce)
    auc_wynik = auc(wlasne, obce)
    ci = przedzialy_ufnosci(
        trafienia,
        zaakceptowane_ataki.astype(int),
        odrzucone_zywe.astype(int),
        wlasne,
        obce,
        n_bootstrap=max(50, int(n_bootstrap)),
    )

    return {
        "prog": round(float(prog), 4),
        "accuracy": round(float(trafienia.mean()), 4),
        "far": round(float(zaakceptowane_ataki.mean()), 4),
        "zaakceptowane_ataki": int(zaakceptowane_ataki.sum()),
        "liczba_atakow": int(len(obce)),
        "frr": round(float(odrzucone_zywe.mean()), 4),
        "odrzucone_zywe": int(odrzucone_zywe.sum()),
        "liczba_zywych": int(len(wlasne)),
        "eer": krzywa["eer"] if krzywa else None,
        "prog_eer": krzywa["prog"] if krzywa else None,
        "auc": auc_wynik,
        "przedzialy_ufnosci": ci,
    }


def _przebieg_progow(wyniki_zywe: list[dict], wyniki_atak: list[dict]) -> list[dict]:
    """Tabela "co by było, gdyby próg był inny" - dla uczniów i panelu."""
    wlasne = [wpis["wynik"] for wpis in wyniki_zywe]
    obce = [wpis["wynik"] for wpis in wyniki_atak]
    przebieg = []
    for prog in [round(0.30 + 0.05 * krok, 2) for krok in range(13)]:
        far = sum(1 for wynik in obce if wynik >= prog) / max(1, len(obce))
        frr = sum(1 for wynik in wlasne if wynik < prog) / max(1, len(wlasne))
        przebieg.append(
            {
                "prog": prog,
                "far": round(far, 4),
                "frr": round(frr, 4),
                "accuracy": round(
                    (sum(1 for w in wlasne if w >= prog) + sum(1 for w in obce if w < prog))
                    / max(1, len(wlasne) + len(obce)),
                    4,
                ),
            }
        )
    return przebieg


def _bledy(wyniki_zywe: list[dict], wyniki_atak: list[dict], prog: float) -> list[dict]:
    """Najciekawsze pomyłki: ataki przepuszczone i żywe odrzucone."""
    przepuszczone = [
        {
            "plik": wpis["plik"],
            "klasa": "atak",
            "wynik": wpis["wynik"],
            "typ": "atak zaakceptowany",
            "powody": wpis["powody"],
        }
        for wpis in wyniki_atak
        if wpis["wynik"] >= prog
    ]
    odrzucone = [
        {
            "plik": wpis["plik"],
            "klasa": "zywe",
            "wynik": wpis["wynik"],
            "typ": "żywa twarz odrzucona",
            "powody": wpis["powody"],
        }
        for wpis in wyniki_zywe
        if wpis["wynik"] < prog
    ]
    przepuszczone.sort(key=lambda wpis: -wpis["wynik"])
    odrzucone.sort(key=lambda wpis: wpis["wynik"])
    return (przepuszczone + odrzucone)[:10]


def _matplotlib():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def _wykres_rozkladu(
    wyniki_zywe: list[dict], wyniki_atak: list[dict], prog: float, sciezka: Path
) -> None:
    plt = _matplotlib()
    zywe = [wpis["wynik"] for wpis in wyniki_zywe]
    ataki = [wpis["wynik"] for wpis in wyniki_atak]

    rysunek, os = plt.subplots(figsize=(8.5, 4.5))
    przedzialy = np.linspace(0.0, 1.0, 21)
    os.hist(zywe, bins=przedzialy, alpha=0.65, label="żywe twarze", color="#198754")
    os.hist(ataki, bins=przedzialy, alpha=0.65, label="ataki (zdjęcia/ekrany)", color="#dc3545")
    os.axvline(prog, color="#212529", linestyle="--", linewidth=1.4, label=f"próg {prog:.2f}")
    os.set_xlim(0, 1)
    os.set_xlabel("wynik życia (1 = pewnie żywa, 0 = pewnie atak)")
    os.set_ylabel("liczba próbek")
    os.set_title("Rozkład wyniku życia dla obu klas")
    os.legend(loc="upper left")
    os.grid(axis="y", alpha=0.25)
    rysunek.tight_layout()
    rysunek.savefig(sciezka, dpi=140)
    plt.close(rysunek)


def _wykres_podejrzen(
    wyniki_zywe: list[dict], wyniki_atak: list[dict], sciezka: Path
) -> None:
    plt = _matplotlib()
    klucze = ("rozmycie", "siatka")
    nazwy = ("rozmycie / brak detalu", "siatka ekranu")
    srednie_zywe = [
        float(np.mean([wpis["podejrzenia"][klucz] for wpis in wyniki_zywe])) for klucz in klucze
    ]
    srednie_atak = [
        float(np.mean([wpis["podejrzenia"][klucz] for wpis in wyniki_atak])) for klucz in klucze
    ]

    polozenia = np.arange(len(klucze))
    szerokosc = 0.36
    rysunek, os = plt.subplots(figsize=(8.5, 4.2))
    os.bar(polozenia - szerokosc / 2, srednie_zywe, szerokosc, label="żywe", color="#198754")
    os.bar(polozenia + szerokosc / 2, srednie_atak, szerokosc, label="ataki", color="#dc3545")
    os.set_xticks(polozenia, nazwy)
    os.set_ylim(0, 1)
    os.set_ylabel("średnie podejrzenie (0-1)")
    os.set_title("Które sygnały uruchamiają się dla żywych twarzy i ataków?")
    os.legend()
    os.grid(axis="y", alpha=0.25)
    rysunek.tight_layout()
    rysunek.savefig(sciezka, dpi=140)
    plt.close(rysunek)


def _ostrzezenia(metryki: dict, dane: dict) -> list[str]:
    ostrzezenia = [
        "To heurystyka oparta na cechach obrazu, a nie wytrenowany model "
        "antyspoofingowy. Nie traktuj jej jako zabezpieczenia drzwi czy konta.",
        "Próbki ataków zbieraj w tych samych warunkach, w których działa system "
        "(to samo światło, ta sama kamera). Inaczej wynik będzie zbyt optymistyczny.",
    ]
    if dane["zywe"] < 30 or dane["atak"] < 30:
        ostrzezenia.append(
            f"Mało próbek (żywe: {dane['zywe']}, ataki: {dane['atak']}). "
            "Przedziały ufności są szerokie - dołóż co najmniej po 30 zdjęć."
        )
    if metryki["far"] is not None and metryki["far"] > 0.2:
        ostrzezenia.append(
            f"Aż {metryki['far']:.1%} ataków przeszło przez próg. Podnieś próg "
            "albo zbierz więcej przykładów ekranu i wydruku."
        )
    if metryki["frr"] is not None and metryki["frr"] > 0.2:
        ostrzezenia.append(
            f"{metryki['frr']:.1%} prawdziwych twarzy zostało odrzuconych. "
            "Sprawdź oświetlenie i ostrość kamery; ewentualnie obniż próg."
        )
    if metryki["auc"] is not None and metryki["auc"] < 0.8:
        ostrzezenia.append(
            "AUC poniżej 0,8 oznacza słabe rozdzielenie klas. Sama heurystyka "
            "może nie wystarczyć - to dobry moment, by porozmawiać o uczeniu modelu."
        )
    return ostrzezenia


def ocen_zbior(
    folder: Path | None = None,
    prog: float = DOMYSLNY_PROG,
    zapisz: bool = True,
    n_bootstrap: int = 400,
    postep=None,
) -> dict:
    """Ocenia heurystykę na próbkach z folderów ``zywe`` i ``atak``.

    ``postep`` to opcjonalna funkcja ``postep(zrobione, wszystkie)`` - panel
    i CLI mogą dzięki niej pokazywać pasek postępu.

    Zwraca raport (ten sam, który zapisujemy do JSON). Gdy ``zapisz=False``,
    raport powstaje tylko w pamięci.
    """
    if not 0.0 <= prog <= 1.0:
        raise ValueError("Próg życia musi być liczbą od 0 do 1.")

    baza = folder or FOLDER_PROBEK
    pliki = {klasa: _lista_plikow(baza / klasa) for klasa in KLASY}
    dane = {klasa: len(pliki[klasa]) for klasa in KLASY}
    if not dane["zywe"] or not dane["atak"]:
        raise ValueError(
            "Brak próbek do oceny. Potrzebne są zdjęcia w "
            f"{baza / 'zywe'} oraz {baza / 'atak'}. "
            "Najprościej: zakładka Żywa twarz w panelu i przyciski zapisu próbek."
        )
    razem = dane["zywe"] + dane["atak"]
    if razem > MAKS_PROBEK_OCENY:
        raise ValueError(
            f"Zbiór ma {razem} zdjęć (limit {MAKS_PROBEK_OCENY}). "
            "Usuń część próbek albo oceniaj mniejszy folder."
        )

    start = time.perf_counter()
    detektor = _wczytaj_detektor()
    wyniki = {klasa: [] for klasa in KLASY}
    pominiete: list[str] = []
    zrobione = 0

    for klasa in KLASY:
        for sciezka in pliki[klasa]:
            obraz = wczytaj_obraz(sciezka)
            if obraz is None:
                pominiete.append(sciezka.name)
                continue
            try:
                ocena = ocen_zycie(wycinek_twarzy(obraz, detektor), prog)
            except ValueError:
                pominiete.append(sciezka.name)
                continue
            wyniki[klasa].append(
                {
                    **ocena,
                    "plik": sciezka.relative_to(baza).as_posix()
                    if _wewnatrz(sciezka, baza)
                    else sciezka.name,
                }
            )
            zrobione += 1
            if postep is not None:
                postep(zrobione, razem)

    metryki = _metryki(wyniki["zywe"], wyniki["atak"], prog, n_bootstrap)
    przebieg = _przebieg_progow(wyniki["zywe"], wyniki["atak"])
    cechy_klas = {
        klasa: {
            nazwa: _statystyki([wpis["cechy"][nazwa] for wpis in wyniki[klasa]])
            for nazwa in ("ostrosc", "szczegoly", "piki", "piki_max", "nasycenie", "kontrast")
        }
        for klasa in KLASY
    }

    wykresy: dict[str, str] = {}
    if zapisz:
        FOLDER_RAPORTU.mkdir(parents=True, exist_ok=True)
        try:
            plt_sciezka = FOLDER_RAPORTU / "rozklad_wynikow.png"
            _wykres_rozkladu(wyniki["zywe"], wyniki["atak"], prog, plt_sciezka)
            wykresy["rozklad_wynikow"] = plt_sciezka.name
            plt_sciezka = FOLDER_RAPORTU / "podejrzenia.png"
            _wykres_podejrzen(wyniki["zywe"], wyniki["atak"], plt_sciezka)
            wykresy["podejrzenia"] = plt_sciezka.name
        except ImportError:
            print("[uwaga] matplotlib niedostepny - pomijam wykresy.")

    raport = {
        "wersja_raportu": 1,
        "wygenerowano": datetime.now().isoformat(timespec="seconds"),
        "czas_s": round(time.perf_counter() - start, 1),
        "dane": {
            **dane,
            "razem": razem,
            "folder": baza.relative_to(KORZEN).as_posix()
            if _wewnatrz(baza, KORZEN)
            else str(baza),
            "pominiete": pominiete,
            "opis": (
                "Próbki zebrane w panelu: 'zywe' to prawdziwe twarze, "
                "'atak' to zdjęcie lub ekran pokazany kamerze."
            ),
        },
        "metryki": metryki,
        "cechy": cechy_klas,
        "przebieg_progow": przebieg,
        "bledy": _bledy(wyniki["zywe"], wyniki["atak"], prog),
        "progi_cech": {
            "ostrosc": [PROG_OSTROSCI_MALA, PROG_OSTROSCI_DUZA],
            "piki": [PROG_PIKOW_MALA, PROG_PIKOW_DUZA],
            "piki_max": [PROG_PIKOW_MAX_MALA, PROG_PIKOW_MAX_DUZA],
        },
        "ostrzezenia": _ostrzezenia(metryki, dane),
        "wykresy": wykresy,
    }

    if zapisz:
        FOLDER_RAPORTU.mkdir(parents=True, exist_ok=True)
        sciezka_tymczasowa = PLIK_RAPORTU.with_suffix(".json.tmp")
        with open(sciezka_tymczasowa, "w", encoding="utf-8") as plik:
            json.dump(raport, plik, ensure_ascii=False, indent=2)
        sciezka_tymczasowa.replace(PLIK_RAPORTU)

    raport["dostepny"] = True
    try:
        raport["mtime"] = int(PLIK_RAPORTU.stat().st_mtime) if zapisz else 0
    except OSError:
        raport["mtime"] = 0
    return raport
