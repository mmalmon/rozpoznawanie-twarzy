"""Testy wspólnej logiki rozpoznawania (common/rozpoznawanie.py).

Nie wczytujemy wag sieci ani nie uruchamiamy GPU. Testujemy matematykę
dopasowania do wzorców oraz walidację pliku wzorców - czyli miejsca, w których
najłatwiej o cichy błąd.
"""

from __future__ import annotations

import json

import numpy as np
import pytest
import torch

from common.model import (
    WERSJA_PRZYGOTOWANIA_OBRAZU,
    oblicz_znormalizowane_cechy,
    policz_podobienstwa_wzorca,
    przygotuj_przeksztalcenie,
)
from common.rozpoznawanie import (
    BrakWzorcowError,
    NiepoprawneWzorceError,
    NAZWA_NIEZNANEJ,
    ocen_kandydatow,
    przygotuj_obrazy_kamery,
    rozpoznaj_twarz,
    wczytaj_wzorce,
)


# ------------------------------------------------------------ plik wzorcow
def _dane_wzorcow(prog: float = 0.8) -> dict:
    return {
        "wersja_przygotowania_obrazu": WERSJA_PRZYGOTOWANIA_OBRAZU,
        "osoby": {
            "Ala": {"prototypy": [[1.0, 0.0], [0.9, 0.1]], "prog_podobienstwa": prog},
            "Bob": {"prototypy": [[0.0, 1.0]], "prog_podobienstwa": 0.7},
        },
    }


def test_wczytaj_wzorce_z_poprawnego_pliku(tmp_path):
    sciezka = tmp_path / "wzorce_osob.json"
    sciezka.write_text(json.dumps(_dane_wzorcow()), encoding="utf-8")

    wzorce = wczytaj_wzorce(sciezka)

    assert set(wzorce) == {"Ala", "Bob"}
    assert wzorce["Ala"]["prototypy"].shape == (2, 2)
    assert wzorce["Ala"]["prog"] == 0.8
    assert wzorce["Bob"]["prog"] == 0.7


def test_wczytaj_wzorce_zglasza_brak_pliku(tmp_path):
    with pytest.raises(BrakWzorcowError):
        wczytaj_wzorce(tmp_path / "brak.json")


def test_wczytaj_wzorce_odrzuca_uszkodzony_json(tmp_path):
    sciezka = tmp_path / "wzorce.json"
    sciezka.write_text("{zepsuty", encoding="utf-8")

    with pytest.raises(NiepoprawneWzorceError, match="uszkodzony"):
        wczytaj_wzorce(sciezka)


def test_wczytaj_wzorce_odrzuca_stara_wersje(tmp_path):
    dane = _dane_wzorcow()
    dane["wersja_przygotowania_obrazu"] = "stara-wersja"
    sciezka = tmp_path / "wzorce.json"
    sciezka.write_text(json.dumps(dane), encoding="utf-8")

    with pytest.raises(NiepoprawneWzorceError, match="nieaktualne"):
        wczytaj_wzorce(sciezka)


def test_wczytaj_wzorce_odrzuca_brakujace_pola(tmp_path):
    dane = _dane_wzorcow()
    del dane["osoby"]["Ala"]["prog_podobienstwa"]
    sciezka = tmp_path / "wzorce.json"
    sciezka.write_text(json.dumps(dane), encoding="utf-8")

    with pytest.raises(NiepoprawneWzorceError, match="Ala"):
        wczytaj_wzorce(sciezka)


# ------------------------------------------------------------- dopasowanie
def _wzorce_do_testu() -> dict[str, dict]:
    return {
        "Ala": {"prototypy": torch.tensor([[1.0, 0.0]]), "prog": 0.8},
        "Bob": {"prototypy": torch.tensor([[0.0, 1.0]]), "prog": 0.8},
    }


def test_ocen_kandydatow_wybiera_najlepsza_osobe():
    etykieta, podobienstwo, kandydaci = ocen_kandydatow(
        torch.tensor([0.95, 0.05]), _wzorce_do_testu()
    )

    assert etykieta == "Ala"
    assert podobienstwo == pytest.approx(0.95)
    assert [kandydat["osoba"] for kandydat in kandydaci] == ["Ala", "Bob"]
    assert kandydaci[0]["akceptacja"] is True
    assert kandydaci[1]["akceptacja"] is False


def test_ocen_kandydatow_zwraca_nieznana_gdy_prog_nie_przekroczony():
    etykieta, podobienstwo, kandydaci = ocen_kandydatow(
        torch.tensor([0.95, 0.05]), _wzorce_do_testu(), korekta_progu=0.2
    )

    assert etykieta == NAZWA_NIEZNANEJ
    # Przy braku akceptacji zwracamy najlepsze podobieństwo ogólne.
    assert podobienstwo == pytest.approx(0.95)
    assert all(kandydat["akceptacja"] is False for kandydat in kandydaci)
    assert kandydaci[0]["prog"] == pytest.approx(1.0)


def test_ocen_kandydatow_obniza_prog_ale_nie_ponizej_zera():
    etykieta, _, kandydaci = ocen_kandydatow(
        torch.tensor([0.95, 0.05]), _wzorce_do_testu(), korekta_progu=-2.0
    )

    assert etykieta == "Ala"
    assert all(kandydat["prog"] == 0.0 for kandydat in kandydaci)


def test_ocen_kandydatow_bez_wzorcow():
    assert ocen_kandydatow(torch.tensor([1.0, 0.0]), {}) == (NAZWA_NIEZNANEJ, 0.0, [])


def test_rozpoznaj_twarz_to_skrot_ocen_kandydatow():
    etykieta, podobienstwo = rozpoznaj_twarz(
        torch.tensor([0.95, 0.05]), _wzorce_do_testu()
    )
    assert etykieta == "Ala"
    assert podobienstwo == pytest.approx(0.95)


# ------------------------------------------------------- podobienstwa i obraz
def test_policz_podobienstwa_wzorca_dla_wektora_i_macierzy():
    wektor = torch.tensor([1.0, 0.0])
    assert policz_podobienstwa_wzorca(wektor, wektor).item() == pytest.approx(1.0)

    embeddingi = torch.tensor([[1.0, 0.0], [0.0, 1.0]])
    prototypy = torch.tensor([[1.0, 0.0], [0.8, 0.6]])
    wynik = policz_podobienstwa_wzorca(embeddingi, prototypy)

    assert wynik.tolist() == pytest.approx([1.0, 0.6])


def test_oblicz_znormalizowane_cechy_daja_wektor_jednostkowy():
    class Tozsamosciowy(torch.nn.Module):
        def forward(self, x: torch.Tensor) -> torch.Tensor:
            return x

    wynik = oblicz_znormalizowane_cechy(
        Tozsamosciowy(), torch.tensor([[3.0, 4.0]])
    )

    assert torch.linalg.vector_norm(wynik).item() == pytest.approx(1.0)
    assert wynik[0].tolist() == pytest.approx([0.6, 0.8])


def test_przygotuj_przeksztalcenie_dla_kamery():
    obraz_rgb = np.zeros((224, 224, 3), dtype=np.uint8)
    obraz_rgb[:, :, 0] = 255

    przeksztalcenie = przygotuj_przeksztalcenie(wejscie_z_kamery=True)
    tensor = przeksztalcenie(obraz_rgb)

    assert tensor.shape == (3, 224, 224)
    assert torch.isfinite(tensor).all()


def test_przygotuj_przeksztalcenie_waliduje_skale():
    for skala in (0.0, -0.5, 1.5):
        with pytest.raises(ValueError, match="skala_kadru"):
            przygotuj_przeksztalcenie(skala_kadru=skala)


def test_przygotuj_obrazy_kamery_zwraca_dwie_skale():
    przeksztalcenia = przygotuj_obrazy_kamery()
    assert len(przeksztalcenia) == 2
