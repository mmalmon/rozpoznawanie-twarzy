"""Testy banku pytań quizowych i lokalnego dziennika wyników."""

from __future__ import annotations

import pytest

from common import quizy


def test_bank_ma_cztery_quizy_i_waliduje_sie():
    dane = quizy.wczytaj_quizy()
    assert len(dane["quizy"]) == 4
    assert all(quiz["pytania"] for quiz in dane["quizy"])
    for quiz in dane["quizy"]:
        for pytanie in quiz["pytania"]:
            assert set(pytanie["opcje"]) == {"A", "B", "C", "D"}
            assert pytanie["poprawna"] in pytanie["opcje"]


def test_lista_quizow():
    lista = quizy.lista_quizow()
    assert {quiz["id"] for quiz in lista} == {
        "podstawy",
        "metryki",
        "etyka",
        "karta",
    }
    assert all(quiz["liczba_pytan"] == 9 for quiz in lista)


def test_pytania_bez_odpowiedzi_nie_ujawniaja_klucza():
    quiz = quizy.znajdz_quiz("podstawy")
    assert quiz is not None
    pytania = quizy.pytania_bez_odpowiedzi(quiz)
    assert pytania
    assert "poprawna" not in pytania[0]
    assert "wyjasnienie" not in pytania[0]


def test_sprawdz_odpowiedz():
    dobra = quizy.sprawdz_odpowiedz("podstawy", "p1", "B")
    assert dobra["poprawna"] is True
    assert dobra["poprawna_odpowiedz"] == "B"
    assert dobra["wyjasnienie"]

    zla = quizy.sprawdz_odpowiedz("podstawy", "p1", "A")
    assert zla["poprawna"] is False

    with pytest.raises(KeyError):
        quizy.sprawdz_odpowiedz("brak", "p1", "A")
    with pytest.raises(ValueError):
        quizy.sprawdz_odpowiedz("podstawy", "p1", "Z")


def test_zapisz_wynik_i_eksport(tmp_path):
    plik = tmp_path / "wyniki.jsonl"
    rekord = quizy.zapisz_wynik(
        "podstawy", 7, 9, identyfikator="grupa 1", sciezka=plik
    )
    assert rekord["wynik"] == 7
    assert rekord["total"] == 9
    assert rekord["procent"] == 77.8
    assert len(quizy.wczytaj_wyniki(plik)) == 1

    csv_tekst = quizy.eksport_csv(plik)
    assert "grupa 1" in csv_tekst
    assert "podstawy" in csv_tekst
    assert "czas" in csv_tekst


def test_zapisz_wynik_zly_total(tmp_path):
    with pytest.raises(ValueError, match="nie zgadza"):
        quizy.zapisz_wynik(
            "podstawy", 1, 99, sciezka=tmp_path / "wyniki.jsonl"
        )


def test_zapisz_wynik_poza_zakresem(tmp_path):
    with pytest.raises(ValueError, match="zakresie"):
        quizy.zapisz_wynik(
            "podstawy", 10, 9, sciezka=tmp_path / "wyniki.jsonl"
        )


def test_zapisz_wynik_z_bledami_filtruje_nieznane_i_duplikaty(tmp_path):
    plik = tmp_path / "wyniki.jsonl"
    rekord = quizy.zapisz_wynik(
        "podstawy",
        6,
        9,
        sciezka=plik,
        bledy=["p2", "p2", "nie-ma", "p1"],
    )
    assert rekord["bledy"] == ["p1", "p2"]
    csv_tekst = quizy.eksport_csv(plik)
    assert "p1;p2" in csv_tekst


def test_zapisz_wynik_zly_format_bledow(tmp_path):
    with pytest.raises(ValueError, match="listą"):
        quizy.zapisz_wynik(
            "podstawy", 1, 9, sciezka=tmp_path / "w.jsonl", bledy="p1"
        )
