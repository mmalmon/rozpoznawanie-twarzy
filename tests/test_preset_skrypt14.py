"""Testy ``--preset`` w skrypcie 14 (uczony antyspoofing).

Ładujemy skrypt przez ``spec_from_file_location`` (jak ``test_watchdog``),
a zmienna ``ROZPOZNAWANIE_TWARZY_VENV_AKTYWNY=1`` wyłącza przełączanie
na .venv — testy nie potrzebują kamery ani prawdziwych danych.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

KORZEN = Path(__file__).resolve().parents[1]
SCIEZKA = KORZEN / "14_uczony_antyspoofing.py"


def _parsuj(monkeypatch, argv: list[str]):
    monkeypatch.setenv("ROZPOZNAWANIE_TWARZY_VENV_AKTYWNY", "1")
    spec = importlib.util.spec_from_file_location("skrypt14_testowy", SCIEZKA)
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul.parsuj_argumenty(argv)


def test_bez_presetu_dziala_jak_dotychczas(monkeypatch):
    arg = _parsuj(monkeypatch, ["--demo"])
    assert arg.preset is None
    assert arg.iteracje == 800
    assert arg.alfa == pytest.approx(0.01)
    assert arg.tempo == pytest.approx(0.1)
    assert arg.augmentacja == 2
    assert arg.seed == 42
    assert arg.n_bootstrap == 200


def test_preset_szybki(monkeypatch):
    arg = _parsuj(monkeypatch, ["--demo", "--preset", "szybki"])
    assert arg.iteracje == 400
    assert arg.augmentacja == 1
    assert arg.n_bootstrap == 100
    assert arg.seed == 42  # z presetu bazowego


def test_preset_dokladny(monkeypatch):
    arg = _parsuj(monkeypatch, ["--trening", "--preset", "dokladny"])
    assert arg.iteracje == 1500
    assert arg.augmentacja == 3
    assert arg.n_bootstrap == 400


def test_preset_manual_z_recznymi_wartosciami(monkeypatch):
    arg = _parsuj(
        monkeypatch,
        ["--demo", "--preset", "manual", "--iteracje", "900", "--tempo", "0.05"],
    )
    assert arg.iteracje == 900
    assert arg.tempo == pytest.approx(0.05)
    assert arg.augmentacja == 2  # domyślna, niepodana


def test_override_jednej_flag_przy_presecie(monkeypatch):
    arg = _parsuj(monkeypatch, ["--demo", "--preset", "szybki", "--iteracje", "300"])
    assert arg.iteracje == 300  # nadpisane
    assert arg.augmentacja == 1  # nadal z presetu szybkiego


def test_manual_bez_flag_daje_domyslne(monkeypatch):
    arg = _parsuj(monkeypatch, ["--demo", "--preset", "manual"])
    assert arg.iteracje == 800
    assert arg.n_bootstrap == 200


def test_nieznany_preset_odrzucany_przez_argparse(monkeypatch):
    with pytest.raises(SystemExit) as exc:
        _parsuj(monkeypatch, ["--demo", "--preset", "magiczny"])
    assert exc.value.code != 0


def test_wartosc_poza_zakresem_odrzucana(monkeypatch):
    with pytest.raises(SystemExit) as exc:
        _parsuj(monkeypatch, ["--demo", "--iteracje", "1"])
    assert exc.value.code != 0


def test_bez_presetu_z_reczna_flaga(monkeypatch):
    # Zgodność wstecz: stare komendy z ręcznymi flagami działają bez --preset.
    arg = _parsuj(monkeypatch, ["--demo", "--iteracje", "500", "--seed", "1"])
    assert arg.preset is None
    assert arg.iteracje == 500
    assert arg.seed == 1
    assert arg.augmentacja == 2
