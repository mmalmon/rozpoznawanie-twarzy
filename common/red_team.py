"""Symulowane ataki na zdjecia - laboratorium red team bez realnych osob.

DLA UCZNIOW: system rozpoznawania twarzy moze zawiesc, gdy zdjecie jest
ciemne, rozmyte, zasloniete albo mocno skompresowane. Ten modul zawiera
**symulowane warunki i proby oszukania** modelu. Uzywamy ich wylacznie na
syntetycznych twarzach z sandboxa.

DLA NAUCZYCIELA: to nie jest pentest prawdziwego systemu biometrycznego.
Chodzi o nauke myslenia "co moze pojsc zle" i o etyke: nie testujemy atakow
na systemach, do ktorych nie mamy zgody. Zasady etyki sa w stalej
``ZASADY_ETYKI`` i trafiaja do raportu laboratorium.

Modul korzysta z Pillow i NumPy - bez OpenCV, PyTorcha i kamery.
"""

from __future__ import annotations

import io
from typing import Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

__all__ = [
    "LISTA_ATAKOW",
    "OPISY_ATAKOW",
    "ZASADY_ETYKI",
    "zastosuj_atak",
    "zastosuj_ataki",
]

LISTA_ATAKOW: tuple[str, ...] = (
    "jasnosc_plus",
    "jasnosc_minus",
    "rozmycie",
    "szum",
    "jpeg",
    "zasloniecie",
    "pomniejszenie",
)

OPISY_ATAKOW: dict[str, str] = {
    "jasnosc_plus": "Bardzo jasne zdjecie (przeswietlenie).",
    "jasnosc_minus": "Bardzo ciemne zdjecie (slabe swiatlo).",
    "rozmycie": "Rozmycie ruchu lub nieostre zdjecie.",
    "szum": "Szum kamery przy slabym swietle.",
    "jpeg": "Silna kompresja JPEG (slaba jakosc).",
    "zasloniecie": "Czesc twarzy zaslonieta (np. dlonia lub maska).",
    "pomniejszenie": "Twarz daleko od kamery (niska rozdzielczosc).",
}

ZASADY_ETYKI: tuple[str, ...] = (
    "Ataki testujemy tylko na wlasnych, syntetycznych danych.",
    "Nie testujemy atakow na systemach, do ktorych nie mamy zgody.",
    "Nie publikujemy zdjec ani nagran osob bez ich zgody.",
    "Celem cwiczenia jest obrona systemu, a nie oszukanie konkretnej osoby.",
    "Jesli znajdziesz blad w prawdziwym systemie, zglos go odpowiedzialnie.",
)


def _do_obrazu(obraz: np.ndarray) -> Image.Image:
    """Zamienia tablice uint8 (H, W) lub (H, W, C) na obraz PIL."""

    tablica = np.asarray(obraz)
    if tablica.dtype != np.uint8:
        tablica = np.clip(tablica, 0, 255).astype(np.uint8)
    if tablica.ndim == 2:
        return Image.fromarray(tablica, mode="L")
    if tablica.ndim == 3:
        if tablica.shape[2] == 3:
            return Image.fromarray(tablica, mode="RGB")
        if tablica.shape[2] == 4:
            return Image.fromarray(tablica, mode="RGBA").convert("RGB")
    raise ValueError("Obraz musi miec ksztalt (H, W), (H, W, 3) lub (H, W, 4).")


def _z_obrazu(obraz: Image.Image, oryginal: np.ndarray) -> np.ndarray:
    """Przywraca typ tablicy z wejscia (L zostaje L, kolor zostaje kolorem)."""

    if np.asarray(oryginal).ndim == 2:
        return np.asarray(obraz.convert("L"), dtype=np.uint8)
    return np.asarray(obraz.convert("RGB"), dtype=np.uint8)


def zastosuj_atak(
    obraz: np.ndarray,
    atak: str,
    seed: int = 0,
) -> np.ndarray:
    """Naklada jeden symulowany atak i zwraca nowa tablice uint8.

    ``obraz`` to tablica NumPy (H, W) w odcieniach szarosci albo (H, W, 3)
    w RGB. Funkcja nie modyfikuje wejscia. ``seed`` dotyczy tylko szumu,
    dzieki czemu wynik jest powtarzalny.
    """

    if atak not in LISTA_ATAKOW:
        raise ValueError(
            f"Nieznany atak {atak!r}. Dostepne: {', '.join(LISTA_ATAKOW)}."
        )

    oryginal = np.asarray(obraz)
    if oryginal.ndim not in (2, 3):
        raise ValueError("Obraz musi miec 2 lub 3 wymiary.")

    pil = _do_obrazu(oryginal)
    szerokosc, wysokosc = pil.size

    if atak == "jasnosc_plus":
        pil = ImageEnhance.Brightness(pil).enhance(1.6)
    elif atak == "jasnosc_minus":
        pil = ImageEnhance.Brightness(pil).enhance(0.45)
    elif atak == "rozmycie":
        pil = pil.filter(ImageFilter.GaussianBlur(radius=2.5))
    elif atak == "szum":
        tablica = np.asarray(pil, dtype=np.int16)
        losowy = np.random.default_rng(seed)
        szum = losowy.normal(0.0, 28.0, size=tablica.shape)
        tablica = np.clip(tablica + szum, 0, 255).astype(np.uint8)
        pil = Image.fromarray(tablica, mode="L" if tablica.ndim == 2 else "RGB")
    elif atak == "jpeg":
        bufor = io.BytesIO()
        pil.save(bufor, format="JPEG", quality=15)
        bufor.seek(0)
        with Image.open(bufor) as skompresowany:
            pil = skompresowany.convert(pil.mode)
    elif atak == "zasloniecie":
        pil = pil.copy()
        rysownik = ImageDraw.Draw(pil)
        # Zaslaniamy dolna-centralna czesc twarzy - okolice ust i brody.
        rysownik.rectangle(
            (
                int(szerokosc * 0.30),
                int(wysokosc * 0.62),
                int(szerokosc * 0.70),
                wysokosc,
            ),
            fill=0,
        )
    elif atak == "pomniejszenie":
        maly = pil.resize(
            (max(1, szerokosc // 4), max(1, wysokosc // 4)),
            resample=Image.Resampling.BILINEAR,
        )
        pil = maly.resize((szerokosc, wysokosc), resample=Image.Resampling.BILINEAR)
    else:  # pragma: no cover - zabezpieczenie na przyszle ataki
        raise ValueError(f"Atak {atak!r} nie ma implementacji.")

    return _z_obrazu(pil, oryginal)


def zastosuj_ataki(
    obraz: np.ndarray,
    ataki: Sequence[str] = LISTA_ATAKOW,
    seed: int = 0,
) -> dict[str, np.ndarray]:
    """Zwraca slownik ``atak -> obraz po ataku``."""

    return {atak: zastosuj_atak(obraz, atak, seed=seed) for atak in ataki}
