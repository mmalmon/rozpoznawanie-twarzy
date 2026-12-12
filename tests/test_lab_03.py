"""Testy laboratorium 03 (wizualizacja cech / embeddingów)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from common.sandbox import generuj_twarze

KORZEN = Path(__file__).resolve().parents[1]
SCIEZKA = KORZEN / "scripts" / "lab_03_embeddingi.py"


def _modul_labu():
    pytest.importorskip("sklearn")
    spec = importlib.util.spec_from_file_location("lab_03_testowy", SCIEZKA)
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def test_lab_03_pca_zapisuje_raport(tmp_path):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=3, zdjec_na_osobe=6, seed=2, rozmiar=64
    )
    lab = _modul_labu()
    assert (
        lab.uruchom_lab(
            katalog,
            metoda="pca",
            zrodlo="piksele",
            seed=1,
            bez_wykresu=True,
            cicho=True,
        )
        == 0
    )
    plik = katalog / "wyniki" / "lab_03.json"
    assert plik.is_file()
    raport = json.loads(plik.read_text(encoding="utf-8"))
    assert raport["liczba_zdjec"] == 18
    assert raport["liczba_osob"] == 3
    assert "piksele" in raport["zrodlo"]
    assert len(raport["punkty"]) == 18
    assert 0.0 <= raport["accuracy_1nn_loo"] <= 1.0
    assert all("pomylka" in punkt for punkt in raport["punkty"])
    assert "syntetycznych" in raport["uwaga"]


def test_lab_03_tsne_dziala(tmp_path):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=3, zdjec_na_osobe=4, seed=3, rozmiar=64
    )
    lab = _modul_labu()
    assert (
        lab.uruchom_lab(
            katalog,
            metoda="tsne",
            zrodlo="piksele",
            seed=1,
            bez_wykresu=True,
            cicho=True,
        )
        == 0
    )
    raport = json.loads((katalog / "wyniki" / "lab_03.json").read_text(encoding="utf-8"))
    assert raport["metoda"] == "tsne"
    assert raport["liczba_zdjec"] == 12


def test_lab_03_cli(tmp_path):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=2, zdjec_na_osobe=4, seed=4, rozmiar=64
    )
    lab = _modul_labu()
    assert (
        lab.main(
            ["--dane", str(katalog), "--zrodlo", "piksele", "--bez-wykresu"]
        )
        == 0
    )
    assert (katalog / "wyniki" / "lab_03.json").is_file()
