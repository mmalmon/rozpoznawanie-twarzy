"""Testy metryk podgrup (bias) - bez modeli, bez danych osobowych."""

from __future__ import annotations

import pytest

from common import bias


def test_przedzial_wilsona_skraje():
    assert bias.przedzial_wilsona(0, 0) == (0.0, 0.0)
    dol, gora = bias.przedzial_wilsona(10, 10)
    assert 0.0 <= dol <= 1.0
    assert gora == 1.0
    dol, gora = bias.przedzial_wilsona(0, 10)
    assert dol == 0.0
    assert 0.0 <= gora <= 1.0


def test_przedzial_wilsona_obejmuje_odsetek():
    dol, gora = bias.przedzial_wilsona(7, 10)
    assert dol < 0.7 < gora


def test_metryki_podgrupy_liczy_accuracy():
    przewidziane = [0, 0, 1, 1, 0, 1]
    prawdziwe = [0, 1, 1, 1, 0, 0]
    grupy = ["A", "A", "A", "B", "B", "B"]
    wynik = bias.metryki_podgrupy(przewidziane, prawdziwe, grupy)
    assert wynik["A"]["n"] == 3
    assert wynik["A"]["poprawne"] == 2
    assert wynik["A"]["accuracy"] == pytest.approx(0.6667, abs=1e-4)
    assert wynik["B"]["poprawne"] == 2
    assert wynik["B"]["accuracy"] == pytest.approx(0.6667, abs=1e-4)
    assert wynik["B"]["dol"] < wynik["B"]["accuracy"] < wynik["B"]["gora"]


def test_metryki_podgrupy_waliduje_dlugosc():
    with pytest.raises(ValueError):
        bias.metryki_podgrupy([0], [0, 1], ["A", "A"])


def test_podgrupy_z_metryk_czytelne_nazwy():
    wiersze = [
        {"okulary": 1, "czapka": 0, "usmiech": 1, "jasnosc": 1.25},
        {"okulary": 0, "czapka": 1, "usmiech": 0, "jasnosc": 0.75},
    ]
    opis = bias.podgrupy_z_metryk(wiersze)
    assert opis[0] == {
        "okulary": "z okularami",
        "czapka": "bez czapki",
        "usmiech": "usmiech",
        "jasnosc": "jasne",
    }
    assert opis[1]["okulary"] == "bez okularow"
    assert opis[1]["jasnosc"] == "ciemne"


def test_metryki_wg_atrybutow_pomija_brak_atrybutu():
    wiersze = [{"okulary": 1}, {"okulary": 0}]
    wynik = bias.metryki_wg_atrybutow([0, 0], [0, 1], wiersze)
    assert set(wynik) == {"okulary"}
    assert set(wynik["okulary"]) == {"z okularami", "bez okularow"}
