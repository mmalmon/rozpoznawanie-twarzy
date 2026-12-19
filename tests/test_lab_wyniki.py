"""Testy zapisu i raportowania wyników laboratoriów (P0 UX).

Wszystko działa lokalnie: bez GPU, kamery i internetu. Ścieżki wyników są
przekierowane do ``tmp_path``, żeby testy nie pisały do prawdziwego ``data/``.
"""

from __future__ import annotations

import json
from pathlib import Path

from common import quizy
from common.sandbox import generuj_twarze
from projekt import cleanup, labs, lms, nauczyciel

RAPORT_OK = {
    "accuracy": 0.8,
    "liczba_zdjec": 18,
    "macierz_pomylek": [[5, 1], [2, 10]],
}


def _raport(katalog: Path) -> Path:
    """Zapisuje poprawny raport lab 1 w strukturze sandboxa."""

    plik = katalog / "wyniki" / "lab_01.json"
    plik.parent.mkdir(parents=True, exist_ok=True)
    plik.write_text(json.dumps(RAPORT_OK), encoding="utf-8")
    return plik


def _wpis(
    numer: int = 1,
    uczen: str = "ala",
    ok: bool = True,
    czas: str = "2026-01-01T10:00:00",
) -> dict:
    return {
        "czas": czas,
        "lab": numer,
        "nazwa": f"lab {numer}",
        "seed": 42,
        "dane": "data/sandbox",
        "ok": ok,
        "bledy": [] if ok else ["błąd"],
        "raport": f"data/sandbox/wyniki/lab_0{numer}.json",
        "uczen": uczen,
    }


def test_zapis_i_odczyt_wpisu(tmp_path):
    plik = tmp_path / "wyniki.jsonl"
    rekord = labs.zapisz_wynik(
        1,
        "okulary",
        ok=False,
        bledy=["brak pola"],
        raport="r.json",
        seed=7,
        dane="dane",
        uczen="  ala   nowak  ",
        sciezka=plik,
    )
    assert rekord["uczen"] == "ala nowak"
    assert rekord["czas"]

    wpisy = labs.wczytaj_wyniki(plik)
    assert len(wpisy) == 1
    assert wpisy[0]["ok"] is False
    assert wpisy[0]["bledy"] == ["brak pola"]
    assert wpisy[0]["seed"] == 7
    assert wpisy[0]["raport"] == "r.json"


def test_brak_pliku_to_pusta_lista(tmp_path):
    assert labs.wczytaj_wyniki(tmp_path / "nie-ma.jsonl") == []


def test_uszkodzona_linia_jest_pomijana(tmp_path, capsys):
    plik = tmp_path / "wyniki.jsonl"
    plik.write_text(
        json.dumps(_wpis(1))
        + "\n"
        + "{to nie json}\n"
        + json.dumps(_wpis(2))
        + "\n",
        encoding="utf-8",
    )
    wpisy = labs.wczytaj_wyniki(plik)
    assert [wpis["lab"] for wpis in wpisy] == [1, 2]
    assert "uszkodzoną linię" in capsys.readouterr().err


def test_linia_niebedaca_obiektem_jest_pomijana(tmp_path, capsys):
    plik = tmp_path / "wyniki.jsonl"
    plik.write_text(
        json.dumps(_wpis(1)) + "\n" + json.dumps([1, 2]) + "\n",
        encoding="utf-8",
    )
    wpisy = labs.wczytaj_wyniki(plik)
    assert [wpis["lab"] for wpis in wpisy] == [1]
    assert "to nie obiekt JSON" in capsys.readouterr().err


def test_nieutf8_plik_to_pusta_lista(tmp_path, capsys):
    plik = tmp_path / "wyniki.jsonl"
    plik.write_bytes(b"\xff\xfe\x00\x00")
    assert labs.wczytaj_wyniki(plik) == []
    assert "Nie można odczytać" in capsys.readouterr().err


def test_bom_nie_psuje_pierwszej_linii(tmp_path):
    plik = tmp_path / "wyniki.jsonl"
    plik.write_text(json.dumps(_wpis(1)), encoding="utf-8-sig")
    assert [wpis["lab"] for wpis in labs.wczytaj_wyniki(plik)] == [1]



def test_cli_uczen_zapisuje_wynik(tmp_path, monkeypatch):
    katalog = tmp_path / "sandbox"
    _raport(katalog)
    plik = tmp_path / "wyniki.jsonl"
    monkeypatch.setattr(labs, "PLIK_WYNIKOW", plik)

    kod = labs.uruchom_lab(
        [
            "1",
            "--dane",
            str(katalog),
            "--tylko-sprawdz",
            "--uczen",
            "ala",
            "--seed",
            "7",
            "--json",
        ]
    )
    assert kod == 0
    wpisy = labs.wczytaj_wyniki(plik)
    assert len(wpisy) == 1
    assert wpisy[0]["uczen"] == "ala"
    assert wpisy[0]["lab"] == 1
    assert wpisy[0]["ok"] is True
    assert wpisy[0]["seed"] == 7


def test_bez_ucznia_zapisuje_puste_id(tmp_path, monkeypatch):
    katalog = tmp_path / "sandbox"
    _raport(katalog)
    plik = tmp_path / "wyniki.jsonl"
    monkeypatch.setattr(labs, "PLIK_WYNIKOW", plik)

    assert labs.uruchom_lab(["1", "--dane", str(katalog), "--tylko-sprawdz"]) == 0
    assert labs.wczytaj_wyniki(plik)[0]["uczen"] == ""


def test_bez_zapisu_nie_tworzy_pliku(tmp_path, monkeypatch):
    katalog = tmp_path / "sandbox"
    _raport(katalog)
    plik = tmp_path / "wyniki.jsonl"
    monkeypatch.setattr(labs, "PLIK_WYNIKOW", plik)

    kod = labs.uruchom_lab(
        ["1", "--dane", str(katalog), "--tylko-sprawdz", "--bez-zapisu"]
    )
    assert kod == 0
    assert not plik.exists()


def test_sprawdz_uruchamia_i_zapisuje(tmp_path, monkeypatch):
    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=3, zdjec_na_osobe=4, seed=2, rozmiar=64
    )
    plik = tmp_path / "wyniki.jsonl"
    monkeypatch.setattr(labs, "PLIK_WYNIKOW", plik)

    kod = labs.uruchom_lab(
        ["1", "--dane", str(katalog), "--sprawdz", "--json", "--bez-wykresu"]
    )
    assert kod == 0
    wpisy = labs.wczytaj_wyniki(plik)
    assert len(wpisy) == 1
    assert wpisy[0]["ok"] is True
    assert wpisy[0]["dane"] == str(katalog)


def test_ok_jako_string_false_nie_jest_zaliczeniem():
    raport = nauczyciel.zbuduj_raport(
        [],
        quizy={},
        runy=[],
        laby=[
            {**_wpis(1, "ala"), "ok": "false"},
            {**_wpis(2, "ala"), "ok": "TRUE"},
        ],
    )
    ala = raport["laby"]["uczniowie"]["ala"]
    assert ala["1"]["ok"] is False
    assert ala["2"]["ok"] is True
    assert raport["laby"]["podsumowanie"]["1"]["liczba_ok"] == 0


def test_lab_nieliczbowy_jest_pomijany():
    raport = nauczyciel.zbuduj_raport(
        [],
        quizy={},
        runy=[],
        laby=[
            {**_wpis(), "lab": "pierwszy"},
            _wpis(2, "ala"),
        ],
    )
    assert set(raport["laby"]["uczniowie"]["ala"]) == {"2"}


def test_pseudonim_sanityzowany_przy_odczycie():
    dlugi = "a" * 60
    raport = nauczyciel.zbuduj_raport(
        [],
        quizy={},
        runy=[],
        laby=[_wpis(1, "ala\nnowak"), _wpis(2, dlugi)],
    )
    klucze = raport["laby"]["uczniowie"]
    assert "ala nowak" in klucze
    assert dlugi[:40] in klucze
    assert all("\n" not in klucz and len(klucz) <= 40 for klucz in klucze)


def test_markdown_escapuje_pipe_i_nazwe_labu():
    raport = nauczyciel.zbuduj_raport(
        [],
        quizy={},
        runy=[],
        laby=[{**_wpis(1, "a|b"), "nazwa": "linia\nz | kreska"}],
    )
    markdown = nauczyciel.formatuj_markdown(raport)
    assert "a\\|b" in markdown
    assert "linia z \\| kreska" in markdown
    assert "linia\nz" not in markdown


def test_markdown_escapuje_backslash_przed_pipe():
    assert nauczyciel._escape_markdown("a\\|b") == "a\\\\\\|b"


def test_bezpieczna_komorka_prefiksy():
    assert lms.bezpieczna_komorka("+1") == "'+1"
    assert lms.bezpieczna_komorka("-1") == "'-1"
    assert lms.bezpieczna_komorka("\tx") == "'\tx"
    assert lms.bezpieczna_komorka("\rx") == "'\rx"
    assert lms.bezpieczna_komorka("ala") == "ala"
    assert lms.bezpieczna_komorka(5) == 5


def test_csv_lms_uczen_tylko_z_labow():
    raport = nauczyciel.zbuduj_raport(
        [{"quiz": "podstawy", "procent": 50.0, "identyfikator": "ala"}],
        quizy={},
        runy=[],
        laby=[_wpis(1, "zula", True)],
    )
    tekst = lms.eksport_ocen_csv(raport)
    assert "zula,,1" in tekst
    assert "ala,50.0,0" in tekst
    # Uczeń widoczny tylko w labach też jest uczestnikiem raportu.
    assert raport["liczba_osob"] == 2


def test_csv_chroni_przed_formulami():
    raport = nauczyciel.zbuduj_raport(
        [{"quiz": "podstawy", "procent": 50.0, "identyfikator": "=HYPERLINK()"}],
        quizy={},
        runy=[],
        laby=[_wpis(1, "@zly")],
    )
    zwykly = nauczyciel.eksport_csv(raport)
    assert "'=HYPERLINK()" in zwykly

    szeroki = lms.eksport_ocen_csv(raport)
    assert "'@zly" in szeroki
    assert "'=HYPERLINK()" in szeroki


def test_blad_zapisu_nie_zmienia_kodu_wyjscia(tmp_path, monkeypatch):
    katalog = tmp_path / "sandbox"
    _raport(katalog)

    def _wybuch(*argumenty, **klucze):
        raise OSError("brak miejsca na dysku")

    monkeypatch.setattr(labs, "zapisz_wynik", _wybuch)
    assert labs.uruchom_lab(["1", "--dane", str(katalog), "--tylko-sprawdz"]) == 0


def test_nauczyciel_scala_laby_i_csv(tmp_path):
    wpisy = [
        _wpis(1, "ala", True, "2026-01-01T10:00:00"),
        _wpis(1, "ala", False, "2026-01-01T09:00:00"),  # starszy, ale później w pliku
        _wpis(2, "ala", False),
        _wpis(1, "bob", False),
    ]
    raport = nauczyciel.zbuduj_raport([], quizy={}, runy=[], laby=wpisy)

    ala = raport["laby"]["uczniowie"]["ala"]
    assert ala["1"]["ok"] is True  # najnowszy czas, nie kolejność pliku
    assert ala["1"]["seed"] == 42
    assert raport["laby"]["podsumowanie"]["1"] == {
        "nazwa": "lab 1",
        "liczba_osob": 2,
        "liczba_ok": 1,
    }
    assert raport["liczba_osob"] == 2

    markdown = nauczyciel.formatuj_markdown(raport)
    assert "## Laboratoria" in markdown
    assert "| OK |" in markdown and "| X |" in markdown and "| - |" in markdown

    csv_tekst = lms.eksport_ocen_csv(raport)
    assert "lab_zaliczone" in csv_tekst
    assert "ala,1" in csv_tekst
    assert "bob,0" in csv_tekst


def test_scalanie_nie_nadpisuje_nowszego_starszym(tmp_path):
    """Starszy wpis z drugiego komputera nie może wygrać z nowszym."""
    nowszy = tmp_path / "komputer1"
    starszy = tmp_path / "komputer2"
    nowszy.mkdir()
    starszy.mkdir()
    (nowszy / "laby.jsonl").write_text(
        json.dumps(_wpis(1, "ala", True, "2026-01-02T10:00:00")) + "\n",
        encoding="utf-8",
    )
    (starszy / "laby.jsonl").write_text(
        json.dumps(_wpis(1, "ala", False, "2026-01-01T10:00:00")) + "\n",
        encoding="utf-8",
    )

    _, laby, _ = nauczyciel.scalaj_katalogi([nowszy, starszy])
    raport = nauczyciel.zbuduj_raport([], quizy={}, runy=[], laby=laby)
    assert raport["laby"]["uczniowie"]["ala"]["1"]["ok"] is True


def test_lms_csv_bez_labow_bez_zmian():
    raport = {"quizy": {}, "osoby_quizy": {}}
    tekst = lms.eksport_ocen_csv(raport)
    assert "lab_zaliczone" not in tekst
    assert tekst.strip() == "identyfikator"


def test_nauczyciel_cli_z_labami(tmp_path):
    quiz_plik = tmp_path / "quizy.jsonl"
    quizy.zapisz_wynik(
        "podstawy", 5, 9, identyfikator="ala", sciezka=quiz_plik
    )
    lab_plik = tmp_path / "laby.jsonl"
    labs.zapisz_wynik(
        1,
        "okulary",
        ok=True,
        bledy=[],
        raport="r",
        seed=42,
        dane="d",
        uczen="ala",
        sciezka=lab_plik,
    )
    wyjscie_md = tmp_path / "raport.md"
    wyjscie_json = tmp_path / "raport.json"
    wyjscie_csv = tmp_path / "lms.csv"

    kod = nauczyciel.uruchom_nauczyciel(
        [
            "--wyniki",
            str(quiz_plik),
            "--laby",
            str(lab_plik),
            "--bez-runow",
            "--md",
            str(wyjscie_md),
            "--json",
            str(wyjscie_json),
            "--lms-csv",
            str(wyjscie_csv),
        ]
    )
    assert kod == 0
    assert "## Laboratoria" in wyjscie_md.read_text(encoding="utf-8")
    dane = json.loads(wyjscie_json.read_text(encoding="utf-8"))
    assert dane["laby"]["uczniowie"]["ala"]["1"]["ok"] is True
    csv_tekst = wyjscie_csv.read_text(encoding="utf-8")
    assert "lab_zaliczone" in csv_tekst
    assert "ala" in csv_tekst


def test_nauczyciel_cli_bez_pliku_labow(tmp_path):
    quiz_plik = tmp_path / "quizy.jsonl"
    quizy.zapisz_wynik("podstawy", 5, 9, identyfikator="ala", sciezka=quiz_plik)
    wyjscie_md = tmp_path / "raport.md"

    kod = nauczyciel.uruchom_nauczyciel(
        [
            "--wyniki",
            str(quiz_plik),
            "--laby",
            str(tmp_path / "brak.jsonl"),
            "--bez-runow",
            "--md",
            str(wyjscie_md),
        ]
    )
    assert kod == 0
    assert "## Laboratoria" not in wyjscie_md.read_text(encoding="utf-8")


def test_nauczyciel_cli_bez_labow(tmp_path):
    quiz_plik = tmp_path / "quizy.jsonl"
    quizy.zapisz_wynik("podstawy", 5, 9, identyfikator="ala", sciezka=quiz_plik)
    lab_plik = tmp_path / "laby.jsonl"
    labs.zapisz_wynik(
        1, "okulary", ok=True, bledy=[], raport="r", seed=42, dane="d",
        uczen="ala", sciezka=lab_plik,
    )
    wyjscie_md = tmp_path / "raport.md"

    kod = nauczyciel.uruchom_nauczyciel(
        [
            "--wyniki",
            str(quiz_plik),
            "--laby",
            str(lab_plik),
            "--bez-labow",
            "--bez-runow",
            "--md",
            str(wyjscie_md),
        ]
    )
    assert kod == 0
    assert "## Laboratoria" not in wyjscie_md.read_text(encoding="utf-8")


def test_cleanup_obejmuje_wyniki_labow(tmp_path):
    folder = tmp_path / "data" / "lab"
    folder.mkdir(parents=True)
    (folder / "wyniki.jsonl").write_text("{}\n", encoding="utf-8")

    cele = cleanup.zbierz_cele(tmp_path)
    assert any(
        cel.sciezka == folder.resolve() and cel.etykieta == "wyniki laboratoriów"
        for cel in cele
    )
