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


def _raport_rozszerzony() -> dict:
    return {
        **RAPORT,
        "typowe_bledy": {
            "podstawy": [
                {
                    "id": f"p{numer}",
                    "tresc": f"Pytanie {numer}",
                    "liczba_bledow": 10 - numer,
                    "odsetek": 50.0,
                }
                for numer in range(1, 8)
            ],
            "etyka": [
                {
                    "id": "e1",
                    "tresc": "<b>Etyka</b>",
                    "liczba_bledow": 2,
                    "odsetek": 20.0,
                }
            ],
        },
        "runy": [{"id": "r1"}, {"id": "r2"}],
        "laby": {
            "uczniowie": {
                "ala": {"1": {"ok": True}, "2": {"ok": False}},
                "<img src=x onerror=alert(1)>": {"1": {"ok": False}},
            },
            "podsumowanie": {
                "1": {"nazwa": "Detekcja", "liczba_osob": 2, "liczba_ok": 1},
                "2": {"nazwa": "Dane", "liczba_osob": 1, "liczba_ok": 0},
            },
        },
    }


def test_html_bez_labow_nie_ma_sekcji_labow():
    strona = lms.html_raportu(RAPORT)
    assert "<h2>Laboratoria</h2>" not in strona


def test_html_z_labami_ma_tabele_i_podsumowanie():
    strona = lms.html_raportu(_raport_rozszerzony())
    assert "<h2>Laboratoria</h2>" in strona
    assert "Lab 1" in strona and "Lab 2" in strona
    assert "OK" in strona and "<td>X</td>" in strona
    assert "Zaliczone" in strona
    assert "Podsumowanie laboratoriów" in strona
    assert "Detekcja" in strona


def test_html_escapuje_dane_z_labow_i_bledow():
    strona = lms.html_raportu(_raport_rozszerzony())
    assert "<img src=x onerror=alert(1)>" not in strona
    assert "&lt;img" in strona
    assert "<b>Etyka</b>" not in strona
    assert "&lt;b&gt;Etyka&lt;/b&gt;" in strona


def test_html_ma_najwyzej_piec_bledow_na_quiz():
    strona = lms.html_raportu(_raport_rozszerzony())
    sekcja = strona.split("<h3>Podstawy</h3>", 1)[1].split("</ul>", 1)[0]
    assert sekcja.count("<li>") == 5


def test_html_liczy_runy_bez_szczegolow():
    strona = lms.html_raportu(_raport_rozszerzony())
    assert "Zapisanych eksperymentów: <strong>2</strong>" in strona
    assert "r1" not in strona and "r2" not in strona


def test_html_zawiera_shim_scorm():
    for raport in (RAPORT, _raport_rozszerzony()):
        strona = lms.html_raportu(raport)
        assert "LMSInitialize" in strona
        assert "cmi.core.lesson_status" in strona
        assert "LMSFinish" in strona
        # Shim nie może ustawiać oceny: raport nauczyciela nie jest oceną.
        assert "score.raw" not in strona


def test_manifest_wymienia_pliki_pakietu(tmp_path):
    cel = lms.pakiet_scorm(RAPORT, tmp_path / "raport.zip")
    with zipfile.ZipFile(cel) as pakiet:
        nazwy = set(pakiet.namelist())
        manifest = pakiet.read("imsmanifest.xml").decode("utf-8")
    korzen = ElementTree.fromstring(manifest)
    przestrzen = "{http://www.imsproject.org/xsd/imscp_rootv1p1p2}"
    hrefs = {
        element.get("href")
        for element in korzen.iter(f"{przestrzen}file")
    }
    assert hrefs == {"index.html", "README.txt"}
    assert hrefs <= nazwy


def test_zip_ma_poprawne_wpisy(tmp_path):
    cel = lms.pakiet_scorm(RAPORT, tmp_path / "raport.zip")
    with zipfile.ZipFile(cel) as pakiet:
        assert pakiet.testzip() is None
        for nazwa in pakiet.namelist():
            assert pakiet.read(nazwa)
        assert pakiet.read("index.html").decode("utf-8").startswith(
            "<!DOCTYPE html>"
        )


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
