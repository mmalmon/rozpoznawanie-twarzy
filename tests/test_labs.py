"""Testy sprawdzania laboratoriów (B7) — bez kamery, GPU i internetu."""

from __future__ import annotations

import json

from common.sandbox import generuj_twarze
from projekt import labs
from projekt.cli import main as cli_main


def test_sprawdz_lab_01_ok():
    raport = {
        "accuracy": 0.8,
        "liczba_zdjec": 18,
        "macierz_pomylek": [[5, 1], [2, 10]],
    }
    assert labs.sprawdz_raport(1, raport) == []


def test_sprawdz_lab_02_ok():
    raport = {
        "test_accuracy": 0.8,
        "liczba_zdjec": 18,
        "historia": {
            "train_loss": [1.0, 0.5],
            "val_loss": [1.1, 0.6],
            "train_acc": [0.5, 0.8],
            "val_acc": [0.4, 0.7],
        },
    }
    assert labs.sprawdz_raport(2, raport) == []


def test_sprawdz_lab_03_ok():
    raport = {
        "accuracy_1nn_loo": 0.8,
        "liczba_zdjec": 2,
        "punkty": [{"x": 0.0, "y": 1.0}, {"x": 2.0, "y": 3.0}],
    }
    assert labs.sprawdz_raport(3, raport) == []


def test_sprawdz_lab_04_ok():
    raport = {
        "test_accuracy": 0.8,
        "atrybuty": {
            "okulary": {
                "z okularami": {
                    "n": 3,
                    "accuracy": 0.66,
                    "dol": 0.2,
                    "gora": 0.95,
                }
            }
        },
    }
    assert labs.sprawdz_raport(4, raport) == []


def test_sprawdz_lab_05_ok():
    raport = {
        "wyniki": {
            "czyste": {"accuracy": 0.9, "odsetek_niepewnych": 0.1},
            "rozmycie": {"accuracy": 0.7, "odsetek_niepewnych": 0.4},
        },
        "najgorszy_atak": "rozmycie",
    }
    assert labs.sprawdz_raport(5, raport) == []


def test_sprawdz_lab_06_ok():
    raport = {
        "krzywa": [
            {"etykiety": 4, "losowo_accuracy": 0.5, "aktywne_accuracy": 0.5},
            {"etykiety": 7, "losowo_accuracy": 0.7, "aktywne_accuracy": 0.8},
        ],
        "wygrana": "aktywne",
    }
    assert labs.sprawdz_raport(6, raport) == []


def test_sprawdz_wykrywa_bledy():
    assert any(
        "accuracy" in blad
        for blad in labs.sprawdz_raport(
            1,
            {"accuracy": 1.5, "liczba_zdjec": 1, "macierz_pomylek": [[1, 0]]},
        )
    )
    assert any(
        "historia" in blad
        for blad in labs.sprawdz_raport(2, {"test_accuracy": 0.5})
    )
    assert any(
        "współrzędnych" in blad
        for blad in labs.sprawdz_raport(
            3,
            {"accuracy_1nn_loo": 0.5, "liczba_zdjec": 1, "punkty": [{}]},
        )
    )
    assert any(
        "przedziałem" in blad
        for blad in labs.sprawdz_raport(
            4,
            {
                "test_accuracy": 0.5,
                "atrybuty": {
                    "okulary": {
                        "z okularami": {
                            "n": 1,
                            "accuracy": 0.9,
                            "dol": 0.8,
                            "gora": 0.85,
                        }
                    }
                },
            },
        )
    )
    assert any(
        "czyste" in blad
        for blad in labs.sprawdz_raport(5, {"wyniki": {}, "najgorszy_atak": "x"})
    )
    assert any(
        "rosnąć" in blad
        for blad in labs.sprawdz_raport(
            6,
            {
                "krzywa": [
                    {"etykiety": 7, "losowo_accuracy": 0.5, "aktywne_accuracy": 0.5},
                    {"etykiety": 4, "losowo_accuracy": 0.6, "aktywne_accuracy": 0.6},
                ],
                "wygrana": "remis",
            },
        )
    )
    assert labs.sprawdz_raport(99, {}) == ["nieznane laboratorium: 99"]


def test_sprawdz_nie_wybucha_na_blednych_typach():
    bledy = labs.sprawdz_raport(
        2,
        {
            "test_accuracy": "x",
            "liczba_zdjec": "x",
            "historia": {
                "train_loss": [None],
                "val_loss": [],
                "train_acc": [],
                "val_acc": [],
            },
        },
    )
    assert bledy
    assert all(isinstance(blad, str) for blad in bledy)


def test_lab_01_sprawdz_integracja(tmp_path, capsys):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=3, zdjec_na_osobe=4, seed=2, rozmiar=64
    )
    kod = labs.uruchom_lab(
        ["1", "--dane", str(katalog), "--sprawdz", "--json"]
    )
    assert kod == 0
    assert (katalog / "wyniki" / "lab_01.json").is_file()

    wyjscie = capsys.readouterr().out.strip().splitlines()
    wynik = json.loads(wyjscie[-1])
    assert wynik["ok"] is True
    assert wynik["lab"] == 1
    assert wynik["bledy"] == []


def test_lab_tylko_sprawdz_bez_raportu(tmp_path):
    assert (
        labs.uruchom_lab(
            ["2", "--dane", str(tmp_path), "--tylko-sprawdz"]
        )
        == 1
    )


def test_lab_cli_przekazuje_argumenty(tmp_path):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=2, zdjec_na_osobe=4, seed=3, rozmiar=64
    )
    kod = cli_main(
        ["lab", "1", "--dane", str(katalog), "--sprawdz", "--json"]
    )
    assert kod == 0
    assert (katalog / "wyniki" / "lab_01.json").is_file()
