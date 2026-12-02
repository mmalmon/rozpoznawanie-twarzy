"""Testy wyjaśniania decyzji (common/xai.py).

Sprawdzamy matematykę podobieństwa, sortowanie najbliższych prototypów
i mapę okluzji na bardzo małym, sztucznym obrazie. Nie potrzebujemy wag
MobileNet ani GPU.
"""

from __future__ import annotations

import numpy as np
import pytest
import torch

from common.xai import (
    _opis_komorki,
    mapa_okluzji,
    najblizsze_prototypy,
    podobienstwo_do_osoby,
)


def test_podobienstwo_do_osoby_wybiera_najlepszy_prototyp():
    embedding = torch.tensor([0.8, 0.6])
    wzorce = {
        "Ala": {"prototypy": torch.tensor([[1.0, 0.0], [0.6, 0.8]])},
    }

    assert podobienstwo_do_osoby(embedding, wzorce, "Ala") == pytest.approx(0.96)
    assert podobienstwo_do_osoby(embedding, wzorce, "Nie ma") == 0.0


def test_najblizsze_prototypy_sortuja_globalnie_i_znaja_zrodla():
    embedding = torch.tensor([[1.0, 0.0]])
    wzorce = {
        "Ala": {"prototypy": torch.tensor([[1.0, 0.0], [0.0, 1.0]])},
        "Bob": {"prototypy": torch.tensor([[0.8, 0.6]])},
    }
    zrodla = {
        "Ala": [{"plik": "ala_0.jpg", "jasnosc": 0.5}, {"plik": "ala_1.jpg"}],
        "Bob": [{"plik": "bob_0.jpg"}],
    }

    wynik = najblizsze_prototypy(embedding, wzorce, zrodla, top=2)

    assert [wpis["osoba"] for wpis in wynik] == ["Ala", "Bob"]
    assert wynik[0]["plik"] == "ala_0.jpg"
    assert wynik[0]["podobienstwo"] == pytest.approx(1.0)
    assert wynik[1]["podobienstwo"] == pytest.approx(0.8)
    assert najblizsze_prototypy(embedding, {}, top=5) == []


def test_opis_komorki_dzieli_twarz_na_dziewiec_czesci():
    assert _opis_komorki(0, 0, 6) == "najważniejszy obszar to górnej lewej część twarzy"
    assert _opis_komorki(3, 3, 6) == "najważniejszy obszar to środkowej środkowej część twarzy"
    assert _opis_komorki(5, 5, 6) == "najważniejszy obszar to dolnej prawej część twarzy"


def test_mapa_okluzji_zwraca_siatke_i_opis():
    class EkstraktorPlaski(torch.nn.Module):
        def forward(self, x: torch.Tensor) -> torch.Tensor:
            return torch.flatten(x, start_dim=1)

    def przygotuj(obraz: np.ndarray) -> torch.Tensor:
        return torch.from_numpy(obraz).permute(2, 0, 1).float()

    obraz = np.full((16, 16, 3), 200, dtype=np.uint8)
    wzorce = {"Ala": {"prototypy": torch.ones(1, 16 * 16 * 3)}}

    wynik = mapa_okluzji(
        EkstraktorPlaski(),
        obraz,
        [przygotuj],
        wzorce,
        "Ala",
        torch.device("cpu"),
        podobienstwo_bazowe=1.0,
        siatka=2,
        rozmiar_plamki=0.5,
    )

    assert wynik["siatka"] == 2
    assert np.asarray(wynik["mapa"]).shape == (2, 2)
    assert wynik["mapa_pelna"].shape == (16, 16)
    assert 0 <= wynik["komorka"]["wiersz"] < 2
    assert 0 <= wynik["komorka"]["kolumna"] < 2
    assert "najważniejszy obszar" in wynik["opis"]


def test_mapa_okluzji_waliduje_parametry():
    with pytest.raises(ValueError, match="Siatka"):
        mapa_okluzji(None, np.zeros((16, 16, 3)), [], {}, "Ala", "cpu", 1.0, siatka=1)
    with pytest.raises(ValueError, match="Rozmiar plamki"):
        mapa_okluzji(None, np.zeros((16, 16, 3)), [], {}, "Ala", "cpu", 1.0, rozmiar_plamki=0.0)
    with pytest.raises(ValueError, match="za mała"):
        mapa_okluzji(None, np.zeros((4, 4, 3)), [], {}, "Ala", "cpu", 1.0)
