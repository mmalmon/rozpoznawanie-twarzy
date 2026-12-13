"""Uruchamianie i sprawdzanie laboratoriów sandbox (B7).

DLA UCZNIÓW: zamiast szukać pliku JSON i ręcznie sprawdzać, czy wynik ma
sens, możesz uruchomić laboratorium i jego kontrolę jednym poleceniem::

    python -m projekt lab 1 --sprawdz

DLA NAUCZYCIELA: kontrola nie ocenia, czy wynik jest „dobry”. Sprawdza, czy
raport ma wymagane pola, czy metryki mieszczą się w zakresie 0–1 i czy
struktura danych jest spójna. Dzięki temu zepsuty laboratorium nie przejdzie
po cichu.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Laboratorium:
    """Opis jednego laboratorium i jego raportu."""

    numer: int
    nazwa: str
    skrypt: str
    raport: str
    sprawdz: Callable[[dict], list[str]]


def _w_zakresie(
    dane: dict,
    klucz: str,
    minimum: float,
    maksimum: float,
    bledy: list[str],
    gdzie: str = "",
) -> None:
    """Dodaje błąd, gdy brakuje klucza albo wartość jest poza zakresem."""

    if klucz not in dane:
        bledy.append(f"{gdzie}brak pola „{klucz}”")
        return
    try:
        wartosc = float(dane[klucz])
    except (TypeError, ValueError):
        bledy.append(f"{gdzie}„{klucz}” nie jest liczbą")
        return
    if not math.isfinite(wartosc) or not minimum <= wartosc <= maksimum:
        bledy.append(
            f"{gdzie}„{klucz}”={wartosc} poza zakresem {minimum}–{maksimum}"
        )


def _liczba_dodatnia(dane: dict, klucz: str, bledy: list[str]) -> None:
    if klucz not in dane:
        bledy.append(f"brak pola „{klucz}”")
        return
    try:
        wartosc = int(dane[klucz])
    except (TypeError, ValueError):
        bledy.append(f"„{klucz}” nie jest liczbą całkowitą")
        return
    if wartosc < 1:
        bledy.append(f"„{klucz}” musi być większe od zera")


def _sprawdz_lab_01(raport: dict) -> list[str]:
    bledy: list[str] = []
    _w_zakresie(raport, "accuracy", 0.0, 1.0, bledy)
    _liczba_dodatnia(raport, "liczba_zdjec", bledy)
    macierz = raport.get("macierz_pomylek")
    if not (
        isinstance(macierz, list)
        and len(macierz) == 2
        and all(isinstance(wiersz, list) and len(wiersz) == 2 for wiersz in macierz)
    ):
        bledy.append("„macierz_pomylek” musi być macierzą 2×2")
    return bledy


def _sprawdz_lab_02(raport: dict) -> list[str]:
    bledy: list[str] = []
    _w_zakresie(raport, "test_accuracy", 0.0, 1.0, bledy)
    _liczba_dodatnia(raport, "liczba_zdjec", bledy)

    historia = raport.get("historia")
    if not isinstance(historia, dict):
        bledy.append("brak słownika „historia”")
        return bledy

    dlugosci = []
    for klucz in ("train_loss", "val_loss", "train_acc", "val_acc"):
        wartosci = historia.get(klucz)
        if not isinstance(wartosci, list) or not wartosci:
            bledy.append(f"„historia.{klucz}” musi być niepustą listą")
            continue
        dlugosci.append(len(wartosci))
        if klucz.endswith("_loss"):
            try:
                liczby = [float(wartosc) for wartosc in wartosci]
            except (TypeError, ValueError):
                bledy.append(f"„historia.{klucz}” zawiera wartość nieliczbową")
            else:
                if not all(math.isfinite(wartosc) for wartosc in liczby):
                    bledy.append(f"„historia.{klucz}” zawiera nieliczbę")
    if dlugosci and len(set(dlugosci)) != 1:
        bledy.append("wszystkie serie w „historia” muszą mieć tę samą długość")
    return bledy


def _sprawdz_lab_03(raport: dict) -> list[str]:
    bledy: list[str] = []
    _w_zakresie(raport, "accuracy_1nn_loo", 0.0, 1.0, bledy)
    _liczba_dodatnia(raport, "liczba_zdjec", bledy)

    punkty = raport.get("punkty")
    if not isinstance(punkty, list) or not punkty:
        bledy.append("„punkty” musi być niepustą listą")
        return bledy
    try:
        oczekiwana = int(raport.get("liczba_zdjec", len(punkty)))
    except (TypeError, ValueError):
        bledy.append("„liczba_zdjec” nie jest liczbą całkowitą")
        oczekiwana = len(punkty)
    if len(punkty) != oczekiwana:
        bledy.append("liczba punktów nie zgadza się z „liczba_zdjec”")
    for numer, punkt in enumerate(punkty, start=1):
        if not isinstance(punkt, dict):
            bledy.append(f"punkt {numer} nie jest słownikiem")
        elif "x" not in punkt or "y" not in punkt:
            bledy.append(f"punkt {numer} nie ma współrzędnych x/y")
    return bledy


def _sprawdz_lab_04(raport: dict) -> list[str]:
    bledy: list[str] = []
    _w_zakresie(raport, "test_accuracy", 0.0, 1.0, bledy)

    atrybuty = raport.get("atrybuty")
    if not isinstance(atrybuty, dict) or not atrybuty:
        bledy.append("„atrybuty” musi być niepustym słownikiem")
        return bledy

    for atrybut, grupy in atrybuty.items():
        if not isinstance(grupy, dict) or not grupy:
            bledy.append(f"atrybut „{atrybut}” nie ma grup")
            continue
        for nazwa, metryki in grupy.items():
            if not isinstance(metryki, dict):
                bledy.append(f"{atrybut}/{nazwa}: metryki nie są słownikiem")
                continue
            _liczba_dodatnia(metryki, "n", bledy)
            _w_zakresie(metryki, "accuracy", 0.0, 1.0, bledy, f"{atrybut}/{nazwa}: ")
            _w_zakresie(metryki, "dol", 0.0, 1.0, bledy, f"{atrybut}/{nazwa}: ")
            _w_zakresie(metryki, "gora", 0.0, 1.0, bledy, f"{atrybut}/{nazwa}: ")
            if all(klucz in metryki for klucz in ("accuracy", "dol", "gora")):
                try:
                    dol = float(metryki["dol"])
                    accuracy = float(metryki["accuracy"])
                    gora = float(metryki["gora"])
                except (TypeError, ValueError):
                    bledy.append(
                        f"{atrybut}/{nazwa}: accuracy, dol i gora muszą być liczbami"
                    )
                else:
                    if not dol <= accuracy <= gora:
                        bledy.append(
                            f"{atrybut}/{nazwa}: accuracy poza przedziałem ufności"
                        )
    return bledy


def _sprawdz_lab_05(raport: dict) -> list[str]:
    bledy: list[str] = []
    wyniki = raport.get("wyniki")
    if not isinstance(wyniki, dict) or "czyste" not in wyniki:
        bledy.append("„wyniki” musi zawierać klucz „czyste”")
        return bledy

    for atak, metryki in wyniki.items():
        if not isinstance(metryki, dict):
            bledy.append(f"{atak}: metryki nie są słownikiem")
            continue
        _w_zakresie(metryki, "accuracy", 0.0, 1.0, bledy, f"{atak}: ")
        _w_zakresie(
            metryki, "odsetek_niepewnych", 0.0, 1.0, bledy, f"{atak}: "
        )
    if not raport.get("najgorszy_atak"):
        bledy.append("brak pola „najgorszy_atak”")
    return bledy


def _sprawdz_lab_06(raport: dict) -> list[str]:
    bledy: list[str] = []
    krzywa = raport.get("krzywa")
    if not isinstance(krzywa, list) or not krzywa:
        bledy.append("„krzywa” musi być niepustą listą")
        return bledy

    etykiety = []
    for numer, punkt in enumerate(krzywa, start=1):
        if not isinstance(punkt, dict):
            bledy.append(f"punkt {numer} nie jest słownikiem")
            continue
        if "etykiety" not in punkt:
            bledy.append(f"punkt {numer} nie ma pola „etykiety”")
        else:
            try:
                etykiety.append(int(punkt["etykiety"]))
            except (TypeError, ValueError):
                bledy.append(f"punkt {numer}: „etykiety” nie jest liczbą całkowitą")
        _w_zakresie(punkt, "losowo_accuracy", 0.0, 1.0, bledy, f"punkt {numer}: ")
        _w_zakresie(punkt, "aktywne_accuracy", 0.0, 1.0, bledy, f"punkt {numer}: ")

    if etykiety != sorted(etykiety):
        bledy.append("liczba etykiet w „krzywa” musi rosnąć")
    if len(etykiety) != len(set(etykiety)):
        bledy.append("liczba etykiet w „krzywa” nie może się powtarzać")
    if raport.get("wygrana") not in {"aktywne", "losowe", "remis"}:
        bledy.append("„wygrana” musi być aktywne, losowe albo remis")
    return bledy


LABORATORIA: dict[int, Laboratorium] = {
    1: Laboratorium(
        1, "okulary", "scripts/lab_01_okulary.py", "lab_01.json", _sprawdz_lab_01
    ),
    2: Laboratorium(
        2, "mała sieć", "scripts/lab_02_mala_siec.py", "lab_02.json", _sprawdz_lab_02
    ),
    3: Laboratorium(
        3,
        "embeddingi",
        "scripts/lab_03_embeddingi.py",
        "lab_03.json",
        _sprawdz_lab_03,
    ),
    4: Laboratorium(
        4, "bias", "scripts/lab_04_bias.py", "lab_04.json", _sprawdz_lab_04
    ),
    5: Laboratorium(
        5,
        "red team",
        "scripts/lab_05_red_team.py",
        "lab_05.json",
        _sprawdz_lab_05,
    ),
    6: Laboratorium(
        6,
        "aktywne uczenie",
        "scripts/lab_06_aktywne_uczenie.py",
        "lab_06.json",
        _sprawdz_lab_06,
    ),
}


def sprawdz_raport(numer: int, raport: dict) -> list[str]:
    """Zwraca listę problemów w raporcie laboratorium (pusta = OK)."""

    laboratorium = LABORATORIA.get(int(numer))
    if laboratorium is None:
        return [f"nieznane laboratorium: {numer}"]
    if not isinstance(raport, dict):
        return ["raport nie jest słownikiem"]
    return laboratorium.sprawdz(raport)


def _sciezka_raportu(laboratorium: Laboratorium, dane: Path) -> Path:
    return Path(dane) / "wyniki" / laboratorium.raport


def _uruchom_skrypt(
    laboratorium: Laboratorium,
    dane: Path,
    seed: int,
    cicho: bool = False,
) -> int:
    komenda = [
        sys.executable,
        str(KORZEN / laboratorium.skrypt),
        "--dane",
        str(dane),
        "--seed",
        str(seed),
        "--bez-wykresu",
    ]
    if not cicho:
        print(f"[lab {laboratorium.numer:02d}] Uruchamiam: {' '.join(komenda)}")
    wynik = subprocess.run(
        komenda,
        cwd=KORZEN,
        check=False,
        capture_output=cicho,
        text=True,
    )
    if wynik.returncode != 0 and cicho:
        print(wynik.stdout)
        print(wynik.stderr, file=sys.stderr)
    return int(wynik.returncode)


def uruchom_lab(argv: Sequence[str] | None = None) -> int:
    """CLI: ``python -m projekt lab <1-6> [--sprawdz]``."""

    parser = argparse.ArgumentParser(
        prog="python -m projekt lab",
        description="Uruchom laboratorium sandbox i opcjonalnie sprawdź raport.",
    )
    parser.add_argument(
        "numer",
        type=int,
        choices=sorted(LABORATORIA),
        help="Numer laboratorium 1–6.",
    )
    parser.add_argument(
        "--dane",
        default="data/sandbox",
        help="Katalog danych sandbox (domyślnie data/sandbox).",
    )
    parser.add_argument("--seed", type=int, default=42, help="Ziarno losowania.")
    parser.add_argument(
        "--sprawdz",
        action="store_true",
        help="Po uruchomieniu sprawdź strukturę raportu JSON.",
    )
    parser.add_argument(
        "--tylko-sprawdz",
        action="store_true",
        help="Sprawdź istniejący raport bez uruchamiania laboratorium.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="jako_json",
        help="Wypisz wynik sprawdzenia jako JSON.",
    )
    argumenty = parser.parse_args(list(argv) if argv is not None else None)

    if argumenty.sprawdz and argumenty.tylko_sprawdz:
        print("[błąd] Użyj --sprawdz albo --tylko-sprawdz, nie oba naraz.")
        return 2

    laboratorium = LABORATORIA[argumenty.numer]
    dane = Path(argumenty.dane)

    if not argumenty.tylko_sprawdz:
        kod = _uruchom_skrypt(
            laboratorium, dane, argumenty.seed, cicho=argumenty.jako_json
        )
        if kod != 0:
            print(
                f"[lab {laboratorium.numer:02d}] Laboratorium zakończyło się "
                f"kodem {kod}."
            )
            return 1

    if not argumenty.sprawdz and not argumenty.tylko_sprawdz:
        return 0

    plik = _sciezka_raportu(laboratorium, dane)
    if not plik.is_file():
        bledy = [f"brak raportu: {plik}"]
    else:
        try:
            raport = json.loads(plik.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as blad:
            bledy = [f"nie można wczytać raportu: {blad}"]
        else:
            bledy = sprawdz_raport(argumenty.numer, raport)

    if argumenty.jako_json:
        print(
            json.dumps(
                {
                    "lab": argumenty.numer,
                    "nazwa": laboratorium.nazwa,
                    "ok": not bledy,
                    "bledy": bledy,
                    "raport": str(plik),
                },
                ensure_ascii=False,
            )
        )
    elif bledy:
        print(f"[lab {laboratorium.numer:02d}] Sprawdzenie: BŁĄD")
        for blad in bledy:
            print(f" - {blad}")
    else:
        print(f"[lab {laboratorium.numer:02d}] Sprawdzenie: OK ({laboratorium.nazwa})")

    return 0 if not bledy else 1


if __name__ == "__main__":
    raise SystemExit(uruchom_lab())
