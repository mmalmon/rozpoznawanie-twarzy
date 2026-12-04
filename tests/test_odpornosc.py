"""Testy modułu odporności (krok 15) - bez ładowania sieci i bez GPU.

Sprawdzamy rzeczy, które łatwo zepsuć przy zmianach:
  - każde zniekształcenie zwraca obraz w tym samym rozmiarze,
  - wczytywanie zdjęć z podfolderów-klas respektuje limit,
  - metryki zgadzają się na prostym, ręcznie policzonym przykładzie,
  - wnioski wskazują najgorszy wariant,
  - test życia wybiera prawdziwe próbki, a gdy ich brak - demo.
"""

from __future__ import annotations

import numpy as np
import torch
from PIL import Image

from common import odpornosc
from common.odpornosc import (
    WARIANTY,
    ocen_embeddingi,
    przeksztalc,
    wczytaj_probki,
    wczytaj_probki_zycia,
    zbuduj_wnioski,
)


def _zapisz_obraz(sciezka, kolor=(120, 80, 40)) -> None:
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (64, 64), kolor).save(sciezka)


def test_przeksztalcenia_zwracaja_ten_sam_rozmiar():
    obraz = Image.new("RGB", (80, 60), (100, 120, 140))
    for wariant in WARIANTY:
        wynik = przeksztalc(obraz, wariant["nazwa"], seed=7)
        assert isinstance(wynik, Image.Image)
        assert wynik.size == obraz.size
        assert wynik.mode == "RGB"


def test_oryginal_nie_zmienia_pikseli_a_szum_tak():
    obraz = Image.new("RGB", (32, 32), (100, 100, 100))
    oryginal = np.asarray(przeksztalc(obraz, "oryginal"))
    assert np.array_equal(oryginal, np.asarray(obraz))

    zaszumiony = np.asarray(przeksztalc(obraz, "szum", seed=1))
    assert not np.array_equal(zaszumiony, np.asarray(obraz))

    # To samo ziarno = ten sam wynik (powtarzalność eksperymentu).
    drugi = np.asarray(przeksztalc(obraz, "szum", seed=1))
    assert np.array_equal(zaszumiony, drugi)


def test_wczytaj_probki_uklada_klasy_i_respektuje_limit(tmp_path):
    _zapisz_obraz(tmp_path / "ala" / "a1.jpg")
    _zapisz_obraz(tmp_path / "ala" / "a2.jpg")
    _zapisz_obraz(tmp_path / "ala" / "a3.jpg")
    _zapisz_obraz(tmp_path / "bob" / "b1.png")
    (tmp_path / ".ukryty").mkdir()
    _zapisz_obraz(tmp_path / ".ukryty" / "x.jpg")

    probki, klasy = wczytaj_probki(tmp_path, limit_na_klase=2)
    assert klasy == ["ala", "bob"]
    assert len(probki) == 3  # 2 zdjęcia Ali + 1 Boba
    assert [etykieta for _, etykieta in probki] == [0, 0, 1]


def test_ocen_embeddingi_prosty_przyklad():
    wzorce = {
        "ala": {"prototypy": torch.tensor([[1.0, 0.0]]), "prog": 0.5},
        "bob": {"prototypy": torch.tensor([[0.0, 1.0]]), "prog": 0.5},
    }
    osoby = ["ala", "bob"]
    klasy = ["ala", "bob", "obcy"]
    embeddingi = torch.tensor(
        [
            [1.0, 0.0],  # ala - poprawnie
            [0.0, 1.0],  # bob - poprawnie
            [0.2, 0.2],  # obcy - poniżej progu, czyli "Nieznana osoba"
        ]
    )
    etykiety = [0, 1, 2]

    metryki = ocen_embeddingi(
        embeddingi,
        etykiety,
        klasy,
        wzorce,
        osoby,
        n_bootstrap=20,
        pelne_przedzialy=False,
    )

    assert metryki["accuracy_zamknieta"] == 1.0
    assert metryki["accuracy_otwarta"] == 1.0
    assert metryki["far"] == 0.0
    assert metryki["frr"] == 0.0
    assert metryki["liczba_znanych"] == 2
    assert metryki["liczba_obcych"] == 1


def test_ocen_embeddingi_liczy_far_gdy_obcy_przekroczy_prog():
    wzorce = {
        "ala": {"prototypy": torch.tensor([[1.0, 0.0]]), "prog": 0.5},
        "bob": {"prototypy": torch.tensor([[0.0, 1.0]]), "prog": 0.5},
    }
    embeddingi = torch.tensor(
        [
            [1.0, 0.0],
            [0.9, 0.9],  # obcy podobny do obu osób powyżej progu
        ]
    )
    metryki = ocen_embeddingi(
        embeddingi,
        [0, 2],
        ["ala", "bob", "obcy"],
        wzorce,
        ["ala", "bob"],
        n_bootstrap=10,
    )
    assert metryki["far"] == 1.0
    assert metryki["zaakceptowani_obcy"] == 1


def test_zbuduj_wnioski_wskazuje_najgorszy_wariant():
    warianty = [
        {
            "nazwa": "oryginal",
            "etykieta": "Oryginał",
            "metryki": {"accuracy_otwarta": 0.9, "far": 0.0},
        },
        {
            "nazwa": "rozmycie",
            "etykieta": "Rozmycie",
            "metryki": {"accuracy_otwarta": 0.4, "far": 0.1},
        },
    ]
    wnioski = zbuduj_wnioski(warianty)
    assert any("Rozmycie" in tekst for tekst in wnioski)
    assert any("SYMULOWANY" in tekst for tekst in wnioski)


def test_wczytaj_probki_zycia_wybiera_demo(tmp_path, monkeypatch):
    _zapisz_obraz(tmp_path / "zywe" / "z1.jpg")
    _zapisz_obraz(tmp_path / "demo" / "zywe" / "dz1.jpg")
    _zapisz_obraz(tmp_path / "demo" / "atak" / "da1.jpg")
    monkeypatch.setattr(odpornosc, "FOLDER_ZYCIE", tmp_path)

    probki, zrodlo = wczytaj_probki_zycia()
    assert zrodlo == "demo"
    assert len(probki["zywe"]) == 1
    assert len(probki["atak"]) == 1


def test_wczytaj_probki_zycia_bez_probek(tmp_path, monkeypatch):
    monkeypatch.setattr(odpornosc, "FOLDER_ZYCIE", tmp_path)
    probki, zrodlo = wczytaj_probki_zycia()
    assert zrodlo is None
    assert probki == {"zywe": [], "atak": []}
