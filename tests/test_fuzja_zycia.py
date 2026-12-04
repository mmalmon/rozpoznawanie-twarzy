"""Testy fuzji heurystyki i modelu uczonego (krok 13).

Testujemy matematykę łączenia sygnałów, podział zapisany w modelu oraz
kalibrację na małym, sztucznym zbiorze. Nie potrzebujemy kamery ani
prawdziwych zdjęć twarzy.
"""

from __future__ import annotations

import json

import cv2
import numpy as np
import pytest

import common.fuzja_zycia as fuzja
from common.fuzja_zycia import (
    _podzial_z_modelu,
    dobierz_wage,
    kalibruj,
    ocen_fuzje,
    status_reguly,
)
from common.uczony_antyspoofing import CECHY, BrakDanych


def test_dobierz_wage_wybierze_heurystyke_gdy_jest_lepsza():
    y = np.array([1, 1, 0, 0])
    heurystyka = np.array([0.9, 0.8, 0.2, 0.1])
    uczony = np.array([0.1, 0.2, 0.9, 0.8])

    waga, prog, tabela = dobierz_wage(y, heurystyka, uczony)

    # Przy kilku wagach EER wynosi 0, więc algorytm świadomie wybiera wagę
    # bliższą 0,5 zamiast „skrajnej” i stabilniejszej liczbowo.
    assert waga > 0.5
    assert 0.0 <= prog <= 1.0
    assert len(tabela) == 21


def test_dobierz_wage_wybierze_model_gdy_jest_lepszy():
    y = np.array([1, 1, 0, 0])
    heurystyka = np.array([0.1, 0.2, 0.9, 0.8])
    uczony = np.array([0.9, 0.8, 0.2, 0.1])

    waga, _, _ = dobierz_wage(y, heurystyka, uczony)

    assert waga < 0.5


def test_dobierz_wage_wymaga_obu_klas():
    with pytest.raises(BrakDanych, match="obie klasy"):
        dobierz_wage(
            np.array([1, 1, 1]),
            np.array([0.9, 0.8, 0.7]),
            np.array([0.6, 0.5, 0.4]),
        )


def test_podzial_z_modelu_uzywa_zapisanych_grup():
    probki = [
        {"grupa": "a", "klasa": "zywe"},
        {"grupa": "a", "klasa": "atak"},
        {"grupa": "b", "klasa": "zywe"},
        {"grupa": "b", "klasa": "atak"},
        {"grupa": "c", "klasa": "zywe"},
        {"grupa": "c", "klasa": "atak"},
    ]
    model = {
        "podzial_grup": {
            "train": ["a"],
            "val": ["b"],
            "test": ["c"],
        }
    }

    podzial, uzyto = _podzial_z_modelu(probki, model, seed=1)

    assert uzyto is True
    assert [p["grupa"] for p in podzial["train"]] == ["a", "a"]
    assert [p["grupa"] for p in podzial["val"]] == ["b", "b"]
    assert [p["grupa"] for p in podzial["test"]] == ["c", "c"]


def test_podzial_z_modelu_odrzuca_nowe_grupy():
    model = {
        "podzial_grup": {
            "train": ["a"],
            "val": ["b"],
            "test": ["c"],
        }
    }
    probki = [{"grupa": "nowa", "klasa": "zywe"}]

    with pytest.raises(BrakDanych, match="nowe grupy"):
        _podzial_z_modelu(probki, model, seed=1)


def test_ocen_fuzje_liczy_wazona_srednia(monkeypatch):
    monkeypatch.setattr(
        fuzja,
        "ocen_zycie",
        lambda obraz: {"wynik": 0.8},
    )
    monkeypatch.setattr(
        fuzja,
        "ocen_zycie_uczony",
        lambda obraz, model=None: {"wynik": 0.4},
    )
    model = {"cechy": list(CECHY)}
    regula = {"waga_heurystyki": 0.25, "prog": 0.5}

    ocena = ocen_fuzje(
        np.zeros((32, 32, 3), dtype=np.uint8),
        model=model,
        regula=regula,
    )

    assert ocena["wynik"] == pytest.approx(0.5, abs=1e-4)
    assert ocena["zywa"] is True
    assert ocena["skladniki"] == {"heurystyka": 0.8, "uczony": 0.4}
    assert ocena["waga_heurystyki"] == 0.25
    assert ocena["waga_uczonego"] == 0.75


def test_status_reguly_dla_braku_pliku(tmp_path):
    status = status_reguly(tmp_path / "brak.json")

    assert status["dostepny"] is False
    assert "Brak reguły" in status["komunikat"]


def _zapisz_zbior(folder, grupy: list[str]) -> None:
    """Zapisuje po jednej żywej i jednej atakującej próbce na grupę."""
    rng = np.random.default_rng(7)
    for grupa in grupy:
        for klasa, prefiks in (("zywe", "zywa"), ("atak", "atak")):
            katalog = folder / klasa
            katalog.mkdir(parents=True, exist_ok=True)
            obraz = rng.integers(0, 255, (96, 96, 3), dtype=np.uint8)
            sciezka = katalog / f"{grupa}__{prefiks}_0000.jpg"
            assert cv2.imwrite(str(sciezka), obraz)


def test_kalibruj_uzywa_podzialu_z_modelu(tmp_path, monkeypatch):
    grupy = ["g1", "g2", "g3", "g4", "g5"]
    _zapisz_zbior(tmp_path, grupy)

    model = {
        "typ": "regresja_logistyczna",
        "cechy": list(CECHY),
        "srednia": [0.0] * len(CECHY),
        "odchylenie": [1.0] * len(CECHY),
        "wagi": [0.0] * len(CECHY),
        "bias": 0.0,
        "prog": 0.5,
        "prog_heurystyki": 0.6,
        "podzial_grup": {
            "train": ["g1", "g2"],
            "val": ["g3"],
            "test": ["g4", "g5"],
        },
    }
    sciezka_modelu = tmp_path / "model.json"
    sciezka_modelu.write_text(
        json.dumps(model, ensure_ascii=False), encoding="utf-8"
    )

    # Heurystyka i model dostają przewidywalne wyniki, żeby test nie zależał
    # od przypadkowego szumu w obrazach.
    monkeypatch.setattr(fuzja, "ocen_zycie", lambda obraz: {"wynik": 0.8})
    monkeypatch.setattr(
        fuzja,
        "ocen_zycie_uczony",
        lambda obraz, model=None: {"wynik": 0.2},
    )

    raport = kalibruj(
        folder=tmp_path,
        model_sciezka=sciezka_modelu,
        n_bootstrap=50,
        zapisz=False,
    )

    assert raport["dane"]["test"] == 4
    assert 0.0 <= raport["waga_heurystyki"] <= 1.0
    assert len(raport["porownanie_regul"]) == 7
    assert raport["korelacja"]["pearson"] is None
