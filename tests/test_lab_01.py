"""Testy laboratorium 01 (okulary na syntetycznych twarzach)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from common.sandbox import generuj_twarze

KORZEN = Path(__file__).resolve().parents[1]
SCIEZKA = KORZEN / "scripts" / "lab_01_okulary.py"


def _modul_labu():
    pytest.importorskip("sklearn")
    spec = importlib.util.spec_from_file_location("lab_01_testowy", SCIEZKA)
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def test_lab_tworzy_raport(tmp_path, capsys):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=3, zdjec_na_osobe=6, seed=2, rozmiar=96
    )
    lab = _modul_labu()
    kod = lab.uruchom_lab(katalog, seed=1, test_size=0.34, bez_wykresu=True)
    assert kod == 0

    plik = katalog / "wyniki" / "lab_01.json"
    assert plik.is_file()
    raport = json.loads(plik.read_text(encoding="utf-8"))
    assert 0.0 <= raport["accuracy"] <= 1.0
    assert 0.0 <= raport["precision_okulary"] <= 1.0
    assert 0.0 <= raport["recall_okulary"] <= 1.0
    assert len(raport["macierz_pomylek"]) == 2
    assert len(raport["macierz_pomylek"][0]) == 2
    assert raport["liczba_zdjec"] == 18
    assert raport["liczba_osob"] == 3
    assert "syntetycznych" in raport["uwaga"]

    wyjscie = capsys.readouterr().out
    assert "Accuracy" in wyjscie
    assert "Pamiętaj" in wyjscie


def test_lab_cli_bez_wykresu(tmp_path):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=2, zdjec_na_osobe=4, seed=3, rozmiar=64
    )
    lab = _modul_labu()
    assert lab.main(["--dane", str(katalog), "--bez-wykresu", "--seed", "5"]) == 0
    assert (katalog / "wyniki" / "lab_01.json").is_file()


def test_lab_odrzuca_zly_test_size(tmp_path):
    lab = _modul_labu()
    assert lab.main(["--dane", str(tmp_path), "--test-size", "0.9"]) == 2
