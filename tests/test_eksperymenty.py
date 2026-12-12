"""Testy dziennika eksperymentów (zapis, lista, porównanie)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from common import eksperymenty as dziennik


def test_zapisuje_run_i_artefakty(tmp_path):
    artefakt = tmp_path / "raport.json"
    artefakt.write_text("{}", encoding="utf-8")
    folder = tmp_path / "runs"

    cel = dziennik.zapisz_run(
        "test run",
        konfiguracja={"seed": 1},
        metryki={"accuracy": 0.9},
        artefakty=[artefakt],
        notatki="notatka",
        folder=folder,
    )

    assert (cel / "run.json").is_file()
    assert (cel / "raport.json").is_file()
    run = json.loads((cel / "run.json").read_text(encoding="utf-8"))
    assert run["nazwa"] == "test run"
    assert run["metryki"]["accuracy"] == 0.9
    assert run["konfiguracja"]["seed"] == 1
    assert run["artefakty"] == ["raport.json"]
    assert run["notatki"] == "notatka"


def test_dwa_runy_w_tej_samej_sekundzie_maja_rozne_id(tmp_path):
    folder = tmp_path / "runs"
    pierwszy = dziennik.zapisz_run("test", folder=folder)
    drugi = dziennik.zapisz_run("test", folder=folder)
    assert pierwszy != drugi
    assert pierwszy.is_dir() and drugi.is_dir()


def test_lista_sortuje_od_najnowszego(tmp_path):
    folder = tmp_path / "runs"
    for ident, czas in (("a", "2026-01-01T10:00:00"), ("b", "2026-01-02T10:00:00")):
        katalog = folder / ident
        katalog.mkdir(parents=True)
        (katalog / "run.json").write_text(
            json.dumps(
                {"id": ident, "czas": czas, "nazwa": ident, "metryki": {}}
            ),
            encoding="utf-8",
        )

    assert [run["id"] for run in dziennik.lista_runow(folder)] == ["b", "a"]


def test_wczytaj_run_brak(tmp_path):
    with pytest.raises(FileNotFoundError, match="Brak runa"):
        dziennik.wczytaj_run("nie-ma", tmp_path)


def test_formatuj_liste_pusty(tmp_path):
    tekst = dziennik.formatuj_liste(dziennik.lista_runow(tmp_path))
    assert "Brak zapisanych" in tekst


def test_formatuj_porownanie():
    runy = [
        {"id": "a", "metryki": {"accuracy": 0.8, "test_accuracy": 0.7}},
        {"id": "b", "metryki": {"accuracy": 0.9, "test_accuracy": 0.85}},
    ]
    tekst = dziennik.formatuj_porownanie(runy)
    assert "Metryka" in tekst
    assert "accuracy" in tekst
    assert "0.9" in tekst
    assert "a" in tekst and "b" in tekst


def test_porownanie_wymaga_dwoch_runow():
    assert "co najmniej dwa" in dziennik.formatuj_porownanie(
        [{"id": "a", "metryki": {}}]
    )
