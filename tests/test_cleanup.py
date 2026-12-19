"""Testy bezpiecznego czyszczenia danych po lekcji (A3)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from projekt import cleanup, cli


def _przygotuj(tmp_path: Path) -> Path:
    """Tworzy mini-projekt z danymi, modelami, logami i .gitkeep."""

    for wzgledna in (
        "data/raw/ala",
        "data/raw_test/ala",
        "data/processed/train/ala",
        "data/liveness/zywe",
        "data/sandbox/raw",
        "data/rejestr",
        "data/quiz",
        "models/xai",
        "logs",
        "wyniki/runs/20260101_test",
        "common/modele",
    ):
        (tmp_path / wzgledna).mkdir(parents=True, exist_ok=True)

    (tmp_path / "data/raw/ala/0000.jpg").write_bytes(b"x" * 10)
    (tmp_path / "data/raw/.gitkeep").write_text("", encoding="utf-8")
    (tmp_path / "data/raw_test/ala/0000.jpg").write_bytes(b"x" * 10)
    (tmp_path / "data/processed/train/ala/0000.jpg").write_bytes(b"x" * 10)
    (tmp_path / "data/liveness/zywe/0000.jpg").write_bytes(b"x" * 10)
    (tmp_path / "data/sandbox/raw/0000.png").write_bytes(b"x" * 10)
    (tmp_path / "data/rejestr/rejestr.db").write_bytes(b"x" * 10)
    (tmp_path / "data/rejestr/audyt_dostepu.db").write_bytes(b"x" * 10)
    (tmp_path / "data/rejestr/.gitkeep").write_text("", encoding="utf-8")
    (tmp_path / "data/quiz/wyniki.jsonl").write_text("{}\n", encoding="utf-8")
    (tmp_path / "models/wzorce_osob.json").write_text("{}", encoding="utf-8")
    (tmp_path / "models/xai/mapa.png").write_bytes(b"x" * 10)
    (tmp_path / "models/.gitkeep").write_text("", encoding="utf-8")
    (tmp_path / "logs/watchdog.log").write_text("log", encoding="utf-8")
    (tmp_path / "wyniki/runs/20260101_test/run.json").write_text(
        "{}", encoding="utf-8"
    )
    (tmp_path / "common/modele/model.onnx").write_bytes(b"x" * 10)

    # Pliki, których cleanup nie może ruszyć.
    (tmp_path / "README.md").write_text("dokumentacja", encoding="utf-8")
    (tmp_path / "dane_osob.py").write_text("kod", encoding="utf-8")
    return tmp_path


def test_zbiera_tylko_znane_cele(tmp_path):
    korzen = _przygotuj(tmp_path)
    cele = cleanup.zbierz_cele(korzen)
    sciezki = {cel.sciezka.relative_to(korzen).as_posix() for cel in cele}
    assert "data/raw" in sciezki
    assert "models" in sciezki
    assert "logs" in sciezki
    assert "wyniki" in sciezki
    assert "data/rejestr/rejestr.db" in sciezki
    assert "data/quiz/wyniki.jsonl" in sciezki
    assert "common/modele" not in sciezki


def test_podsumowanie_liczy_pliki_i_bajty(tmp_path):
    korzen = _przygotuj(tmp_path)
    raport = cleanup.podsumuj(cleanup.zbierz_cele(korzen))
    assert raport["plikow"] == 12
    assert raport["bajtow"] == 91
    assert any(
        pozycja["etykieta"] == "zdjęcia osób" for pozycja in raport["pozycje"]
    )


def test_dry_run_nic_nie_usowa(tmp_path, capsys):
    korzen = _przygotuj(tmp_path)
    assert cleanup.uruchom_cleanup([], korzen=korzen) == 0
    assert "podgląd" in capsys.readouterr().out
    assert (korzen / "data/raw/ala/0000.jpg").is_file()


def test_yes_usowa_dane_ale_zostawia_gitkeep(tmp_path, capsys):
    korzen = _przygotuj(tmp_path)
    assert cleanup.uruchom_cleanup(["--yes"], korzen=korzen) == 0
    wyjscie = capsys.readouterr().out
    assert "[ok]" in wyjscie
    assert not (korzen / "data/raw/ala").exists()
    assert (korzen / "data/raw/.gitkeep").is_file()
    assert not (korzen / "models/wzorce_osob.json").exists()
    assert (korzen / "models/.gitkeep").is_file()
    assert not (korzen / "data/rejestr/rejestr.db").exists()
    assert (korzen / "README.md").is_file()
    assert (korzen / "dane_osob.py").is_file()


def test_zachowaj_modele_zostawia_katalog_models(tmp_path):
    korzen = _przygotuj(tmp_path)
    assert cleanup.uruchom_cleanup(["--yes", "--zachowaj-modele"], korzen=korzen) == 0
    assert (korzen / "models/wzorce_osob.json").is_file()
    assert not (korzen / "data/raw/ala").exists()


def test_modele_wstepne_sa_opcjonalne(tmp_path):
    korzen = _przygotuj(tmp_path)
    assert (
        cleanup.uruchom_cleanup(
            ["--yes", "--modele-wstepne"],
            korzen=korzen,
        )
        == 0
    )
    assert not (korzen / "common/modele/model.onnx").exists()


def test_pozostalosci_wykrywa_nieusuniete_pliki(tmp_path):
    korzen = _przygotuj(tmp_path)
    zostalo = cleanup.pozostalosci(korzen)
    assert any(plik.name == "0000.jpg" for plik in zostalo)

    cleanup.uruchom_cleanup(["--yes"], korzen=korzen)
    assert cleanup.pozostalosci(korzen) == []


def test_pozostalosci_uwzglednia_pojedyncze_pliki(tmp_path):
    """Raport „czyste” nie może przeoczyć plików z PLIKI (rejestr, quiz)."""

    korzen = _przygotuj(tmp_path)
    for wzgledna, _ in cleanup.FOLDERY:
        shutil.rmtree(korzen / wzgledna, ignore_errors=True)

    nazwy = {plik.relative_to(korzen).as_posix() for plik in cleanup.pozostalosci(korzen)}
    assert "data/rejestr/rejestr.db" in nazwy
    assert "data/rejestr/audyt_dostepu.db" in nazwy
    assert "data/quiz/wyniki.jsonl" in nazwy


def test_pozostalosci_pomijaj_modele_nie_ukrywa_rejestru(tmp_path):
    korzen = _przygotuj(tmp_path)
    cleanup.uruchom_cleanup(["--yes", "--zachowaj-modele"], korzen=korzen)

    nazwy = {
        plik.relative_to(korzen).as_posix()
        for plik in cleanup.pozostalosci(korzen, pomijaj_modele=True)
    }
    assert not any(nazwa.startswith("models/") for nazwa in nazwy)
    assert not any(nazwa.startswith("data/rejestr/") for nazwa in nazwy)


def test_odmawia_czyszczenia_poza_projektem(tmp_path):
    with pytest.raises(ValueError, match="poza projektem"):
        cleanup._bezpieczna_sciezka(tmp_path.parent / "gdzie-indziej", tmp_path)


def test_cli_cleanup_dry_run_nie_usowa(tmp_path, monkeypatch, capsys):
    korzen = _przygotuj(tmp_path)
    monkeypatch.setattr(cleanup, "KORZEN", korzen)
    assert cli.main(["cleanup"]) == 0
    assert "dry-run" in capsys.readouterr().out
    assert (korzen / "data/raw/ala/0000.jpg").is_file()
