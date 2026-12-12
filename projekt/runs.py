"""CLI dziennika eksperymentów: ``python -m projekt runs ...``."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from common.eksperymenty import (
    formatuj_liste,
    formatuj_porownanie,
    formatuj_run,
    lista_runow,
    wczytaj_run,
)


def uruchom_runs(argv: Sequence[str] | None = None) -> int:
    """Obsługuje ``list``, ``show`` i ``compare``."""

    parser = argparse.ArgumentParser(
        prog="python -m projekt runs",
        description="Dziennik eksperymentów: lista, szczegóły i porównanie runów.",
    )
    podkomendy = parser.add_subparsers(dest="komenda", required=True)
    podkomendy.add_parser("list", help="Lista zapisanych eksperymentów.")
    pokaz = podkomendy.add_parser("show", help="Szczegóły jednego eksperymentu.")
    pokaz.add_argument("run_id", help="Identyfikator runa (nazwa katalogu).")
    porownaj = podkomendy.add_parser(
        "compare", help="Porównaj metryki co najmniej dwóch runów."
    )
    porownaj.add_argument("run_ids", nargs="+", help="Identyfikatory runów.")

    argumenty = parser.parse_args(list(argv) if argv is not None else None)

    if argumenty.komenda == "list":
        print(formatuj_liste(lista_runow()))
        return 0
    if argumenty.komenda == "show":
        try:
            print(formatuj_run(wczytaj_run(argumenty.run_id)))
        except FileNotFoundError as blad:
            print(f"[błąd] {blad}")
            return 1
        return 0
    if argumenty.komenda == "compare":
        try:
            runy = [wczytaj_run(run_id) for run_id in argumenty.run_ids]
        except FileNotFoundError as blad:
            print(f"[błąd] {blad}")
            return 1
        print(formatuj_porownanie(runy))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(uruchom_runs())
