"""Testy lekkiego watchdoga zasobów (bez API i bez zabijania procesów)."""

from __future__ import annotations

import importlib.util
import time
from pathlib import Path

import pytest

KORZEN = Path(__file__).resolve().parents[1]
SCIEZKA = KORZEN / "scripts" / "watchdog.py"


def _modul():
    spec = importlib.util.spec_from_file_location("watchdog_testowy", SCIEZKA)
    assert spec is not None and spec.loader is not None
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def test_dozwolone_dlugotrwale_zadania():
    w = _modul()
    assert w._dozwolona("python 03_trenowanie_modelu.py")
    assert w._dozwolona("python -m pytest -q")
    assert w._dozwolona("python scripts/watchdog.py --yes")


def test_nieznana_komenda_nie_jest_dozwolona():
    w = _modul()
    assert not w._dozwolona('powershell -Command "Start-Sleep -Seconds 600"')
    assert not w._dozwolona("python -c \"import time; time.sleep(3600)\"")


def test_wiek_bez_czasu_startu():
    w = _modul()
    assert w._wiek_s(None) == 0.0
    assert w._wiek_s(0) == 0.0


def test_wiek_liczony_od_startu():
    w = _modul()
    start = int((time.time() - 10) * 1000)
    assert 9.0 <= w._wiek_s(start) <= 12.0


def test_idle_gdy_brak_cpu_i_wyjscia(monkeypatch):
    w = _modul()
    monkeypatch.setattr(w, "_cpu_czas", lambda pid: 1.0)
    monkeypatch.setattr(w, "_rozmiar_pliku", lambda plik: 100)
    monkeypatch.setattr(w.time, "sleep", lambda sekundy: None)
    bezczynny, powod = w._idle(1234, "plik.out", 5.0)
    assert bezczynny is True
    assert "brak" in powod


def test_nie_idle_gdy_cpu_rosnie(monkeypatch):
    w = _modul()
    wartosci = iter([1.0, 2.0])
    monkeypatch.setattr(w, "_cpu_czas", lambda pid: next(wartosci))
    monkeypatch.setattr(w, "_rozmiar_pliku", lambda plik: 100)
    monkeypatch.setattr(w.time, "sleep", lambda sekundy: None)
    bezczynny, powod = w._idle(1234, "plik.out", 5.0)
    assert bezczynny is False
    assert "CPU" in powod


def test_nie_idle_gdy_wyjscie_rosnie(monkeypatch):
    w = _modul()
    wartosci = iter([100, 200])
    monkeypatch.setattr(w, "_cpu_czas", lambda pid: 1.0)
    monkeypatch.setattr(w, "_rozmiar_pliku", lambda plik: next(wartosci))
    monkeypatch.setattr(w.time, "sleep", lambda sekundy: None)
    bezczynny, powod = w._idle(1234, "plik.out", 5.0)
    assert bezczynny is False
    assert "wyj" in powod


def test_idle_gdy_proces_nie_istnieje(monkeypatch):
    w = _modul()
    monkeypatch.setattr(w, "_cpu_czas", lambda pid: None)
    monkeypatch.setattr(w, "_rozmiar_pliku", lambda plik: None)
    monkeypatch.setattr(w.time, "sleep", lambda sekundy: None)
    bezczynny, powod = w._idle(1234, None, 5.0)
    assert bezczynny is True
    assert "nie istnieje" in powod


def test_rozmiar_pliku(tmp_path):
    w = _modul()
    plik = tmp_path / "wyjscie.txt"
    plik.write_text("abc", encoding="utf-8")
    assert w._rozmiar_pliku(str(plik)) == 3
    assert w._rozmiar_pliku(None) is None
    assert w._rozmiar_pliku(str(tmp_path / "brak.txt")) is None
