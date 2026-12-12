"""Testy CLI ``python -m projekt runs``."""

from __future__ import annotations

import json

from common import eksperymenty as dziennik
from projekt import runs


def _utworz_run(folder, ident: str, accuracy: float) -> None:
    katalog = folder / ident
    katalog.mkdir(parents=True)
    (katalog / "run.json").write_text(
        json.dumps(
            {
                "id": ident,
                "czas": "2026-01-01T10:00:00",
                "nazwa": ident,
                "metryki": {"accuracy": accuracy},
            }
        ),
        encoding="utf-8",
    )


def test_runs_list(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(dziennik, "FOLDER_RUNOW", tmp_path)
    _utworz_run(tmp_path, "run_a", 0.8)
    assert runs.uruchom_runs(["list"]) == 0
    wyjscie = capsys.readouterr().out
    assert "run_a" in wyjscie
    assert "accuracy=0.8" in wyjscie


def test_runs_show_brak(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(dziennik, "FOLDER_RUNOW", tmp_path)
    assert runs.uruchom_runs(["show", "brak"]) == 1
    assert "Brak runa" in capsys.readouterr().out


def test_runs_compare(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(dziennik, "FOLDER_RUNOW", tmp_path)
    _utworz_run(tmp_path, "run_a", 0.8)
    _utworz_run(tmp_path, "run_b", 0.9)
    assert runs.uruchom_runs(["compare", "run_a", "run_b"]) == 0
    wyjscie = capsys.readouterr().out
    assert "accuracy" in wyjscie
    assert "0.8" in wyjscie and "0.9" in wyjscie
