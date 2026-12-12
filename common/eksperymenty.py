"""Dziennik eksperymentów: zapis, lista i porównanie uruchomień.

DLA UCZNIÓW: eksperyment bez zapisu jest jak doświadczenie bez notatki.
Ten moduł zapisuje konfigurację, metryki, wersję kodu (commit Git) i artefakty
(JSON, PNG) do katalogu ``wyniki/runs/<id>/``.

DLA NAUCZYCIELA: dzięki temu można porównać dwa warianty (np. różny seed,
liczbę zdjęć albo model) i sprawdzić, czy różnica nie jest przypadkiem.

Katalog ``wyniki/`` jest ignorowany przez Git — to lokalne wyniki, nie dane
osobowe i nie modele.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

KORZEN = Path(__file__).resolve().parent.parent
FOLDER_RUNOW = KORZEN / "wyniki" / "runs"
WERSJA = 1


def _slug(nazwa: str) -> str:
    """Bezpieczny fragment nazwy katalogu."""

    tekst = re.sub(r"[^a-zA-Z0-9_-]+", "_", nazwa.strip().lower()).strip("_")
    return tekst or "run"


def _git_commit() -> str | None:
    """Krótki hash commita, jeśli jesteśmy w repozytorium Git."""

    try:
        wynik = subprocess.run(
            ["git", "-c", "safe.directory=*", "rev-parse", "--short", "HEAD"],
            cwd=str(KORZEN),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if wynik.returncode != 0:
        return None
    return wynik.stdout.strip() or None


def _json_bezpieczny(dane: Any) -> Any:
    """Zamienia Path i inne typy na JSON-owalne, zachowując strukturę."""

    if isinstance(dane, Path):
        return str(dane)
    if isinstance(dane, dict):
        return {str(klucz): _json_bezpieczny(wartosc) for klucz, wartosc in dane.items()}
    if isinstance(dane, (list, tuple)):
        return [_json_bezpieczny(wartosc) for wartosc in dane]
    if isinstance(dane, (str, int, float, bool)) or dane is None:
        return dane
    return str(dane)


def zapisz_run(
    nazwa: str,
    konfiguracja: dict | None = None,
    metryki: dict | None = None,
    artefakty: list[Path] | None = None,
    notatki: str = "",
    folder: Path | None = None,
) -> Path:
    """Zapisuje jeden eksperyment i zwraca katalog runu."""

    folder = Path(folder or FOLDER_RUNOW)
    folder.mkdir(parents=True, exist_ok=True)
    znacznik = datetime.now().strftime("%Y%m%d_%H%M%S")
    bazowy = f"{znacznik}_{_slug(nazwa)}"
    cel = folder / bazowy
    numer = 2
    while cel.exists():
        cel = folder / f"{bazowy}_{numer}"
        numer += 1
    cel.mkdir(parents=True)

    skopiowane: list[str] = []
    for artefakt in artefakty or []:
        zrodlo = Path(artefakt)
        if not zrodlo.is_file():
            continue
        celownik = cel / zrodlo.name
        if zrodlo.resolve() == celownik.resolve():
            continue
        shutil.copy2(zrodlo, celownik)
        skopiowane.append(celownik.name)

    run = {
        "wersja": WERSJA,
        "id": cel.name,
        "nazwa": nazwa,
        "czas": datetime.now().isoformat(timespec="seconds"),
        "git_commit": _git_commit(),
        "konfiguracja": _json_bezpieczny(konfiguracja or {}),
        "metryki": _json_bezpieczny(metryki or {}),
        "artefakty": sorted(skopiowane),
        "notatki": notatki,
    }
    (cel / "run.json").write_text(
        json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return cel


def lista_runow(folder: Path | None = None) -> list[dict]:
    """Zwraca runy od najnowszego; uszkodzone wpisy pomija."""

    folder = Path(folder or FOLDER_RUNOW)
    if not folder.is_dir():
        return []
    runy: list[dict] = []
    for plik in folder.glob("*/run.json"):
        try:
            dane = json.loads(plik.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(dane, dict):
            dane.setdefault("id", plik.parent.name)
            runy.append(dane)
    return sorted(runy, key=lambda run: str(run.get("czas", "")), reverse=True)


def wczytaj_run(run_id: str, folder: Path | None = None) -> dict:
    """Wczytuje run po identyfikatorze (nazwie katalogu)."""

    folder = Path(folder or FOLDER_RUNOW)
    plik = folder / str(run_id) / "run.json"
    if not plik.is_file():
        raise FileNotFoundError(f"Brak runa „{run_id}” w {folder}.")
    return json.loads(plik.read_text(encoding="utf-8"))


def _skrot(wartosc: Any, maks: int = 70) -> str:
    tekst = (
        json.dumps(wartosc, ensure_ascii=False)
        if isinstance(wartosc, (dict, list))
        else str(wartosc)
    )
    return tekst if len(tekst) <= maks else tekst[: maks - 3] + "..."


def formatuj_liste(runy: list[dict]) -> str:
    """Czytelna tabela runów (ID, data, nazwa, najważniejsze metryki)."""

    if not runy:
        return (
            "Brak zapisanych eksperymentów. Uruchom laboratorium z flagą "
            "`--zapisz-run` albo `python -m projekt demo`."
        )
    linie = ["ID | CZAS | NAZWA | METRYKI", "-" * 96]
    klucze = (
        "accuracy",
        "test_accuracy",
        "accuracy_1nn_loo",
        "f1_okulary",
        "liczba_pomylek",
    )
    for run in runy:
        metryki = run.get("metryki") or {}
        wybrane = [
            f"{klucz}={metryki[klucz]}" for klucz in klucze if klucz in metryki
        ]
        linie.append(
            f"{run.get('id')} | {run.get('czas')} | {run.get('nazwa')} | "
            f"{', '.join(wybrane) or _skrot(metryki)}"
        )
    return "\n".join(linie)


def formatuj_run(run: dict) -> str:
    """Szczegóły jednego runu."""

    linie = [
        f"ID: {run.get('id')}",
        f"Nazwa: {run.get('nazwa')}",
        f"Czas: {run.get('czas')}",
        f"Commit: {run.get('git_commit') or '-'}",
        "",
        "Konfiguracja:",
        json.dumps(run.get("konfiguracja") or {}, ensure_ascii=False, indent=2),
        "",
        "Metryki:",
        json.dumps(run.get("metryki") or {}, ensure_ascii=False, indent=2),
    ]
    if run.get("artefakty"):
        linie.extend(["", "Artefakty: " + ", ".join(run["artefakty"])])
    if run.get("notatki"):
        linie.extend(["", "Notatki: " + str(run["notatki"])])
    return "\n".join(linie)


def formatuj_porownanie(runy: list[dict]) -> str:
    """Tabela metryk: wiersze = metryki, kolumny = runy."""

    if len(runy) < 2:
        return "Do porównania potrzebne są co najmniej dwa runy."
    klucze = sorted(
        {klucz for run in runy for klucz in (run.get("metryki") or {})}
    )
    naglowek = ["Metryka"] + [str(run.get("id")) for run in runy]
    linie = [" | ".join(naglowek), "-" * max(20, len(" | ".join(naglowek)))]
    for klucz in klucze:
        wartosci = [
            str((run.get("metryki") or {}).get(klucz, "-")) for run in runy
        ]
        linie.append(" | ".join([klucz] + wartosci))
    return "\n".join(linie)
