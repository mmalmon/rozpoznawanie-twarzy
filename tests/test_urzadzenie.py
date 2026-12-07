"""Testy wyboru urządzenia (CPU/GPU) bez prawdziwej karty graficznej.

Monkeypatchujemy ``_gpu_jest_uzywalne``, więc testy są szybkie i działają
zarówno na maszynie z CUDA, jak i na czystym CPU w CI.
"""

from __future__ import annotations

import pytest
import torch

from common import model


def test_cpu_jest_zwracane_bez_sprawdzania_gpu(monkeypatch):
    def _nie_wolaj():
        raise AssertionError("Dla CPU nie wolno dotykać CUDA")

    monkeypatch.setattr(model, "_gpu_jest_uzywalne", _nie_wolaj)
    assert model.pobierz_urzadzenie("cpu") == torch.device("cpu")


def test_nieznane_urzadzenie_jest_odrzucane():
    with pytest.raises(ValueError, match="auto, cpu, gpu"):
        model.pobierz_urzadzenie("tpu")


def test_cuda_jest_aliasem_gpu(monkeypatch):
    monkeypatch.setattr(model, "_gpu_jest_uzywalne", lambda: (True, None))
    assert model.pobierz_urzadzenie("cuda") == torch.device("cuda")


def test_gpu_bez_cuda_konczy_sie_czytelnym_bledem(monkeypatch):
    monkeypatch.setattr(
        model, "_gpu_jest_uzywalne", lambda: (False, "nie wykryto GPU")
    )
    with pytest.raises(RuntimeError, match="Wybrano GPU"):
        model.pobierz_urzadzenie("gpu")


def test_gpu_ktore_nie_liczy_konczy_sie_bledem(monkeypatch):
    monkeypatch.setattr(
        model,
        "_gpu_jest_uzywalne",
        lambda: (False, "brak kernelow dla tej karty"),
    )
    with pytest.raises(RuntimeError, match="brak kernelow"):
        model.pobierz_urzadzenie("gpu")


def test_auto_wraca_na_cpu_bez_cuda(monkeypatch):
    monkeypatch.setattr(
        model, "_gpu_jest_uzywalne", lambda: (False, "nie wykryto GPU")
    )
    assert model.pobierz_urzadzenie("auto") == torch.device("cpu")


def test_auto_wybiera_dzialajace_gpu(monkeypatch):
    monkeypatch.setattr(model, "_gpu_jest_uzywalne", lambda: (True, None))
    assert model.pobierz_urzadzenie("auto") == torch.device("cuda")


def test_auto_jest_domyslne(monkeypatch):
    monkeypatch.setattr(model, "_gpu_jest_uzywalne", lambda: (False, "brak"))
    assert model.pobierz_urzadzenie() == torch.device("cpu")
