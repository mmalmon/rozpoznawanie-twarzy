"""Testy decyzji kontroli dostępu (krok 14).

Sprawdzamy czystą logikę: politykę, kolejność warunków i podsumowanie.
Nie potrzebujemy kamery, modeli ani zdjęć - decyzja jest funkcją liczb.
"""

from __future__ import annotations

import numpy as np
import pytest

from common.kontrola_dostepu import (
    DOMYSLNA_POLITYKA,
    ODRZUCONY_ATAK,
    ODRZUCONY_NIEPEWNY,
    ODRZUCONY_NIEZNANA,
    PRZYZNANY,
    normalizuj_polityke,
    ocen_zycie_metoda,
    podejmij_decyzje,
    podsumuj_decyzje,
    wczytaj_polityke,
    zapisz_polityke,
)
from common.rozpoznawanie import NAZWA_NIEZNANEJ


def _ocena(wynik: float, prog: float = 0.55, metoda: str = "heurystyka") -> dict:
    return {
        "wynik": wynik,
        "zywa": wynik >= prog,
        "prog": prog,
        "metoda": metoda,
    }


def _polityka(**zmiany) -> dict:
    polityka = dict(DOMYSLNA_POLITYKA)
    polityka.update(zmiany)
    return polityka


def test_normalizuj_polityke_przycina_liczby_i_odrzuca_zla_metode():
    wynik = normalizuj_polityke(
        {
            "metoda_zycia": "nie-ma-takiej",
            "prog_zycia": 7.5,
            "min_podobienstwo": -2,
            "wymagaj_zycia": 0,
        }
    )

    assert wynik["metoda_zycia"] == DOMYSLNA_POLITYKA["metoda_zycia"]
    assert wynik["prog_zycia"] == 1.0
    assert wynik["min_podobienstwo"] == 0.0
    assert wynik["wymagaj_zycia"] is False


def test_normalizuj_polityke_ignoruje_zle_typy():
    wynik = normalizuj_polityke({"prog_zycia": "duzo", "min_podobienstwo": None})

    assert wynik["prog_zycia"] == DOMYSLNA_POLITYKA["prog_zycia"]
    assert wynik["min_podobienstwo"] == DOMYSLNA_POLITYKA["min_podobienstwo"]


def test_polityke_mozna_zapisac_i_wczytac(tmp_path):
    sciezka = tmp_path / "polityka.json"

    zapisana = zapisz_polityke(
        {
            "metoda_zycia": "uczony",
            "prog_zycia": 0.7,
            "min_podobienstwo": 0.45,
            "wymagaj_zycia": False,
        },
        sciezka,
    )

    assert zapisana["metoda_zycia"] == "uczony"
    assert zapisana["prog_zycia"] == 0.7
    assert zapisana["wymagaj_zycia"] is False
    assert "zapisano" in zapisana

    wczytana = wczytaj_polityke(sciezka)
    assert wczytana["metoda_zycia"] == "uczony"
    assert wczytana["prog_zycia"] == 0.7
    assert wczytana["min_podobienstwo"] == 0.45
    assert wczytana["wymagaj_zycia"] is False


def test_brak_pliku_polityki_daje_domyslna():
    assert wczytaj_polityke("nie/ma/takiego/pliku.json") == DOMYSLNA_POLITYKA


def test_nieznana_osoba_jest_odrzucana_mimo_dobrego_zycia():
    decyzja = podejmij_decyzje(
        NAZWA_NIEZNANEJ,
        0.95,
        _ocena(0.99),
        _polityka(min_podobienstwo=0.5),
    )

    assert decyzja["status"] == ODRZUCONY_NIEZNANA
    assert decyzja["dostep"] is False
    assert "nie przekroczyła progu" in decyzja["powod"]


def test_zbyt_niskie_podobienstwo_jest_niepewne():
    decyzja = podejmij_decyzje(
        "Ala",
        0.42,
        _ocena(0.99),
        _polityka(min_podobienstwo=0.5),
    )

    assert decyzja["status"] == ODRZUCONY_NIEPEWNY
    assert decyzja["dostep"] is False
    assert "0.50" in decyzja["powod"]


def test_brak_oceny_zycia_przy_wymaganym_zyciu_jest_odrzuceniem():
    decyzja = podejmij_decyzje(
        "Ala",
        0.9,
        None,
        _polityka(wymagaj_zycia=True),
    )

    assert decyzja["status"] == ODRZUCONY_NIEPEWNY
    assert decyzja["dostep"] is False
    assert decyzja["zycie_wynik"] is None


def test_rozpoznana_ale_podejrzana_twarz_to_atak():
    decyzja = podejmij_decyzje(
        "Ala",
        0.9,
        _ocena(0.2),
        _polityka(wymagaj_zycia=True),
    )

    assert decyzja["status"] == ODRZUCONY_ATAK
    assert decyzja["dostep"] is False
    assert decyzja["zycie_zywa"] is False


def test_rozpoznana_i_zywa_twarz_dostaje_dostep():
    decyzja = podejmij_decyzje(
        "Ala",
        0.9,
        _ocena(0.9),
        _polityka(wymagaj_zycia=True, min_podobienstwo=0.5),
    )

    assert decyzja["status"] == PRZYZNANY
    assert decyzja["dostep"] is True
    assert decyzja["etykieta"] == "DOSTĘP PRZYZNANY"


def test_wylaczone_zycie_wpuszcza_zdjecie_znanej_osoby():
    decyzja = podejmij_decyzje(
        "Ala",
        0.9,
        _ocena(0.2),
        _polityka(wymagaj_zycia=False, min_podobienstwo=0.5),
    )

    assert decyzja["status"] == PRZYZNANY
    assert decyzja["dostep"] is True
    assert decyzja["wymagano_zycia"] is False


def test_podsumowanie_liczy_statusy():
    decyzje = [
        {"status": PRZYZNANY},
        {"status": PRZYZNANY},
        {"status": ODRZUCONY_ATAK},
        {"status": ODRZUCONY_NIEZNANA},
        {"status": ODRZUCONY_NIEPEWNY},
        {"status": "cos-innego"},
    ]

    wynik = podsumuj_decyzje(decyzje)

    assert wynik["razem"] == 6
    assert wynik["przyznane"] == 2
    assert wynik["odrzucone_atak"] == 1
    assert wynik["odrzucone_nieznana"] == 1
    assert wynik["odrzucone_niepewne"] == 1


def test_ocen_zycie_metoda_odrzuca_nieznana_metode():
    obraz = np.zeros((32, 32, 3), dtype=np.uint8)

    with pytest.raises(ValueError, match="Nieznana metoda"):
        ocen_zycie_metoda(obraz, "nie-ma-takiej")
