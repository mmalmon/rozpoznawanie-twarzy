"""Testy pakietu ``projekt`` (doctor + demo).

Bez kamery, GPU i sieci: importy, subprocess i generator sandbox są
podmieniane przez ``monkeypatch``/fake'e, a pliki lądują w ``tmp_path``.
"""

from __future__ import annotations

import sys
import types

import pytest

from projekt import cli, demo, doctor


# ------------------------------------------------------------------ doctor
def test_python_stary_jest_blokujacy():
    wynik = doctor.sprawdz_python((3, 9, 18))
    assert wynik.blokujacy is True
    assert wynik.status == doctor.STATUS_BLAD


def test_python_ok():
    wynik = doctor.sprawdz_python((3, 11, 4))
    assert wynik.blokujacy is False
    assert wynik.status == doctor.STATUS_OK
    assert "3.11.4" in wynik.szczegoly


def test_brakujacy_import_jest_blokujacy():
    def importer(nazwa):
        if nazwa == "torch":
            raise ImportError("brak torch")
        return types.SimpleNamespace(__version__="1.0")

    wyniki = {w.nazwa: w for w in doctor.sprawdz_importy(importer)}
    assert wyniki["Import torch"].blokujacy is True
    assert "requirements" in wyniki["Import torch"].szczegoly
    assert wyniki["Import numpy"].blokujacy is False


def test_brak_wymaganego_modelu_jest_blokujacy(tmp_path):
    wyniki = doctor.sprawdz_modele(tmp_path)
    wymagany = [w for w in wyniki if w.nazwa == f"Model {doctor.WYMAGANY_MODEL}"][0]
    assert wymagany.blokujacy is True
    opcjonalne = [w for w in wyniki if "opcjonalny" in w.nazwa]
    assert opcjonalne and all(not w.blokujacy for w in opcjonalne)


def test_wymagany_model_istnieje(tmp_path):
    (tmp_path / doctor.WYMAGANY_MODEL).write_bytes(b"x")
    wyniki = doctor.sprawdz_modele(tmp_path)
    wymagany = [w for w in wyniki if w.nazwa == f"Model {doctor.WYMAGANY_MODEL}"][0]
    assert wymagany.status == doctor.STATUS_OK


def test_brak_katalogu_data_to_ostrzezenie(tmp_path):
    (wynik,) = doctor.sprawdz_katalogi(tmp_path)
    assert wynik.status == doctor.STATUS_OSTRZEZENIE
    assert wynik.blokujacy is False
    (tmp_path / "data").mkdir()
    (wynik,) = doctor.sprawdz_katalogi(tmp_path)
    assert wynik.status == doctor.STATUS_OK


def test_zbyt_malo_miejsca_jest_blokujace(tmp_path):
    class Uzycie:
        free = 1024 * 1024  # 1 MiB

    wynik = doctor.sprawdz_miejsce(tmp_path, funkcja_dysk=lambda p: Uzycie())
    assert wynik.blokujacy is True


def test_duzo_miejsca_ok(tmp_path):
    class Uzycie:
        free = 5 * 1024 * 1024 * 1024

    wynik = doctor.sprawdz_miejsce(tmp_path, funkcja_dysk=lambda p: Uzycie())
    assert wynik.status == doctor.STATUS_OK


def test_gpu_informacyjnie_bez_cuda():
    fake_torch = types.SimpleNamespace(
        cuda=types.SimpleNamespace(is_available=lambda: False)
    )
    wynik = doctor.sprawdz_gpu(importer=lambda nazwa: fake_torch)
    assert wynik.blokujacy is False
    assert "CPU" in wynik.szczegoly


def test_git_z_data_jest_blokujacy(tmp_path):
    def runner(*args, **kwargs):
        return types.SimpleNamespace(
            returncode=0, stdout="?? data/osoby/ala.jpg\n", stderr=""
        )

    wynik = doctor.sprawdz_git(tmp_path, runner=runner)
    assert wynik.blokujacy is True
    assert "data/" in wynik.szczegoly


def test_git_czysty_ok(tmp_path):
    def runner(*args, **kwargs):
        return types.SimpleNamespace(returncode=0, stdout=" M README.md\n", stderr="")

    wynik = doctor.sprawdz_git(tmp_path, runner=runner)
    assert wynik.status == doctor.STATUS_OK


def test_git_niedostepny_to_ostrzezenie(tmp_path):
    def runner(*args, **kwargs):
        raise OSError("brak git")

    wynik = doctor.sprawdz_git(tmp_path, runner=runner)
    assert wynik.status == doctor.STATUS_OSTRZEZENIE
    assert wynik.blokujacy is False


def test_doctor_exit_code_przy_blokujacych_bledach(tmp_path, monkeypatch, capsys):
    blokujacy = doctor.WynikSprawdzenia("X", doctor.STATUS_BLAD, "zle", True)
    monkeypatch.setattr(doctor, "zbierz_wyniki", lambda korzen=None: [blokujacy])
    assert doctor.uruchom_doctor(tmp_path) == 1
    assert "NIE GOTOWE" in capsys.readouterr().out


def test_doctor_exit_code_gdy_wszystko_ok(tmp_path, monkeypatch, capsys):
    dobry = doctor.WynikSprawdzenia("X", doctor.STATUS_OK, "dobrze")
    monkeypatch.setattr(doctor, "zbierz_wyniki", lambda korzen=None: [dobry])
    assert doctor.uruchom_doctor(tmp_path) == 0
    assert "GOTOWE" in capsys.readouterr().out


# -------------------------------------------------------------------- demo
def _fake_sandbox(monkeypatch, wynik=None):
    """Wpina fake ``common.sandbox``; zwraca listę wywołanych kwargs."""
    wywolania: list[dict] = []

    def generuj_twarze(katalog, osoby, zdjec_na_osobe, seed, rozmiar):
        wywolania.append(
            {
                "katalog": katalog,
                "osoby": osoby,
                "zdjec_na_osobe": zdjec_na_osobe,
                "seed": seed,
                "rozmiar": rozmiar,
            }
        )
        return wynik if wynik is not None else {"osoby": osoby, "katalog": str(katalog)}

    modul = types.ModuleType("common.sandbox")
    modul.generuj_twarze = generuj_twarze  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "common.sandbox", modul)
    return wywolania


def test_demo_sukces_generuje_i_uruchamia_lab(tmp_path, monkeypatch, capsys):
    wywolania = _fake_sandbox(monkeypatch)
    komendy: list[list[str]] = []

    def runner(cmd, cwd=None):
        komendy.append(list(cmd))
        return types.SimpleNamespace(returncode=0)

    kod = demo.uruchom_demo(
        korzen=tmp_path, osoby=3, zdjec_na_osobe=4, seed=7, rozmiar=128, runner=runner
    )

    assert kod == 0
    assert wywolania == [
        {
            "katalog": tmp_path / "data" / "sandbox",
            "osoby": 3,
            "zdjec_na_osobe": 4,
            "seed": 7,
            "rozmiar": 128,
        }
    ]
    assert komendy and komendy[0][-3:] == [
        "--dane",
        str(tmp_path / "data" / "sandbox"),
        "--zapisz-run",
    ]
    assert "lab_01_okulary" in komendy[0][1]
    wyjscie = capsys.readouterr().out
    assert "GOTOWE" in wyjscie
    assert "Następne kroki" in wyjscie


def test_demo_brak_modulu_sandbox_czytelny_blad(tmp_path, monkeypatch, capsys):
    def importer(nazwa):
        raise ImportError("No module named 'common.sandbox'")

    kod = demo.uruchom_demo(korzen=tmp_path, importer=importer)
    assert kod == 1
    assert "common.sandbox" in capsys.readouterr().out


def test_demo_bledne_lab_zwraca_1(tmp_path, monkeypatch):
    _fake_sandbox(monkeypatch)

    def runner(cmd, cwd=None):
        return types.SimpleNamespace(returncode=3)

    assert demo.uruchom_demo(korzen=tmp_path, runner=runner) == 1


def test_demo_gui_tylko_informuje(tmp_path, monkeypatch, capsys):
    _fake_sandbox(monkeypatch)
    kod = demo.uruchom_demo(
        korzen=tmp_path,
        gui=True,
        runner=lambda cmd, cwd=None: types.SimpleNamespace(returncode=0),
    )
    assert kod == 0
    wyjscie = capsys.readouterr().out
    assert "python gui/main.py" in wyjscie


# --------------------------------------------------------------------- CLI
def test_cli_doctor(monkeypatch):
    monkeypatch.setattr(cli, "uruchom_doctor", lambda: 0)
    assert cli.main(["doctor"]) == 0


def test_cli_demo_przekazuje_argumenty(monkeypatch):
    przechwycone = {}

    def fake_demo(**kwargs):
        przechwycone.update(kwargs)
        return 0

    monkeypatch.setattr(cli, "uruchom_demo", fake_demo)
    assert cli.main(["demo", "--gui", "--osoby", "2", "--seed", "5"]) == 0
    assert przechwycone["gui"] is True
    assert przechwycone["osoby"] == 2
    assert przechwycone["seed"] == 5


def test_cli_runs_przekazuje_argumenty(monkeypatch):
    przechwycone = {}

    def fake_runs(argv):
        przechwycone["argv"] = list(argv)
        return 0

    monkeypatch.setattr(cli, "uruchom_runs", fake_runs)
    assert cli.main(["runs", "list"]) == 0
    assert przechwycone["argv"] == ["list"]


def test_cli_nauczyciel_przekazuje_argumenty(monkeypatch):
    przechwycone = {}

    def fake_nauczyciel(argv):
        przechwycone["argv"] = list(argv)
        return 0

    monkeypatch.setattr(cli, "uruchom_nauczyciel", fake_nauczyciel)
    assert cli.main(["nauczyciel", "--bez-runow"]) == 0
    assert przechwycone["argv"] == ["--bez-runow"]


def test_cli_nauczyciel_zachowuje_kolejnosc_opcji(monkeypatch):
    """Regresja: REMAINDER przestawiał --lms-csv na koniec bez wartości."""

    przechwycone = {}

    def fake_nauczyciel(argv):
        przechwycone["argv"] = list(argv)
        return 0

    monkeypatch.setattr(cli, "uruchom_nauczyciel", fake_nauczyciel)
    kod = cli.main(
        [
            "nauczyciel",
            "--bez-runow",
            "--lms-csv",
            "oceny.csv",
            "--lms-scorm",
            "raport.zip",
        ]
    )
    assert kod == 0
    assert przechwycone["argv"] == [
        "--bez-runow",
        "--lms-csv",
        "oceny.csv",
        "--lms-scorm",
        "raport.zip",
    ]


def test_cli_bez_komendy_blad():
    with pytest.raises(SystemExit):
        cli.main([])
