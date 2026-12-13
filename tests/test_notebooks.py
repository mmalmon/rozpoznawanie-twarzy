"""Testy notebooków laboratoryjnych (B2).

Sprawdzamy dwie rzeczy:

1. **Struktura** — każdy notebook ma cele, zadania, asercje i kod bez magii
   Jupytera, której nie umiemy uruchomić w CI.
2. **Wykonanie** — kod wszystkich komórek działa na małym, syntetycznym
   sandboxie. Dzięki temu notebook nie psuje się po cichu, gdy zmieni się
   wspólny moduł.
"""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("MPLBACKEND", "Agg")

from common.sandbox import generuj_twarze  # noqa: E402 - backend musi być pierwszy

KORZEN = Path(__file__).resolve().parents[1]
FOLDER = KORZEN / "notebooks"
NOTEBOOKI = sorted(FOLDER.glob("*.ipynb"))


@pytest.fixture(scope="module")
def dane_notebookow(tmp_path_factory):
    """Jeden mały sandbox dla wszystkich notebooków (szybko i bez sieci)."""

    katalog = tmp_path_factory.mktemp("notebooki") / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=3, zdjec_na_osobe=8, seed=42, rozmiar=96
    )
    return katalog


def _wczytaj(sciezka: Path) -> dict:
    return json.loads(sciezka.read_text(encoding="utf-8"))


def _komorki_kodu(notebook: dict) -> list[str]:
    return [
        "".join(komorka["source"])
        for komorka in notebook["cells"]
        if komorka["cell_type"] == "code"
    ]


def test_jest_szesc_notebookow():
    assert len(NOTEBOOKI) >= 6, [sciezka.name for sciezka in NOTEBOOKI]


@pytest.mark.parametrize("sciezka", NOTEBOOKI, ids=lambda p: p.stem)
def test_notebook_ma_strukture(sciezka):
    notebook = _wczytaj(sciezka)
    assert notebook["nbformat"] == 4

    tekst_markdown = "\n".join(
        "".join(komorka["source"])
        for komorka in notebook["cells"]
        if komorka["cell_type"] == "markdown"
    ).lower()
    for slowo in ("cel", "zadani", "asercj"):
        assert slowo in tekst_markdown, f"{sciezka.name}: brak „{slowo}”"

    komorki = _komorki_kodu(notebook)
    assert len(komorki) >= 4, f"{sciezka.name}: za mało komórek kodu"

    liczba_assertow = 0
    for kod in komorki:
        for linia in kod.splitlines():
            czysta = linia.strip()
            assert not czysta.startswith("!"), f"{sciezka.name}: komenda shell"
            assert not czysta.startswith("%"), f"{sciezka.name}: magia Jupytera"
        drzewo = ast.parse(kod)
        liczba_assertow += sum(
            isinstance(węzeł, ast.Assert) for węzeł in ast.walk(drzewo)
        )
    assert liczba_assertow >= 3, f"{sciezka.name}: za mało asercji"


@pytest.mark.parametrize("sciezka", NOTEBOOKI, ids=lambda p: p.stem)
def test_notebook_wykonuje_sie(sciezka, dane_notebookow, monkeypatch, capsys):
    monkeypatch.setenv("PROJEKT_DANE", str(dane_notebookow))
    notebook = _wczytaj(sciezka)
    przestrzen: dict[str, object] = {
        "__name__": "__notebook__",
        "__file__": str(sciezka),
    }

    for numer, kod in enumerate(_komorki_kodu(notebook), start=1):
        if not kod.strip():
            continue
        nazwa = f"{sciezka.name}:komorka{numer}"
        exec(compile(kod, nazwa, "exec"), przestrzen)  # noqa: S102 - test kontroluje kod

    capsys.readouterr()
    try:
        import matplotlib.pyplot as plt

        plt.close("all")
    except Exception:
        pass
