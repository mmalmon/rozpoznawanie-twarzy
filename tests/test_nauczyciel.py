"""Testy panelu nauczyciela (raport z quizów i eksperymentów)."""

from __future__ import annotations

from common import quizy
from projekt import nauczyciel


def _wyniki(tmp_path):
    plik = tmp_path / "wyniki.jsonl"
    quizy.zapisz_wynik(
        "podstawy",
        7,
        9,
        identyfikator="grupa 1",
        sciezka=plik,
        bledy=["p1", "p2"],
    )
    quizy.zapisz_wynik(
        "podstawy",
        9,
        9,
        identyfikator="grupa 2",
        sciezka=plik,
        bledy=[],
    )
    quizy.zapisz_wynik(
        "metryki",
        6,
        9,
        identyfikator="",
        sciezka=plik,
        bledy=["m2"],
    )
    return quizy.wczytaj_wyniki(plik)


def test_zbuduj_raport_agreguje_quizy_i_osoby(tmp_path):
    raport = nauczyciel.zbuduj_raport(_wyniki(tmp_path), runy=[])
    assert raport["liczba_wynikow"] == 3
    assert raport["liczba_osob"] == 3

    podstawy = raport["quizy"]["podstawy"]
    assert podstawy["liczba_wynikow"] == 2
    assert podstawy["liczba_osob"] == 2
    assert podstawy["sredni_procent"] == 88.9
    assert podstawy["min_procent"] == 77.8
    assert podstawy["max_procent"] == 100.0

    assert raport["osoby"]["grupa 1"]["sredni_procent"] == 77.8
    assert raport["osoby"][nauczyciel.BEZ_IDENTYFIKATORA]["sredni_procent"] == 66.7
    assert raport["osoby_quizy"]["grupa 2"]["podstawy"]["liczba_wynikow"] == 1


def test_zbuduj_raport_typowe_bledy(tmp_path):
    raport = nauczyciel.zbuduj_raport(_wyniki(tmp_path), runy=[])
    bledy = raport["typowe_bledy"]["podstawy"]
    assert [pozycja["id"] for pozycja in bledy] == ["p1", "p2"]
    assert all(pozycja["liczba_bledow"] == 1 for pozycja in bledy)
    assert bledy[0]["tresc"]
    assert "odsetek" in bledy[0]


def test_markdown_i_csv(tmp_path):
    raport = nauczyciel.zbuduj_raport(_wyniki(tmp_path), runy=[])
    markdown = nauczyciel.formatuj_markdown(raport)
    assert "Panel nauczyciela" in markdown
    assert "Typowe błędy" in markdown
    assert "grupa 1" in markdown
    assert "Prywatność" in markdown

    csv_tekst = nauczyciel.eksport_csv(raport)
    assert "identyfikator,quiz,liczba_wynikow,sredni_procent" in csv_tekst
    assert "grupa 1,podstawy,1,77.8" in csv_tekst


def test_urzadzenie_cli_zapisuje_pliki(tmp_path):
    plik = tmp_path / "wyniki.jsonl"
    quizy.zapisz_wynik(
        "podstawy", 5, 9, identyfikator="klasa 3a", sciezka=plik, bledy=["p3"]
    )
    wyjscie_md = tmp_path / "raport.md"
    wyjscie_csv = tmp_path / "oceny.csv"
    wyjscie_json = tmp_path / "raport.json"
    kod = nauczyciel.uruchom_nauczyciel(
        [
            "--wyniki",
            str(plik),
            "--bez-runow",
            "--md",
            str(wyjscie_md),
            "--csv",
            str(wyjscie_csv),
            "--json",
            str(wyjscie_json),
        ]
    )
    assert kod == 0
    assert wyjscie_md.is_file()
    assert wyjscie_csv.is_file()
    assert wyjscie_json.is_file()
    assert "klasa 3a" in wyjscie_md.read_text(encoding="utf-8")
    assert "klasa 3a" in wyjscie_csv.read_text(encoding="utf-8")


def test_pusty_raport_nie_wywala_sie(tmp_path):
    raport = nauczyciel.zbuduj_raport([], runy=[])
    markdown = nauczyciel.formatuj_markdown(raport)
    assert "Brak zapisanych wyników quizów" in markdown
    assert nauczyciel.eksport_csv(raport).startswith("identyfikator,quiz")
