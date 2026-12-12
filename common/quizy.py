"""Bank pytań quizowych i lokalny dziennik wyników.

DLA UCZNIÓW: quiz sprawdza zrozumienie pojęć, a nie zapamiętywanie. Po każdej
odpowiedzi dostajesz krótkie wyjaśnienie.

DLA NAUCZYCIELA: wyniki zapisują się lokalnie w ``data/quiz/wyniki.jsonl``
i można je wyeksportować do CSV. Identyfikator jest opcjonalny — nie trzeba
podawać imienia i nazwiska.
"""

from __future__ import annotations

import csv
import io
import json
import re
from datetime import datetime
from pathlib import Path

KORZEN = Path(__file__).resolve().parent.parent
PLIK_QUIZOW = KORZEN / "materialy_dla_nauczyciela" / "quizy" / "quizy.json"
FOLDER_WYNIKOW = KORZEN / "data" / "quiz"
PLIK_WYNIKOW = FOLDER_WYNIKOW / "wyniki.jsonl"

__all__ = [
    "eksport_csv",
    "lista_quizow",
    "pytania_bez_odpowiedzi",
    "sprawdz_odpowiedz",
    "wczytaj_quizy",
    "wczytaj_wyniki",
    "zapisz_wynik",
    "znajdz_quiz",
]


def wczytaj_quizy(sciezka: Path | None = None) -> dict:
    """Wczytuje i waliduje bank pytań."""

    sciezka = Path(sciezka or PLIK_QUIZOW)
    dane = json.loads(sciezka.read_text(encoding="utf-8"))
    quizy = dane.get("quizy")
    if not isinstance(quizy, list) or not quizy:
        raise ValueError(f"Plik {sciezka} nie zawiera listy quizów.")

    widziane_quizy: set[str] = set()
    for quiz in quizy:
        if not isinstance(quiz, dict):
            raise ValueError("Każdy quiz musi być obiektem.")
        quiz_id = str(quiz.get("id", "")).strip()
        tytul = str(quiz.get("tytul", "")).strip()
        pytania = quiz.get("pytania")
        if not quiz_id or quiz_id in widziane_quizy:
            raise ValueError(f"Niepoprawny lub powtórzony id quizu: {quiz_id!r}.")
        if not tytul:
            raise ValueError(f"Quiz {quiz_id} nie ma tytułu.")
        if not isinstance(pytania, list) or not pytania:
            raise ValueError(f"Quiz {quiz_id} nie ma pytań.")
        widziane_quizy.add(quiz_id)
        widziane_pytania: set[str] = set()
        for pytanie in pytania:
            if not isinstance(pytanie, dict):
                raise ValueError(f"Pytanie w quizie {quiz_id} musi być obiektem.")
            pytanie_id = str(pytanie.get("id", "")).strip()
            opcje = pytanie.get("opcje")
            poprawna = str(pytanie.get("poprawna", "")).strip().upper()
            if not pytanie_id or pytanie_id in widziane_pytania:
                raise ValueError(
                    f"Niepoprawny lub powtórzony id pytania w {quiz_id}: "
                    f"{pytanie_id!r}."
                )
            if not isinstance(opcje, dict) or set(opcje) != {"A", "B", "C", "D"}:
                raise ValueError(
                    f"Pytanie {quiz_id}/{pytanie_id} musi mieć opcje A-D."
                )
            if poprawna not in opcje:
                raise ValueError(
                    f"Pytanie {quiz_id}/{pytanie_id} ma niepoprawną odpowiedź."
                )
            widziane_pytania.add(pytanie_id)
    return dane


def lista_quizow(sciezka: Path | None = None) -> list[dict]:
    """Krótka lista quizów dla panelu."""

    dane = wczytaj_quizy(sciezka)
    return [
        {
            "id": quiz["id"],
            "tytul": quiz["tytul"],
            "opis": quiz.get("opis", ""),
            "liczba_pytan": len(quiz["pytania"]),
        }
        for quiz in dane["quizy"]
    ]


def znajdz_quiz(quiz_id: str, sciezka: Path | None = None) -> dict | None:
    """Zwraca quiz po id albo None."""

    for quiz in wczytaj_quizy(sciezka)["quizy"]:
        if quiz["id"] == quiz_id:
            return quiz
    return None


def pytania_bez_odpowiedzi(quiz: dict) -> list[dict]:
    """Pytania dla klienta — bez pola ``poprawna`` i wyjaśnienia."""

    return [
        {
            "id": pytanie["id"],
            "pytanie": pytanie["pytanie"],
            "opcje": pytanie["opcje"],
        }
        for pytanie in quiz["pytania"]
    ]


def sprawdz_odpowiedz(
    quiz_id: str,
    pytanie_id: str,
    wybor: str,
    sciezka: Path | None = None,
) -> dict:
    """Sprawdza jedną odpowiedź i zwraca feedback."""

    quiz = znajdz_quiz(quiz_id, sciezka)
    if quiz is None:
        raise KeyError(f"Nie ma quizu „{quiz_id}”.")
    pytanie = next(
        (p for p in quiz["pytania"] if p["id"] == pytanie_id), None
    )
    if pytanie is None:
        raise KeyError(f"Nie ma pytania „{pytanie_id}” w quizie „{quiz_id}”.")
    wybor = str(wybor).strip().upper()
    if wybor not in pytanie["opcje"]:
        raise ValueError("Odpowiedź musi być jedną z opcji A, B, C, D.")
    poprawna = str(pytanie["poprawna"]).strip().upper()
    return {
        "ok": True,
        "poprawna": wybor == poprawna,
        "poprawna_odpowiedz": poprawna,
        "wyjasnienie": pytanie.get("wyjasnienie", ""),
    }


def _czysty_identyfikator(identyfikator: object) -> str:
    tekst = re.sub(r"\s+", " ", str(identyfikator or "")).strip()
    return tekst[:40]


def _czyste_bledy(bledy: object, quiz: dict) -> list[str]:
    """Zostawia tylko znane id pytań, bez powtórzeń i w kolejności quizu."""

    if bledy is None:
        return []
    if not isinstance(bledy, (list, tuple, set)):
        raise ValueError("Pole 'bledy' musi być listą identyfikatorów pytań.")
    podane = {str(pytanie).strip() for pytanie in bledy}
    kolejnosc = [pytanie["id"] for pytanie in quiz["pytania"]]
    return [pytanie_id for pytanie_id in kolejnosc if pytanie_id in podane]


def zapisz_wynik(
    quiz_id: str,
    wynik: int,
    total: int,
    identyfikator: str = "",
    sciezka: Path | None = None,
    *,
    bledy: list[str] | None = None,
) -> dict:
    """Dopisuje wynik do lokalnego JSONL i zwraca zapisany rekord.

    ``bledy`` to opcjonalna lista identyfikatorów pytań, na które uczeń
    odpowiedział źle. Służy nauczycielowi do znajdowania typowych błędów.
    """

    quiz = znajdz_quiz(quiz_id)
    if quiz is None:
        raise ValueError(f"Nie ma quizu „{quiz_id}”.")
    oczekiwany_total = len(quiz["pytania"])
    wynik = int(wynik)
    total = int(total)
    if total != oczekiwany_total:
        raise ValueError(
            f"Liczba pytań ({total}) nie zgadza się z quizem "
            f"({oczekiwany_total})."
        )
    if not 0 <= wynik <= total:
        raise ValueError("Wynik musi być w zakresie 0-total.")

    rekord = {
        "czas": datetime.now().isoformat(timespec="seconds"),
        "quiz": quiz_id,
        "wynik": wynik,
        "total": total,
        "procent": round(100.0 * wynik / total, 1),
        "identyfikator": _czysty_identyfikator(identyfikator),
        "bledy": _czyste_bledy(bledy, quiz),
    }
    cel = Path(sciezka or PLIK_WYNIKOW)
    cel.parent.mkdir(parents=True, exist_ok=True)
    with cel.open("a", encoding="utf-8") as plik:
        plik.write(json.dumps(rekord, ensure_ascii=False) + "\n")
    return rekord


def wczytaj_wyniki(sciezka: Path | None = None) -> list[dict]:
    """Czyta lokalny dziennik wyników; pomija uszkodzone linie."""

    sciezka = Path(sciezka or PLIK_WYNIKOW)
    if not sciezka.is_file():
        return []
    wyniki: list[dict] = []
    for linia in sciezka.read_text(encoding="utf-8").splitlines():
        if not linia.strip():
            continue
        try:
            dane = json.loads(linia)
        except json.JSONDecodeError:
            continue
        if isinstance(dane, dict):
            wyniki.append(dane)
    return wyniki


def eksport_csv(sciezka: Path | None = None) -> str:
    """Zwraca CSV z wynikami (nagłówek nawet przy braku danych)."""

    bufor = io.StringIO()
    zapis = csv.writer(bufor)
    zapis.writerow(
        ["czas", "quiz", "wynik", "total", "procent", "identyfikator", "bledy"]
    )
    for rekord in wczytaj_wyniki(sciezka):
        zapis.writerow(
            [
                rekord.get("czas", ""),
                rekord.get("quiz", ""),
                rekord.get("wynik", ""),
                rekord.get("total", ""),
                rekord.get("procent", ""),
                rekord.get("identyfikator", ""),
                ";".join(str(b) for b in rekord.get("bledy") or []),
            ]
        )
    return bufor.getvalue()
