"""Statyczny audyt dostępności panelu GUI (WCAG 2.1 — wybrane kryteria).

DLA NAUCZYCIELA: uruchom przed lekcją albo po zmianie szablonu::

    python scripts/audyt_dostepnosci.py

Skrypt nie zastępuje testu z czytnikiem ekranu. Sprawdza rzeczy, które
da się wykryć automatycznie: język strony, link „Przejdź do treści”,
opisy obrazów, etykiety pól formularza, region komunikatów, widoczny fokus,
obsługę ``prefers-reduced-motion`` i ``prefers-contrast``.

Kod wyjścia: 0 = brak błędów, 1 = są błędy do poprawy. Ostrzeżenia nie
zmieniają kodu wyjścia.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

SZABLON = Path("gui") / "templates" / "index.html"
ARKUSZ = Path("gui") / "static" / "css" / "app.css"

_ATRYBUT = r"""(?:["']([^"']*)["'])"""
_WZOR_ID = re.compile(r"\bid\s*=" + _ATRYBUT, re.IGNORECASE)
_WZOR_KLASA = re.compile(r"\bclass\s*=" + _ATRYBUT, re.IGNORECASE)
_WZOR_FOR = re.compile(r"<label\b[^>]*\bfor\s*=" + _ATRYBUT, re.IGNORECASE)
_WZOR_TAG = re.compile(r"<(?P<tag>img|input|select|textarea)\b[^>]*>", re.IGNORECASE)
_WZOR_LANG = re.compile(r"<html\b[^>]*\blang\s*=" + _ATRYBUT, re.IGNORECASE)
_WZOR_TABINDEX = re.compile(r"\btabindex\s*=\s*[\"']?(-?\d+)", re.IGNORECASE)
_WZOR_MAIN = re.compile(r"<main\b(?P<atrybuty>[^>]*)>", re.IGNORECASE)
_WZOR_SKIP = re.compile(
    r"<a\b[^>]*class\s*=\s*[\"'][^\"']*skip-link[^\"']*[\"'][^>]*>", re.IGNORECASE
)
_WZOR_HREF = re.compile(r"\bhref\s*=\s*[\"']#([^\"']+)[\"']", re.IGNORECASE)


@dataclass(frozen=True)
class Ustalenie:
    poziom: str  # "blad" albo "ostrzeżenie"
    plik: str
    opis: str


def _atrybut(tag: str, nazwa: str) -> str | None:
    wzor = re.compile(
        r"\b" + re.escape(nazwa) + r"\s*=\s*(?:\"([^\"]*)\"|'([^']*)')",
        re.IGNORECASE,
    )
    trafienie = wzor.search(tag)
    if not trafienie:
        return None
    return trafienie.group(1) if trafienie.group(1) is not None else trafienie.group(2)


def audyt_html(tekst: str, plik: str = str(SZABLON)) -> list[Ustalenie]:
    """Sprawdza szablon HTML pod kątem wybranych kryteriów WCAG."""

    ustalenia: list[Ustalenie] = []

    if not _WZOR_LANG.search(tekst):
        ustalenia.append(
            Ustalenie("blad", plik, "Brak atrybutu lang na elemencie <html>.")
        )

    etykiety = {trafienie.group(1) for trafienie in _WZOR_FOR.finditer(tekst)}
    identyfikatory = {
        trafienie.group(1) for trafienie in _WZOR_ID.finditer(tekst)
    }

    for trafienie in _WZOR_TAG.finditer(tekst):
        tag = trafienie.group("tag").lower()
        caly = trafienie.group(0)
        typ = (_atrybut(caly, "type") or "").lower()

        if tag == "img":
            if _atrybut(caly, "alt") is None:
                ustalenia.append(
                    Ustalenie(
                        "blad",
                        plik,
                        f"Obraz bez atrybutu alt: {caly[:80]}…",
                    )
                )
            continue

        if tag == "input" and typ in ("hidden", "submit", "button", "image", "reset"):
            continue

        identyfikator = _atrybut(caly, "id")
        ma_arie = _atrybut(caly, "aria-label") or _atrybut(caly, "aria-labelledby")
        ma_etykiete = bool(identyfikator and identyfikator in etykiety)
        if not (ma_arie or ma_etykiete):
            nazwa = identyfikator or typ or tag
            ustalenia.append(
                Ustalenie(
                    "blad",
                    plik,
                    f"Pole formularza bez etykiety (aria-label/label for): {nazwa}.",
                )
            )

    for trafienie in _WZOR_TABINDEX.finditer(tekst):
        if int(trafienie.group(1)) > 0:
            ustalenia.append(
                Ustalenie(
                    "ostrzeżenie",
                    plik,
                    "tabindex > 0 zaburza naturalną kolejność fokusu.",
                )
            )

    glowny = _WZOR_MAIN.search(tekst)
    skip = _WZOR_SKIP.search(tekst)
    if not glowny:
        ustalenia.append(Ustalenie("blad", plik, "Brak elementu <main>."))
    else:
        cel = _atrybut(glowny.group(0), "id")
        if not cel:
            ustalenia.append(
                Ustalenie("blad", plik, "Element <main> nie ma id (cel linku).")
            )
    if not skip:
        ustalenia.append(
            Ustalenie("blad", plik, "Brak linku „Przejdź do treści” (skip-link).")
        )
    else:
        href = _WZOR_HREF.search(skip.group(0))
        if not href:
            ustalenia.append(
                Ustalenie("blad", plik, "Link skip-link nie prowadzi do #id.")
            )
        elif href.group(1) not in identyfikatory:
            ustalenia.append(
                Ustalenie(
                    "blad",
                    plik,
                    f"Link skip-link wskazuje nieistniejący #{href.group(1)}.",
                )
            )

    if not re.search(r"aria-live\s*=", tekst, re.IGNORECASE):
        ustalenia.append(
            Ustalenie(
                "ostrzeżenie",
                plik,
                "Brak regionu aria-live dla komunikatów dynamicznych.",
            )
        )

    return ustalenia


def audyt_css(tekst: str, plik: str = str(ARKUSZ)) -> list[Ustalenie]:
    """Sprawdza arkusz stylów pod kątem fokusu i preferencji systemowych."""

    ustalenia: list[Ustalenie] = []
    wymagane = {
        ":focus-visible": "Brak reguły :focus-visible (widoczny fokus).",
        "prefers-reduced-motion": "Brak obsługi prefers-reduced-motion.",
        "prefers-contrast": "Brak obsługi prefers-contrast.",
    }
    for wzor, opis in wymagane.items():
        if wzor not in tekst:
            ustalenia.append(Ustalenie("blad", plik, opis))
    return ustalenia


def audyt(korzen: Path | None = None) -> list[Ustalenie]:
    """Czyta pliki panelu i zwraca wszystkie ustalenia."""

    korzen = korzen or Path(__file__).resolve().parents[1]
    ustalenia: list[Ustalenie] = []

    szablon = korzen / SZABLON
    if szablon.is_file():
        ustalenia.extend(audyt_html(szablon.read_text(encoding="utf-8"), str(SZABLON)))
    else:
        ustalenia.append(Ustalenie("blad", str(SZABLON), "Brak szablonu HTML."))

    arkusz = korzen / ARKUSZ
    if arkusz.is_file():
        ustalenia.extend(audyt_css(arkusz.read_text(encoding="utf-8"), str(ARKUSZ)))
    else:
        ustalenia.append(Ustalenie("blad", str(ARKUSZ), "Brak arkusza CSS."))

    return ustalenia


def uruchom_audyt(argv: list[str] | None = None, korzen: Path | None = None) -> int:
    """CLI: wypisuje ustalenia i zwraca 0/1."""

    parser = argparse.ArgumentParser(
        prog="python scripts/audyt_dostepnosci.py",
        description="Statyczny audyt dostępności panelu (WCAG, wybrane kryteria).",
    )
    parser.add_argument("--katalog", help="Katalog projektu (domyślnie bieżący).")
    argumenty = parser.parse_args(argv)

    baza = Path(argumenty.katalog) if argumenty.katalog else korzen
    ustalenia = audyt(baza)
    bledy = [u for u in ustalenia if u.poziom == "blad"]
    ostrzezenia = [u for u in ustalenia if u.poziom != "blad"]

    print("=== audyt dostępności panelu ===")
    if not ustalenia:
        print("[ok] Nie znaleziono problemów w automatycznym zakresie.")
    for ustalenie in bledy + ostrzezenia:
        print(f"[{ustalenie.poziom}] {ustalenie.plik}: {ustalenie.opis}")
    print()
    if bledy:
        print(
            f"WYNIK: {len(bledy)} błąd(-ów), {len(ostrzezenia)} ostrzeżeń. "
            "Popraw błędy i uruchom ponownie."
        )
        return 1
    print(
        f"WYNIK: OK ({len(ostrzezenia)} ostrzeżeń). "
        "Pamiętaj o teście z czytnikiem ekranu — patrz docs/DOSTEPNOSC.md."
    )
    return 0


if __name__ == "__main__":
    sys.exit(uruchom_audyt())
