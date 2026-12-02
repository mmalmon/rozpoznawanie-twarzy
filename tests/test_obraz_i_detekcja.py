"""Testy geometrii detekcji i pomocniczych funkcji kamery."""

from __future__ import annotations

import numpy as np

from common.camera import WykrytaKamera, dopasuj_do_ekranu
from common.face_detector import WykrytaTwarz


def test_wykryta_twarz_wycina_z_marginesem():
    klatka = np.arange(100 * 100 * 3, dtype=np.uint8).reshape(100, 100, 3)
    twarz = WykrytaTwarz(x=20, y=20, w=40, h=40)

    wycinek = twarz.wytnij(klatka, margines=0.2)

    # Margines 20% z 40 px to 8 px z każdej strony: 40 + 16 = 56.
    assert wycinek.shape == (56, 56, 3)
    assert wycinek[0, 0].tolist() == klatka[12, 12].tolist()


def test_wykryta_twarz_nie_wychodzi_poza_obraz():
    klatka = np.zeros((50, 50, 3), dtype=np.uint8)
    twarz = WykrytaTwarz(x=0, y=0, w=20, h=20)

    wycinek = twarz.wytnij(klatka, margines=0.5)

    assert wycinek.shape == (30, 30, 3)


def test_wykryta_twarz_bez_marginesu():
    klatka = np.zeros((50, 50, 3), dtype=np.uint8)
    twarz = WykrytaTwarz(x=10, y=10, w=20, h=15)

    assert twarz.wytnij(klatka, margines=0.0).shape == (15, 20, 3)


def test_czy_prawdopodobnie_4k():
    assert WykrytaKamera(0, 3840, 2160).czy_prawdopodobnie_4k is True
    assert WykrytaKamera(0, 1920, 1080).czy_prawdopodobnie_4k is False


def test_dopasuj_do_ekranu_nie_powieksza_malej_klatki():
    klatka = np.zeros((32, 48, 3), dtype=np.uint8)
    wynik = dopasuj_do_ekranu(klatka)

    assert wynik.shape == klatka.shape
    assert wynik is klatka
