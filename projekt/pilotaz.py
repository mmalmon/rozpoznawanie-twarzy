"""Analiza wyników pilotażu (test pre/post + SUS).

DLA NAUCZYCIELA: po cyklu lekcji wpisz wyniki do arkusza CSV i uruchom::

    python -m projekt pilotaz --csv arkusz_zbiorczy.csv
    python -m projekt pilotaz --csv arkusz_zbiorczy.csv --md raport.md

Narzędzie liczy prostą statystykę opisową: średni wynik przed i po, średni
oraz medianowy przyrost, odsetek uczniów z przyrostem co najmniej ``--prog``
punktów procentowych i średnią SUS. Nie robi testu istotności i nie
identyfikuje uczniów — do raportu trafiają tylko agregaty.

DLA UCZNIÓW: to nie jest ocena. Test pokazuje, czy materiał pomógł całej
klasie, a nie kto jest „lepszy”.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections.abc import Sequence
from pathlib import Path

WYMAGANE = ("kod", "pre", "post")
ALIASY = {
    "kod": ("kod_ucznia", "uczen", "uczestnik", "identyfikator", "kod"),
    "pre": ("pre_procent", "pre", "pretest", "pre_test", "wynik_pre"),
    "post": ("post_procent", "post", "posttest", "post_test", "wynik_post"),
    "sus": ("sus", "sus_punkty", "wynik_sus"),
    "klasa": ("klasa", "grupa", "oddzial"),
    "uwagi": ("uwagi", "komentarz", "notatka"),
}


def _klucz(nazwa: str) -> str:
    return nazwa.strip().lower().replace(" ", "_")


def _mapowanie(naglowki: Sequence[str]) -> dict[str, str]:
    """Mapuje logiczne kolumny na rzeczywiste nagłówki CSV."""

    dostepne = {_klucz(naglowek): naglowek for naglowek in naglowki}
    mapa: dict[str, str] = {}
    for logiczna, aliasy in ALIASY.items():
        for alias in aliasy:
            if alias in dostepne:
                mapa[logiczna] = dostepne[alias]
                break
    brakujace = [kolumna for kolumna in WYMAGANE if kolumna not in mapa]
    if brakujace:
        raise ValueError(
            "Brak wymaganych kolumn: "
            + ", ".join(brakujace)
            + ". Oczekiwane np.: kod_ucznia, pre_procent, post_procent, sus."
        )
    return mapa


def _liczba(wartosc: object, minimum: float, maksimum: float) -> float | None:
    tekst = str(wartosc or "").strip().replace(",", ".")
    if not tekst:
        return None
    try:
        liczba = float(tekst)
    except ValueError:
        return None
    if liczba < minimum or liczba > maksimum:
        return None
    return liczba


def wczytaj_arkusz(sciezka: Path) -> list[dict]:
    """Czyta CSV i zwraca wiersze z liczbami lub ``None`` przy brakach."""

    with sciezka.open(encoding="utf-8-sig", newline="") as plik:
        czytnik = csv.DictReader(plik)
        if not czytnik.fieldnames:
            raise ValueError("Plik CSV nie ma nagłówka.")
        mapa = _mapowanie(czytnik.fieldnames)

        wiersze: list[dict] = []
        for numer, wiersz in enumerate(czytnik, start=2):
            kod = str(wiersz.get(mapa["kod"], "") or "").strip()
            if not kod:
                kod = f"(wiersz {numer})"
            pre = _liczba(wiersz.get(mapa["pre"]), 0.0, 100.0)
            post = _liczba(wiersz.get(mapa["post"]), 0.0, 100.0)
            sus = (
                _liczba(wiersz.get(mapa["sus"]), 0.0, 100.0)
                if "sus" in mapa
                else None
            )
            klasa = (
                str(wiersz.get(mapa["klasa"], "") or "").strip()
                if "klasa" in mapa
                else ""
            )
            uwagi = (
                str(wiersz.get(mapa["uwagi"], "") or "").strip()
                if "uwagi" in mapa
                else ""
            )
            wiersze.append(
                {
                    "kod": kod,
                    "pre": pre,
                    "post": post,
                    "sus": sus,
                    "klasa": klasa,
                    "uwagi": uwagi,
                }
            )
    return wiersze


def podsumuj(wiersze: Sequence[dict], prog: float = 30.0) -> dict:
    """Liczy agregaty; uczniów bez pary pre/post pomija w statystykach."""

    pary: list[tuple[float, float]] = []
    susy: list[float] = []
    braki: list[dict] = []
    widziane: set[str] = set()
    ostrzezenia: list[str] = []

    for wiersz in wiersze:
        kod = wiersz["kod"]
        if kod in widziane:
            ostrzezenia.append(f"Zduplikowany kod ucznia: {kod} (pominięto).")
            continue
        widziane.add(kod)

        if wiersz["pre"] is None or wiersz["post"] is None:
            powod = []
            if wiersz["pre"] is None:
                powod.append("brak lub błędny pre")
            if wiersz["post"] is None:
                powod.append("brak lub błędny post")
            braki.append({"kod": kod, "powod": ", ".join(powod)})
        else:
            pary.append((wiersz["pre"], wiersz["post"]))

        if wiersz["sus"] is None:
            if wiersz.get("uwagi"):
                # Uwagi mogą zawierać dane osobowe lub wrażliwy komentarz
                # ucznia, więc raport (Markdown i JSON) ich nie powtarza.
                ostrzezenia.append(
                    f"{kod}: brak SUS (uwaga ucznia pominięta w raporcie)."
                )
        else:
            susy.append(wiersz["sus"])

    przyrosty = [post - pre for pre, post in pary]
    liczba_par = len(pary)
    odsetek = (
        round(100.0 * sum(1 for przyrost in przyrosty if przyrost >= prog) / liczba_par, 1)
        if liczba_par
        else None
    )

    return {
        "liczba_wierszy": len(wiersze),
        "liczba_par": liczba_par,
        "pre_srednia": round(statistics.fmean(pre for pre, _ in pary), 1)
        if pary
        else None,
        "post_srednia": round(statistics.fmean(post for _, post in pary), 1)
        if pary
        else None,
        "przyrost_sredni": round(statistics.fmean(przyrosty), 1) if pary else None,
        "przyrost_mediana": round(statistics.median(przyrosty), 1) if pary else None,
        "prog_punktow": prog,
        "odsetek_przyrostu": odsetek,
        "poprawa": sum(1 for przyrost in przyrosty if przyrost > 0),
        "pogorszenie": sum(1 for przyrost in przyrosty if przyrost < 0),
        "bez_zmian": sum(1 for przyrost in przyrosty if przyrost == 0),
        "sus_srednia": round(statistics.fmean(susy), 1) if susy else None,
        "sus_liczba": len(susy),
        "sus_min": round(min(susy), 1) if susy else None,
        "sus_max": round(max(susy), 1) if susy else None,
        "braki": braki,
        "ostrzezenia": ostrzezenia,
    }


def formatuj_markdown(raport: dict) -> str:
    """Czytelne podsumowanie dla nauczyciela."""

    linie = ["# Podsumowanie pilotażu", ""]
    linie.append(
        f"Uczniowie z parą pre/post: **{raport['liczba_par']}** "
        f"(wierszy w arkuszu: {raport['liczba_wierszy']})."
    )
    linie.append("")

    if raport["liczba_par"] == 0:
        linie.append(
            "Brak pełnych par pre/post — nie można policzyć przyrostu wiedzy. "
            "Sprawdź, czy w arkuszu są kolumny `pre_procent` i `post_procent`."
        )
        linie.append("")
    else:
        linie += [
            "## Wiedza",
            "",
            "| Miara | Wartość |",
            "| --- | ---: |",
            f"| Średni wynik przed | {raport['pre_srednia']}% |",
            f"| Średni wynik po | {raport['post_srednia']}% |",
            f"| Średni przyrost | {raport['przyrost_sredni']} p.p. |",
            f"| Mediana przyrostu | {raport['przyrost_mediana']} p.p. |",
            (
                f"| Uczniowie z przyrostem ≥ {raport['prog_punktow']} p.p. "
                f"| {raport['odsetek_przyrostu']}% |"
            ),
            f"| Poprawa / bez zmian / pogorszenie | "
            f"{raport['poprawa']} / {raport['bez_zmian']} / {raport['pogorszenie']} |",
            "",
        ]

    linie += ["## Użyteczność (SUS)", ""]
    if raport["sus_liczba"]:
        linie += [
            f"- Średnia SUS: **{raport['sus_srednia']}** "
            f"(zakres {raport['sus_min']}–{raport['sus_max']}).",
            f"- Liczba wypełnionych ankiet: {raport['sus_liczba']}.",
            "- Próg sukcesu: średnia ≥ 70. Przy małej grupie podaj liczebność.",
        ]
    else:
        linie.append("Brak wyników SUS w arkuszu.")
    linie.append("")

    if raport["braki"]:
        linie += ["## Braki danych", ""]
        for brak in raport["braki"]:
            linie.append(f"- `{brak['kod']}`: {brak['powod']}")
        linie.append("")

    if raport["ostrzezenia"]:
        linie += ["## Ostrzeżenia", ""]
        for ostrzezenie in raport["ostrzezenia"]:
            linie.append(f"- {ostrzezenie}")
        linie.append("")

    linie += [
        "## Jak czytać",
        "",
        "- To statystyka opisowa, nie test istotności. Przy 20–60 uczniach",
        "  raportuj liczebność i rozrzut, nie tylko średnią.",
        "- Wysoki wynik przed testem może oznaczać efekt sufitu — nie podnoś",
        "  progu po fakcie.",
        "- Nie publikuj arkusza z kodami uczniów ani wyników pojedynczych osób.",
        "",
    ]
    return "\n".join(linie)


def uruchom_pilotaz(argv: Sequence[str] | None = None) -> int:
    """CLI: ``python -m projekt pilotaz --csv arkusz.csv``."""

    parser = argparse.ArgumentParser(
        prog="python -m projekt pilotaz",
        description="Podsumowanie wyników pilotażu: pre/post, przyrost i SUS.",
    )
    parser.add_argument(
        "--csv", dest="plik_csv", required=True, help="Arkusz wyników (CSV)."
    )
    parser.add_argument("--md", dest="plik_md", help="Zapisz podsumowanie Markdown.")
    parser.add_argument("--json", dest="plik_json", help="Zapisz podsumowanie JSON.")
    parser.add_argument(
        "--prog",
        type=float,
        default=30.0,
        metavar="PP",
        help="Próg przyrostu w punktach procentowych (domyślnie 30).",
    )
    argumenty = parser.parse_args(list(argv) if argv is not None else None)

    try:
        wiersze = wczytaj_arkusz(Path(argumenty.plik_csv))
    except (OSError, ValueError, csv.Error) as blad:
        print(f"[błąd] Nie można odczytać arkusza: {blad}")
        return 1

    raport = podsumuj(wiersze, prog=max(0.0, argumenty.prog))
    markdown = formatuj_markdown(raport)

    if argumenty.plik_md:
        cel = Path(argumenty.plik_md)
        cel.parent.mkdir(parents=True, exist_ok=True)
        cel.write_text(markdown, encoding="utf-8")
        print(f"[pilotaz] Zapisano Markdown: {cel}")
    if argumenty.plik_json:
        cel = Path(argumenty.plik_json)
        cel.parent.mkdir(parents=True, exist_ok=True)
        cel.write_text(
            json.dumps(raport, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"[pilotaz] Zapisano JSON: {cel}")
    if not (argumenty.plik_md or argumenty.plik_json):
        print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(uruchom_pilotaz())
