"""Testy aktywnego testu życia (common/active_liveness.py).

Testy nie potrzebują kamery, MediaPipe ani modelu. Budujemy sztuczne
landmarki twarzy (468 punktów) i sprawdzamy matematykę oraz maszynę stanów.
Dzięki temu wiemy, że logika mrugnięcia i obrotu działa, zanim uruchomimy
prawdziwy model na lekcji.
"""

from __future__ import annotations

import numpy as np
import pytest

from common.active_liveness import (
    STAN_GOTOWE,
    STAN_KALIBRACJA,
    STAN_MRUGNIJ,
    STAN_NIEUDANY,
    STAN_OBROC,
    STAN_SZUKAM,
    DetektorLandmarkow,
    TestAktywnegoZycia,
    cechy_twarzy,
    decyzja_laczna,
    najwieksza_twarz,
    obrys_twarzy,
    odchylenie_glowy,
    wspolczynnik_oczu,
)


def landmarki(ear: float = 0.30, yaw: float = 0.0) -> np.ndarray:
    """Buduje 468 punktów twarzy z zadanym EAR i obrotem głowy.

    Tylko kilka punktów ma znaczenie dla naszych wzorów, ale tablica musi
    mieć pełny rozmiar, żeby przejść walidację (jak wynik MediaPipe).
    """
    punkty = np.full((468, 2), 0.5, dtype=float)

    # Oko po lewej stronie obrazu (indeksy 33, 160, 158, 133, 153, 144).
    cx, cy, polowa = 0.40, 0.40, 0.05
    wysokosc = ear * polowa
    punkty[33] = (cx - polowa, cy)
    punkty[133] = (cx + polowa, cy)
    punkty[160] = (cx - polowa * 0.5, cy - wysokosc)
    punkty[158] = (cx + polowa * 0.5, cy - wysokosc)
    punkty[153] = (cx + polowa * 0.5, cy + wysokosc)
    punkty[144] = (cx - polowa * 0.5, cy + wysokosc)

    # Oko po prawej stronie obrazu (indeksy 362, 385, 387, 263, 373, 380).
    cx = 0.60
    punkty[362] = (cx + polowa, cy)
    punkty[263] = (cx - polowa, cy)
    punkty[385] = (cx + polowa * 0.5, cy - wysokosc)
    punkty[387] = (cx - polowa * 0.5, cy - wysokosc)
    punkty[373] = (cx - polowa * 0.5, cy + wysokosc)
    punkty[380] = (cx + polowa * 0.5, cy + wysokosc)

    # Policzki i nos. Szerokość twarzy wynosi 0,3, więc yaw=0,2 przesuwa nos
    # o 0,06 w prawo.
    punkty[234] = (0.35, 0.50)
    punkty[454] = (0.65, 0.50)
    punkty[1] = (0.50 + yaw * 0.30, 0.55)
    punkty[152] = (0.50, 0.72)
    return punkty


# ------------------------------------------------------------------ cechy
def test_wspolczynnik_oczu_odroznia_oko_otwarte_od_zamknietego():
    otwarte = wspolczynnik_oczu(landmarki(ear=0.30))
    zamkniete = wspolczynnik_oczu(landmarki(ear=0.03))

    assert otwarte == pytest.approx(0.30, abs=0.01)
    assert zamkniete == pytest.approx(0.03, abs=0.01)
    assert otwarte > zamkniete * 5


def test_odchylenie_glowy_rosnie_przy_obrocie():
    assert odchylenie_glowy(landmarki(yaw=0.0)) == pytest.approx(0.0, abs=1e-6)
    assert odchylenie_glowy(landmarki(yaw=0.2)) == pytest.approx(0.2, abs=1e-6)
    assert odchylenie_glowy(landmarki(yaw=-0.2)) == pytest.approx(-0.2, abs=1e-6)


def test_cechy_twarzy_zwracaja_ear_i_yaw():
    cechy = cechy_twarzy(landmarki(ear=0.25, yaw=0.1))

    assert set(cechy) == {"ear", "yaw"}
    assert cechy["ear"] == pytest.approx(0.25, abs=0.01)
    assert cechy["yaw"] == pytest.approx(0.1, abs=1e-4)


def test_za_malo_punktow_jest_czytelnym_bledem():
    with pytest.raises(ValueError, match="Za mało punktów"):
        wspolczynnik_oczu(np.zeros((10, 2)))
    with pytest.raises(ValueError, match="Brak landmarków"):
        cechy_twarzy(None)


def test_obrys_twarzy_jest_w_obrazie_i_ma_margines():
    x, y, szerokosc, wysokosc = obrys_twarzy(landmarki(), 640, 480)

    assert 0 <= x < 640
    assert 0 <= y < 480
    assert szerokosc > 0
    assert wysokosc > 0
    assert x + szerokosc <= 640
    assert y + wysokosc <= 480


def test_najwieksza_twarz_wybiera_najblizsza_osobe():
    mala = landmarki()
    mala[:, 0] *= 0.3
    mala[:, 1] *= 0.3
    duza = landmarki()
    duza[:, 0] *= 0.6
    duza[:, 1] *= 0.6

    assert najwieksza_twarz([mala, duza]) is duza
    assert najwieksza_twarz([]) is None


# ------------------------------------------------------------ maszyna stanów
def _kalibruj(test: TestAktywnegoZycia, start: float = 0.0) -> float:
    """Podaje 12 klatek otwartych oczu i zwraca czas następnej klatki."""
    czas = start
    for _ in range(12):
        wynik = test.krok(landmarki(ear=0.30), teraz=czas)
        czas += 0.05
    assert wynik["stan"] == STAN_MRUGNIJ
    return czas


def test_pelny_test_konczy_sie_sukcesem():
    test = TestAktywnegoZycia()
    czas = _kalibruj(test)

    # Mrugnięcie: kilka klatek z zamkniętym okiem, potem powrót do otwartego.
    for _ in range(2):
        test.krok(landmarki(ear=0.03), teraz=czas)
        czas += 0.05
    wynik = None
    for _ in range(2):
        wynik = test.krok(landmarki(ear=0.30), teraz=czas)
        czas += 0.05
    assert wynik["stan"] == STAN_OBROC
    assert wynik["mrugniecia"] == 1

    # Obrót: trzy kolejne klatki z wychyloną głową.
    for _ in range(3):
        wynik = test.krok(landmarki(ear=0.30, yaw=0.25), teraz=czas)
        czas += 0.05

    assert wynik["stan"] == STAN_GOTOWE
    assert wynik["sukces"] is True
    assert wynik["obrot_zaliczony"] is True
    assert wynik["postep"] == 1.0
    assert wynik["blad"] is None


def test_brak_mrugniecia_konczy_sie_niepowodzeniem():
    test = TestAktywnegoZycia()
    czas = _kalibruj(test)

    wynik = None
    while czas < 10.0:
        wynik = test.krok(landmarki(ear=0.30), teraz=czas)
        czas += 0.2

    assert wynik["stan"] == STAN_NIEUDANY
    assert wynik["sukces"] is False
    assert "mrugni" in wynik["blad"].lower()


def test_brak_obrotu_konczy_sie_niepowodzeniem():
    test = TestAktywnegoZycia()
    czas = _kalibruj(test)

    for _ in range(2):
        test.krok(landmarki(ear=0.03), teraz=czas)
        czas += 0.05
    for _ in range(2):
        wynik = test.krok(landmarki(ear=0.30), teraz=czas)
        czas += 0.05
    assert wynik["stan"] == STAN_OBROC

    while czas < 20.0:
        wynik = test.krok(landmarki(ear=0.30, yaw=0.0), teraz=czas)
        czas += 0.2

    assert wynik["stan"] == STAN_NIEUDANY
    assert "obrotu" in wynik["blad"].lower()


def test_znikniecie_twarzy_na_dluzej_niz_dwie_sekundy_konczy_test():
    test = TestAktywnegoZycia()
    czas = _kalibruj(test)

    wynik = test.krok(None, teraz=czas)
    assert wynik["stan"] == STAN_MRUGNIJ  # jeszcze nie karzemy za chwilę

    wynik = test.krok(None, teraz=czas + 2.5)
    assert wynik["stan"] == STAN_NIEUDANY
    assert "zniknęła" in wynik["blad"]


def test_bez_twarzy_test_czeka_i_nie_liczy_czasu():
    test = TestAktywnegoZycia()
    wynik = test.krok(None, teraz=100.0)

    assert wynik["stan"] == STAN_SZUKAM
    assert wynik["twarz_widoczna"] is False
    assert wynik["czas_s"] == 0.0
    assert wynik["ear"] is None
    assert wynik["yaw"] is None


def test_reset_po_sukcesie_zaczyna_od_nowa():
    test = TestAktywnegoZycia()
    czas = _kalibruj(test)
    for _ in range(2):
        test.krok(landmarki(ear=0.03), teraz=czas)
        czas += 0.05
    for _ in range(2):
        test.krok(landmarki(ear=0.30), teraz=czas)
        czas += 0.05
    for _ in range(3):
        wynik = test.krok(landmarki(ear=0.30, yaw=0.25), teraz=czas)
        czas += 0.05
    assert wynik["stan"] == STAN_GOTOWE

    test.reset(teraz=czas)
    assert test.snapshot()["stan"] == STAN_SZUKAM
    assert test.snapshot()["sukces"] is False


def test_walidacja_parametrow_testu():
    with pytest.raises(ValueError, match="Próg obrotu"):
        TestAktywnegoZycia(prog_obrotu=0.0)
    with pytest.raises(ValueError, match="Czasy"):
        TestAktywnegoZycia(czas_calego=0)
    with pytest.raises(ValueError, match="kalibracji"):
        TestAktywnegoZycia(klatki_kalibracji=2)


# ------------------------------------------------------------ decyzja łączna
def test_decyzja_laczna_wymaga_obu_testow():
    aktywna_ok = {"stan": STAN_GOTOWE, "sukces": True, "blad": None}
    aktywna_zla = {"stan": STAN_NIEUDANY, "sukces": False, "blad": "brak mrugnięcia"}
    pasywna_ok = {"zywa": True, "wynik": 0.9}
    pasywna_zla = {"zywa": False, "wynik": 0.2}

    assert decyzja_laczna(pasywna_ok, aktywna_ok)["status"] == "zywa"
    assert decyzja_laczna(pasywna_ok, aktywna_ok)["zywa"] is True

    odrzucona = decyzja_laczna(pasywna_ok, aktywna_zla)
    assert odrzucona["status"] == "odrzucona"
    assert odrzucona["zywa"] is False

    odrzucona = decyzja_laczna(pasywna_zla, aktywna_ok)
    assert odrzucona["status"] == "odrzucona"
    assert "pasywna" in odrzucona["opis"]

    w_toku = decyzja_laczna(pasywna_ok, {"stan": STAN_MRUGNIJ, "sukces": False})
    assert w_toku["status"] == "w_toku"

    brak = decyzja_laczna(None, aktywna_ok)
    assert brak["status"] == "brak_pasywnej"
    assert brak["zywa"] is True


# ------------------------------------------------------------------ detektor
def test_detektor_sprawdza_tylko_istnienie_pliku(tmp_path):
    brak = tmp_path / "brak.task"
    assert DetektorLandmarkow.dostepny(brak) is False

    plik = tmp_path / "model.task"
    plik.write_bytes(b"nieprawdziwy model")
    assert DetektorLandmarkow.dostepny(plik) is True

    with pytest.raises(RuntimeError, match="Brak modelu"):
        DetektorLandmarkow(brak)
