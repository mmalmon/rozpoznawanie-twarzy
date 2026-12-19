"""Testy sprawdzania laboratoriów (B7) — bez kamery, GPU i internetu."""

from __future__ import annotations

import json
from pathlib import Path

from common.sandbox import generuj_twarze
from projekt import labs
from projekt.cli import main as cli_main


class _WynikProcesu:
    """Minimalny zamiennik ``subprocess.CompletedProcess`` do testów."""

    def __init__(self, kod: int = 0) -> None:
        self.returncode = kod
        self.stdout = ""
        self.stderr = ""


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
        [
            "1",
            "--dane",
            str(katalog),
            "--sprawdz",
            "--json",
            "--bez-zapisu",
            "--bez-wykresu",
        ]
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
            ["2", "--dane", str(tmp_path), "--tylko-sprawdz", "--bez-zapisu"]
        )
        == 1
    )


def test_lab_cli_przekazuje_argumenty(tmp_path):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=2, zdjec_na_osobe=4, seed=3, rozmiar=64
    )
    kod = cli_main(
        [
            "lab",
            "1",
            "--dane",
            str(katalog),
            "--sprawdz",
            "--json",
            "--bez-zapisu",
            "--bez-wykresu",
        ]
    )
    assert kod == 0
    assert (katalog / "wyniki" / "lab_01.json").is_file()


# --- P1: wykresy, parametry po ``--`` i dziennik runów ---------------------


def _raport_lab_01(katalog: Path, wykres: Path | None = None) -> Path:
    plik = katalog / "wyniki" / "lab_01.json"
    plik.parent.mkdir(parents=True, exist_ok=True)
    raport = {
        "accuracy": 0.8,
        "liczba_zdjec": 4,
        "macierz_pomylek": [[1, 0], [0, 1]],
    }
    if wykres is not None:
        raport["wykres"] = str(wykres)
    plik.write_text(json.dumps(raport), encoding="utf-8")
    return plik


def test_uruchom_skrypt_domyslnie_bez_wylaczania_wykresu(monkeypatch):
    zapisane: dict = {}

    def _fake_run(komenda, **klucze):
        zapisane["komenda"] = komenda
        return _WynikProcesu(0)

    monkeypatch.setattr(labs.subprocess, "run", _fake_run)
    assert labs._uruchom_skrypt(labs.LABORATORIA[2], Path("dane"), 7) == 0
    komenda = zapisane["komenda"]
    assert "--bez-wykresu" not in komenda
    assert komenda[komenda.index("--dane") + 1] == "dane"
    assert komenda[komenda.index("--seed") + 1] == "7"


def test_uruchom_skrypt_z_flaga_bez_wykresu(monkeypatch):
    zapisane: dict = {}

    def _fake_run(komenda, **klucze):
        zapisane["komenda"] = komenda
        return _WynikProcesu(0)

    monkeypatch.setattr(labs.subprocess, "run", _fake_run)
    labs._uruchom_skrypt(
        labs.LABORATORIA[2], Path("dane"), 7, bez_wykresu=True
    )
    assert "--bez-wykresu" in zapisane["komenda"]


def test_uruchom_skrypt_przekazuje_dodatkowe_w_kolejnosci(monkeypatch):
    zapisane: dict = {}

    def _fake_run(komenda, **klucze):
        zapisane["komenda"] = komenda
        return _WynikProcesu(0)

    monkeypatch.setattr(labs.subprocess, "run", _fake_run)
    labs._uruchom_skrypt(
        labs.LABORATORIA[2],
        Path("dane"),
        7,
        dodatkowe=["--epoki", "5", "--lr", "0.01"],
    )
    assert zapisane["komenda"][-4:] == ["--epoki", "5", "--lr", "0.01"]


def test_lab_cli_argumenty_po_separatorze(monkeypatch):
    wywolanie: dict = {}

    def _fake_skrypt(
        laboratorium, dane, seed, cicho=False, bez_wykresu=False, dodatkowe=()
    ):
        wywolanie.update(
            numer=laboratorium.numer,
            dane=dane,
            seed=seed,
            cicho=cicho,
            bez_wykresu=bez_wykresu,
            dodatkowe=list(dodatkowe),
        )
        return 0

    monkeypatch.setattr(labs, "_uruchom_skrypt", _fake_skrypt)
    kod = labs.uruchom_lab(
        [
            "2",
            "--dane",
            "sandbox",
            "--seed",
            "3",
            "--bez-wykresu",
            "--",
            "--epoki",
            "5",
            "--lr",
            "0.01",
        ]
    )
    assert kod == 0
    assert wywolanie["numer"] == 2
    assert wywolanie["seed"] == 3
    assert wywolanie["bez_wykresu"] is True
    assert wywolanie["dodatkowe"] == ["--epoki", "5", "--lr", "0.01"]


def test_lab_zapisz_run_po_sprawdzeniu(tmp_path, monkeypatch):
    katalog = tmp_path / "sandbox"
    wykres = katalog / "wyniki" / "lab_01_macierz.png"
    wykres.parent.mkdir(parents=True, exist_ok=True)
    wykres.write_bytes(b"png")
    raport = _raport_lab_01(katalog, wykres)
    zapisane: dict = {}

    def _fake_zapisz(nazwa, **klucze):
        zapisane["nazwa"] = nazwa
        zapisane.update(klucze)
        return tmp_path / "run"

    monkeypatch.setattr(labs, "zapisz_run", _fake_zapisz)
    kod = labs.uruchom_lab(
        [
            "1",
            "--dane",
            str(katalog),
            "--tylko-sprawdz",
            "--bez-zapisu",
            "--zapisz-run",
            "--",
            "--test-size",
            "0.3",
        ]
    )
    assert kod == 0
    assert zapisane["nazwa"] == "lab_01_okulary"
    konfiguracja = zapisane["konfiguracja"]
    assert konfiguracja["lab"] == 1
    assert konfiguracja["seed"] == 42
    assert konfiguracja["dane"] == str(katalog)
    assert konfiguracja["parametry"] == ["--test-size", "0.3"]
    assert konfiguracja["wykres"] is True
    assert zapisane["metryki"]["ok"] is True
    assert zapisane["metryki"]["liczba_bledow"] == 0
    assert raport in zapisane["artefakty"]
    assert wykres in zapisane["artefakty"]
    assert zapisane["notatki"]


def test_lab_bez_zapisz_run_nic_nie_zapisuje(tmp_path, monkeypatch):
    katalog = tmp_path / "sandbox"
    _raport_lab_01(katalog)

    def _nie_powinno(*argumenty, **klucze):
        raise AssertionError("bez --zapisz-run dziennik nie może być ruszany")

    monkeypatch.setattr(labs, "zapisz_run", _nie_powinno)
    kod = labs.uruchom_lab(
        ["1", "--dane", str(katalog), "--tylko-sprawdz", "--bez-zapisu"]
    )
    assert kod == 0


def test_lab_zapisz_run_z_bledami(tmp_path, monkeypatch):
    katalog = tmp_path / "sandbox"
    zapisane: dict = {}

    def _fake_zapisz(nazwa, **klucze):
        zapisane.update(klucze)
        return tmp_path / "run"

    monkeypatch.setattr(labs, "zapisz_run", _fake_zapisz)
    kod = labs.uruchom_lab(
        [
            "2",
            "--dane",
            str(katalog),
            "--tylko-sprawdz",
            "--bez-zapisu",
            "--zapisz-run",
            "--json",
        ]
    )
    assert kod == 1
    assert zapisane["metryki"]["ok"] is False
    assert zapisane["metryki"]["liczba_bledow"] >= 1
    assert zapisane["metryki"]["bledy"]
    assert zapisane["artefakty"] == []


def test_blad_dziennika_nie_zmienia_kodu_wyjscia(tmp_path, monkeypatch):
    katalog = tmp_path / "sandbox"
    _raport_lab_01(katalog)

    def _wybuch(*argumenty, **klucze):
        raise OSError("brak miejsca na dysku")

    monkeypatch.setattr(labs, "zapisz_run", _wybuch)
    kod = labs.uruchom_lab(
        [
            "1",
            "--dane",
            str(katalog),
            "--tylko-sprawdz",
            "--bez-zapisu",
            "--zapisz-run",
        ]
    )
    assert kod == 0
