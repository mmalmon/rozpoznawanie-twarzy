"""``python -m projekt demo`` — start bez kamery i bez danych osobowych.

DLA UCZNIÓW: ta komenda generuje syntetyczne twarze do ``data/sandbox``
(modul ``common.sandbox.generuj_twarze``) i uruchamia pierwsze
laboratorium ``scripts/lab_01_okulary.py --dane data/sandbox``.

Panel GUI celowo NIE jest tu otwierany: uruchamia się go osobno
(``python gui/main.py`` albo ``Uruchom panel.bat``). Flaga ``--gui``
jedynie przypomina o tym w komunikacie.
"""

from __future__ import annotations

import importlib
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from projekt.doctor import korzen_projektu


def _wczytaj_generator(importer: Callable[[str], object] | None = None):
    """Importuje ``common.sandbox.generuj_twarze`` albo zgłasza czytelny błąd."""

    importuj = importer or importlib.import_module
    try:
        modul = importuj("common.sandbox")
    except ImportError as blad:
        raise ImportError(
            "Brak modułu common.sandbox (generator syntetycznych twarzy). "
            "Zadanie sandbox (A4) jeszcze nie zostało dodane do projektu — "
            "demo zadziała po jego dodaniu. Szczegóły: "
            "python -m projekt doctor"
        ) from blad
    generator = getattr(modul, "generuj_twarze", None)
    if generator is None or not callable(generator):
        raise ImportError(
            "Moduł common.sandbox nie udostępnia funkcji generuj_twarze. "
            "Oczekiwany kontrakt: generuj_twarze(katalog, osoby, "
            "zdjec_na_osobe, seed, rozmiar) -> dict."
        )
    return generator


def uruchom_demo(
    korzen: Path | None = None,
    *,
    gui: bool = False,
    osoby: int = 5,
    zdjec_na_osobe: int = 12,
    seed: int = 42,
    rozmiar: int = 224,
    katalog: Path | None = None,
    importer: Callable[[str], object] | None = None,
    runner: Callable[..., object] | None = None,
) -> int:
    """Generuje dane sandbox, uruchamia lab_01 i wypisuje podsumowanie.

    Zwraca 0 przy sukcesie i 1 przy braku generatora albo nieudanym
    laboratorium.
    """

    korzen = korzen or korzen_projektu()
    katalog = katalog or (korzen / "data" / "sandbox")

    try:
        generuj_twarze = _wczytaj_generator(importer)
    except ImportError as blad:
        print(f"[błąd] {blad}")
        return 1

    print(f"[demo] Generuję syntetyczne twarze do: {katalog}", flush=True)
    try:
        wynik = generuj_twarze(
            katalog=katalog,
            osoby=osoby,
            zdjec_na_osobe=zdjec_na_osobe,
            seed=seed,
            rozmiar=rozmiar,
        )
    except TypeError as blad:
        print(
            "[błąd] Funkcja common.sandbox.generuj_twarze nie przyjmuje "
            "oczekiwanych argumentów (katalog, osoby, zdjec_na_osobe, "
            f"seed, rozmiar): {blad}"
        )
        return 1
    except Exception as blad:
        print(f"[błąd] Generowanie danych sandbox nie powiodło się: {blad}")
        return 1

    if isinstance(wynik, dict):
        podsumowanie = ", ".join(
            f"{klucz}={wartosc}" for klucz, wartosc in wynik.items()
        )
        print(
            f"[demo] Wygenerowano dane sandbox: {podsumowanie or 'OK'}",
            flush=True,
        )
    else:
        print(f"[demo] Wygenerowano dane sandbox: {wynik}")

    skrypt_lab = korzen / "scripts" / "lab_01_okulary.py"
    print(
        f"[demo] Uruchamiam laboratorium: {skrypt_lab} --dane {katalog} "
        "--zapisz-run",
        flush=True,
    )
    uruchom = runner or subprocess.run
    try:
        rezultat = uruchom(
            [
                sys.executable,
                str(skrypt_lab),
                "--dane",
                str(katalog),
                "--zapisz-run",
            ],
            cwd=str(korzen),
        )
    except Exception as blad:
        print(f"[błąd] Nie udało się uruchomić laboratorium: {blad}")
        return 1

    kod = int(getattr(rezultat, "returncode", 0))
    if kod != 0:
        print(
            f"[błąd] Laboratorium lab_01_okulary.py zakończyło się "
            f"kodem {kod}. Sprawdź komunikat powyżej."
        )
        return 1

    print()
    print("[demo] GOTOWE — dane sandbox leżą w:", katalog)
    print("Następne kroki:")
    print("  1. Otwórz wynik laboratorium powyżej i odpowiedz na pytania.")
    print("  2. Zmień jeden parametr (np. --osoby albo --seed) i porównaj.")
    if gui:
        print(
            "  3. Panel GUI (--gui): uruchamia się osobno — "
            "python gui/main.py albo „Uruchom panel.bat”."
        )
    else:
        print("  3. Panel GUI uruchamia się osobno: python gui/main.py")
    return 0
