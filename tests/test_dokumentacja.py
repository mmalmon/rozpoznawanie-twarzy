"""Kontrola linków względnych w dokumentacji Markdown.

DLA UCZNIÓW: dokumentacja starzeje się najszybciej. Gdy zmienisz nazwę pliku
albo przeniesiesz folder, link w README potrafi prowadzić donikąd. Ten test
sprawdza, czy każdy link względny (do pliku lub folderu) istnieje.

Sprawdzamy pliki śledzone przez Git, więc prywatne notatki spoza repozytorium
nie wpływają na wynik. Gdy Git nie jest dostępny, skanujemy wszystkie pliki
``*.md`` poza typowymi katalogami tymczasowymi.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

KORZEN = Path(__file__).resolve().parents[1]
POMIJANE_KATALOGI = {".git", ".venv", "venv", "__pycache__", "node_modules"}

WZOR_LINKU = re.compile(r"\]\(\s*([^)]+?)\s*\)")
WZOR_KODU_INLINE = re.compile(r"`[^`]*`")


def _pliki_markdown() -> list[Path]:
    try:
        wynik = subprocess.run(
            ["git", "ls-files", "*.md"],
            cwd=KORZEN,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        wynik = None

    if wynik is not None and wynik.returncode == 0:
        pliki = [
            KORZEN / linia.strip()
            for linia in wynik.stdout.splitlines()
            if linia.strip().endswith(".md")
        ]
        if pliki:
            return sorted(pliki)

    return sorted(
        plik
        for plik in KORZEN.rglob("*.md")
        if not (set(plik.relative_to(KORZEN).parts) & POMIJANE_KATALOGI)
    )


def _linki_z_pliku(plik: Path) -> list[tuple[int, str]]:
    linki: list[tuple[int, str]] = []
    w_bloku_kodu = False

    for numer, linia in enumerate(plik.read_text(encoding="utf-8").splitlines(), start=1):
        if linia.lstrip().startswith(("```", "~~~")):
            w_bloku_kodu = not w_bloku_kodu
            continue
        if w_bloku_kodu:
            continue

        linia_bez_kodu = WZOR_KODU_INLINE.sub("", linia)
        for dopasowanie in WZOR_LINKU.finditer(linia_bez_kodu):
            cel = dopasowanie.group(1).strip()
            # Markdown pozwala otoczyć adres nawiasami kątowymi: [x](<plik>).
            if cel.startswith("<") and ">" in cel:
                cel = cel[1 : cel.index(">")]
            linki.append((numer, cel))
    return linki


def _czy_link_zewnetrzny(cel: str) -> bool:
    cel = cel.strip().lower()
    return cel.startswith(
        ("http://", "https://", "mailto:", "tel:", "data:", "javascript:", "#")
    )


def test_wszystkie_linki_wzledne_w_dokumentacji_istnieja():
    braki: list[str] = []
    sprawdzone = 0

    for plik in _pliki_markdown():
        for numer, cel in _linki_z_pliku(plik):
            if not cel or _czy_link_zewnetrzny(cel):
                continue

            # Tytuł linku, np. [x](plik.md "opis"), odcinamy od adresu.
            cel = cel.split()[0]
            cel = unquote(cel.split("#", 1)[0].split("?", 1)[0])
            if not cel:
                continue

            sciezka = Path(cel)
            if sciezka.is_absolute():
                docelowa = sciezka
            else:
                docelowa = plik.parent / sciezka

            sprawdzone += 1
            if not docelowa.exists():
                braki.append(
                    f"{plik.relative_to(KORZEN).as_posix()}:{numer} -> {cel}"
                )

    assert sprawdzone > 0, "Nie znaleziono żadnych linków względnych do sprawdzenia."
    assert not braki, "Nie działające linki w dokumentacji:\n" + "\n".join(braki)
