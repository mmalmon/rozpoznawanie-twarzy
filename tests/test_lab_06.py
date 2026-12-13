"""Testy laboratorium 06 (aktywne uczenie na syntetycznych twarzach)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from common.sandbox import generuj_twarze

KORZEN = Path(__file__).resolve().parents[1]
SCIEZKA = KORZEN / "scripts" / "lab_06_aktywne_uczenie.py"


def _modul_labu():
    spec = importlib.util.spec_from_file_location("lab_06_testowy", SCIEZKA)
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def test_lab_06_tworzy_raport(tmp_path):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=3, zdjec_na_osobe=8, seed=2, rozmiar=64
    )
    lab = _modul_labu()
    kod = lab.uruchom_lab(
        katalog,
        seed=1,
        test_size=0.3,
        start_na_klase=2,
        batch=2,
        cel=0.5,
        bez_wykresu=True,
        cicho=True,
    )
    assert kod == 0

    plik = katalog / "wyniki" / "lab_06.json"
    assert plik.is_file()
    raport = json.loads(plik.read_text(encoding="utf-8"))
    assert raport["liczba_zdjec"] == 24
    assert raport["liczba_train"] + raport["liczba_test"] == 24
    assert raport["liczba_cech"] == 32 * 32
    assert raport["start_etykiet"] == 6
    assert len(raport["krzywa"]) >= 2

    etykiety = [punkt["etykiety"] for punkt in raport["krzywa"]]
    assert etykiety == sorted(etykiety)
    assert etykiety[-1] == raport["liczba_train"]
    for punkt in raport["krzywa"]:
        assert 0.0 <= punkt["losowo_accuracy"] <= 1.0
        assert 0.0 <= punkt["aktywne_accuracy"] <= 1.0
    assert raport["wygrana"] in {"aktywne", "losowe", "remis"}
    assert "syntetycznych" in raport["uwaga"]

    raport_md = katalog / "wyniki" / "lab_06_raport.md"
    tekst = raport_md.read_text(encoding="utf-8")
    assert "Przebieg" in tekst
    assert "Pytania do dyskusji" in tekst
    assert "Ograniczenia" in tekst


def test_lab_06_za_malo_zdjec(tmp_path):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=2, zdjec_na_osobe=2, seed=4, rozmiar=64
    )
    lab = _modul_labu()
    assert (
        lab.uruchom_lab(katalog, bez_wykresu=True, cicho=True) == 1
    )


def test_lab_06_walidacja_argumentow(tmp_path):
    lab = _modul_labu()
    assert lab.uruchom_lab(tmp_path, test_size=0.9, cicho=True) == 2
    assert lab.uruchom_lab(tmp_path, start_na_klase=0, cicho=True) == 2
    assert lab.uruchom_lab(tmp_path, batch=0, cicho=True) == 2
    assert lab.uruchom_lab(tmp_path, cel=0.0, cicho=True) == 2
    assert lab.uruchom_lab(tmp_path, max_etykiet=0, cicho=True) == 2
