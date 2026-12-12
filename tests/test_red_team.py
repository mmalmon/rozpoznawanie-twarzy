"""Testy symulowanych atakow red team - na syntetycznych tablicach."""

from __future__ import annotations

import numpy as np
import pytest

from common import red_team


def _obraz() -> np.ndarray:
    tablica = np.zeros((64, 64), dtype=np.uint8)
    tablica[16:48, 16:48] = 200
    return tablica


def test_kazdy_atak_zwraca_ten_sam_ksztalt_i_typ():
    obraz = _obraz()
    for atak in red_team.LISTA_ATAKOW:
        wynik = red_team.zastosuj_atak(obraz, atak)
        assert wynik.shape == obraz.shape
        assert wynik.dtype == np.uint8
        assert wynik is not obraz


def test_ataki_zmieniaja_obraz():
    obraz = _obraz()
    for atak in red_team.LISTA_ATAKOW:
        wynik = red_team.zastosuj_atak(obraz, atak)
        assert not np.array_equal(obraz, wynik), atak


def test_szum_jest_powtarzalny():
    obraz = _obraz()
    pierwszy = red_team.zastosuj_atak(obraz, "szum", seed=7)
    drugi = red_team.zastosuj_atak(obraz, "szum", seed=7)
    trzeci = red_team.zastosuj_atak(obraz, "szum", seed=8)
    assert np.array_equal(pierwszy, drugi)
    assert not np.array_equal(pierwszy, trzeci)


def test_nieznany_atak_rzuca_blad():
    with pytest.raises(ValueError, match="Nieznany atak"):
        red_team.zastosuj_atak(_obraz(), "magia")


def test_obraz_rgb_zachowuje_kanaly():
    obraz = np.zeros((32, 32, 3), dtype=np.uint8)
    obraz[8:24, 8:24] = (120, 80, 40)
    wynik = red_team.zastosuj_atak(obraz, "jpeg")
    assert wynik.shape == (32, 32, 3)
    assert wynik.dtype == np.uint8


def test_zestaw_atakow_ma_opisy_i_etyke():
    assert set(red_team.LISTA_ATAKOW) == set(red_team.OPISY_ATAKOW)
    assert red_team.ZASADY_ETYKI
    assert all(zasada.strip() for zasada in red_team.ZASADY_ETYKI)
