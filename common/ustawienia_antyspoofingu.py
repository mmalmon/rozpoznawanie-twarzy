"""Ustawienia uczenia antyspoofingu (skrypt 14).

DLA UCZNIÓW - dlaczego tutaj są „iteracje”, a nie „epoki”?

Skrypt 14 uczy regresję logistyczną metodą gradientu prostego. To nie jest
sieć neuronowa z epokami: każda iteracja to jeden krok poprawiania wag na
całym zbiorze treningowym. 800 iteracji oznacza 800 kroków gradientu, a nie
800 przejść przez sieć. Model liczy się w NumPy na CPU — wybór GPU nie ma
tutaj zastosowania.

Presety pozwalają zacząć od gotowego zestawu, a potem ręcznie zmienić każdą
wartość. Walidacja jest wspólna dla konsoli i panelu GUI.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, fields
from typing import Any, Mapping

from common.uczony_antyspoofing import (
    DOMYSLNA_ALFA,
    DOMYSLNA_AUGMENTACJA,
    DOMYSLNE_ITERACJE,
    DOMYSLNE_TEMPO,
    DOMYSLNY_SEED,
)

DOMYSLNY_N_BOOTSTRAP = 200

ZAKRESY = {
    "iteracje": (50, 10000),
    "alfa": (0.0, 1.0),
    "tempo": (0.001, 1.0),
    "augmentacja": (0, 10),
    "seed": (0, 2**32 - 1),
    "n_bootstrap": (50, 2000),
}


@dataclass(frozen=True)
class UstawieniaAntyspoofingu:
    """Parametry uczenia regresji logistycznej z kroku 12."""

    iteracje: int = DOMYSLNE_ITERACJE
    alfa: float = DOMYSLNA_ALFA
    tempo: float = DOMYSLNE_TEMPO
    augmentacja: int = DOMYSLNA_AUGMENTACJA
    seed: int = DOMYSLNY_SEED
    n_bootstrap: int = DOMYSLNY_N_BOOTSTRAP

    def do_json(self) -> dict[str, Any]:
        return {
            "iteracje": self.iteracje,
            "alfa": self.alfa,
            "tempo": self.tempo,
            "augmentacja": self.augmentacja,
            "seed": self.seed,
            "n_bootstrap": self.n_bootstrap,
            "epoki": None,
            "urzadzenie": "cpu (NumPy)",
        }


PRESETY_ANTYSPOOFINGU: dict[str, UstawieniaAntyspoofingu] = {
    "domyslny": UstawieniaAntyspoofingu(),
    "szybki": UstawieniaAntyspoofingu(
        iteracje=400,
        augmentacja=1,
        n_bootstrap=100,
    ),
    "dokladny": UstawieniaAntyspoofingu(
        iteracje=1500,
        augmentacja=3,
        n_bootstrap=400,
    ),
}

OPISY_PRESETOW = {
    "domyslny": "Domyślny: 800 kroków gradientu, 2 warianty augmentacji.",
    "szybki": "Szybki: 400 kroków, mniej augmentacji i krótszy bootstrap.",
    "dokladny": "Dokładny: 1500 kroków, więcej augmentacji i dłuższy bootstrap.",
    "manual": "Własny: wszystkie wartości ustawiasz ręcznie.",
}


def _liczba_calkowita(wartosc: Any, nazwa: str, minimum: int, maksimum: int) -> int:
    if isinstance(wartosc, bool):
        raise ValueError(f"{nazwa} musi być liczbą całkowitą.")
    try:
        liczba = int(wartosc)
        if float(wartosc) != liczba:
            raise ValueError
    except (TypeError, ValueError) as blad:
        raise ValueError(f"{nazwa} musi być liczbą całkowitą.") from blad
    if not minimum <= liczba <= maksimum:
        raise ValueError(f"{nazwa} musi być w zakresie {minimum}-{maksimum}.")
    return liczba


def _liczba_zmiennoprzecinkowa(
    wartosc: Any, nazwa: str, minimum: float, maksimum: float
) -> float:
    if isinstance(wartosc, bool):
        raise ValueError(f"{nazwa} musi być liczbą.")
    try:
        liczba = float(wartosc)
    except (TypeError, ValueError) as blad:
        raise ValueError(f"{nazwa} musi być liczbą.") from blad
    if not math.isfinite(liczba):
        raise ValueError(f"{nazwa} musi być skończoną liczbą.")
    if not minimum <= liczba <= maksimum:
        raise ValueError(f"{nazwa} musi być w zakresie {minimum}-{maksimum}.")
    return liczba


def zbuduj_ustawienia(
    preset: str = "manual", nadpisania: Mapping[str, Any] | None = None
) -> UstawieniaAntyspoofingu:
    """Łączy preset z ręcznymi wartościami i sprawdza zakresy."""

    nazwa_presetu = (preset or "manual").strip().lower()
    if nazwa_presetu not in (*PRESETY_ANTYSPOOFINGU, "manual"):
        dostepne = ", ".join((*PRESETY_ANTYSPOOFINGU, "manual"))
        raise ValueError(f"Nieznany preset „{preset}”. Dostępne: {dostepne}.")

    baza = PRESETY_ANTYSPOOFINGU.get(nazwa_presetu, UstawieniaAntyspoofingu())
    nadpisania = dict(nadpisania or {})
    znane_pola = {pole.name for pole in fields(UstawieniaAntyspoofingu)}
    nieznane = set(nadpisania) - znane_pola
    if nieznane:
        raise ValueError(
            "Nieznane ustawienie antyspoofingu: "
            + ", ".join(sorted(nieznane))
            + "."
        )

    dane = baza.do_json()
    dane.update(nadpisania)

    return UstawieniaAntyspoofingu(
        iteracje=_liczba_calkowita(dane["iteracje"], "iteracje", *ZAKRESY["iteracje"]),
        alfa=_liczba_zmiennoprzecinkowa(dane["alfa"], "alfa", *ZAKRESY["alfa"]),
        tempo=_liczba_zmiennoprzecinkowa(dane["tempo"], "tempo", *ZAKRESY["tempo"]),
        augmentacja=_liczba_calkowita(
            dane["augmentacja"], "augmentacja", *ZAKRESY["augmentacja"]
        ),
        seed=_liczba_calkowita(dane["seed"], "seed", *ZAKRESY["seed"]),
        n_bootstrap=_liczba_calkowita(
            dane["n_bootstrap"], "n_bootstrap", *ZAKRESY["n_bootstrap"]
        ),
    )


def argumenty_cli(ustawienia: UstawieniaAntyspoofingu) -> tuple[str, ...]:
    """Argumenty dokładane do ``14_uczony_antyspoofing.py``."""

    return (
        "--iteracje",
        str(ustawienia.iteracje),
        "--alfa",
        f"{ustawienia.alfa:g}",
        "--tempo",
        f"{ustawienia.tempo:g}",
        "--augmentacja",
        str(ustawienia.augmentacja),
        "--seed",
        str(ustawienia.seed),
        "--n-bootstrap",
        str(ustawienia.n_bootstrap),
    )


def podsumowanie(ustawienia: UstawieniaAntyspoofingu) -> str:
    return (
        f"iteracje={ustawienia.iteracje}, alfa={ustawienia.alfa:g}, "
        f"tempo={ustawienia.tempo:g}, augmentacja={ustawienia.augmentacja}, "
        f"seed={ustawienia.seed}, bootstrap={ustawienia.n_bootstrap}"
    )
