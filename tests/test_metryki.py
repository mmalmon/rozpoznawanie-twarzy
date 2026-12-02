"""Testy metryk jakości rozpoznawania (common/metryki.py).

Te funkcje są sercem ewaluacji, więc testujemy je na małych, ręcznie
policzalnych przykładach. Dzięki temu wiemy, że FAR/FRR/EER/AUC nie zmienią
się po cichu przy okazji refaktoryzacji.
"""

from __future__ import annotations

import numpy as np
import pytest
import torch

from common.metryki import (
    accuracy_zamknieta,
    auc,
    decyzje_prototypy,
    decyzje_z_progiem,
    krzywa_i_eer,
    metryki_openset,
    podobienstwa_do_osob,
    podobienstwa_knn,
    przedzial_ufnosci_bootstrap,
    przedzial_ufnosci_proporcji,
    przedzialy_ufnosci,
)
from common.rozpoznawanie import NAZWA_NIEZNANEJ


# --------------------------------------------------------------------- EER
def test_krzywa_i_eer_dla_idealnie_rozdzielonych_klas():
    krzywa = krzywa_i_eer(
        np.array([0.90, 0.85, 0.80]), np.array([0.10, 0.15, 0.20])
    )

    assert krzywa is not None
    assert krzywa["eer"] == pytest.approx(0.0, abs=0.01)
    assert len(krzywa["progi"]) == 201
    assert len(krzywa["far"]) == len(krzywa["frr"]) == 201


def test_krzywa_i_eer_wymaga_obu_klas():
    assert krzywa_i_eer(np.array([]), np.array([0.5])) is None
    assert krzywa_i_eer(np.array([0.5]), np.array([])) is None


# --------------------------------------------------------------------- AUC
def test_auc_idealne_odwrocone_i_remisy():
    assert auc(np.array([0.9, 0.8]), np.array([0.2, 0.1])) == 1.0
    assert auc(np.array([0.1, 0.2]), np.array([0.8, 0.9])) == 0.0
    # Wszystkie wyniki takie same -> model nie rozróżnia klas, AUC = 0,5.
    assert auc(np.array([0.5, 0.5]), np.array([0.5, 0.5])) == 0.5
    assert auc(np.array([]), np.array([0.5])) is None


# --------------------------------------------------------- przedzialy ufnosci
def test_przedzial_ufnosci_proporcji_wilsona():
    dol, gora = przedzial_ufnosci_proporcji(50, 100)
    assert dol == pytest.approx(0.404, abs=0.005)
    assert gora == pytest.approx(0.596, abs=0.005)

    # 0 błędów na 128 próbach NIE oznacza 100% pewności.
    dol_zero, gora_zero = przedzial_ufnosci_proporcji(0, 128)
    assert dol_zero == 0.0
    assert 0.0 < gora_zero < 0.04

    assert przedzial_ufnosci_proporcji(0, 0) is None


def test_przedzial_ufnosci_bootstrap_jest_powtarzalny():
    wartosci = np.array([0, 1, 1, 1, 0, 1, 1, 0], dtype=float)
    pierwszy = przedzial_ufnosci_bootstrap(wartosci, n_bootstrap=200, seed=7)
    drugi = przedzial_ufnosci_bootstrap(wartosci, n_bootstrap=200, seed=7)

    assert pierwszy == drugi
    assert pierwszy is not None
    assert pierwszy[0] <= wartosci.mean() <= pierwszy[1]
    assert przedzial_ufnosci_bootstrap(np.array([])) is None


def test_przedzialy_ufnosci_zwracaja_wszystkie_klucze():
    wynik = przedzialy_ufnosci(
        trafienia=np.array([1, 1, 0, 1]),
        akceptacje_obcych=np.array([0, 0, 1]),
        odrzucenia_znanych=np.array([0, 0, 1, 0]),
        wlasne=np.array([0.9, 0.8, 0.4, 0.85]),
        obce=np.array([0.2, 0.3, 0.7]),
        n_bootstrap=50,
    )

    assert wynik["poziom"] == 0.95
    assert wynik["n_bootstrap"] == 50
    assert set(wynik["metryki"]) == {"accuracy", "far", "frr", "eer", "auc"}
    for przedzial in wynik["metryki"].values():
        if przedzial is not None:
            assert 0.0 <= przedzial[0] <= przedzial[1] <= 1.0


# --------------------------------------------------------------- decyzje
def test_decyzje_prototypy_respektuja_indywidualne_progi():
    podobienstwa = np.array(
        [
            [0.90, 0.40],  # Ala przekracza swój próg 0,80
            [0.50, 0.80],  # Bob przekracza swój próg 0,70
            [0.30, 0.40],  # nikt nie przekracza progu
        ]
    )
    etykiety, wyniki = decyzje_prototypy(
        podobienstwa, ["Ala", "Bob"], {"Ala": 0.80, "Bob": 0.70}
    )

    assert etykiety == ["Ala", "Bob", NAZWA_NIEZNANEJ]
    # Przy braku akceptacji zwracamy najlepsze podobieństwo w wierszu.
    assert wyniki.tolist() == pytest.approx([0.90, 0.80, 0.40])


def test_decyzje_z_wspolnym_progiem():
    podobienstwa = np.array([[0.9, 0.1], [0.4, 0.45]])
    etykiety, maksima = decyzje_z_progiem(podobienstwa, ["Ala", "Bob"], 0.5)

    assert etykiety == ["Ala", NAZWA_NIEZNANEJ]
    assert maksima.tolist() == pytest.approx([0.9, 0.45])
    assert decyzje_z_progiem(np.zeros((0, 2)), ["Ala", "Bob"], 0.5)[0] == []


def test_accuracy_zamknieta():
    podobienstwa = np.array([[0.9, 0.1], [0.2, 0.8], [0.7, 0.3]])
    assert accuracy_zamknieta(podobienstwa, [0, 1, 1]) == pytest.approx(2 / 3)
    assert accuracy_zamknieta(np.zeros((0, 2)), []) == 0.0


def test_metryki_openset_licza_far_i_frr():
    wynik = metryki_openset(
        prawdziwe_znane=["Ala", "Ala", "Bob"],
        przewidziane_znane=["Ala", NAZWA_NIEZNANEJ, "Bob"],
        przewidziane_obce=[NAZWA_NIEZNANEJ, "Ala"],
    )

    assert wynik["accuracy"] == pytest.approx(2 / 3, abs=0.0001)
    assert wynik["poprawne"] == 2
    assert wynik["frr"] == pytest.approx(1 / 3, abs=0.0001)
    assert wynik["far"] == pytest.approx(1 / 2, abs=0.0001)
    assert wynik["zaakceptowani_obcy"] == 1


def test_metryki_openset_bez_prob_to_nie_zero_przez_zero():
    wynik = metryki_openset([], [], [])

    assert wynik["accuracy"] == 0.0
    assert wynik["frr"] == 0.0
    assert wynik["far"] is None


# --------------------------------------------------- prototypy i k-NN
def test_podobienstwa_do_osob_wybieraja_najlepszy_prototyp():
    embeddingi = torch.tensor([[1.0, 0.0], [0.0, 1.0]])
    wzorce = {
        "Ala": {"prototypy": torch.tensor([[1.0, 0.0], [0.8, 0.2]])},
        "Bob": {"prototypy": torch.tensor([[0.0, 1.0]])},
    }

    macierz = podobienstwa_do_osob(embeddingi, wzorce, ["Ala", "Bob"])

    assert macierz.shape == (2, 2)
    assert macierz[0, 0] == pytest.approx(1.0)
    assert macierz[0, 1] == pytest.approx(0.0)
    assert macierz[1, 1] == pytest.approx(1.0)
    assert podobienstwa_do_osob(torch.zeros((0, 2)), wzorce, ["Ala"]).shape == (0, 1)


def test_podobienstwa_knn_usredniaja_k_najblizszych():
    zapytania = torch.tensor([[1.0, 0.0]])
    trening = torch.tensor(
        [
            [1.0, 0.0],  # Ala, podobieństwo 1,0
            [0.8, 0.6],  # Ala, podobieństwo 0,8
            [0.0, 1.0],  # Bob, podobieństwo 0,0
        ]
    )

    macierz = podobienstwa_knn(
        zapytania,
        trening,
        etykiety_trening=[0, 0, 1],
        klasy_trening=["Ala", "Bob"],
        osoby=["Ala", "Bob"],
        k=2,
    )

    assert macierz.shape == (1, 2)
    assert macierz[0, 0] == pytest.approx(0.9)
    assert macierz[0, 1] == pytest.approx(0.0)
