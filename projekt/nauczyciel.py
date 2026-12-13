"""Panel nauczyciela v1 - zbiorczy raport z quizów i eksperymentów.

DLA NAUCZYCIELA: uruchom po lekcji albo po całym dziale::

    python -m projekt nauczyciel
    python -m projekt nauczyciel --md raport.md --csv oceny.csv --json raport.json

Raport czyta **lokalne** wyniki quizów (``data/quiz/wyniki.jsonl``) oraz
dziennik eksperymentów (``wyniki/runs/``). Nie wysyła nic do internetu.
Identyfikator w quizie jest opcjonalny - jeśli uczeń go nie podał, wynik
trafia do grupy ``(bez identyfikatora)``.

DLA UCZNIÓW: raport pokazuje, które pytania sprawiają najwięcej trudności.
To wskazówka do powtórki, a nie ocena osoby.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Sequence

from common.eksperymenty import lista_runow
from common.quizy import PLIK_WYNIKOW, wczytaj_quizy, wczytaj_wyniki
from projekt.lms import eksport_lms

BEZ_IDENTYFIKATORA = "(bez identyfikatora)"


def _nazwa_identyfikatora(wartosc: object) -> str:
    tekst = str(wartosc or "").strip()
    return tekst or BEZ_IDENTYFIKATORA


def _srednia(wartosci: Sequence[float]) -> float:
    return round(sum(wartosci) / len(wartosci), 1) if wartosci else 0.0


def _bank_quizow() -> dict[str, dict]:
    """Wczytuje bank quizów; brak pliku nie może wywalić raportu."""

    try:
        dane = wczytaj_quizy()
    except (OSError, ValueError):
        return {}
    return {quiz["id"]: quiz for quiz in dane.get("quizy", [])}


def zbuduj_raport(
    wyniki: Sequence[dict],
    quizy: dict[str, dict] | None = None,
    runy: Sequence[dict] | None = None,
    top_bledow: int = 5,
) -> dict:
    """Agreguje wyniki quizów i eksperymenty do jednego słownika."""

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

    return {
        "wygenerowano": datetime.now().isoformat(timespec="seconds"),
        "liczba_wynikow": len(wyniki),
        "liczba_osob": len(
            {_nazwa_identyfikatora(r.get("identyfikator")) for r in wyniki}
        ),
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
                f"| {identyfikator} | {stat['liczba_wynikow']} | "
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
                    f"### {tytul}",
                    "",
                    "| Pytanie | Błędne odpowiedzi | Odsetek |",
                    "| --- | ---: | ---: |",
                ]
            )
            for pozycja in pozycje:
                tresc = pozycja["tresc"].replace("|", "\\|")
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

    linie.extend(
        [
            "",
            "## Prywatność",
            "",
            "Raport powstał lokalnie z plików `data/quiz/` i `wyniki/runs/`.",
            "Identyfikator w quizie jest opcjonalny. Nie publikuj raportu z",
            "imionami uczniów bez zgody i nie dodawaj go do repozytorium.",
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
                    identyfikator,
                    quiz_id,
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
        "--top", type=int, default=5, help="Ile typowych błędów pokazać."
    )
    argumenty = parser.parse_args(list(argv) if argv is not None else None)

    try:
        wyniki = wczytaj_wyniki(Path(argumenty.wyniki))
    except OSError as blad:
        print(f"[błąd] Nie można odczytać wyników: {blad}")
        return 1

    runy = [] if argumenty.bez_runow else lista_runow()
    raport = zbuduj_raport(wyniki, runy=runy, top_bledow=max(1, argumenty.top))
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
