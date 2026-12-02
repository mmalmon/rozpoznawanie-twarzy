"""Testy rejestru obecności (common/rejestr.py).

Każdy test dostaje WŁASNĄ bazę SQLite w katalogu tymczasowym. Dzięki temu
testy nie dotykają prawdziwego rejestru uczniów i mogą działać równolegle.
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

import common.rejestr as modul_rejestru
from common.rejestr import (
    ODSTEP_ZAPISU_S,
    ZRODLO_RECZNE,
    RejestrObecnosci,
    poprawna_data,
)


@pytest.fixture
def rejestr(tmp_path):
    return RejestrObecnosci(sciezka=tmp_path / "rejestr.db")


def test_poprawna_data():
    assert poprawna_data(None) == date.today().isoformat()
    assert poprawna_data("2026-12-02") == "2026-12-02"
    assert poprawna_data("2026-13-40") is None
    assert poprawna_data("2 grudnia") is None


def test_zapis_respektuje_odstep_i_wymuszenie(rejestr):
    assert rejestr.zapisz("Ala", 0.91, kamera=0) is True
    # Druga klatka tej samej osoby w krótkim odstępie jest pomijana.
    assert rejestr.zapisz("Ala", 0.92, kamera=0) is False
    # Wymuszenie zapisuje mimo odstępu (np. ręczne "dopisz obecność").
    assert rejestr.zapisz("Ala", 0.93, kamera=0, wymus=True) is True
    assert rejestr.zapisz("", 0.5) is False

    assert rejestr.status()["liczba_wpisow"] == 2
    assert ODSTEP_ZAPISU_S > 0


def test_wylaczony_rejestr_nie_zapisuje(rejestr):
    assert rejestr.ustaw_wlaczony(False) is False
    assert rejestr.wlaczony is False
    assert rejestr.zapisz("Ala", 0.9) is False
    assert rejestr.zapisz("Ala", 0.9, wymus=True) is True
    assert rejestr.ustaw_wlaczony(True) is True


def test_ustawienie_wlaczenia_jest_trwale(tmp_path):
    sciezka = tmp_path / "rejestr.db"
    pierwszy = RejestrObecnosci(sciezka=sciezka)
    pierwszy.ustaw_wlaczony(False)

    drugi = RejestrObecnosci(sciezka=sciezka)
    assert drugi.wlaczony is False


def test_dopisz_i_frekwencja_dnia(rejestr, monkeypatch):
    monkeypatch.setattr(modul_rejestru, "osoby_z_modelu", lambda: ["Ala", "Bob"])

    wpis = rejestr.dopisz("Ala")
    assert wpis["osoba"] == "Ala"
    assert wpis["zrodlo"] == ZRODLO_RECZNE
    assert wpis["podobienstwo"] is None

    dzien = rejestr.dzien()
    assert dzien["data"] == date.today().isoformat()
    assert [osoba["osoba"] for osoba in dzien["obecni"]] == ["Ala"]
    assert dzien["nieobecni"] == ["Bob"]
    assert dzien["osoby"] == ["Ala", "Bob"]
    assert dzien["liczba_rozpoznan"] == 1


def test_dopisz_dla_przeszlej_daty_ustawia_godzine_12(rejestr):
    wpis = rejestr.dopisz("Ala", "2020-01-02")

    assert wpis["czas"] == "2020-01-02T12:00:00"
    assert wpis["data"] == "2020-01-02"


def test_dopisz_waliduje_dane(rejestr):
    with pytest.raises(ValueError):
        rejestr.dopisz("")
    with pytest.raises(ValueError):
        rejestr.dopisz("Ala", "zla-data")


def test_ostatnie_zwraca_najnowsze_i_ogranicza_limit(rejestr):
    for numer, osoba in enumerate(["Ala", "Bob", "Cela"]):
        rejestr.zapisz(osoba, 0.9, wymus=True)

    wpisy = rejestr.ostatnie(limit=2)
    assert len(wpisy) == 2
    assert {wpis["osoba"] for wpis in wpisy} == {"Bob", "Cela"}

    # Limit jest przycinany do bezpiecznego zakresu 1..200.
    assert len(rejestr.ostatnie(limit=0)) == 1
    assert len(rejestr.ostatnie(limit=9999)) == 3


def test_usun_dzien_i_wyczysc(rejestr):
    rejestr.dopisz("Ala", "2020-01-02")
    rejestr.dopisz("Bob", "2020-01-02")
    rejestr.dopisz("Cela", "2020-01-03")

    assert rejestr.usun_dzien("2020-01-02") == 2
    assert rejestr.dzien("2020-01-02")["obecni"] == []
    assert rejestr.usun_dzien("2020-01-02") == 0

    with pytest.raises(ValueError):
        rejestr.usun_dzien("2020-99-99")

    assert rejestr.wyczysc() == 1
    assert rejestr.status()["liczba_wpisow"] == 0


def test_usun_starsze_respektuje_retencje(rejestr):
    stare = (date.today() - timedelta(days=120)).isoformat()
    nowe = (date.today() - timedelta(days=2)).isoformat()
    rejestr.dopisz("Ala", stare)
    rejestr.dopisz("Bob", nowe)

    assert rejestr.usun_starsze(90) == 1
    assert rejestr.dzien(nowe)["obecni"][0]["osoba"] == "Bob"

    with pytest.raises(ValueError):
        rejestr.usun_starsze(0)


def test_eksport_csv_jest_gotowy_dla_excela(rejestr, monkeypatch):
    monkeypatch.setattr(modul_rejestru, "osoby_z_modelu", lambda: ["Ala", "Bob"])
    rejestr.dopisz("Ala")

    csv = rejestr.eksport_csv()

    assert csv.startswith("\ufeff")  # BOM - Excel rozpozna UTF-8
    assert "data;osoba;pierwsze;ostatnie;liczba;status" in csv
    assert ";Ala;" in csv
    assert ";Bob;;;0;nieobecny" in csv
    assert "\r\n" in csv


def test_status_podaje_plik_i_liczby(rejestr):
    rejestr.dopisz("Ala")
    status = rejestr.status()

    assert status["wlaczony"] is True
    assert status["liczba_wpisow"] == 1
    assert status["liczba_dzis"] == 1
    assert status["ostatni"]["osoba"] == "Ala"
    assert status["blad"] is None
    assert status["plik"].endswith("rejestr.db")
