"""Testy pomocniczych funkcji danych osobowych (common/dane_osob.py)."""

from __future__ import annotations

import json

import pytest

import common.dane_osob as dane_osob
from common.dane_osob import (
    lista_osob,
    nastepny_numer_zdjecia,
    poprawna_nazwa,
    przetrenuj_bez_usunietych,
    sciezki_do_usuniecia,
    usun_dane_osoby,
    usun_stare_pliki_modelu,
)


def test_poprawna_nazwa():
    assert poprawna_nazwa("Ala") is True
    assert poprawna_nazwa("ala_1") is True
    assert poprawna_nazwa("jan-kowalski") is True
    assert poprawna_nazwa("") is False
    assert poprawna_nazwa("Ala Nowak") is False
    assert poprawna_nazwa("../Ala") is False


def test_nastepny_numer_zdjecia_nie_nadpisuje_plikow(tmp_path):
    for nazwa in ("ala_0000.jpg", "ala_0009.jpg", "ala_opis.jpg", "bob_0005.jpg"):
        (tmp_path / nazwa).write_bytes(b"x")

    assert nastepny_numer_zdjecia(tmp_path, "ala") == 10
    assert nastepny_numer_zdjecia(tmp_path, "bob") == 6
    assert nastepny_numer_zdjecia(tmp_path, "cela") == 0


def test_lista_osob_laczy_foldery_i_wzorce(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    raw_test = tmp_path / "raw_test"
    wzorce = tmp_path / "wzorce_osob.json"
    raw.mkdir()
    raw_test.mkdir()
    (raw / "Ala").mkdir()
    (raw / "nieznajomy").mkdir()
    (raw_test / "Bob").mkdir()
    wzorce.write_text(
        json.dumps({"osoby": {"Cela": {}, "nieznajomy": {}, "Zly/x": {}}}),
        encoding="utf-8",
    )

    monkeypatch.setattr(dane_osob, "FOLDER_RAW", raw)
    monkeypatch.setattr(dane_osob, "FOLDER_RAW_TEST", raw_test)
    monkeypatch.setattr(dane_osob, "PLIK_WZORCOW", wzorce)

    assert lista_osob() == ["Ala", "Bob", "Cela"]


def test_lista_osob_ignoruje_uszkodzony_json(tmp_path, monkeypatch, capsys):
    wzorce = tmp_path / "wzorce_osob.json"
    wzorce.write_text("{to nie jest json", encoding="utf-8")
    monkeypatch.setattr(dane_osob, "FOLDER_RAW", tmp_path / "brak_raw")
    monkeypatch.setattr(dane_osob, "FOLDER_RAW_TEST", tmp_path / "brak_raw_test")
    monkeypatch.setattr(dane_osob, "PLIK_WZORCOW", wzorce)

    assert lista_osob() == []
    assert "Nie mozna odczytac" in capsys.readouterr().out


def test_sciezki_i_usuwanie_danych_osoby(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    raw_test = tmp_path / "raw_test"
    processed = tmp_path / "processed"
    for folder in (
        raw / "Ala",
        raw_test / "Ala",
        processed / "train" / "Ala",
        processed / "val" / "Ala",
        processed / "test" / "Ala",
    ):
        folder.mkdir(parents=True)

    monkeypatch.setattr(dane_osob, "FOLDER_RAW", raw)
    monkeypatch.setattr(dane_osob, "FOLDER_RAW_TEST", raw_test)
    monkeypatch.setattr(dane_osob, "FOLDER_PROCESSED", processed)

    assert len(sciezki_do_usuniecia("Ala")) == 5
    usun_dane_osoby("Ala")

    assert sciezki_do_usuniecia("Ala") == []
    with pytest.raises(ValueError, match="Niepoprawna nazwa"):
        usun_dane_osoby("Ala Nowak")


def test_usun_stare_pliki_modelu_nie_rusza_innych(tmp_path, monkeypatch):
    models = tmp_path / "models"
    models.mkdir()
    for nazwa in ("model_twarzy.pt", "klasy.json", "krzywe_uczenia.png", "wzorce_osob.json"):
        (models / nazwa).write_text("x", encoding="utf-8")

    monkeypatch.setattr(dane_osob, "KORZEN", tmp_path)

    usuniete = usun_stare_pliki_modelu()

    assert {sciezka.name for sciezka in usuniete} == {
        "model_twarzy.pt",
        "klasy.json",
        "krzywe_uczenia.png",
    }
    assert (models / "wzorce_osob.json").is_file()


def test_przetrenuj_bez_osob_czysci_wzorce_i_podzial(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    processed = tmp_path / "processed"
    wzorce = tmp_path / "wzorce_osob.json"
    raw.mkdir()
    processed.mkdir()
    wzorce.write_text("{}", encoding="utf-8")

    monkeypatch.setattr(dane_osob, "FOLDER_RAW", raw)
    monkeypatch.setattr(dane_osob, "FOLDER_PROCESSED", processed)
    monkeypatch.setattr(dane_osob, "PLIK_WZORCOW", wzorce)

    assert przetrenuj_bez_usunietych() is True
    assert not wzorce.exists()
    assert not processed.exists()
