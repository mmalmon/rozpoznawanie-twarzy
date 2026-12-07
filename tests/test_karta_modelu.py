"""Testy karty modelu (krok 16) - bez sieci, bez GPU i bez prawdziwych danych.

Sprawdzamy rzeczy, które łatwo zepsuć przy zmianach:
  - wykrywanie niezgodności wymiaru cech w pliku wzorców,
  - liczenie zdjęć w podfolderach-klasach,
  - ujednolicanie nazw metryk z różnych raportów,
  - ważenie statusów checklisty i procent gotowości,
  - sortowanie ryzyk od najgroźniejszych,
  - kompletność sekcji Markdown,
  - atomowy zapis JSON + Markdown.
"""

from __future__ import annotations

import json

from common import karta_modelu
from common.karta_modelu import (
    _oblicz_gotowosc,
    _pozycja,
    policz_zdjecia,
    sprawdz_model,
    wczytaj_raporty,
    zapisz_karte,
    zbuduj_karte,
    zbuduj_markdown,
    zbuduj_metryki,
    zbuduj_ryzyka,
)


def _zapisz_json(sciezka, dane) -> None:
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    sciezka.write_text(json.dumps(dane, ensure_ascii=False), encoding="utf-8")


# --------------------------------------------------------------- model
def test_sprawdz_model_wykrywa_zgodny_wymiar(tmp_path):
    sciezka = tmp_path / "wzorce.json"
    _zapisz_json(
        sciezka,
        {
            "wymiar_cech": 3,
            "wersja_przygotowania_obrazu": 3,
            "osoby": {
                "ala": {
                    "prototypy": [[0.1, 0.2, 0.3], [0.3, 0.2, 0.1]],
                    "prog_podobienstwa": 0.87,
                }
            },
        },
    )

    wynik = sprawdz_model(sciezka)
    assert wynik["dostepny"] is True
    assert wynik["osoby"] == ["ala"]
    assert wynik["wymiar_z_prototypow"] == 3
    assert wynik["wymiar_z_metadanych"] == 3
    assert wynik["zgodnosc_wymiaru"] is True
    assert wynik["liczba_prototypow"] == {"ala": 2}
    assert wynik["progi"] == {"ala": 0.87}


def test_sprawdz_model_wykrywa_niezgodnosc_wymiaru(tmp_path):
    """Regresja: pole wymiar_cech mówiło 384, a prototypy miały 576 liczb."""
    sciezka = tmp_path / "wzorce.json"
    _zapisz_json(
        sciezka,
        {
            "wymiar_cech": 384,
            "osoby": {
                "ala": {"prototypy": [[0.0] * 576], "prog_podobienstwa": 0.87}
            },
        },
    )

    wynik = sprawdz_model(sciezka)
    assert wynik["wymiar_z_metadanych"] == 384
    assert wynik["wymiar_z_prototypow"] == 576
    assert wynik["zgodnosc_wymiaru"] is False


def test_sprawdz_model_brak_pliku_nie_rzuca(tmp_path):
    wynik = sprawdz_model(tmp_path / "nie-ma.json")
    assert wynik["dostepny"] is False
    assert wynik["blad"]


def test_skrypt_treningu_zapisuje_wymiar_embeddingu_nie_liczbe_prototypow():
    """Regresja: `wymiar_cech` musi brać shape[1], a nie shape[0].

    shape[0] to liczba prototypów, więc zapis „384” przy 576-wymiarowych
    embeddingach mylił audyt karty modelu. Nie importujemy skryptu 03
    (nazwa zaczyna się od cyfry i uruchamia przełączanie venv), tylko
    sprawdzamy samą linię zapisu metadanych.
    """
    from pathlib import Path

    zrodlo = Path(__file__).resolve().parent.parent / "03_trenowanie_modelu.py"
    tekst = zrodlo.read_text(encoding="utf-8")
    linia = next(
        (linia for linia in tekst.splitlines() if '"wymiar_cech"' in linia),
        "",
    )
    assert "shape[1]" in linia
    assert "shape[0]" not in linia


# ---------------------------------------------------------------- dane
def test_policz_zdjecia_liczy_tylko_obrazy(tmp_path):
    for nazwa in ("a.jpg", "b.PNG", "c.txt", "d.webp"):
        (tmp_path / nazwa).write_bytes(b"x")
    (tmp_path / "podfolder").mkdir()
    (tmp_path / "podfolder" / "e.jpg").write_bytes(b"x")

    assert policz_zdjecia(tmp_path) == {"podfolder": 1}


def test_policz_zdjecia_brak_folderu(tmp_path):
    assert policz_zdjecia(tmp_path / "nie-ma") == {}


# ------------------------------------------------------------- metryki
def test_zbuduj_metryki_normalizuje_nazwy_i_dolicza_eer_auc():
    zrodla = [
        {
            "klucz": "ewaluacja",
            "nazwa": "Ewaluacja (07)",
            "opis": "test",
            "dostepny": True,
            "wygenerowano": "2026-01-01T10:00:00",
            "demo": False,
            "dane": {
                "prototypy": {
                    "metryki": {
                        "accuracy_otwarta": 0.9,
                        "far": 0.01,
                        "frr": 0.02,
                    },
                    "eer": 0.015,
                    "auc": 0.99,
                }
            },
        }
    ]

    wynik = zbuduj_metryki(zrodla)
    assert len(wynik) == 1
    wpis = wynik[0]
    assert wpis["accuracy"] == 0.9
    assert wpis["far"] == 0.01
    assert wpis["frr"] == 0.02
    assert wpis["eer"] == 0.015
    assert wpis["auc"] == 0.99
    assert wpis["demo"] is False


def test_zbuduj_metryki_pomija_raport_bez_metryk():
    zrodla = [
        {
            "klucz": "ewaluacja",
            "nazwa": "Ewaluacja (07)",
            "dostepny": True,
            "demo": False,
            "dane": {},
        }
    ]
    assert zbuduj_metryki(zrodla) == []


# ------------------------------------------------------------ checklista
def test_oblicz_gotowosc_wazy_statusy():
    checklista = [
        _pozycja("Dane", "a", "spelnione", "", waga=1),
        _pozycja("Model", "b", "uwaga", "", waga=1),
        _pozycja("Model", "c", "brak", "", waga=2),
    ]

    gotowosc = _oblicz_gotowosc(checklista)
    # (1 + 0.5 + 0) / 4 = 37.5%
    assert gotowosc["procent"] == 37.5
    assert gotowosc["poziom"] == "niska"
    assert gotowosc["spelnione"] == 1
    assert gotowosc["uwagi"] == 1
    assert gotowosc["braki"] == 1
    kategorie = {wpis["nazwa"]: wpis for wpis in gotowosc["kategorie"]}
    assert kategorie["Dane"]["procent"] == 100.0
    assert kategorie["Model"]["procent"] == 16.7  # (0.5 / 3) * 100, zaokrąglone


def test_oblicz_gotowosc_pusta_lista():
    gotowosc = _oblicz_gotowosc([])
    assert gotowosc["procent"] == 0.0
    assert gotowosc["kategorie"] == []


def test_pozycja_odrzuca_nieznany_status():
    import pytest

    with pytest.raises(ValueError):
        _pozycja("Dane", "x", "nie-wiem", "")


# --------------------------------------------------------------- ryzyka
def test_zbuduj_ryzyka_sortuje_i_oznacza_wysokie():
    model = {"osoby": ["ala"], "dostepny": True}
    metryki = [
        {"klucz": "ewaluacja", "far": 0.12, "frr": 0.0},
    ]
    ryzyka = zbuduj_ryzyka(model, {}, [], metryki)

    assert ryzyka[0]["poziom"] == "wysokie"
    assert "FAR" in ryzyka[0]["ryzyko"]
    poziomy = [wpis["poziom"] for wpis in ryzyka]
    kolejnosc = {"wysokie": 0, "średnie": 1, "niskie": 2}
    assert poziomy == sorted(poziomy, key=lambda p: kolejnosc[p])


# --------------------------------------------------------------- demo
def test_wczytaj_raporty_oznacza_demo_i_brak(tmp_path):
    sciezka_demo = tmp_path / "demo" / "raport.json"
    _zapisz_json(sciezka_demo, {"metryki": {"accuracy": 0.8}})

    zrodla = [
        {
            "klucz": "x",
            "nazwa": "Demo",
            "sciezki": (sciezka_demo,),
            "wymagane": True,
        },
        {
            "klucz": "y",
            "nazwa": "Brak",
            "sciezki": (tmp_path / "nie-ma.json",),
            "wymagane": False,
        },
    ]

    wynik = wczytaj_raporty(zrodla)
    assert wynik[0]["dostepny"] is True
    assert wynik[0]["demo"] is True
    assert wynik[1]["dostepny"] is False
    assert wynik[1]["blad"]


# --------------------------------------------------------------- karta
def _minimalna_karta() -> dict:
    return {
        "wygenerowano": "2026-01-01T10:00:00",
        "czas_s": 0.1,
        "identyfikacja": {
            "nazwa": "Test",
            "typ": "prototypy",
            "backbone": "MobileNetV3-Small",
            "rozmiar_wejscia": 224,
            "wymiar_embeddingu": 3,
            "wersja_przygotowania_obrazu": 3,
            "osoby": ["ala"],
            "progi": {"ala": 0.87},
            "liczba_prototypow": {"ala": 2},
            "liczba_osob": 1,
            "liczba_zdjec_test": 4,
        },
        "dane": {
            "podzial": {"test": {"ala": 4}},
            "suma": {"train": 8, "val": 4, "test": 4},
            "zycie": {"prawdziwe": {}, "demo": {"zywe": 1, "atak": 2}},
            "prawdziwe_zycie": False,
        },
        "metryki": [],
        "zrodla": [],
        "checklista": [
            _pozycja("Dane", "Zgoda", "uwaga", "opis"),
            _pozycja("Model", "Ewaluacja", "spelnione", "opis"),
        ],
        "ryzyka": [],
        "gotowosc": {"procent": 75.0, "poziom": "średnia", "spelnione": 1, "uwagi": 1, "braki": 0},
        "wnioski": ["Wniosek testowy."],
        "rekomendacje": ["Rekomendacja testowa."],
        "ostrzezenia": ["Ostrzeżenie testowe."],
    }


def test_zbuduj_markdown_zawiera_sekcje():
    markdown = zbuduj_markdown(_minimalna_karta())
    for naglowek in (
        "# Karta modelu",
        "## 1. Identyfikacja modelu",
        "## 2. Dane",
        "## 3. Metryki",
        "## 4. Checklista odpowiedzialnego AI",
        "## 5. Ryzyka",
        "## 6. Ślad audytowy",
        "## 7. Wnioski",
        "## 8. Rekomendacje",
        "## 9. Ostrzeżenia",
    ):
        assert naglowek in markdown
    assert "Wniosek testowy." in markdown
    assert "nie certyfikat" in markdown


def test_zapisz_karte_tworzy_json_i_markdown(tmp_path, monkeypatch):
    sciezka_json = tmp_path / "karta_modelu.json"
    sciezka_md = tmp_path / "karta_modelu.md"
    monkeypatch.setattr(karta_modelu, "FOLDER_KARTY", tmp_path)
    monkeypatch.setattr(karta_modelu, "PLIK_JSON", sciezka_json)
    monkeypatch.setattr(karta_modelu, "PLIK_MARKDOWN", sciezka_md)

    zapisz_karte(_minimalna_karta())

    assert sciezka_json.is_file()
    assert sciezka_md.is_file()
    assert json.loads(sciezka_json.read_text(encoding="utf-8"))["czas_s"] == 0.1
    assert "# Karta modelu" in sciezka_md.read_text(encoding="utf-8")


def test_zbuduj_karte_sklada_spojny_slownik():
    model = {
        "dostepny": True,
        "osoby": ["ala"],
        "progi": {"ala": 0.87},
        "liczba_prototypow": {"ala": 2},
        "wymiar_z_prototypow": 3,
        "wymiar_z_metadanych": 3,
        "zgodnosc_wymiaru": True,
        "wersja_przygotowania_obrazu": 3,
    }
    dane = {
        "podzial": {"test": {"ala": 4}},
        "suma": {"train": 8, "val": 4, "test": 4},
        "test_osoby": ["ala"],
        "zycie": {"prawdziwe": {}, "demo": {}},
    }
    prywatnosc = {
        "gitignore_chroni_dane": True,
        "plik_usuwania": True,
        "modul_usuwania": True,
        "rejestr": True,
        "audyt": True,
        "retencja": {"rejestr_dni": 90, "audyt_dni": 90},
    }

    karta = zbuduj_karte(
        model=model, dane=dane, zrodla=[], prywatnosc=prywatnosc, czas_s=0.5
    )

    assert karta["identyfikacja"]["liczba_osob"] == 1
    assert karta["identyfikacja"]["wymiar_embeddingu"] == 3
    assert 0.0 <= karta["gotowosc"]["procent"] <= 100.0
    assert isinstance(karta["ryzyka"], list)
    assert karta["wnioski"]
    assert karta["ostrzezenia"]


def test_sprawdz_model_czyta_ustawienia_treningu(tmp_path):
    sciezka = tmp_path / "wzorce.json"
    ustawienia = {
        "urzadzenie": "cpu",
        "batch_size": 16,
        "warianty_jasnosci": [0.65, 1.0, 1.4],
        "epoki": None,
    }
    _zapisz_json(
        sciezka,
        {
            "wymiar_cech": 3,
            "ustawienia_treningu": ustawienia,
            "osoby": {
                "ala": {"prototypy": [[0.1, 0.2, 0.3]], "prog_podobienstwa": 0.87}
            },
        },
    )

    wynik = sprawdz_model(sciezka)
    assert wynik["ustawienia_treningu"] == ustawienia


def test_markdown_pokazuje_ustawienia_i_brak_epok():
    karta = _minimalna_karta()
    karta["identyfikacja"]["ustawienia_treningu"] = {
        "tryb": "embeddingi + prototypy (bez douczania sieci)",
        "urzadzenie_wykonane": "cpu",
        "preset": "cpu",
        "batch_size": 16,
        "margines_bezpieczenstwa": 0.03,
        "warianty_jasnosci": [0.65, 1.0, 1.4],
        "maks_wzorcow_na_jasnosc": 128,
        "liczba_workerow": 2,
        "epoki": None,
    }

    markdown = zbuduj_markdown(karta)
    assert "**Ustawienia treningu:**" in markdown
    assert "| Epoki |" in markdown
    assert "nie dotyczy" in markdown
    assert "0.65, 1.0, 1.4" in markdown
