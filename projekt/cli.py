"""Interfejs CLI pakietu ``projekt`` (``python -m projekt ...``)."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from projekt.demo import uruchom_demo
from projekt.doctor import uruchom_doctor
from projekt.runs import uruchom_runs


def zbuduj_parser() -> argparse.ArgumentParser:
    """Buduje parser z podkomendami doctor i demo."""

    parser = argparse.ArgumentParser(
        prog="python -m projekt",
        description=(
            "Narzędzia startowe projektu „Rozpoznawanie twarzy”: "
            "doctor sprawdza środowisko, demo generuje dane syntetyczne."
        ),
    )
    podkomendy = parser.add_subparsers(dest="komenda", required=True)

    podkomendy.add_parser(
        "doctor", help="Sprawdź środowisko (Python, importy, modele, dysk, git)."
    )

    runs = podkomendy.add_parser(
        "runs", help="Dziennik eksperymentów: list, show, compare."
    )
    runs.add_argument("argumenty", nargs=argparse.REMAINDER)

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


def main(argv: Sequence[str] | None = None) -> int:
    """Punkt wejścia CLI; zwraca kod wyjścia (0 = sukces)."""

    parser = zbuduj_parser()
    argumenty = parser.parse_args(list(argv) if argv is not None else None)

    if argumenty.komenda == "doctor":
        return uruchom_doctor()
    if argumenty.komenda == "runs":
        return uruchom_runs(argumenty.argumenty)
    if argumenty.komenda == "demo":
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
