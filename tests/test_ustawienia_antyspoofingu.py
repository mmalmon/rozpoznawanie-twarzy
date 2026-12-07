"""Testy ustawień uczenia antyspoofingu (skrypt 14).

Regresja logistyczna liczy się w NumPy na CPU — te testy nie potrzebują
PyTorcha ani kamery.
"""

from __future__ import annotations

import pytest

from common.ustawienia_antyspoofingu import (
    PRESETY_ANTYSPOOFINGU,
    UstawieniaAntyspoofingu,
    argumenty_cli,
    podsumowanie,
    zbuduj_ustawienia,
)


def test_domyslne_ustawienia_odpowiadaja_dotychczasowym_stalym():
    ustawienia = UstawieniaAntyspoofingu()
    assert ustawienia.iteracje == 800
    assert ustawienia.alfa == 0.01
    assert ustawienia.tempo == 0.1
    assert ustawienia.augmentacja == 2
    assert ustawienia.seed == 42
    assert ustawienia.n_bootstrap == 200


def test_preset_szybki_jest_szybszy():
    ustawienia = zbuduj_ustawienia("szybki")
    assert ustawienia.iteracje == 400
    assert ustawienia.augmentacja == 1
    assert ustawienia.n_bootstrap == 100


def test_preset_dokladny_jest_dokladniejszy():
    ustawienia = zbuduj_ustawienia("dokladny")
    assert ustawienia.iteracje == 1500
    assert ustawienia.augmentacja == 3
    assert ustawienia.n_bootstrap == 400


def test_nadpisania_maja_pierwszenstwo():
    ustawienia = zbuduj_ustawienia("dokladny", {"iteracje": 900, "tempo": 0.05})
    assert ustawienia.iteracje == 900
    assert ustawienia.tempo == 0.05
    assert ustawienia.n_bootstrap == 400  # z presetu


def test_nieznany_preset_daje_czytelny_blad():
    with pytest.raises(ValueError, match="Nieznany preset"):
        zbuduj_ustawienia("magiczny")


def test_nieznane_pole_jest_odrzucane():
    with pytest.raises(ValueError, match="Nieznane ustawienie"):
        zbuduj_ustawienia("manual", {"epoki": 20})


@pytest.mark.parametrize("iteracje", [0, 49, 10001, 10.5, "abc", True])
def test_iteracje_musza_byc_poprawna_liczba(iteracje):
    with pytest.raises(ValueError, match="iteracje"):
        zbuduj_ustawienia("manual", {"iteracje": iteracje})


@pytest.mark.parametrize("alfa", [-0.01, 1.5, "abc", float("inf")])
def test_alfa_musi_byc_w_zakresie(alfa):
    with pytest.raises(ValueError, match="alfa"):
        zbuduj_ustawienia("manual", {"alfa": alfa})


@pytest.mark.parametrize("tempo", [0, 0.0001, 1.01, "abc"])
def test_tempo_musi_byc_w_zakresie(tempo):
    with pytest.raises(ValueError, match="tempo"):
        zbuduj_ustawienia("manual", {"tempo": tempo})


@pytest.mark.parametrize("bootstrap", [0, 49, 2001])
def test_bootstrap_musi_byc_w_zakresie(bootstrap):
    with pytest.raises(ValueError, match="n_bootstrap"):
        zbuduj_ustawienia("manual", {"n_bootstrap": bootstrap})


def test_do_json_mowi_wprost_ze_to_nie_epoki():
    dane = UstawieniaAntyspoofingu().do_json()
    assert dane["epoki"] is None
    assert "cpu" in dane["urzadzenie"].lower()
    assert dane["iteracje"] == 800


def test_argumenty_cli_zawieraja_tempo():
    argumenty = argumenty_cli(zbuduj_ustawienia("manual", {"tempo": 0.05}))
    assert argumenty[argumenty.index("--tempo") + 1] == "0.05"
    assert argumenty[argumenty.index("--iteracje") + 1] == "800"


def test_podsumowanie_wymienia_iteracje_i_tempo():
    tekst = podsumowanie(zbuduj_ustawienia("manual"))
    assert "iteracje=800" in tekst
    assert "tempo=" in tekst


def test_wszystkie_presety_sa_dostepne():
    assert set(PRESETY_ANTYSPOOFINGU) == {"domyslny", "szybki", "dokladny"}
