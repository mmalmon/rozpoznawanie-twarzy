"""Testy bezpiecznego zapisu i odczytu obrazów (common/imgio.py).

Najważniejszy przypadek to polska nazwa folderu. Na Windows OpenCV potrafi
po cichu zawieść przy takich ścieżkach - nasze funkcje muszą działać.
"""

from __future__ import annotations

import numpy as np
import pytest

from common.imgio import wczytaj_obraz, zapisz_obraz


def test_zapis_i_odczyt_obrazu_z_polskimi_znakami(tmp_path):
    sciezka = tmp_path / "zażółć gęślą jaźń" / "zdjęcie próbne.jpg"
    obraz = np.zeros((32, 48, 3), dtype=np.uint8)
    obraz[:, :, 1] = 200

    assert zapisz_obraz(sciezka, obraz) is True
    assert sciezka.is_file()

    wczytany = wczytaj_obraz(sciezka)
    assert wczytany is not None
    assert wczytany.shape == obraz.shape
    # JPEG jest stratny, więc porównujemy z tolerancją.
    assert int(wczytany[10, 10, 1]) == pytest.approx(200, abs=10)


def test_zapis_tworzy_folder_docelowy(tmp_path):
    sciezka = tmp_path / "nowy" / "gleboki" / "folder" / "obraz.png"
    assert zapisz_obraz(sciezka, np.zeros((8, 8, 3), dtype=np.uint8)) is True
    assert sciezka.is_file()


def test_wczytaj_obraz_zwraca_none_dla_braku_i_smieci(tmp_path):
    assert wczytaj_obraz(tmp_path / "nie_ma.jpg") is None

    smieci = tmp_path / "smieci.jpg"
    smieci.write_bytes(b"to nie jest obraz")
    assert wczytaj_obraz(smieci) is None


def test_wczytaj_obraz_z_flagą_skali_szarosci(tmp_path):
    sciezka = tmp_path / "kolor.jpg"
    obraz = np.zeros((16, 16, 3), dtype=np.uint8)
    obraz[:, :, 2] = 255
    zapisz_obraz(sciezka, obraz)

    import cv2

    szary = wczytaj_obraz(sciezka, cv2.IMREAD_GRAYSCALE)
    assert szary is not None
    assert szary.ndim == 2
