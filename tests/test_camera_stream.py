"""Testy stanu strumienia kamery (gui/camera_stream.py) bez otwierania kamery.

Konstruktor `StrumienKamery` nie uruchamia sprzętu - dopiero `start()` otwiera
kamerę. Dzięki temu możemy bezpiecznie sprawdzić status, próg życia i błędy
wywołań w złym trybie.
"""

from __future__ import annotations

import pytest

from gui.camera_stream import (
    STAN_ZATRZYMANY,
    TRYB_ANTYSPOOFING,
    TRYB_DETEKCJA,
    TRYB_KONTROLA,
    TRYB_TEST_ZYCIE,
    TRYBY,
    StrumienKamery,
)


@pytest.fixture
def strumien():
    return StrumienKamery()


def test_nowy_strumien_jest_zatrzymany(strumien):
    status = strumien.status()

    assert status["stan"] == STAN_ZATRZYMANY
    assert status["dziala"] is False
    assert status["tryb"] == TRYB_DETEKCJA
    assert status["prog_zycia"] == 0.6
    assert status["rejestr"] is False


def test_prog_zycia_mozna_zmienic_i_jest_walidowany(strumien):
    assert strumien.ustaw_prog_zycia(0.75) == 0.75
    assert strumien.status()["prog_zycia"] == 0.75

    for prog in (-0.1, 1.1):
        with pytest.raises(ValueError, match="od 0 do 1"):
            strumien.ustaw_prog_zycia(prog)


def test_emocje_i_rejestr_zmieniaja_status(strumien):
    strumien.ustaw_emocje(True)
    assert strumien.status()["emocje"] is True

    strumien.ustaw_rejestr(None)
    assert strumien.status()["rejestr"] is False


def test_zapis_proby_wymaga_trybu_antyspoofingu(strumien):
    with pytest.raises(RuntimeError, match="tylko w trybie Antyspoofing"):
        strumien.zapisz_probowke("zywe")

    # Tryb można ustawić bez otwierania kamery - interesuje nas sama walidacja.
    strumien._tryb = TRYB_ANTYSPOOFING
    with pytest.raises(RuntimeError, match="Brak aktualnej twarzy"):
        strumien.zapisz_probowke("zywe")


def test_wyjasnianie_wymaga_trybu_rozpoznawania(strumien):
    with pytest.raises(RuntimeError, match="tylko w trybie Rozpoznawanie"):
        strumien.wyjasnij(0)


def test_aktywny_test_zycia_jest_dostepnym_trybem():
    assert TRYB_TEST_ZYCIE in TRYBY


def test_status_zawiera_stan_aktywnego_testu(strumien):
    status = strumien.status()

    assert "test_zycia" in status
    assert status["test_zycia"] is None
    assert "test_zycia_dostepny" in status
    assert status["test_zycia_blad"] is None


def test_aktywny_test_wymaga_modelu(strumien, monkeypatch):
    import gui.camera_stream as mod

    monkeypatch.setattr(
        mod.DetektorLandmarkow,
        "dostepny",
        staticmethod(lambda sciezka=None: False),
    )

    with pytest.raises(RuntimeError, match="Brak modelu Face Landmarker"):
        strumien.start(0, 0.6, 0.5, tryb=TRYB_TEST_ZYCIE)


def test_reset_aktywnego_testu_czysci_wynik(strumien):
    strumien._aktywne_zycie = {"stan": "gotowe"}
    strumien._blad_aktywnego = "test"

    status = strumien.resetuj_test_zycia()

    assert status["test_zycia"] is None
    assert status["test_zycia_blad"] is None


def test_kontrola_dostepu_jest_dostepnym_trybem():
    assert TRYB_KONTROLA in TRYBY


def test_status_zawiera_decyzje_kontroli(strumien):
    status = strumien.status()

    assert status["decyzje"] == []
    assert status["decyzje_aktualne"] is False
    assert status["kontrola_podsumowanie"]["razem"] == 0
    assert status["wymagaj_zycia"] is True
    assert status["audyt"] is False
    assert status["audyt_blad"] is None


def test_audyt_mozna_podlaczyc_i_odpiac(strumien):
    obiekt = object()

    strumien.ustaw_audyt(obiekt)
    assert strumien.status()["audyt"] is True
    assert strumien.audyt is obiekt

    strumien.ustaw_audyt(None)
    assert strumien.status()["audyt"] is False
    assert strumien.audyt is None


def test_kontrola_wymaga_modelu_rozpoznawania(strumien):
    with pytest.raises(RuntimeError, match="Model rozpoznawania"):
        strumien.start(0, 0.6, 0.5, tryb=TRYB_KONTROLA)


def test_kontrola_waliduje_metode_zycia(strumien):
    with pytest.raises(ValueError, match="Nieznana metoda"):
        strumien.start(
            0,
            0.6,
            0.5,
            tryb=TRYB_KONTROLA,
            metoda_zycia="nie-ma-takiej",
        )
