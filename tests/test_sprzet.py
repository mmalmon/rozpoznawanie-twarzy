"""Testy profilu sprzętu i trybu niskosprzętowego (D3).

Bez prawdziwego GPU, RAM-u i dysku: wszystkie źródła są podmieniane.
"""

from __future__ import annotations

from common import profil_sprzetu as ps
from projekt import cli, sprzet


def _profil(**nadpisania) -> ps.ProfilSprzetu:
    dane = {
        "system": "win32",
        "cpu_count": 8,
        "ram_gb": 16.0,
        "gpu": True,
        "wolne_dysk_gb": 50.0,
        "kamera": True,
    }
    dane.update(nadpisania)
    return ps.ProfilSprzetu(**dane)


def test_dobry_komputer_nie_jest_niskosprzetowy():
    profil = _profil()
    assert ps.czy_niskosprzetowy(profil) is False
    wskazowki = ps.zalecenia(profil)
    assert wskazowki["tryb"] == "standardowy"
    assert wskazowki["preset"] == "auto"


def test_brak_gpu_daje_preset_cpu_ale_nie_tryb_niski():
    profil = _profil(gpu=False)
    assert ps.czy_niskosprzetowy(profil) is False
    wskazowki = ps.zalecenia(profil)
    assert wskazowki["tryb"] == "standardowy"
    assert wskazowki["preset"] == "cpu"
    assert any("GPU" in uwaga for uwaga in wskazowki["uwagi"])


def test_malo_ram_wlacza_tryb_niski():
    profil = _profil(ram_gb=4.0)
    assert ps.czy_niskosprzetowy(profil) is True
    assert any("RAM" in uwaga for uwaga in ps.zalecenia(profil)["uwagi"])


def test_malo_rdzeni_wlacza_tryb_niski():
    profil = _profil(cpu_count=2)
    assert ps.czy_niskosprzetowy(profil) is True


def test_malo_dysku_wlacza_tryb_niski():
    profil = _profil(wolne_dysk_gb=1.0)
    assert ps.czy_niskosprzetowy(profil) is True


def test_brak_kamery_sugeruje_sandbox():
    profil = _profil(kamera=False)
    wskazowki = ps.zalecenia(profil)
    assert wskazowki["sandbox_zamiast_kamery"] is True
    assert any("syntetycznych" in uwaga for uwaga in wskazowki["uwagi"])


def test_formatuj_profil_zawiera_najwazniejsze_dane():
    profil = _profil(ram_gb=7.5, gpu=False)
    tekst = ps.formatuj_profil(profil, ps.zalecenia(profil))
    assert "Rdzenie CPU: 8" in tekst
    assert "RAM: 7.5 GiB" in tekst
    assert "preset treningu: niski" in tekst
    assert "python -m projekt demo" in tekst


def test_wykryj_profil_uzywa_podmienionych_zrodel(monkeypatch):
    monkeypatch.setattr(ps.os, "cpu_count", lambda: 6)
    monkeypatch.setattr(ps, "wykryj_ram_gb", lambda system=None: 12.0)
    monkeypatch.setattr(ps, "wykryj_gpu", lambda importer=None: True)
    monkeypatch.setattr(ps, "wykryj_wolny_dysk_gb", lambda katalog=None: 30.0)
    profil = ps.wykryj_profil(system="linux")
    assert profil.cpu_count == 6
    assert profil.ram_gb == 12.0
    assert profil.gpu is True
    assert profil.wolne_dysk_gb == 30.0


def test_wykryj_gpu_brak_torch_to_false():
    def importer(_nazwa):
        raise ImportError("brak torch")

    assert ps.wykryj_gpu(importer=importer) is False


def test_cli_sprzet_bez_gpu(monkeypatch, capsys):
    monkeypatch.setattr(
        sprzet,
        "wykryj_profil",
        lambda katalog=None, importer=None: _profil(gpu=False),
    )
    assert sprzet.uruchom_sprzet(["--bez-gpu"]) == 0
    wyjscie = capsys.readouterr().out
    assert "GPU (PyTorch): nie" in wyjscie
    assert "preset treningu: cpu" in wyjscie


def test_cli_sprzet_zapisuje_json(monkeypatch, tmp_path):
    monkeypatch.setattr(
        sprzet,
        "wykryj_profil",
        lambda katalog=None, importer=None: _profil(),
    )
    cel = tmp_path / "sprzet.json"
    assert sprzet.uruchom_sprzet(["--json", str(cel)]) == 0
    assert cel.is_file()
    assert '"preset": "auto"' in cel.read_text(encoding="utf-8")


def test_cli_sprzet_przekazuje_argumenty(monkeypatch):
    przechwycone = {}

    def fake_sprzet(argv):
        przechwycone["argv"] = list(argv)
        return 0

    monkeypatch.setattr(cli, "uruchom_sprzet", fake_sprzet)
    assert cli.main(["sprzet", "--bez-gpu"]) == 0
    assert przechwycone["argv"] == ["--bez-gpu"]
