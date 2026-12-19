"""Interfejs CLI pakietu ``projekt`` (``python -m projekt ...``)."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from projekt.cleanup import uruchom_cleanup
from projekt.demo import uruchom_demo
from projekt.doctor import uruchom_doctor
from projekt.labs import uruchom_lab
from projekt.nauczyciel import uruchom_nauczyciel
from projekt.pilotaz import uruchom_pilotaz
from projekt.runs import uruchom_runs
from projekt.sprzet import uruchom_sprzet


def zbuduj_parser() -> argparse.ArgumentParser:
    """Buduje parser z podkomendami doctor i demo."""

    parser = argparse.ArgumentParser(
        prog="python -m projekt",
        description=(
            "Narzędzia startowe projektu „Rozpoznawanie twarzy”: "
            "doctor sprawdza środowisko, sprzet podpowiada tryb pracy, "
            "demo generuje dane syntetyczne, cleanup czyści dane po lekcji, "
            "lab uruchamia i sprawdza laboratoria sandbox, "
            "nauczyciel tworzy raport z quizów, pilotaz podsumowuje wyniki "
            "testu pre/post i SUS."
        ),
    )
    podkomendy = parser.add_subparsers(dest="komenda", required=True)

    doctor = podkomendy.add_parser(
        "doctor", help="Sprawdź środowisko (Python, importy, modele, dysk, git)."
    )
    doctor.add_argument(
        "--bez-kamery",
        action="store_true",
        help="Pomiń sprawdzanie kamery (szybciej i mniej inwazyjnie).",
    )

    sprzet = podkomendy.add_parser(
        "sprzet", help="Sprawdź RAM, CPU, GPU i zalecany tryb pracy."
    )
    sprzet.add_argument("argumenty", nargs=argparse.REMAINDER)

    runs = podkomendy.add_parser(
        "runs", help="Dziennik eksperymentów: list, show, compare."
    )
    runs.add_argument("argumenty", nargs=argparse.REMAINDER)

    nauczyciel = podkomendy.add_parser(
        "nauczyciel", help="Raport z quizów i dziennika eksperymentów."
    )
    nauczyciel.add_argument("argumenty", nargs=argparse.REMAINDER)

    pilotaz = podkomendy.add_parser(
        "pilotaz", help="Podsumuj wyniki pilotażu: pre/post, przyrost i SUS."
    )
    pilotaz.add_argument("argumenty", nargs=argparse.REMAINDER)

    cleanup = podkomendy.add_parser(
        "cleanup",
        help="Usuń dane osobowe, modele, logi i wyniki (domyślnie dry-run).",
    )
    cleanup.add_argument("argumenty", nargs=argparse.REMAINDER)

    lab = podkomendy.add_parser(
        "lab",
        help="Uruchom laboratorium 1–6 i opcjonalnie sprawdź jego raport.",
    )
    lab.add_argument("argumenty", nargs=argparse.REMAINDER)

    demo = podkomendy.add_parser(
        "demo",
        help="Wygeneruj dane sandbox i uruchom laboratorium lab_01_okulary.",
    )
    demo.add_argument(
        "--gui",
        action="store_true",
        help="Tylko przypomnij, że panel GUI uruchamia się osobno.",
    )
    demo.add_argument(
        "--osoby", type=int, default=5, metavar="N", help="Liczba syntetycznych osób."
    )
    demo.add_argument(
        "--zdjec-na-osobe",
        type=int,
        default=12,
        metavar="N",
        help="Zdjęć na osobę w danych syntetycznych.",
    )
    demo.add_argument(
        "--seed", type=int, default=42, metavar="N", help="Ziarno losowania."
    )
    demo.add_argument(
        "--rozmiar",
        type=int,
        default=224,
        metavar="PX",
        help="Rozmiar boku obrazu syntetycznej twarzy w pikselach.",
    )
    return parser


# Opcje, które nie przyjmują wartości. Każdy inny token zaczynający się od
# „-” traktujemy jako opcję z wartością, żeby nie pomylić jej z podkomendą.
_FLAGI_BEZ_WARTOSCI = frozenset(
    {
        "-h",
        "--help",
        "--gui",
        "--yes",
        "--tak",
        "--dry-run",
        "--json",
        "--zachowaj-modele",
        "--modele-wstepne",
    }
)


def _indeks_komendy(lista: Sequence[str], komenda: str) -> int | None:
    """Zwraca indeks prawdziwej podkomendy, pomijając wartości opcji.

    ``lista.index(komenda)`` myli się, gdy wartość opcji przed podkomendą
    równa się jej nazwie (np. ``--dane lab lab 1``). Skanujemy więc tokeny
    od lewej: opcję z wartością (nieznaną lub znaną jako wymagającą
    argumentu) przeskakujemy razem z jej wartością, a flagi bez wartości
    tylko o jeden token.
    """

    indeks = 0
    while indeks < len(lista):
        token = lista[indeks]
        if token == komenda:
            return indeks
        if token.startswith("-") and token != "-" and token not in _FLAGI_BEZ_WARTOSCI:
            # ``--opcja=wartosc`` to jeden token; ``--opcja wartosc`` to dwa.
            indeks += 1 if "=" in token else 2
            continue
        indeks += 1
    return None


def main(argv: Sequence[str] | None = None) -> int:
    """Punkt wejścia CLI; zwraca kod wyjścia (0 = sukces)."""

    lista = list(argv) if argv is not None else sys.argv[1:]
    parser = zbuduj_parser()
    argumenty, nieznane = parser.parse_known_args(lista)

    # ``argparse.REMAINDER`` potrafi przestawić opcje (np. ``--lms-csv``
    # wyląduje na końcu bez wartości). Dlatego podkomendom przekazujemy
    # dokładny ogon argv po nazwie komendy, zachowując kolejność.
    def ogon() -> list[str]:
        indeks = _indeks_komendy(lista, argumenty.komenda)
        if indeks is None:
            return list(argumenty.argumenty) + nieznane
        return lista[indeks + 1 :]

    if argumenty.komenda == "doctor":
        if nieznane:
            parser.error(f"Nieznane argumenty: {' '.join(nieznane)}")
        return uruchom_doctor(bez_kamery=argumenty.bez_kamery)
    if argumenty.komenda == "runs":
        return uruchom_runs(ogon())
    if argumenty.komenda == "sprzet":
        return uruchom_sprzet(ogon())
    if argumenty.komenda == "nauczyciel":
        return uruchom_nauczyciel(ogon())
    if argumenty.komenda == "pilotaz":
        return uruchom_pilotaz(ogon())
    if argumenty.komenda == "cleanup":
        return uruchom_cleanup(ogon())
    if argumenty.komenda == "lab":
        return uruchom_lab(ogon())
    if argumenty.komenda == "demo":
        if nieznane:
            parser.error(f"Nieznane argumenty: {' '.join(nieznane)}")
        return uruchom_demo(
            gui=argumenty.gui,
            osoby=argumenty.osoby,
            zdjec_na_osobe=argumenty.zdjec_na_osobe,
            seed=argumenty.seed,
            rozmiar=argumenty.rozmiar,
        )
    parser.error(f"Nieznana komenda: {argumenty.komenda}")
    return 2  # nieosiągalne, parser.error kończy SystemExit


if __name__ == "__main__":
    raise SystemExit(main())
