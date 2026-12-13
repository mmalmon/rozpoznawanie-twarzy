"""Testy modułu aktywnego uczenia (bez danych osobowych i bez kamery)."""

from __future__ import annotations

import numpy as np
import pytest

from common.active_learning import (
    etykiety_do_celu,
    poczatkowe_etykiety,
    przebieg_strategii,
    wybierz_losowo,
    wybierz_najmniej_pewne,
)


class _Model:
    """Minimalny model z gotowymi prawdopodobieństwami (do testu wyboru)."""

    def __init__(self, prawdopodobienstwa):
        self.prawdopodobienstwa = np.asarray(prawdopodobienstwa, dtype=float)

    def predict_proba(self, X):  # noqa: N803 - zgodność z API sklearn
        assert len(X) == len(self.prawdopodobienstwa)
        return self.prawdopodobienstwa


def test_wybierz_najmniej_pewne_zwraca_najnizsza_pewnosc():
    model = _Model(
        [
            [0.5, 0.5],
            [0.95, 0.05],
            [0.6, 0.4],
            [0.55, 0.45],
        ]
    )
    wybrane = wybierz_najmniej_pewne(
        model, np.zeros((4, 2)), 2, np.random.default_rng(1)
    )
    assert wybrane == [0, 3]


def test_wybierz_najmniej_pewne_pusty_batch():
    model = _Model([[0.5, 0.5]])
    assert wybierz_najmniej_pewne(model, np.zeros((1, 2)), 0) == []
    assert wybierz_najmniej_pewne(model, np.zeros((0, 2)), 2) == []


def test_poczatkowe_etykiety_po_klase_i_powtarzalne():
    y = np.array([0, 0, 0, 1, 1, 1])
    wybrane = poczatkowe_etykiety(y, 2, np.random.default_rng(7))
    assert len(wybrane) == 4
    assert sorted(y[wybrane].tolist()) == [0, 0, 1, 1]
    assert wybrane == poczatkowe_etykiety(y, 2, np.random.default_rng(7))


def test_poczatkowe_etykiety_nie_wychodzi_poza_klase():
    y = np.array([0, 0, 1])
    wybrane = poczatkowe_etykiety(y, 5, np.random.default_rng(3))
    assert sorted(y[wybrane].tolist()) == [0, 0, 1]


def test_wybierz_losowo_bez_powtorzen():
    wybrane = wybierz_losowo(10, 4, np.random.default_rng(11))
    assert len(wybrane) == 4
    assert len(set(wybrane)) == 4
    assert all(0 <= indeks < 10 for indeks in wybrane)


def test_przebieg_strategii_jest_powtarzalny_i_rosnie():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(40, 5))
    y = np.array([0, 1] * 20)
    argumenty = dict(
        indeksy_startowe=[0, 1],
        strategia="aktywne",
        batch=3,
        seed=5,
    )
    pierwszy = przebieg_strategii(X, y, X, y, **argumenty)
    drugi = przebieg_strategii(X, y, X, y, **argumenty)
    assert pierwszy == drugi

    etykiety = [punkt["etykiety"] for punkt in pierwszy["krzywa"]]
    assert etykiety == sorted(etykiety)
    assert etykiety[0] == 2
    assert etykiety[-1] == 40
    assert pierwszy["liczba_etykiet"] == 40
    assert 0.0 <= pierwszy["koncowa_accuracy"] <= 1.0


def test_przebieg_strategii_respektuje_limit():
    rng = np.random.default_rng(2)
    X = rng.normal(size=(30, 4))
    y = np.array([0, 1, 2] * 10)
    wynik = przebieg_strategii(
        X,
        y,
        X,
        y,
        indeksy_startowe=[0, 1, 2],
        strategia="losowe",
        batch=2,
        max_etykiet=9,
        seed=1,
    )
    assert wynik["liczba_etykiet"] == 9
    assert wynik["krzywa"][-1]["etykiety"] == 9


def test_przebieg_strategii_odrzuca_zly_start():
    X = np.zeros((4, 2))
    y = np.array([0, 0, 0, 0])
    with pytest.raises(ValueError):
        przebieg_strategii(X, y, X, y, indeksy_startowe=[0, 1])


def test_etykiety_do_celu():
    krzywa = [
        {"etykiety": 2, "accuracy": 0.5},
        {"etykiety": 5, "accuracy": 0.8},
        {"etykiety": 8, "accuracy": 0.85},
    ]
    assert etykiety_do_celu(krzywa, 0.8) == 5
    assert etykiety_do_celu(krzywa, 0.9) is None
