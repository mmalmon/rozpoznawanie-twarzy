"""Testy eksportu LMS (D4): szeroki CSV i pakiet SCORM 1.2."""

from __future__ import annotations

import csv
import io
import zipfile
from xml.etree import ElementTree

from projekt import lms
from projekt.nauczyciel import uruchom_nauczyciel

RAPORT = {
    "wygenerowano": "2026-12-13T10:00:00",
    "liczba_wynikow": 3,
    "liczba_osob": 2,
    "quizy": {
        "podstawy": {"tytul": "Podstawy"},
        "etyka": {"tytul": "Etyka"},
    },
    "osoby_quizy": {
        "ala": {
            "podstawy": {"liczba_wynikow": 2, "sredni_procent": 75.0},
            "etyka": {"liczba_wynikow": 1, "sredni_procent": 90.0},
        },
        "bob": {
            "podstawy": {"liczba_wynikow": 1, "sredni_procent": 50.0},
        },
    },
}


def test_csv_ma_stale_kolumny_i_braki():
    tekst = lms.eksport_ocen_csv(RAPORT)
    wiersze = list(csv.reader(io.StringIO(tekst)))
    assert wiersze[0] == ["identyfikator", "etyka", "podstawy"]
    dane = {wiersz[0]: wiersz for wiersz in wiersze[1:]}
    assert dane["ala"] == ["ala", "90.0", "75.0"]
    assert dane["bob"] == ["bob", "", "50.0"]


def test_csv_bez_identyfikatora_ma_czytelna_nazwe():
    raport = {
        "quizy": {"podstawy": {"tytul": "Podstawy"}},
        "osoby_quizy": {
            lms.BEZ_IDENTYFIKATORA: {
                "podstawy": {"liczba_wynikow": 1, "sredni_procent": 10.0}
            }
        },
    }
    assert lms.BEZ_IDENTYFIKATORA in lms.eksport_ocen_csv(raport)


def test_scorm_to_poprawny_zip_z_manifestem(tmp_path):
    cel = lms.pakiet_scorm(RAPORT, tmp_path / "raport.zip")
    assert cel.is_file()
    with zipfile.ZipFile(cel) as pakiet:
        nazwy = set(pakiet.namelist())
        assert {"imsmanifest.xml", "index.html", "README.txt"} <= nazwy
        manifest = pakiet.read("imsmanifest.xml").decode("utf-8")
        strona = pakiet.read("index.html").decode("utf-8")
    korzen = ElementTree.fromstring(manifest)
    assert korzen.tag.endswith("manifest")
    assert "ADL SCORM" in manifest
    assert 'href="index.html"' in manifest
    assert "ala" in strona
    assert "90.0%" in strona
    assert "Pakiet informacyjny" in strona


def test_scorm_escapuje_identyfikator(tmp_path):
    raport = {
        "quizy": {},
        "osoby_quizy": {
            "<script>alert(1)</script>": {},
        },
    }
    cel = lms.pakiet_scorm(raport, tmp_path / "x.zip")
    with zipfile.ZipFile(cel) as pakiet:
        strona = pakiet.read("index.html").decode("utf-8")
    assert "<script>alert(1)</script>" not in strona
    assert "&lt;script&gt;" in strona


def test_eksport_lms_zapisuje_oba_formaty(tmp_path):
    komunikaty = lms.eksport_lms(
        RAPORT, tmp_path / "oceny.csv", tmp_path / "raport.zip"
    )
    assert (tmp_path / "oceny.csv").is_file()
    assert (tmp_path / "raport.zip").is_file()
    assert len(komunikaty) == 2


def test_cli_nauczyciel_eksportuje_lms(tmp_path):
    plik_wynikow = tmp_path / "brak.jsonl"
    kod = uruchom_nauczyciel(
        [
            "--wyniki",
            str(plik_wynikow),
            "--bez-runow",
            "--lms-csv",
            str(tmp_path / "oceny.csv"),
            "--lms-scorm",
            str(tmp_path / "raport.zip"),
        ]
    )
    assert kod == 0
    assert (tmp_path / "oceny.csv").is_file()
    assert (tmp_path / "raport.zip").is_file()
