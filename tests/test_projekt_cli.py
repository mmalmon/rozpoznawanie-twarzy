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
    monkeypatch.setattr(
        doctor, "zbierz_wyniki", lambda korzen=None, **kw: [blokujacy]
    )
    assert doctor.uruchom_doctor(tmp_path) == 1
    assert "NIE GOTOWE" in capsys.readouterr().out


def test_doctor_exit_code_gdy_wszystko_ok(tmp_path, monkeypatch, capsys):
    dobry = doctor.WynikSprawdzenia("X", doctor.STATUS_OK, "dobrze")
    monkeypatch.setattr(
        doctor, "zbierz_wyniki", lambda korzen=None, **kw: [dobry]
    )
    assert doctor.uruchom_doctor(tmp_path) == 0
    assert "GOTOWE" in capsys.readouterr().out


# --------------------------------------------------------- doctor: kamera
class _FakeKamera:
    """Minimalny zamiennik ``cv2.VideoCapture`` (bez prawdziwej kamery)."""

    def __init__(self, otwarta: bool) -> None:
        self.otwarta = otwarta
        self.zwolniona = False

    def isOpened(self) -> bool:  # noqa: N802 - nazwa zgodna z OpenCV
        return self.otwarta

    def release(self) -> None:
        self.zwolniona = True


def _fake_cv2(otwarte_indeksy: set[int]):
    """Zwraca (fake cv2, lista utworzonych kamer) bez dotykania sprzętu."""

    utworzone: list[tuple[int, _FakeKamera]] = []

    class FakeCV2:
        @staticmethod
        def VideoCapture(indeks: int) -> _FakeKamera:
            kamera = _FakeKamera(indeks in otwarte_indeksy)
            utworzone.append((indeks, kamera))
            return kamera

    return FakeCV2, utworzone


def test_kamera_znaleziona_jest_ok():
    fake_cv2, utworzone = _fake_cv2({1})
    wynik = doctor.sprawdz_kamera(importer=lambda nazwa: fake_cv2)
    assert wynik.status == doctor.STATUS_OK
    assert wynik.blokujacy is False
    assert "indeks 1" in wynik.szczegoly
    # Sprawdzanie zatrzymuje się na pierwszym działającym indeksie...
    assert [indeks for indeks, _ in utworzone] == [0, 1]
    # ...a każda otwarta kamera jest zwalniana.
    assert all(kamera.zwolniona for _, kamera in utworzone)


def test_brak_kamery_to_ostrzezenie_nie_blad():
    fake_cv2, utworzone = _fake_cv2(set())
    wynik = doctor.sprawdz_kamera(importer=lambda nazwa: fake_cv2)
    assert wynik.status == doctor.STATUS_OSTRZEZENIE
    assert wynik.blokujacy is False
    assert "opcjonalna" in wynik.szczegoly
    assert "sandbox" in wynik.szczegoly
    # Sprawdzamy najwyżej 3 indeksy.
    assert [indeks for indeks, _ in utworzone] == [0, 1, 2]
    assert all(kamera.zwolniona for _, kamera in utworzone)


def test_kamera_bez_opencv_jest_informacja():
    def importer(nazwa: str):
        raise ImportError("brak cv2")

    wynik = doctor.sprawdz_kamera(importer=importer)
    assert wynik.status == doctor.STATUS_OSTRZEZENIE
    assert wynik.blokujacy is False
    assert "brak opencv" in wynik.szczegoly


def test_kamera_wyjatek_nie_przerywa_i_zwalnia():
    zwolnione: list[bool] = []

    class Awaria:
        def isOpened(self) -> bool:  # noqa: N802 - nazwa zgodna z OpenCV
            raise RuntimeError("awaria sterownika")

        def release(self) -> None:
            zwolnione.append(True)

    class FakeCV2:
        @staticmethod
        def VideoCapture(indeks: int) -> Awaria:
            return Awaria()

    wynik = doctor.sprawdz_kamera(importer=lambda nazwa: FakeCV2, maks_indeksow=2)
    assert wynik.status == doctor.STATUS_OSTRZEZENIE
    assert len(zwolnione) == 2  # każda próba posprzątała po sobie


def test_brak_kamery_nie_zmienia_kodu_wyjscia(tmp_path, monkeypatch, capsys):
    kamera = doctor.WynikSprawdzenia(
        "Kamera (informacyjnie)",
        doctor.STATUS_OSTRZEZENIE,
        "kamera: brak (opcjonalna)",
    )
    monkeypatch.setattr(
        doctor, "zbierz_wyniki", lambda korzen=None, **kw: [kamera]
    )
    assert doctor.uruchom_doctor(tmp_path) == 0
    assert "Kamera" in capsys.readouterr().out


def test_zbierz_wyniki_zawiera_sprawdzenie_kamery(tmp_path, monkeypatch):
    kamera = doctor.WynikSprawdzenia(
        "Kamera (informacyjnie)", doctor.STATUS_OSTRZEZENIE, "brak"
    )
    monkeypatch.setattr(
        doctor,
        "sprawdz_python",
        lambda: doctor.WynikSprawdzenia("Python", doctor.STATUS_OK, "ok"),
    )
    monkeypatch.setattr(doctor, "sprawdz_importy", lambda importer=None: [])
    monkeypatch.setattr(doctor, "sprawdz_modele", lambda katalog: [])
    monkeypatch.setattr(doctor, "sprawdz_katalogi", lambda korzen: [])
    monkeypatch.setattr(
        doctor,
        "sprawdz_miejsce",
        lambda korzen, **kw: doctor.WynikSprawdzenia(
            "Dysk", doctor.STATUS_OK, "ok"
        ),
    )
    monkeypatch.setattr(
        doctor,
        "sprawdz_gpu",
        lambda importer=None: doctor.WynikSprawdzenia(
            "GPU", doctor.STATUS_OK, "ok"
        ),
    )
    monkeypatch.setattr(doctor, "sprawdz_kamera", lambda *a, **k: kamera)
    monkeypatch.setattr(
        doctor,
        "sprawdz_git",
        lambda korzen, **kw: doctor.WynikSprawdzenia(
            "Git", doctor.STATUS_OK, "ok"
        ),
    )
    assert kamera in doctor.zbierz_wyniki(tmp_path)


def test_zbierz_wyniki_bez_kamery_pomija_sprawdzenie(tmp_path, monkeypatch):
    def _nie_powinno(*argumenty, **klucze):
        raise AssertionError("--bez-kamery nie może otwierać kamery")

    monkeypatch.setattr(doctor, "sprawdz_python", lambda: doctor.WynikSprawdzenia(
        "Python", doctor.STATUS_OK, "ok"
    ))
    monkeypatch.setattr(doctor, "sprawdz_importy", lambda importer=None: [])
    monkeypatch.setattr(doctor, "sprawdz_modele", lambda katalog: [])
    monkeypatch.setattr(doctor, "sprawdz_katalogi", lambda korzen: [])
    monkeypatch.setattr(
        doctor,
        "sprawdz_miejsce",
        lambda korzen, **kw: doctor.WynikSprawdzenia("Dysk", doctor.STATUS_OK, "ok"),
    )
    monkeypatch.setattr(
        doctor,
        "sprawdz_gpu",
        lambda importer=None: doctor.WynikSprawdzenia("GPU", doctor.STATUS_OK, "ok"),
    )
    monkeypatch.setattr(doctor, "sprawdz_kamera", _nie_powinno)
    monkeypatch.setattr(
        doctor,
        "sprawdz_git",
        lambda korzen, **kw: doctor.WynikSprawdzenia("Git", doctor.STATUS_OK, "ok"),
    )

    wyniki = doctor.zbierz_wyniki(tmp_path, bez_kamery=True)
    kamera = [wynik for wynik in wyniki if wynik.nazwa.startswith("Kamera")]
    assert len(kamera) == 1
    assert "pominięto" in kamera[0].szczegoly
    assert kamera[0].blokujacy is False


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
    przechwycone = {}

    def fake_doctor(**kwargs):
        przechwycone.update(kwargs)
        return 0

    monkeypatch.setattr(cli, "uruchom_doctor", fake_doctor)
    assert cli.main(["doctor"]) == 0
    assert przechwycone["bez_kamery"] is False


def test_cli_doctor_bez_kamery(monkeypatch):
    przechwycone = {}

    def fake_doctor(**kwargs):
        przechwycone.update(kwargs)
        return 0

    monkeypatch.setattr(cli, "uruchom_doctor", fake_doctor)
    assert cli.main(["doctor", "--bez-kamery"]) == 0
    assert przechwycone["bez_kamery"] is True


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


def test_indeks_komendy_pomija_wartosci_opcji():
    assert cli._indeks_komendy(["--dane", "lab", "lab", "1"], "lab") == 2
    assert cli._indeks_komendy(["--dane=plik", "lab", "1"], "lab") == 1
    assert cli._indeks_komendy(["lab", "--dane", "lab"], "lab") == 0
    assert cli._indeks_komendy(["--gui", "demo"], "demo") == 1
    assert cli._indeks_komendy(["--dane", "x"], "lab") is None


def test_cli_ogon_pomija_wartosc_opcji_rowna_komendzie(monkeypatch):
    """Regresja: ``lista.index`` brał wartość opcji za podkomendę."""

    przechwycone = {}

    def fake_lab(argv):
        przechwycone["argv"] = list(argv)
        return 0

    monkeypatch.setattr(cli, "uruchom_lab", fake_lab)
    assert cli.main(["--dane", "lab", "lab", "1"]) == 0
    assert przechwycone["argv"] == ["1"]
