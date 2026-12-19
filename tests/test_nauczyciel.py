"""Testy panelu nauczyciela (raport z quizów i eksperymentów)."""

from __future__ import annotations

import json

from common import quizy
from projekt import nauczyciel


def _zapisz_jsonl(plik, rekordy) -> None:
    """Zapisuje rekordy (dict albo surowy tekst) jako linie JSONL."""

    plik.parent.mkdir(parents=True, exist_ok=True)
    linie = [
        rekord if isinstance(rekord, str) else json.dumps(rekord, ensure_ascii=False)
        for rekord in rekordy
    ]
    plik.write_text("\n".join(linie) + "\n", encoding="utf-8")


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


def test_scal_katalogow_laczy_quizy_laby_i_usuwa_duplikaty(tmp_path, capsys):
    quiz = {"quiz": "podstawy", "identyfikator": "Ala", "procent": 50.0}
    lab = {"lab": 1, "uczen": "Ala", "ok": True}
    lab_2 = {"lab": 2, "uczen": "Ola", "ok": False}
    katalog1 = tmp_path / "komputer1"
    _zapisz_jsonl(katalog1 / "wyniki.jsonl", [quiz, lab, '{"zepsuta": '])
    katalog2 = tmp_path / "komputer2"
    _zapisz_jsonl(
        katalog2 / "podfolder" / "wyniki.jsonl",
        [quiz, lab, lab_2, {"run": "eksperyment"}],
    )
    bazowy_quiz = {"quiz": "etyka", "identyfikator": "Ola", "procent": 70.0}

    quizy, laby, statystyki = nauczyciel.scalaj_katalogi(
        [katalog1, katalog2], [bazowy_quiz], []
    )

    assert quizy == [bazowy_quiz, quiz]
    assert laby == [lab, lab_2]
    assert statystyki["pliki"] == 2
    assert statystyki["rekordy"] == 5
    assert statystyki["quizy"] == 2
    assert statystyki["laby"] == 3
    assert statystyki["duplikaty"] == 2
    assert statystyki["pominiete"] == 2
    assert "uszkodzoną linię" in capsys.readouterr().err


def test_scal_brak_katalogu_ostrzega_i_nie_wywala(tmp_path, capsys):
    quizy, laby, statystyki = nauczyciel.scalaj_katalogi(
        [tmp_path / "nie-ma"], [{"quiz": "podstawy"}], []
    )
    assert quizy == [{"quiz": "podstawy"}]
    assert laby == []
    assert statystyki["brak_katalogow"] == 1
    assert "brak katalogu" in capsys.readouterr().err


def test_zapis_wyniku_normalizuje_identyfikator(tmp_path):
    plik = tmp_path / "wyniki.jsonl"
    rekord = quizy.zapisz_wynik(
        "podstawy", 5, 9, identyfikator="  Ala \n Nowak  ", sciezka=plik
    )
    assert rekord["identyfikator"] == "Ala Nowak"
    dlugi = quizy.zapisz_wynik(
        "podstawy", 5, 9, identyfikator="x" * 60, sciezka=plik
    )
    assert len(dlugi["identyfikator"]) == 40


def test_ostrzezenie_o_podobnych_identyfikatorach(tmp_path):
    plik = tmp_path / "wyniki.jsonl"
    quizy.zapisz_wynik("podstawy", 5, 9, identyfikator="Ala", sciezka=plik)
    quizy.zapisz_wynik("podstawy", 6, 9, identyfikator="ala", sciezka=plik)

    raport = nauczyciel.zbuduj_raport(quizy.wczytaj_wyniki(plik), runy=[])

    ostrzezenia = raport["ostrzezenia_identyfikatorow"]
    assert len(ostrzezenia) == 1
    assert "Ala" in ostrzezenia[0] and "ala" in ostrzezenia[0]
    # Ostrzeżenie nie łączy osób automatycznie.
    assert set(raport["osoby"]) == {"Ala", "ala"}
    markdown = nauczyciel.formatuj_markdown(raport)
    assert "Ostrzeżenia o identyfikatorach" in markdown


def test_raport_bez_scal_nie_ma_sekcji_scalania(tmp_path):
    raport = nauczyciel.zbuduj_raport(_wyniki(tmp_path), runy=[])
    assert "scalanie" not in raport
    assert "Scalanie z wielu komputerów" not in nauczyciel.formatuj_markdown(raport)


def test_cli_scal_z_katalogu(tmp_path):
    katalog = tmp_path / "pracownia"
    _zapisz_jsonl(
        katalog / "quiz.jsonl",
        [{"quiz": "podstawy", "identyfikator": "Ala", "procent": 80.0}],
    )
    _zapisz_jsonl(katalog / "lab.jsonl", [{"lab": 1, "uczen": "Ala", "ok": True}])
    wyjscie = tmp_path / "raport.json"

    kod = nauczyciel.uruchom_nauczyciel(
        [
            "--wyniki",
            str(tmp_path / "brak.jsonl"),
            "--laby",
            str(tmp_path / "brak-lab.jsonl"),
            "--bez-runow",
            "--scal",
            str(katalog),
            "--json",
            str(wyjscie),
        ]
    )

    assert kod == 0
    raport = json.loads(wyjscie.read_text(encoding="utf-8"))
    assert raport["liczba_wynikow"] == 1
    assert raport["osoby"]["Ala"]["liczba_wynikow"] == 1
    assert raport["laby"]["uczniowie"]["Ala"]["1"]["ok"] is True
    assert raport["scalanie"]["pliki"] == 2
