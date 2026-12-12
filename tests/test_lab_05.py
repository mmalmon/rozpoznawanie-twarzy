"""Testy laboratorium 05 (red team na syntetycznych twarzach)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from common.red_team import LISTA_ATAKOW
from common.sandbox import generuj_twarze

KORZEN = Path(__file__).resolve().parents[1]
SCIEZKA = KORZEN / "scripts" / "lab_05_red_team.py"


def _modul_labu():
    spec = importlib.util.spec_from_file_location("lab_05_testowy", SCIEZKA)
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def test_lab_05_tworzy_raport_atakow(tmp_path):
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

    plik = katalog / "wyniki" / "lab_05.json"
    assert plik.is_file()
    raport = json.loads(plik.read_text(encoding="utf-8"))
    assert "czyste" in raport["wyniki"]
    for atak in LISTA_ATAKOW:
        assert atak in raport["wyniki"]
        assert 0.0 <= raport["wyniki"][atak]["accuracy"] <= 1.0
        assert 0.0 <= raport["wyniki"][atak]["odsetek_niepewnych"] <= 1.0
    assert raport["najgorszy_atak"] in LISTA_ATAKOW
    assert raport["zasady_etyki"]
    assert "syntetycznych" in raport["uwaga"]

    raport_md = katalog / "wyniki" / "lab_05_raport.md"
    tekst = raport_md.read_text(encoding="utf-8")
    assert "Zasady etyki" in tekst
    assert "Pytania do dyskusji" in tekst


def test_lab_05_za_malo_zdjec(tmp_path):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=2, zdjec_na_osobe=2, seed=4, rozmiar=64
    )
    lab = _modul_labu()
    assert lab.uruchom_lab(katalog, bez_wykresu=True, cicho=True) == 1
