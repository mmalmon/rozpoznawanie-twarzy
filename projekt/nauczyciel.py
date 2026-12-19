"""Panel nauczyciela v1 - zbiorczy raport z quizów, laboratoriów i eksperymentów.

DLA NAUCZYCIELA: uruchom po lekcji albo po całym dziale::

    python -m projekt nauczyciel
    python -m projekt nauczyciel --md raport.md --csv oceny.csv --json raport.json

Raport czyta **lokalne** wyniki quizów (``data/quiz/wyniki.jsonl``), wyniki
sprawdzeń laboratoriów (``data/lab/wyniki.jsonl``) oraz dziennik eksperymentów
(``wyniki/runs/``). Nie wysyła nic do internetu. Identyfikator w quizie i
pseudonim w laboratorium są opcjonalne - jeśli uczeń ich nie podał, wynik
trafia do grupy ``(bez identyfikatora)``.

DLA UCZNIÓW: raport pokazuje, które pytania sprawiają najwięcej trudności i do
których laboratoriów warto wrócić. To wskazówka do powtórki, a nie ocena osoby.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Sequence

from common.eksperymenty import lista_runow
from common.quizy import PLIK_WYNIKOW, wczytaj_quizy, wczytaj_wyniki
from projekt import labs
from projekt.lms import bezpieczna_komorka, eksport_lms

BEZ_IDENTYFIKATORA = "(bez identyfikatora)"


def _nazwa_identyfikatora(wartosc: object) -> str:
    tekst = str(wartosc or "").strip()
    return tekst or BEZ_IDENTYFIKATORA


def _uczen_labu(wartosc: object) -> str:
    """Czyści pseudonim z JSONL: białe znaki (też newline) i długość."""

    tekst = " ".join(str(wartosc or "").split())
    return tekst[:40] or BEZ_IDENTYFIKATORA


def _klucz_kanoniczny(rekord: dict) -> str:
    """Stabilny klucz rekordu: ta sama treść niezależnie od kolejności pól."""

    return json.dumps(
        rekord, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )


def _rodzaj_rekordu(rekord: dict) -> str | None:
    """Klasyfikuje rekord JSONL: ``quiz``, ``lab`` albo ``None``.

    Rekord z polem ``quiz`` to wynik quizu, rekord z polem ``lab`` to wynik
    laboratorium. Inne rekordy (np. run eksperymentu) nie należą do raportu.
    """

    if str(rekord.get("quiz") or "").strip():
        return "quiz"
    if rekord.get("lab") is not None:
        return "lab"
    return None


def scalaj_katalogi(
    katalogi: Sequence[Path],
    wyniki: Sequence[dict] = (),
    laby: Sequence[dict] = (),
) -> tuple[list[dict], list[dict], dict]:
    """Scala wyniki z wielu komputerów i usuwa dokładne duplikaty.

    ``katalogi`` to foldery zebrane z pracowni. W każdym rekurencyjnie szukamy
    ``*.jsonl`` i klasyfikujemy rekordy po polach: ``quiz`` to wynik quizu,
    ``lab`` to wynik laboratorium. Rekordy dołączamy do bazowych list
    (``wyniki``/``laby``), więc ``--scal`` współpracuje z ``--wyniki``
    i ``--laby``. Uszkodzone linie i rekordy nieznanego typu są pomijane.

    Zwraca ``(wyniki_quizow, wyniki_labow, statystyki)``, gdzie statystyki mają
    liczbę plików, rekordów, duplikatów i pominiętych wpisów.
    """

    statystyki = {
        "pliki": 0,
        "rekordy": 0,
        "duplikaty": 0,
        "quizy": 0,
        "laby": 0,
        "pominiete": 0,
        "brak_katalogow": 0,
    }
    quizy: list[dict] = []
    laboratoria: list[dict] = []
    widziane: set[str] = set()
    widziane_pliki: set[Path] = set()

    def dodaj(rekord: dict, rodzaj: str) -> None:
        klucz = f"{rodzaj}:{_klucz_kanoniczny(rekord)}"
        if klucz in widziane:
            statystyki["duplikaty"] += 1
            return
        widziane.add(klucz)
        if rodzaj == "quiz":
            quizy.append(rekord)
        else:
            laboratoria.append(rekord)

    for rekord in wyniki:
        dodaj(dict(rekord), "quiz")
    for rekord in laby:
        dodaj(dict(rekord), "lab")

    for katalog in katalogi:
        katalog = Path(katalog)
        if not katalog.is_dir():
            print(
                f"[ostrzeżenie] Pomijam brak katalogu: {katalog}",
                file=sys.stderr,
            )
            statystyki["brak_katalogow"] += 1
            continue
        for plik in sorted(katalog.rglob("*.jsonl")):
            klucz_pliku = plik.resolve()
            if klucz_pliku in widziane_pliki:
                continue
            widziane_pliki.add(klucz_pliku)
            statystyki["pliki"] += 1
            try:
                zawartosc = plik.read_text(encoding="utf-8-sig")
            except (OSError, UnicodeDecodeError) as blad:
                print(
                    f"[ostrzeżenie] Nie można odczytać {plik}: {blad}",
                    file=sys.stderr,
                )
                continue
            for numer, linia in enumerate(zawartosc.splitlines(), start=1):
                if not linia.strip():
                    continue
                try:
                    dane = json.loads(linia)
                except json.JSONDecodeError as blad:
                    print(
                        f"[ostrzeżenie] Pomijam uszkodzoną linię {numer} "
                        f"w {plik}: {blad}",
                        file=sys.stderr,
                    )
                    statystyki["pominiete"] += 1
                    continue
                if not isinstance(dane, dict):
                    print(
                        f"[ostrzeżenie] Pomijam linię {numer} w {plik}: "
                        "to nie obiekt JSON",
                        file=sys.stderr,
                    )
                    statystyki["pominiete"] += 1
                    continue
                rodzaj = _rodzaj_rekordu(dane)
                if rodzaj is None:
                    statystyki["pominiete"] += 1
                    continue
                statystyki["rekordy"] += 1
                statystyki["quizy" if rodzaj == "quiz" else "laby"] += 1
                dodaj(dane, rodzaj)

    return quizy, laboratoria, statystyki


def ostrzezenia_identyfikatorow(identyfikatory: Sequence[str]) -> list[str]:
    """Ostrzega, gdy identyfikatory różnią się tylko literami/spacjami.

    Nie łączymy ich automatycznie: ``Ala`` i ``ala`` mogą być tą samą osobą,
    ale też różnymi uczniami. Decyzję zostawiamy nauczycielowi.
    """

    grupy: dict[str, set[str]] = defaultdict(set)
    for identyfikator in identyfikatory:
        tekst = str(identyfikator or "").strip()
        if not tekst or tekst == BEZ_IDENTYFIKATORA:
            continue
        grupy[" ".join(tekst.split()).casefold()].add(tekst)

    ostrzezenia: list[str] = []
    for warianty in sorted(grupy.values(), key=lambda grupa: sorted(grupa)):
        if len(warianty) < 2:
            continue
        opis = ", ".join(f"„{wariant}”" for wariant in sorted(warianty))
        ostrzezenia.append(
            f"Identyfikatory {opis} różnią się tylko wielkością liter lub "
            "spacjami - popraw dane, żeby wyniki trafiły do jednej osoby."
        )
    return ostrzezenia


def _escape_markdown(wartosc: object) -> str:
    """Jedna linia tekstu bezpieczna w tabeli Markdown.

    Najpierw zwija białe znaki, potem escapuje backslash i ``|``. Kolejność
    ma znaczenie: bez escapowania backslashu ``a\\|b`` rozbiłoby tabelę.
    """

    tekst = " ".join(str(wartosc or "").split())
    return tekst.replace("\\", "\\\\").replace("|", "\\|")


def _czy_ok(wartosc: object) -> bool:
    """Tylko prawdziwe ``True`` albo tekst „true” oznacza zaliczenie.

    Ręcznie edytowany JSONL może mieć ``"false"`` albo ``"tak"``; string
    ``"false"`` nie może zostać policzony jako sukces.
    """

    if wartosc is True:
        return True
    return isinstance(wartosc, str) and wartosc.strip().lower() == "true"


def _srednia(wartosci: Sequence[float]) -> float:
    return round(sum(wartosci) / len(wartosci), 1) if wartosci else 0.0


def _bank_quizow() -> dict[str, dict]:
    """Wczytuje bank quizów; brak pliku nie może wywalić raportu."""

    try:
        dane = wczytaj_quizy()
    except (OSError, ValueError):
        return {}
    return {quiz["id"]: quiz for quiz in dane.get("quizy", [])}


def _czas_wpisu(wartosc: object) -> datetime | None:
    """Parsuje znacznik czasu ISO; ``None``, gdy brakuje go lub jest błędny."""

    tekst = str(wartosc or "").strip()
    if not tekst:
        return None
    # Python 3.10 nie zna końcówki „Z” w fromisoformat.
    if tekst.endswith(("Z", "z")):
        tekst = tekst[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(tekst)
    except ValueError:
        return None


def _nowszy_wpis(stary: dict, nowy: dict) -> dict:
    """Zwraca nowszy z dwóch wpisów labu.

    Porównujemy ``czas`` (ISO). Gdy któregoś czasu brakuje lub jest
    niepoprawny, zostaje kolejność pliku: nowszy rekord wygrywa. Mieszanie
    czasu z offsetem i bez offsetu też kończy się fallbackiem, zamiast
    wyjątku ``TypeError``.
    """

    czas_nowy = _czas_wpisu(nowy.get("czas"))
    czas_stary = _czas_wpisu(stary.get("czas"))
    if czas_nowy is None or czas_stary is None:
        return nowy
    try:
        return nowy if czas_nowy >= czas_stary else stary
    except TypeError:
        return nowy


def _agreguj_laby(laby: Sequence[dict]) -> dict:
    """Grupuje wpisy labów per uczeń i per laboratorium.

    Dla każdej pary (uczeń, lab) zostaje **najnowszy** wpis według pola
    ``czas`` (przy braku/niepoprawnym czasie - ostatni w pliku), bo to on
    pokazuje aktualny stan po powtórzeniu ćwiczenia. Podsumowanie liczy, ile
    osób podeszło do danego labu i ile z nich zakończyło je wynikiem OK.
    """

    uczniowie: dict[str, dict[str, dict]] = defaultdict(dict)
    nazwy: dict[str, str] = {}
    for rekord in laby:
        try:
            numer = int(rekord.get("lab"))
        except (TypeError, ValueError):
            continue
        identyfikator = _uczen_labu(rekord.get("uczen"))
        klucz = str(numer)
        wpis = {
            "ok": _czy_ok(rekord.get("ok")),
            "czas": str(rekord.get("czas") or ""),
            "seed": rekord.get("seed"),
        }
        poprzedni = uczniowie[identyfikator].get(klucz)
        uczniowie[identyfikator][klucz] = (
            _nowszy_wpis(poprzedni, wpis) if poprzedni is not None else wpis
        )
        if rekord.get("nazwa"):
            nazwy[klucz] = str(rekord["nazwa"])

    podsumowanie: dict[str, dict] = {}
    for wpisy in uczniowie.values():
        for klucz, wpis in wpisy.items():
            stat = podsumowanie.setdefault(
                klucz,
                {
                    "nazwa": nazwy.get(klucz, f"Lab {klucz}"),
                    "liczba_osob": 0,
                    "liczba_ok": 0,
                },
            )
            stat["liczba_osob"] += 1
            if wpis["ok"]:
                stat["liczba_ok"] += 1

    return {
        "uczniowie": {
            identyfikator: dict(
                sorted(wpisy.items(), key=lambda element: int(element[0]))
            )
            for identyfikator, wpisy in sorted(uczniowie.items())
        },
        "podsumowanie": dict(
            sorted(podsumowanie.items(), key=lambda element: int(element[0]))
        ),
    }


def zbuduj_raport(
    wyniki: Sequence[dict],
    quizy: dict[str, dict] | None = None,
    runy: Sequence[dict] | None = None,
    top_bledow: int = 5,
    laby: Sequence[dict] | None = None,
) -> dict:
    """Agreguje wyniki quizów, laboratoriów i eksperymenty do jednego słownika."""

    quizy = quizy if quizy is not None else _bank_quizow()

    procenty_quiz: dict[str, list[float]] = defaultdict(list)
    procenty_osob: dict[str, list[float]] = defaultdict(list)
    procenty_osob_quiz: dict[str, dict[str, list[float]]] = defaultdict(
        lambda: defaultdict(list)
    )
    osoby_w_quizie: dict[str, set[str]] = defaultdict(set)
    bledy: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    rekordy_z_bledami: dict[str, int] = defaultdict(int)

    for rekord in wyniki:
        quiz_id = str(rekord.get("quiz", "")).strip()
        if not quiz_id:
            continue
        try:
            procent = float(rekord.get("procent", 0.0))
        except (TypeError, ValueError):
            continue
        identyfikator = _nazwa_identyfikatora(rekord.get("identyfikator"))
        procenty_quiz[quiz_id].append(procent)
        procenty_osob[identyfikator].append(procent)
        procenty_osob_quiz[identyfikator][quiz_id].append(procent)
        osoby_w_quizie[quiz_id].add(identyfikator)

        if "bledy" in rekord:
            rekordy_z_bledami[quiz_id] += 1
            for pytanie_id in rekord.get("bledy") or []:
                bledy[quiz_id][str(pytanie_id)] += 1

    quiz_stats: dict[str, dict] = {}
    for quiz_id, wartosci in sorted(procenty_quiz.items()):
        quiz = quizy.get(quiz_id, {})
        quiz_stats[quiz_id] = {
            "tytul": quiz.get("tytul", quiz_id),
            "liczba_wynikow": len(wartosci),
            "liczba_osob": len(osoby_w_quizie[quiz_id]),
            "sredni_procent": _srednia(wartosci),
            "min_procent": round(min(wartosci), 1),
            "max_procent": round(max(wartosci), 1),
        }

    osoby_stats = {
        identyfikator: {
            "liczba_wynikow": len(wartosci),
            "sredni_procent": _srednia(wartosci),
        }
        for identyfikator, wartosci in sorted(procenty_osob.items())
    }

    typowe_bledy: dict[str, list[dict]] = {}
    for quiz_id, liczniki in sorted(bledy.items()):
        quiz = quizy.get(quiz_id, {})
        tresci = {
            pytanie["id"]: pytanie.get("pytanie", "")
            for pytanie in quiz.get("pytania", [])
        }
        mianownik = max(1, rekordy_z_bledami[quiz_id])
        pozycje = [
            {
                "id": pytanie_id,
                "tresc": tresci.get(pytanie_id, pytanie_id),
                "liczba_bledow": liczba,
                "odsetek": round(100.0 * liczba / mianownik, 1),
            }
            for pytanie_id, liczba in liczniki.items()
        ]
        pozycje.sort(key=lambda pozycja: (-pozycja["liczba_bledow"], pozycja["id"]))
        typowe_bledy[quiz_id] = pozycje[:top_bledow]

    agregat = _agreguj_laby(laby) if laby else None
    # Union identyfikatorów quizu i pseudonimów z labów - jak w
    # ``lms.eksport_ocen_csv``, żeby uczeń widoczny tylko w labach też się liczył.
    identyfikatory_osob = {
        _nazwa_identyfikatora(r.get("identyfikator")) for r in wyniki
    }
    if agregat:
        identyfikatory_osob.update(agregat["uczniowie"])

    raport = {
        "wygenerowano": datetime.now().isoformat(timespec="seconds"),
        "liczba_wynikow": len(wyniki),
        "liczba_osob": len(identyfikatory_osob),
        "quizy": quiz_stats,
        "osoby": osoby_stats,
        "osoby_quizy": {
            identyfikator: {
                quiz_id: {
                    "liczba_wynikow": len(wartosci),
                    "sredni_procent": _srednia(wartosci),
                }
                for quiz_id, wartosci in sorted(quizy_osoby.items())
            }
            for identyfikator, quizy_osoby in sorted(procenty_osob_quiz.items())
        },
        "typowe_bledy": typowe_bledy,
        "runy": list(runy or []),
    }
    if agregat and agregat["uczniowie"]:
        raport["laby"] = agregat

    identyfikatory = list(osoby_stats)
    if agregat:
        identyfikatory.extend(agregat["uczniowie"])
    ostrzezenia = ostrzezenia_identyfikatorow(identyfikatory)
    if ostrzezenia:
        raport["ostrzezenia_identyfikatorow"] = ostrzezenia
    return raport


def _sekcja_labow(laby: dict) -> list[str]:
    """Tabela uczniów × laboratoria; pusta lista, gdy brak danych."""

    uczniowie = laby.get("uczniowie") or {}
    if not uczniowie:
        return []

    numery = sorted(
        {int(numer) for wpisy in uczniowie.values() for numer in wpisy}, key=int
    )
    linie = ["", "## Laboratoria", ""]
    naglowek = ["Uczeń", *(f"Lab {numer}" for numer in numery), "Zaliczone"]
    linie.append("| " + " | ".join(naglowek) + " |")
    linie.append(
        "| --- | " + " | ".join(":-:" for _ in numery) + " | ---: |"
    )
    for uczen, wpisy in uczniowie.items():
        komorki = []
        zaliczone = 0
        for numer in numery:
            wpis = wpisy.get(str(numer))
            if not wpis:
                komorki.append("-")
            elif wpis["ok"] is True:
                komorki.append("OK")
                zaliczone += 1
            else:
                komorki.append("X")
        nazwa = _escape_markdown(uczen)
        linie.append(f"| {nazwa} | " + " | ".join(komorki) + f" | {zaliczone} |")

    podsumowanie = laby.get("podsumowanie") or {}
    if podsumowanie:
        linie.extend(["", "Podsumowanie laboratoriów:", ""])
        for klucz, stat in podsumowanie.items():
            nazwa = _escape_markdown(stat.get("nazwa") or f"Lab {klucz}")
            linie.append(
                f"- Lab {klucz} ({nazwa}): {stat['liczba_osob']} osób, "
                f"{stat['liczba_ok']} OK"
            )
    return linie


def _sekcja_scalania(scalanie: dict) -> list[str]:
    """Krótkie podsumowanie scalania z wielu komputerów."""

    linie = [
        "",
        "## Scalanie z wielu komputerów",
        "",
        f"- Plików JSONL: **{scalanie.get('pliki', 0)}**",
        f"- Rekordów: **{scalanie.get('rekordy', 0)}** "
        f"(quizy: {scalanie.get('quizy', 0)}, "
        f"laboratoria: {scalanie.get('laby', 0)})",
        f"- Usuniętych duplikatów: **{scalanie.get('duplikaty', 0)}**",
    ]
    if scalanie.get("pominiete"):
        linie.append(f"- Pominiętych linii/rekordów: {scalanie['pominiete']}")
    if scalanie.get("brak_katalogow"):
        linie.append(
            f"- Brakujących katalogów: {scalanie['brak_katalogow']}"
        )
    return linie


def _sekcja_ostrzezen(ostrzezenia: Sequence[str]) -> list[str]:
    """Lista ostrzeżeń o identyfikatorach; pusta, gdy ich brak."""

    if not ostrzezenia:
        return []
    return [
        "",
        "## Ostrzeżenia o identyfikatorach",
        "",
        *(f"- {ostrzezenie}" for ostrzezenie in ostrzezenia),
    ]


def formatuj_markdown(raport: dict) -> str:
    """Buduje czytelny raport Markdown dla nauczyciela."""

    linie = [
        "# Panel nauczyciela - raport",
        "",
        f"Wygenerowano: {raport['wygenerowano']}",
        "",
        f"- Wyników quizów: **{raport['liczba_wynikow']}**",
        f"- Uczestników (identyfikatorów): **{raport['liczba_osob']}**",
        f"- Zapisanych eksperymentów: **{len(raport['runy'])}**",
        "",
        "## Quizy",
        "",
    ]
    if raport["quizy"]:
        linie.extend(
            [
                "| Quiz | Wyniki | Osoby | Średni % | Min % | Max % |",
                "| --- | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for quiz_id, stat in raport["quizy"].items():
            linie.append(
                f"| {stat['tytul']} | {stat['liczba_wynikow']} | "
                f"{stat['liczba_osob']} | {stat['sredni_procent']:.1f} | "
                f"{stat['min_procent']:.1f} | {stat['max_procent']:.1f} |"
            )
    else:
        linie.append("Brak zapisanych wyników quizów.")

    linie.extend(["", "## Uczestnicy", ""])
    if raport["osoby"]:
        linie.extend(
            [
                "| Identyfikator | Wyniki | Średni % |",
                "| --- | ---: | ---: |",
            ]
        )
        for identyfikator, stat in raport["osoby"].items():
            linie.append(
                f"| {_escape_markdown(identyfikator)} | {stat['liczba_wynikow']} | "
                f"{stat['sredni_procent']:.1f} |"
            )
    else:
        linie.append("Brak danych o uczestnikach.")

    linie.extend(["", "## Typowe błędy", ""])
    if raport["typowe_bledy"]:
        for quiz_id, pozycje in raport["typowe_bledy"].items():
            tytul = raport["quizy"].get(quiz_id, {}).get("tytul", quiz_id)
            linie.extend(
                [
                    f"### {_escape_markdown(tytul)}",
                    "",
                    "| Pytanie | Błędne odpowiedzi | Odsetek |",
                    "| --- | ---: | ---: |",
                ]
            )
            for pozycja in pozycje:
                tresc = _escape_markdown(pozycja["tresc"])
                linie.append(
                    f"| {tresc} | {pozycja['liczba_bledow']} | "
                    f"{pozycja['odsetek']:.1f}% |"
                )
            linie.append("")
    else:
        linie.append(
            "Brak danych o błędach. Nowe wyniki zapisują identyfikatory "
            "błędnych pytań."
        )

    linie.extend(["", "## Eksperymenty", ""])
    if raport["runy"]:
        linie.extend(
            [
                "| Run | Data | Commit |",
                "| --- | --- | --- |",
            ]
        )
        for run in raport["runy"][-10:]:
            linie.append(
                f"| {run.get('nazwa', run.get('id', ''))} | "
                f"{run.get('czas', '')} | {run.get('git_commit') or '-'} |"
            )
    else:
        linie.append("Brak zapisanych eksperymentów.")

    linie.extend(_sekcja_labow(raport.get("laby") or {}))
    if raport.get("scalanie"):
        linie.extend(_sekcja_scalania(raport["scalanie"]))
    linie.extend(
        _sekcja_ostrzezen(raport.get("ostrzezenia_identyfikatorow") or [])
    )

    linie.extend(
        [
            "",
            "## Prywatność",
            "",
            "Raport powstał lokalnie z plików `data/quiz/`, `data/lab/` i `wyniki/runs/`.",
            "Identyfikator w quizie i pseudonim w laboratorium są opcjonalne.",
            "Nie publikuj raportu z imionami uczniów bez zgody i nie dodawaj go",
            "do repozytorium.",
            "",
        ]
    )
    return "\n".join(linie)


def eksport_csv(raport: dict) -> str:
    """CSV: średni wynik uczestnika w każdym quizie."""

    bufor = io.StringIO()
    zapis = csv.writer(bufor)
    zapis.writerow(["identyfikator", "quiz", "liczba_wynikow", "sredni_procent"])
    for identyfikator, quizy in raport.get("osoby_quizy", {}).items():
        for quiz_id, stat in quizy.items():
            zapis.writerow(
                [
                    bezpieczna_komorka(identyfikator),
                    bezpieczna_komorka(quiz_id),
                    stat["liczba_wynikow"],
                    stat["sredni_procent"],
                ]
            )
    return bufor.getvalue()


def uruchom_nauczyciel(argv: Sequence[str] | None = None) -> int:
    """CLI: ``python -m projekt nauczyciel``."""

    parser = argparse.ArgumentParser(
        prog="python -m projekt nauczyciel",
        description="Zbiorczy raport z quizów i dziennika eksperymentów.",
    )
    parser.add_argument(
        "--wyniki",
        default=str(PLIK_WYNIKOW),
        help="Plik JSONL z wynikami quizów (domyślnie data/quiz/wyniki.jsonl).",
    )
    parser.add_argument(
        "--laby",
        default=str(labs.PLIK_WYNIKOW),
        help="Plik JSONL z wynikami laboratoriów (domyślnie data/lab/wyniki.jsonl).",
    )
    parser.add_argument(
        "--scal",
        action="append",
        default=[],
        metavar="KATALOG",
        help=(
            "Scal wyniki z katalogu (rekurencyjnie *.jsonl). Opcję można "
            "powtórzyć, np. --scal pendrive1 --scal pendrive2."
        ),
    )
    parser.add_argument("--json", dest="plik_json", help="Zapisz raport JSON.")
    parser.add_argument("--md", dest="plik_md", help="Zapisz raport Markdown.")
    parser.add_argument("--csv", dest="plik_csv", help="Zapisz podsumowanie CSV.")
    parser.add_argument(
        "--lms-csv",
        dest="plik_lms_csv",
        help="Zapisz szeroki CSV ocen do importu w LMS (jeden wiersz = uczeń).",
    )
    parser.add_argument(
        "--lms-scorm",
        dest="plik_lms_scorm",
        help="Zapisz pakiet SCORM 1.2 (ZIP) z raportem informacyjnym.",
    )
    parser.add_argument(
        "--bez-runow",
        action="store_true",
        help="Pomiń dziennik eksperymentów.",
    )
    parser.add_argument(
        "--bez-labow",
        action="store_true",
        help="Pomiń wyniki sprawdzeń laboratoriów.",
    )
    parser.add_argument(
        "--top", type=int, default=5, help="Ile typowych błędów pokazać."
    )
    argumenty = parser.parse_args(list(argv) if argv is not None else None)

    try:
        wyniki = wczytaj_wyniki(Path(argumenty.wyniki))
    except OSError as blad:
        print(f"[błąd] Nie można odczytać wyników: {blad}")
        return 1

    runy = [] if argumenty.bez_runow else lista_runow()
    laby: list[dict] = []
    if not argumenty.bez_labow:
        laby = labs.wczytaj_wyniki(Path(argumenty.laby))

    scalanie: dict | None = None
    if argumenty.scal:
        wyniki, laby, scalanie = scalaj_katalogi(
            [Path(katalog) for katalog in argumenty.scal], wyniki, laby
        )
        if argumenty.bez_labow:
            laby = []
        print(
            "[nauczyciel] Scalono "
            f"{scalanie['pliki']} plik(ów): "
            f"{scalanie['rekordy']} rekordów "
            f"(quizy: {scalanie['quizy']}, laboratoria: {scalanie['laby']}), "
            f"usunięto duplikatów: {scalanie['duplikaty']}.",
            file=sys.stderr,
        )

    raport = zbuduj_raport(
        wyniki,
        runy=runy,
        top_bledow=max(1, argumenty.top),
        laby=laby,
    )
    if scalanie is not None:
        raport["scalanie"] = scalanie
    markdown = formatuj_markdown(raport)

    if argumenty.plik_md:
        cel_md = Path(argumenty.plik_md)
        cel_md.parent.mkdir(parents=True, exist_ok=True)
        cel_md.write_text(markdown, encoding="utf-8")
        print(f"[nauczyciel] Zapisano Markdown: {cel_md}")
    if argumenty.plik_json:
        cel_json = Path(argumenty.plik_json)
        cel_json.parent.mkdir(parents=True, exist_ok=True)
        cel_json.write_text(
            json.dumps(raport, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"[nauczyciel] Zapisano JSON: {cel_json}")
    if argumenty.plik_csv:
        cel_csv = Path(argumenty.plik_csv)
        cel_csv.parent.mkdir(parents=True, exist_ok=True)
        cel_csv.write_text(eksport_csv(raport), encoding="utf-8", newline="")
        print(f"[nauczyciel] Zapisano CSV: {cel_csv}")

    for komunikat in eksport_lms(
        raport,
        Path(argumenty.plik_lms_csv) if argumenty.plik_lms_csv else None,
        Path(argumenty.plik_lms_scorm) if argumenty.plik_lms_scorm else None,
    ):
        print(komunikat)

    if not (
        argumenty.plik_md
        or argumenty.plik_json
        or argumenty.plik_csv
        or argumenty.plik_lms_csv
        or argumenty.plik_lms_scorm
    ):
        print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(uruchom_nauczyciel())
