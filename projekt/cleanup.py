"""Bezpieczne czyszczenie danych, modeli i logów po lekcji.

DLA NAUCZYCIELA: po demonstracji z prawdziwą kamerą w ``data/``, ``models/``
i ``wyniki/`` mogą zostać zdjęcia, embeddingi, mapy XAI i zrzuty błędów.
Ta komenda domyślnie **tylko pokazuje**, co zostałoby usunięte (dry-run).
Dopiero ``--yes`` (albo ``--tak``) naprawdę czyści.

DLA UCZNIÓW: „cleanup” to nie kosz na śmieci. To dowód, że dane osobowe nie
zostają na komputerze po zakończeniu ćwiczenia.

Czego komenda **nie** usuwa domyślnie:

- kodu, dokumentacji i testów,
- pobranych modeli wstępnych z ``common/modele/`` (są duże i nie zawierają
  danych osobowych; usuń je świadomie flagą ``--modele-wstepne``),
- plików ``.gitkeep``, które utrzymują strukturę katalogów w Git.
"""

from __future__ import annotations

import argparse
import shutil
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

KORZEN = Path(__file__).resolve().parent.parent

# Foldery, których zawartość znika po lekcji. Same foldery zostają.
FOLDERY = (
    ("data/raw", "zdjęcia osób"),
    ("data/raw_test", "zdjęcia testowe"),
    ("data/processed", "przetworzone twarze"),
    ("data/liveness", "próbki żywej twarzy"),
    ("data/sandbox", "dane syntetyczne"),
    ("data/lab", "wyniki laboratoriów"),
    ("models", "wytrenowane modele i raporty"),
    ("logs", "logi działania"),
    ("wyniki", "dziennik eksperymentów"),
)

# Pojedyncze pliki z danymi osobowymi lub wynikami.
PLIKI = (
    ("data/rejestr/rejestr.db", "rejestr obecności"),
    ("data/rejestr/audyt_dostepu.db", "audyt kontroli dostępu"),
    ("data/quiz/wyniki.jsonl", "wyniki quizów"),
)

PLIKI_ZACHOWYWANE = {".gitkeep"}


@dataclass(frozen=True)
class Cel:
    """Jeden element do wyczyszczenia: folder (zawartość) albo plik."""

    sciezka: Path
    etykieta: str
    rodzaj: str  # "folder" | "plik"


def _bezpieczna_sciezka(sciezka: Path, korzen: Path) -> Path:
    """Sprawdza, że nie usuwamy katalogu projektu ani niczego poza nim."""

    rozwiazana = sciezka.resolve()
    baza = korzen.resolve()
    if rozwiazana == baza or baza not in rozwiazana.parents:
        raise ValueError(f"Odmawiam czyszczenia poza projektem: {sciezka}")
    return rozwiazana


def zbierz_cele(
    korzen: Path | None = None,
    *,
    zachowaj_modele: bool = False,
    modele_wstepne: bool = False,
) -> list[Cel]:
    """Zwraca listę celów czyszczenia dla podanego katalogu projektu."""

    baza = Path(korzen or KORZEN)
    cele: list[Cel] = []

    for wzgledna, etykieta in FOLDERY:
        if zachowaj_modele and wzgledna == "models":
            continue
        sciezka = _bezpieczna_sciezka(baza / wzgledna, baza)
        if sciezka.is_dir():
            cele.append(Cel(sciezka, etykieta, "folder"))

    for wzgledna, etykieta in PLIKI:
        sciezka = _bezpieczna_sciezka(baza / wzgledna, baza)
        if sciezka.is_file():
            cele.append(Cel(sciezka, etykieta, "plik"))

    if modele_wstepne:
        sciezka = _bezpieczna_sciezka(baza / "common" / "modele", baza)
        if sciezka.is_dir():
            cele.append(Cel(sciezka, "modele wstępne (do ponownego pobrania)", "folder"))

    return cele


def _zawartosc(cel: Cel) -> list[Path]:
    """Pliki i foldery, które faktycznie znikną dla danego celu."""

    if cel.rodzaj == "plik":
        return [cel.sciezka] if cel.sciezka.is_file() else []
    if not cel.sciezka.is_dir():
        return []
    return [
        dziecko
        for dziecko in cel.sciezka.iterdir()
        if dziecko.name not in PLIKI_ZACHOWYWANE
    ]


def _rozmiar(sciezka: Path) -> tuple[int, int]:
    """Liczba plików i łączny rozmiar w bajtach (rekurencyjnie)."""

    if sciezka.is_file():
        try:
            return 1, sciezka.stat().st_size
        except OSError:
            return 1, 0
    if not sciezka.is_dir():
        return 0, 0
    pliki = 0
    bajty = 0
    for element in sciezka.rglob("*"):
        if not element.is_file():
            continue
        pliki += 1
        try:
            bajty += element.stat().st_size
        except OSError:
            pass
    return pliki, bajty


def podsumuj(cele: Sequence[Cel]) -> dict:
    """Liczy, ile plików i bajtów zniknie, bez usuwania czegokolwiek."""

    pozycje: list[dict] = []
    razem_plikow = 0
    razem_bajtow = 0
    for cel in cele:
        elementy = _zawartosc(cel)
        pliki = 0
        bajty = 0
        for element in elementy:
            czesc_plikow, czesc_bajtow = _rozmiar(element)
            pliki += czesc_plikow
            bajty += czesc_bajtow
        razem_plikow += pliki
        razem_bajtow += bajty
        pozycje.append(
            {
                "sciezka": cel.sciezka,
                "etykieta": cel.etykieta,
                "rodzaj": cel.rodzaj,
                "plikow": pliki,
                "bajtow": bajty,
            }
        )
    return {
        "pozycje": pozycje,
        "plikow": razem_plikow,
        "bajtow": razem_bajtow,
    }


def wyczysc(cele: Sequence[Cel]) -> dict:
    """Usuwa zawartość celów; zwraca liczbę usuniętych elementów."""

    usuniete_pliki = 0
    usuniete_bajty = 0
    bledy: list[str] = []
    for cel in cele:
        for element in _zawartosc(cel):
            pliki, bajty = _rozmiar(element)
            try:
                if element.is_dir():
                    shutil.rmtree(element)
                else:
                    element.unlink()
            except OSError as blad:
                bledy.append(f"{element}: {blad}")
                continue
            usuniete_pliki += pliki
            usuniete_bajty += bajty
    return {
        "plikow": usuniete_pliki,
        "bajtow": usuniete_bajty,
        "bledy": bledy,
    }


def pozostalosci(
    korzen: Path | None = None, *, pomijaj_modele: bool = False
) -> list[Path]:
    """Pliki w data/, models/, logs/ i wyniki/ poza .gitkeep.

    Uwzględnia też pojedyncze pliki z :data:`PLIKI` (rejestr, audyt dostępu,
    wyniki quizów), żeby raport „czyste” nie przeoczył nieusuniętego pliku.
    """

    baza = Path(korzen or KORZEN)
    znalezione: list[Path] = []
    seen: set[Path] = set()
    for wzgledna, _ in FOLDERY:
        if pomijaj_modele and wzgledna == "models":
            continue
        folder = baza / wzgledna
        if not folder.is_dir():
            continue
        for element in folder.rglob("*"):
            if element.is_file() and element.name not in PLIKI_ZACHOWYWANE:
                if element not in seen:
                    seen.add(element)
                    znalezione.append(element)
    for wzgledna, _ in PLIKI:
        plik = baza / wzgledna
        if plik.is_file() and plik not in seen:
            seen.add(plik)
            znalezione.append(plik)
    return znalezione


def _format_bajty(bajty: int) -> str:
    jednostki = ("B", "KB", "MB", "GB")
    wartosc = float(bajty)
    for jednostka in jednostki:
        if wartosc < 1024 or jednostka == jednostki[-1]:
            if jednostka == "B":
                return f"{int(wartosc)} {jednostka}"
            return f"{wartosc:.1f} {jednostka}"
        wartosc /= 1024
    return f"{bajty} B"


def _wypisz_podsumowanie(raport: dict, dry_run: bool, baza: Path) -> None:
    tryb = "podgląd (dry-run)" if dry_run else "usuwanie"
    print(f"=== cleanup — {tryb} ===")
    if not raport["pozycje"]:
        print("Brak danych do usunięcia. Katalogi są już czyste.")
        return

    for pozycja in raport["pozycje"]:
        try:
            wzgledna = Path(pozycja["sciezka"]).relative_to(baza).as_posix()
        except ValueError:
            wzgledna = str(pozycja["sciezka"])
        print(
            f"- {wzgledna:<20} {pozycja['etykieta']}: "
            f"{pozycja['plikow']} plik(ów), {_format_bajty(pozycja['bajtow'])}"
        )
    print(
        f"\nRazem: {raport['plikow']} plik(ów), "
        f"{_format_bajty(raport['bajtow'])}."
    )


def uruchom_cleanup(argv: Sequence[str] | None = None, korzen: Path | None = None) -> int:
    """CLI: ``python -m projekt cleanup [--yes] [--zachowaj-modele]``."""

    parser = argparse.ArgumentParser(
        prog="python -m projekt cleanup",
        description=(
            "Usuwa dane osobowe, modele, logi i wyniki eksperymentów. "
            "Domyślnie tylko pokazuje, co zostałoby usunięte."
        ),
    )
    parser.add_argument(
        "--yes",
        "--tak",
        dest="potwierdzenie",
        action="store_true",
        help="Naprawdę usuń (bez tej flagi działa tylko podgląd).",
    )
    parser.add_argument(
        "--zachowaj-modele",
        action="store_true",
        help="Nie usuwaj zawartości models/ (np. gdy chcesz kontynuować trening).",
    )
    parser.add_argument(
        "--modele-wstepne",
        action="store_true",
        help="Usuń także pobrane modele z common/modele/ (trzeba je pobrać ponownie).",
    )
    argumenty = parser.parse_args(list(argv) if argv is not None else None)

    baza = Path(korzen or KORZEN)
    try:
        cele = zbierz_cele(
            baza,
            zachowaj_modele=argumenty.zachowaj_modele,
            modele_wstepne=argumenty.modele_wstepne,
        )
    except ValueError as blad:
        print(f"[błąd] {blad}")
        return 1

    raport = podsumuj(cele)
    _wypisz_podsumowanie(raport, dry_run=not argumenty.potwierdzenie, baza=baza)

    if not argumenty.potwierdzenie:
        if raport["plikow"]:
            print(
                "\nTo tylko podgląd. Uruchom ponownie z --yes, aby usunąć."
            )
        return 0

    wynik = wyczysc(cele)
    print(
        f"\n[cleanup] Usunięto {wynik['plikow']} plik(ów), "
        f"{_format_bajty(wynik['bajtow'])}."
    )
    if wynik["bledy"]:
        for blad in wynik["bledy"]:
            print(f"[błąd] {blad}")
        return 1

    zostalo = pozostalosci(baza, pomijaj_modele=argumenty.zachowaj_modele)
    if zostalo:
        print(
            f"[uwaga] Poza .gitkeep zostało {len(zostalo)} plik(ów). "
            "Sprawdź:"
        )
        for plik in zostalo[:20]:
            print(f"  - {plik.relative_to(baza)}")
        if len(zostalo) > 20:
            print(f"  ... i {len(zostalo) - 20} więcej.")
        return 1

    print("[ok] data/, models/, logs/ i wyniki/ są czyste (poza .gitkeep).")
    return 0


if __name__ == "__main__":
    raise SystemExit(uruchom_cleanup())
