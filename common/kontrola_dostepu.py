"""Krok 14: kontrola dostępu - jedna decyzja z wielu sygnałów.

DLA UCZNIÓW - dlaczego nie wystarczy samo rozpoznanie twarzy?

Rozpoznawanie odpowiada na pytanie "kto to jest?". Antyspoofing odpowiada
na pytanie "czy to prawdziwa, żywa twarz?". System wejściowy musi odpowiedzieć
na oba pytania naraz:

    dostęp = rozpoznana osoba ORAZ żywa twarz

Jeśli którykolwiek warunek zawiedzie, odmawiamy dostępu. To zasada
"obrony wielosygnałowej": jedna metoda może się mylić, ale dwie niezależne
metody rzadziej mylą się w tym samym momencie.

Ten moduł jest celowo mały i czysty: nie otwiera kamery, nie wczytuje sieci
i nie zapisuje plików. Dzięki temu decyzję można przetestować na liczbach,
a nie tylko "na oko" przed kamerą.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import numpy as np

from common.fuzja_zycia import ocen_fuzje
from common.liveness import ocen_zycie
from common.rozpoznawanie import NAZWA_NIEZNANEJ
from common.uczony_antyspoofing import ocen_zycie_uczony

KORZEN = Path(__file__).resolve().parent.parent
FOLDER_KONTROLI = KORZEN / "models" / "kontrola_dostepu"
PLIK_POLITYKI = FOLDER_KONTROLI / "polityka.json"

METODY_ZYCIE = ("heurystyka", "uczony", "fuzja")

# Statusy decyzji. Trzymamy je jako stałe, żeby panel, CLI i audyt używały
# dokładnie tych samych napisów.
PRZYZNANY = "przyznany"
ODRZUCONY_NIEZNANA = "odrzucony_nieznana"
ODRZUCONY_ATAK = "odrzucony_atak"
ODRZUCONY_NIEPEWNY = "odrzucony_niepewny"

STATUSY = (
    PRZYZNANY,
    ODRZUCONY_NIEZNANA,
    ODRZUCONY_ATAK,
    ODRZUCONY_NIEPEWNY,
)

ETYKIETY = {
    PRZYZNANY: "DOSTĘP PRZYZNANY",
    ODRZUCONY_NIEZNANA: "ODMOWA — NIEZNANA OSOBA",
    ODRZUCONY_ATAK: "ODMOWA — PODEJRZANA TWARZ",
    ODRZUCONY_NIEPEWNY: "ODMOWA — NIEPEWNY WYNIK",
}

# Domyślna polityka. Próg życia dla heurystyki jest tylko wartością startową;
# model uczony i fuzja mają własne progi zapisane w plikach z kroków 12-13.
DOMYSLNA_POLITYKA = {
    "wersja": 1,
    "wymagaj_zycia": True,
    "metoda_zycia": "fuzja",
    "prog_zycia": 0.55,
    "min_podobienstwo": 0.0,
}


def normalizuj_polityke(dane: dict | None) -> dict:
    """Sprowadza politykę do bezpiecznego, znanego formatu.

    Nie ufamy plikowi z dysku ani danym z panelu: złe wartości zamieniamy na
    domyślne, a liczby przycinamy do zakresu 0-1. Dzięki temu literówka w
    JSON-ie nie wyłączy przypadkiem kontroli życia.
    """
    wynik = dict(DOMYSLNA_POLITYKA)
    if not isinstance(dane, dict):
        return wynik

    wynik["wymagaj_zycia"] = bool(dane.get("wymagaj_zycia", wynik["wymagaj_zycia"]))
    metoda = str(dane.get("metoda_zycia", wynik["metoda_zycia"]))
    wynik["metoda_zycia"] = metoda if metoda in METODY_ZYCIE else wynik["metoda_zycia"]

    for klucz in ("prog_zycia", "min_podobienstwo"):
        try:
            wartosc = float(dane.get(klucz, wynik[klucz]))
        except (TypeError, ValueError):
            continue
        wynik[klucz] = round(min(1.0, max(0.0, wartosc)), 4)

    return wynik


def wczytaj_polityke(sciezka: Path | None = None) -> dict:
    """Wczytuje politykę z pliku. Brak pliku to nie błąd - używamy domyślnej."""
    cel = Path(sciezka or PLIK_POLITYKI)
    if not cel.is_file():
        return dict(DOMYSLNA_POLITYKA)
    try:
        with open(cel, "r", encoding="utf-8") as plik:
            dane = json.load(plik)
    except (OSError, json.JSONDecodeError):
        return dict(DOMYSLNA_POLITYKA)
    return normalizuj_polityke(dane)


def zapisz_polityke(polityka: dict, sciezka: Path | None = None) -> dict:
    """Zapisuje politykę i zwraca jej znormalizowaną wersję."""
    wynik = normalizuj_polityke(polityka)
    wynik["zapisano"] = datetime.now().isoformat(timespec="seconds")
    cel = Path(sciezka or PLIK_POLITYKI)
    cel.parent.mkdir(parents=True, exist_ok=True)
    with open(cel, "w", encoding="utf-8") as plik:
        json.dump(wynik, plik, ensure_ascii=False, indent=2)
        plik.write("\n")
    return wynik


def ocen_zycie_metoda(
    wycinek: np.ndarray,
    metoda: str,
    prog: float = 0.55,
    model: dict | None = None,
    regula: dict | None = None,
) -> dict:
    """Ocenia życie wybraną metodą i zwraca jednolity słownik.

    Heurystyka potrzebuje progu z suwaka, model uczony ma próg zapisany w
    pliku, a fuzja dodatkowo wagę obu sygnałów. Ta funkcja ukrywa różnice,
    żeby kontrola dostępu nie musiała znać szczegółów każdego kroku.
    """
    if metoda not in METODY_ZYCIE:
        raise ValueError(f"Nieznana metoda oceny życia: {metoda}.")

    if metoda == "fuzja":
        if model is None or regula is None:
            raise ValueError("Fuzja wymaga modelu uczonego i reguły fuzji.")
        ocena = ocen_fuzje(wycinek, model=model, regula=regula)
    elif metoda == "uczony":
        if model is None:
            raise ValueError("Model uczony wymaga pliku modelu z kroku 12.")
        ocena = ocen_zycie_uczony(wycinek, prog, model)
    else:
        ocena = ocen_zycie(wycinek, prog)
        ocena["metoda"] = "heurystyka"

    ocena.setdefault("metoda", metoda)
    return ocena


def podejmij_decyzje(
    osoba: str,
    podobienstwo: float,
    ocena_zycia: dict | None,
    polityka: dict | None = None,
    prog_zycia: float | None = None,
) -> dict:
    """Łączy rozpoznanie tożsamości i ocenę życia w jedną decyzję.

    Kolejność warunków ma znaczenie dydaktyczne:
      1. Najpierw sprawdzamy, czy w ogóle wiemy, kto to jest.
      2. Potem opcjonalny minimalny próg podobieństwa (polityka ostrożna).
      3. Na końcu wymagamy żywej twarzy - ale tylko jeśli polityka tego żąda.
         Wyłączenie tego warunku pozwala pokazać uczniom, jak wygląda system
         "tylko rozpoznawanie" i dlaczego jest podatny na zdjęcie.
    """
    polityka = normalizuj_polityke(polityka)
    osoba = (osoba or "").strip()
    podobienstwo = float(podobienstwo)
    wynik_zycia = None
    prog_zycia_skuteczny = polityka["prog_zycia"] if prog_zycia is None else float(prog_zycia)
    zywa = None

    if ocena_zycia is not None:
        try:
            wynik_zycia = round(float(ocena_zycia.get("wynik", 0.0)), 4)
        except (TypeError, ValueError):
            wynik_zycia = None
        zywa = bool(ocena_zycia.get("zywa"))
        try:
            prog_zycia_skuteczny = float(ocena_zycia.get("prog", prog_zycia_skuteczny))
        except (TypeError, ValueError):
            pass

    if not osoba or osoba == NAZWA_NIEZNANEJ:
        status = ODRZUCONY_NIEZNANA
        powod = "Twarz nie przekroczyła progu podobieństwa do żadnej znanej osoby."
    elif podobienstwo < polityka["min_podobienstwo"]:
        status = ODRZUCONY_NIEPEWNY
        powod = (
            "Podobieństwo jest poniżej minimalnego progu polityki "
            f"({polityka['min_podobienstwo']:.2f})."
        )
    elif polityka["wymagaj_zycia"] and ocena_zycia is None:
        status = ODRZUCONY_NIEPEWNY
        powod = "Nie udało się ocenić życia twarzy (za mały kadr lub błąd modelu)."
    elif polityka["wymagaj_zycia"] and not zywa:
        status = ODRZUCONY_ATAK
        powod = (
            "Twarz została rozpoznana, ale ocena życia wypadła poniżej progu. "
            "To może być zdjęcie, wydruk albo ekran."
        )
    else:
        status = PRZYZNANY
        powod = (
            "Osoba rozpoznana"
            + (" i żywa twarz." if polityka["wymagaj_zycia"] else ".")
        )

    return {
        "osoba": osoba or NAZWA_NIEZNANEJ,
        "status": status,
        "dostep": status == PRZYZNANY,
        "etykieta": ETYKIETY[status],
        "powod": powod,
        "podobienstwo": round(podobienstwo, 4),
        "zycie_wynik": wynik_zycia,
        "zycie_prog": round(float(prog_zycia_skuteczny), 4),
        "zycie_zywa": zywa,
        "metoda_zycia": (
            str(ocena_zycia.get("metoda")) if ocena_zycia is not None else polityka["metoda_zycia"]
        ),
        "wymagano_zycia": polityka["wymagaj_zycia"],
    }


def podsumuj_decyzje(decyzje: list[dict]) -> dict:
    """Liczy decyzje według statusów - do panelu i raportu."""
    liczniki = {status: 0 for status in STATUSY}
    for decyzja in decyzje:
        status = str(decyzja.get("status", ""))
        if status in liczniki:
            liczniki[status] += 1
    return {
        "razem": len(decyzje),
        "przyznane": liczniki[PRZYZNANY],
        "odrzucone_nieznana": liczniki[ODRZUCONY_NIEZNANA],
        "odrzucone_atak": liczniki[ODRZUCONY_ATAK],
        "odrzucone_niepewne": liczniki[ODRZUCONY_NIEPEWNY],
    }
