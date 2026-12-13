"""Testy porównania trzech metod (C5) — bez kamery i bez prawdziwych osób."""

from __future__ import annotations

import numpy as np
import pytest

from common.porownanie_modeli import porownaj_modele, wczytaj_dane
from common.sandbox import generuj_twarze


def _dane_syntetyczne() -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(0)
    X = np.vstack(
        [rng.normal(loc, 0.35, size=(12, 6)) for loc in (-4.0, 0.0, 4.0)]
    )
    y = np.repeat([0, 1, 2], 12)
    return X, y


def test_porownaj_modele_zwraca_trzy_metody():
    X, y = _dane_syntetyczne()
    wynik = porownaj_modele(X, y, seed=1, test_size=0.25, prog=0.5)

    assert wynik["liczba_klas"] == 3
    assert wynik["liczba_test"] == 9
    assert [metoda["id"] for metoda in wynik["metody"]] == [
        "logistic",
        "1nn",
        "mlp",
    ]
    for metoda in wynik["metody"]:
        for klucz in ("accuracy", "f1_macro", "far", "frr"):
            assert 0.0 <= metoda[klucz] <= 1.0
        assert len(metoda["macierz"]) == 3
        assert all(len(wiersz) == 3 for wiersz in metoda["macierz"])
    assert "proxy" in wynik["uwaga"]


def test_porownaj_modele_walidacja():
    X, y = _dane_syntetyczne()
    with pytest.raises(ValueError):
        porownaj_modele(X, y, test_size=0.9)
    with pytest.raises(ValueError):
        porownaj_modele(X, y, prog=1.5)
    with pytest.raises(ValueError):
        porownaj_modele(X[:1], y[:1])


def test_wczytaj_dane_sandbox(tmp_path):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=3, zdjec_na_osobe=4, seed=2, rozmiar=64
    )
    X, y, klasy = wczytaj_dane(katalog)
    assert X.shape == (12, 32 * 32)
    assert klasy == ["osoba_01", "osoba_02", "osoba_03"]
    assert set(y) == {0, 1, 2}


def test_wczytaj_dane_bez_sandboxa(tmp_path):
    with pytest.raises(ValueError, match="metryki"):
        wczytaj_dane(tmp_path)
