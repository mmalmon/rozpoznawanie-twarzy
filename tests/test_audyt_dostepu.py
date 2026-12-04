"""Testy audytu decyzji kontroli dostępu (krok 14).

Audyt to lokalna baza SQLite. Sprawdzamy zapis, odczyt, cooldown,
statystyki, retencję i czyszczenie - bez kamery i bez modeli.
"""

from __future__ import annotations

import sqlite3

from common.audyt_dostepu import AudytDostepu


def _decyzja(osoba: str = "Ala", status: str = "przyznany") -> dict:
    return {
        "osoba": osoba,
        "status": status,
        "dostep": status == "przyznany",
        "podobienstwo": 0.91,
        "zycie_wynik": 0.88,
        "metoda_zycia": "fuzja",
        "powod": "test",
    }


def test_zapis_odczyt_i_statystyki(tmp_path):
    audyt = AudytDostepu(sciezka=tmp_path / "audyt.db")

    assert audyt.zapisz(_decyzja(), kamera=0, zrodlo="cli", wymus=True) is True

    wpisy = audyt.ostatnie(5)
    assert len(wpisy) == 1
    assert wpisy[0]["osoba"] == "Ala"
    assert wpisy[0]["status"] == "przyznany"
    assert wpisy[0]["dostep"] == 1
    assert wpisy[0]["podobienstwo"] == 0.91
    assert wpisy[0]["zycie_wynik"] == 0.88
    assert wpisy[0]["metoda_zycia"] == "fuzja"
    assert wpisy[0]["zrodlo"] == "cli"

    statystyki = audyt.statystyki(1)
    assert statystyki["razem"] == 1
    assert statystyki["przyznane"] == 1

    status = audyt.status()
    assert status["liczba_wpisow"] == 1
    assert status["liczba_dzis"] == 1
    assert status["statystyki_dzis"]["przyznane"] == 1


def test_cooldown_blokuje_identyczne_wpisy(tmp_path):
    audyt = AudytDostepu(sciezka=tmp_path / "audyt.db")
    decyzja = _decyzja()

    assert audyt.zapisz(decyzja, wymus=False) is True
    assert audyt.zapisz(decyzja, wymus=False) is False
    assert audyt.zapisz(decyzja, wymus=True) is True

    assert len(audyt.ostatnie(10)) == 2


def test_rozne_osoby_nie_blokuja_sie_nawzajem(tmp_path):
    audyt = AudytDostepu(sciezka=tmp_path / "audyt.db")

    assert audyt.zapisz(_decyzja("Ala"), wymus=False) is True
    assert audyt.zapisz(_decyzja("Tomek"), wymus=False) is True

    assert len(audyt.ostatnie(10)) == 2


def test_usun_starsze_respektuje_retencje(tmp_path):
    sciezka = tmp_path / "audyt.db"
    audyt = AudytDostepu(sciezka=sciezka, retencja_dni=1)

    baza = sqlite3.connect(str(sciezka))
    try:
        baza.execute(
            """
            INSERT INTO decyzje (czas, data, osoba, status, dostep, zrodlo)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            ("2020-01-01T08:00:00", "2020-01-01", "Stara", "przyznany", 1, "cli"),
        )
        baza.commit()
    finally:
        baza.close()

    assert audyt.usun_starsze(1) == 1
    assert audyt.status()["liczba_wpisow"] == 0


def test_wyczysc_usowa_wszystkie_wpisy(tmp_path):
    audyt = AudytDostepu(sciezka=tmp_path / "audyt.db")
    audyt.zapisz(_decyzja("Ala"), wymus=True)
    audyt.zapisz(_decyzja("Tomek"), wymus=True)

    assert audyt.wyczysc() == 2
    assert audyt.status()["liczba_wpisow"] == 0
    assert audyt.ostatnie(10) == []


def test_limit_ostatnich_jest_ograniczony(tmp_path):
    audyt = AudytDostepu(sciezka=tmp_path / "audyt.db")
    for indeks in range(5):
        audyt.zapisz(_decyzja(f"Osoba{indeks}"), wymus=True)

    assert len(audyt.ostatnie(2)) == 2
    assert len(audyt.ostatnie(0)) == 1
    assert len(audyt.ostatnie(999)) == 5
