"""Metryki na podgrupach - czy model myli sie tak samo czesto dla wszystkich?

DLA UCZNIOW: sama srednia skutecznosc moze ukryc problem. Jesli model
rozpoznaje dobrze osoby bez okularow, a zle osoby w okularach, to srednia
nadal moze wygladac dobrze. Ten modul liczy skutecznosc **osobno** dla
kazdej grupy (okulary, czapka, usmiech, jasnosc) i pokazuje roznice.

DLA NAUCZYCIELA: metryki podgrup to pierwszy krok do analizy biasu. Nie
dowodza one winy modelu ani nie opisuja prawdziwych ludzi - dzialamy na
syntetycznych twarzach. Przedzialy ufnosci (Wilsona) przypominaja, ze przy
malej liczbie probek roznica moze byc przypadkiem.

Modul nie importuje PyTorcha ani OpenCV. Korzysta tylko ze standardowej
biblioteki, wiec testy sa szybkie i dzialaja offline.
"""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Iterable, Sequence

__all__ = [
    "metryki_podgrupy",
    "metryki_wg_atrybutow",
    "podgrupy_z_metryk",
    "przedzial_wilsona",
]


def przedzial_wilsona(
    poprawne: int,
    razem: int,
    z: float = 1.96,
) -> tuple[float, float]:
    """Przedzial ufnosci Wilsona dla odsetka (domyslnie 95%).

    W odroznieniu od naiwnego ``p +/- 1.96 * sqrt(p(1-p)/n)`` nie wychodzi
    poza zakres 0-1 i lepiej zachowuje sie przy malych probkach.
    """

    if razem <= 0:
        return (0.0, 0.0)
    poprawne = max(0, min(int(poprawne), int(razem)))
    p = poprawne / razem
    mianownik = 1.0 + z * z / razem
    srodek = (p + z * z / (2.0 * razem)) / mianownik
    polowa = (
        z
        * math.sqrt(p * (1.0 - p) / razem + z * z / (4.0 * razem * razem))
        / mianownik
    )
    return (max(0.0, srodek - polowa), min(1.0, srodek + polowa))


def metryki_podgrupy(
    przewidziane: Sequence[int],
    prawdziwe: Sequence[int],
    grupy: Sequence[str],
) -> dict[str, dict[str, float | int]]:
    """Liczy skutecznosc i przedzial ufnosci dla kazdej grupy.

    ``przewidziane`` i ``prawdziwe`` to etykiety klas (np. numery osob),
    a ``grupy`` to nazwa podgrupy dla kazdej probki. Zwraca slownik::

        {"z okularami": {"n": 12, "poprawne": 9, "accuracy": 0.75,
                         "blad": 0.25, "dol": 0.47, "gora": 0.92}, ...}
    """

    if not (len(przewidziane) == len(prawdziwe) == len(grupy)):
        raise ValueError(
            "Listy przewidziane, prawdziwe i grupy musza miec ta sama dlugosc."
        )

    liczniki: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for przewidziana, prawdziwa, grupa in zip(przewidziane, prawdziwe, grupy):
        nazwa = str(grupa).strip() or "(brak grupy)"
        liczniki[nazwa][0] += 1
        if int(przewidziana) == int(prawdziwa):
            liczniki[nazwa][1] += 1

    wynik: dict[str, dict[str, float | int]] = {}
    for nazwa in sorted(liczniki):
        razem, poprawne = liczniki[nazwa]
        dol, gora = przedzial_wilsona(poprawne, razem)
        wynik[nazwa] = {
            "n": razem,
            "poprawne": poprawne,
            "accuracy": round(poprawne / razem, 4),
            "blad": round(1.0 - poprawne / razem, 4),
            "dol": round(dol, 4),
            "gora": round(gora, 4),
        }
    return wynik


def _opis_wartosci(wartosc: object, atrybut: str) -> str:
    """Zamienia surowa wartosc metadanej na czytelna nazwe grupy."""

    if atrybut == "okulary":
        return "z okularami" if int(wartosc) else "bez okularow"
    if atrybut == "czapka":
        return "w czapce" if int(wartosc) else "bez czapki"
    if atrybut == "usmiech":
        return "usmiech" if int(wartosc) else "neutralna"
    if atrybut == "jasnosc":
        return "jasne" if float(wartosc) >= 1.0 else "ciemne"
    return str(wartosc)


def podgrupy_z_metryk(
    wiersze: Iterable[dict],
    atrybuty: Sequence[str] = ("okulary", "czapka", "usmiech", "jasnosc"),
) -> list[dict[str, str]]:
    """Buduje etykiety podgrup z wierszy ``metryki.csv``.

    Kazdy wiersz metadanych opisuje jedno zdjecie. Funkcja zwraca liste
    slownikow z kluczami takimi jak ``okulary``, ``czapka``, ``usmiech``
    i ``jasnosc`` - wartosci sa czytelnymi nazwami grup.
    """

    wynik: list[dict[str, str]] = []
    for wiersz in wiersze:
        opis: dict[str, str] = {}
        for atrybut in atrybuty:
            if atrybut in wiersz:
                opis[atrybut] = _opis_wartosci(wiersz[atrybut], atrybut)
        wynik.append(opis)
    return wynik


def metryki_wg_atrybutow(
    przewidziane: Sequence[int],
    prawdziwe: Sequence[int],
    wiersze: Sequence[dict],
    atrybuty: Sequence[str] = ("okulary", "czapka", "usmiech", "jasnosc"),
) -> dict[str, dict[str, dict[str, float | int]]]:
    """Liczy metryki osobno dla kazdego atrybutu i jego wartosci.

    Zwraca np. ``{"okulary": {"z okularami": {...}, "bez okularow": {...}},
    "czapka": {...}}``. Atrybuty, ktorych nie ma w metadanych, sa pomijane.
    """

    podgrupy = podgrupy_z_metryk(wiersze, atrybuty)
    wynik: dict[str, dict[str, dict[str, float | int]]] = {}
    for atrybut in atrybuty:
        etykiety = [opis.get(atrybut, "") for opis in podgrupy]
        if not any(etykiety):
            continue
        wynik[atrybut] = metryki_podgrupy(przewidziane, prawdziwe, etykiety)
    return wynik
