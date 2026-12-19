"""Testy analizy pilotażu (D6): pre/post, przyrost i SUS."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from projekt import pilotaz

ARKUSZ = """kod_ucznia,pre_procent,post_procent,sus,klasa,uwagi
K01,40,80,75,2A,
K02,50,60,65,2A,
K03,70,90,,2A,
K04,30,,50,2A,brak testu końcowego
"""


def _zapisz(tmp_path: Path, tresc: str, kodowanie: str = "utf-8") -> Path:
    plik = tmp_path / "arkusz.csv"
    plik.write_text(tresc, encoding=kodowanie)
    return plik


def test_wczytuje_arkusz_i_podstawowe_agregaty(tmp_path):
    wiersze = pilotaz.wczytaj_arkusz(_zapisz(tmp_path, ARKUSZ))
    raport = pilotaz.podsumuj(wiersze)

    assert raport["liczba_wierszy"] == 4
    assert raport["liczba_par"] == 3
    assert raport["pre_srednia"] == pytest.approx(53.3)
    assert raport["post_srednia"] == pytest.approx(76.7)
    assert raport["przyrost_sredni"] == pytest.approx(23.3)
    assert raport["przyrost_mediana"] == pytest.approx(20.0)
    assert raport["poprawa"] == 3
    assert raport["pogorszenie"] == 0
    assert raport["bez_zmian"] == 0
    assert raport["odsetek_przyrostu"] == pytest.approx(33.3)
    assert raport["sus_srednia"] == pytest.approx(63.3)
    assert raport["sus_liczba"] == 3
    assert raport["sus_min"] == 50
    assert raport["sus_max"] == 75
    assert [brak["kod"] for brak in raport["braki"]] == ["K04"]


def test_aliasy_kolumn_i_bom(tmp_path):
    tresc = "Uczen,Pre,Post,SUS\nA1,10,40,50\n"
    raport = pilotaz.podsumuj(
        pilotaz.wczytaj_arkusz(_zapisz(tmp_path, tresc, kodowanie="utf-8-sig"))
    )
    assert raport["liczba_par"] == 1
    assert raport["przyrost_sredni"] == 30
    assert raport["sus_srednia"] == 50


def test_przecinek_dziesietny_i_zakres(tmp_path):
    tresc = 'kod_ucznia,pre_procent,post_procent,sus\nA1,"10,5","40,5",55\nA2,150,20,200\n'
    raport = pilotaz.podsumuj(pilotaz.wczytaj_arkusz(_zapisz(tmp_path, tresc)))
    assert raport["liczba_par"] == 1
    assert raport["przyrost_sredni"] == 30.0
    assert [brak["kod"] for brak in raport["braki"]] == ["A2"]


def test_brak_wymaganej_kolumny_to_blad(tmp_path):
    with pytest.raises(ValueError, match="Brak wymaganych kolumn"):
        pilotaz.wczytaj_arkusz(_zapisz(tmp_path, "kod_ucznia,pre_procent\nA1,10\n"))


def test_pusty_arkusz_nie_wywala_raportu(tmp_path):
    raport = pilotaz.podsumuj(pilotaz.wczytaj_arkusz(_zapisz(tmp_path, ARKUSZ.splitlines()[0] + "\n")))
    assert raport["liczba_par"] == 0
    assert raport["przyrost_sredni"] is None
    assert "Brak pełnych par" in pilotaz.formatuj_markdown(raport)


def test_duplikat_kodu_jest_ostrzezeniem(tmp_path):
    tresc = "kod,pre,post\nA1,10,20\nA1,30,40\n"
    raport = pilotaz.podsumuj(pilotaz.wczytaj_arkusz(_zapisz(tmp_path, tresc)))
    assert raport["liczba_par"] == 1
    assert any("Zduplikowany" in ostrzezenie for ostrzezenie in raport["ostrzezenia"])


def test_prog_moze_byc_zmieniony(tmp_path):
    raport = pilotaz.podsumuj(
        pilotaz.wczytaj_arkusz(_zapisz(tmp_path, ARKUSZ)), prog=15.0
    )
    assert raport["odsetek_przyrostu"] == pytest.approx(66.7)


def test_cli_zapisuje_markdown_i_json(tmp_path, capsys):
    plik = _zapisz(tmp_path, ARKUSZ)
    md = tmp_path / "raport.md"
    js = tmp_path / "raport.json"

    assert (
        pilotaz.uruchom_pilotaz(
            ["--csv", str(plik), "--md", str(md), "--json", str(js)]
        )
        == 0
    )
    assert "[pilotaz] Zapisano Markdown" in capsys.readouterr().out
    assert "Podsumowanie pilotażu" in md.read_text(encoding="utf-8")
    dane = json.loads(js.read_text(encoding="utf-8"))
    assert dane["liczba_par"] == 3


def test_cli_bez_pliku_zwraca_jeden(tmp_path, capsys):
    assert pilotaz.uruchom_pilotaz(["--csv", str(tmp_path / "brak.csv")]) == 1
    assert "[błąd]" in capsys.readouterr().out


def test_cli_wypisuje_raport_gdy_brak_plikow(tmp_path, capsys):
    plik = _zapisz(tmp_path, ARKUSZ)
    assert pilotaz.uruchom_pilotaz(["--csv", str(plik)]) == 0
    assert "Średni przyrost" in capsys.readouterr().out


def test_csv_modul_radzi_sobie_z_naglowkami(tmp_path):
    plik = _zapisz(tmp_path, ARKUSZ)
    with plik.open(encoding="utf-8", newline="") as uchwyt:
        naglowki = next(csv.reader(uchwyt))
    assert naglowki == [
        "kod_ucznia",
        "pre_procent",
        "post_procent",
        "sus",
        "klasa",
        "uwagi",
    ]


def test_uwagi_ucznia_nie_trafiaja_do_raportu(tmp_path):
    """Prywatność: komentarz ucznia zostaje w arkuszu, ale nie w raporcie."""

    tresc = (
        "kod_ucznia,pre_procent,post_procent,sus,uwagi\n"
        "A1,10,20,,bardzo wrazliwy komentarz ucznia\n"
    )
    raport = pilotaz.podsumuj(pilotaz.wczytaj_arkusz(_zapisz(tmp_path, tresc)))

    assert "wrazliwy" not in pilotaz.formatuj_markdown(raport)
    assert "wrazliwy" not in json.dumps(raport, ensure_ascii=False)
    assert any("brak SUS" in ostrzezenie for ostrzezenie in raport["ostrzezenia"])
