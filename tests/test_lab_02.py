"""Testy laboratorium 02 (mała sieć na syntetycznych twarzach)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from common.sandbox import generuj_twarze

KORZEN = Path(__file__).resolve().parents[1]
SCIEZKA = KORZEN / "scripts" / "lab_02_mala_siec.py"


def _modul_labu():
    pytest.importorskip("torch")
    spec = importlib.util.spec_from_file_location("lab_02_testowy", SCIEZKA)
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def test_lab_02_tworzy_raport_i_historie(tmp_path):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=3, zdjec_na_osobe=6, seed=2, rozmiar=64
    )
    lab = _modul_labu()
    kod = lab.uruchom_lab(
        katalog,
        epoki=2,
        seed=1,
        batch=4,
        ukryte=16,
        test_size=0.2,
        val_size=0.2,
        bez_wykresu=True,
        cicho=True,
    )
    assert kod == 0

    plik = katalog / "wyniki" / "lab_02.json"
    assert plik.is_file()
    raport = json.loads(plik.read_text(encoding="utf-8"))
    assert raport["epoki"] == 2
    assert len(raport["historia"]["train_loss"]) == 2
    assert len(raport["historia"]["val_acc"]) == 2
    assert 0.0 <= raport["test_accuracy"] <= 1.0
    assert len(raport["test_macierz_pomylek"]) == 3
    assert "syntetycznych" in raport["uwaga"]


def test_lab_02_cli(tmp_path):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=2, zdjec_na_osobe=4, seed=3, rozmiar=64
    )
    lab = _modul_labu()
    assert (
        lab.main(
            [
                "--dane",
                str(katalog),
                "--epoki",
                "1",
                "--batch",
                "4",
                "--ukryte",
                "8",
                "--bez-wykresu",
            ]
        )
        == 0
    )
    assert (katalog / "wyniki" / "lab_02.json").is_file()


def test_lab_02_za_malo_zdjec(tmp_path):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=2, zdjec_na_osobe=2, seed=4, rozmiar=64
    )
    lab = _modul_labu()
    assert lab.uruchom_lab(katalog, epoki=1, bez_wykresu=True, cicho=True) == 1
