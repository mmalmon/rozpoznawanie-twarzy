"""Testy laboratorium 04 (bias na syntetycznych twarzach)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from common.sandbox import generuj_twarze

KORZEN = Path(__file__).resolve().parents[1]
SCIEZKA = KORZEN / "scripts" / "lab_04_bias.py"


def _modul_labu():
    spec = importlib.util.spec_from_file_location("lab_04_testowy", SCIEZKA)
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def test_lab_04_tworzy_raport_podgrup(tmp_path):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=3, zdjec_na_osobe=6, seed=2, rozmiar=64
    )
    lab = _modul_labu()
    kod = lab.uruchom_lab(
        katalog,
        seed=1,
        test_size=0.3,
        bez_wykresu=True,
        cicho=True,
    )
    assert kod == 0

    plik = katalog / "wyniki" / "lab_04.json"
    assert plik.is_file()
    raport = json.loads(plik.read_text(encoding="utf-8"))
    assert 0.0 <= raport["test_accuracy"] <= 1.0
    assert "okulary" in raport["atrybuty"]
    assert set(raport["atrybuty"]["okulary"]) == {
        "z okularami",
        "bez okularow",
    }
    for grupy in raport["atrybuty"].values():
        for metryki in grupy.values():
            assert 0.0 <= metryki["accuracy"] <= 1.0
            assert 0.0 <= metryki["dol"] <= metryki["accuracy"] <= metryki["gora"]
    assert "syntetycznych" in raport["uwaga"]

    raport_md = katalog / "wyniki" / "lab_04_raport.md"
    tekst = raport_md.read_text(encoding="utf-8")
    assert "Pytania do dyskusji" in tekst
    assert "z okularami" in tekst


def test_lab_04_za_malo_zdjec(tmp_path):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=2, zdjec_na_osobe=2, seed=4, rozmiar=64
    )
    lab = _modul_labu()
    assert lab.uruchom_lab(katalog, bez_wykresu=True, cicho=True) == 1


def test_lab_04_zly_test_size(tmp_path):
    lab = _modul_labu()
    assert lab.uruchom_lab(tmp_path, test_size=0.9, cicho=True) == 2
