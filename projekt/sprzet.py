"""``python -m projekt sprzet`` — profil komputera i tryb niskosprzętowy."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from common.profil_sprzetu import formatuj_profil, wykryj_profil, zalecenia


def _pomin_gpu(_nazwa: str) -> object:
    raise ImportError("sprawdzanie GPU pominięte")


def uruchom_sprzet(
    argv: Sequence[str] | None = None, katalog: Path | None = None
) -> int:
    """Wypisuje profil sprzętu i zalecenia. Zawsze zwraca 0."""

    parser = argparse.ArgumentParser(
        prog="python -m projekt sprzet",
        description="Sprawdza RAM, CPU, GPU i miejsce oraz zaleca tryb pracy.",
    )
    parser.add_argument(
        "--json", dest="plik_json", help="Zapisz profil i zalecenia do JSON."
    )
    parser.add_argument(
        "--bez-gpu",
        action="store_true",
        help="Nie sprawdzaj GPU (szybsze, gdy torch nie jest zainstalowany).",
    )
    argumenty = parser.parse_args(list(argv) if argv is not None else None)

    if argumenty.bez_gpu:
        profil = wykryj_profil(katalog=katalog, importer=_pomin_gpu)
    else:
        profil = wykryj_profil(katalog=katalog)

    wskazowki = zalecenia(profil)

    if argumenty.plik_json:
        cel = Path(argumenty.plik_json)
        cel.parent.mkdir(parents=True, exist_ok=True)
        cel.write_text(
            json.dumps(
                {"profil": profil.do_json(), "zalecenia": wskazowki},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        print(f"[sprzet] Zapisano JSON: {cel}")

    print(formatuj_profil(profil, wskazowki))
    return 0


if __name__ == "__main__":
    raise SystemExit(uruchom_sprzet())
