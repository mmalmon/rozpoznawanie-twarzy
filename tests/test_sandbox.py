"""Testy generatora syntetycznych twarzy (bez osób rzeczywistych)."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest
from PIL import Image

from common.sandbox import generuj_twarze, wczytaj_metryki


def _metryki_csv(katalog: Path) -> list[dict[str, str]]:
    with (katalog / "metryki.csv").open(encoding="utf-8", newline="") as plik:
        return list(csv.DictReader(plik))


def test_generuje_pary_okulary_bez_okularow(tmp_path):
    katalog = tmp_path / "sandbox"
    wynik = generuj_twarze(
        katalog=katalog, osoby=2, zdjec_na_osobe=4, seed=1, rozmiar=96
    )
    assert wynik["osoby"] == 2
    assert wynik["zdjecia"] == 8

    metryki = wczytaj_metryki(katalog)
    assert len(metryki) == 8
    for osoba in ("osoba_01", "osoba_02"):
        wiersze = [m for m in metryki if m["osoba"] == osoba]
        assert len(wiersze) == 4
        assert sum(int(m["okulary"]) for m in wiersze) == 2
        for numer in range(0, len(wiersze), 2):
            bez, z = wiersze[numer], wiersze[numer + 1]
            assert int(bez["okulary"]) == 0
            assert int(z["okulary"]) == 1
            assert bez["id_syntetyczne"] == z["id_syntetyczne"]
            assert bez["jasnosc"] == z["jasnosc"]
            assert bez["czapka"] == z["czapka"]
            assert bez["usmiech"] == z["usmiech"]
            for wpis in (bez, z):
                sciezka = Path(wpis["sciezka"])
                assert sciezka.is_file()
                with Image.open(sciezka) as obraz:
                    assert obraz.size == (96, 96)
            assert Path(bez["sciezka"]).read_bytes() != Path(z["sciezka"]).read_bytes()


def test_generator_jest_deterministyczny(tmp_path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    generuj_twarze(katalog=a, osoby=1, zdjec_na_osobe=2, seed=7, rozmiar=96)
    generuj_twarze(katalog=b, osoby=1, zdjec_na_osobe=2, seed=7, rozmiar=96)

    pliki_a = sorted((a / "raw").rglob("*.jpg"))
    pliki_b = sorted((b / "raw").rglob("*.jpg"))
    assert len(pliki_a) == len(pliki_b) == 2
    for plik_a, plik_b in zip(pliki_a, pliki_b):
        assert plik_a.name == plik_b.name
        assert plik_a.read_bytes() == plik_b.read_bytes()

    metryki_a = _metryki_csv(a)
    metryki_b = _metryki_csv(b)
    assert metryki_a == metryki_b


def test_inny_seed_daje_inne_obrazu(tmp_path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    generuj_twarze(katalog=a, osoby=1, zdjec_na_osobe=2, seed=1, rozmiar=96)
    generuj_twarze(katalog=b, osoby=1, zdjec_na_osobe=2, seed=2, rozmiar=96)
    plik_a = sorted((a / "raw").rglob("*.jpg"))[0]
    plik_b = sorted((b / "raw").rglob("*.jpg"))[0]
    assert plik_a.read_bytes() != plik_b.read_bytes()


def test_nie_tworzy_plikow_poza_sandboxem(tmp_path):
    katalog = tmp_path / "sandbox"
    generuj_twarze(katalog=katalog, osoby=2, zdjec_na_osobe=4, seed=1, rozmiar=64)
    assert not (tmp_path / "data").exists()
    assert not (tmp_path / "models").exists()
    assert all(str(p).startswith(str(katalog)) for p in katalog.rglob("*"))


def test_wczytaj_metryki_brak_pliku(tmp_path):
    with pytest.raises(FileNotFoundError, match="metryki.csv"):
        wczytaj_metryki(tmp_path)


@pytest.mark.parametrize(
    "osoby,zdjec,rozmiar",
    [(0, 4, 64), (1, 1, 64), (1, 4, 32)],
)
def test_walidacja_parametrow(tmp_path, osoby, zdjec, rozmiar):
    with pytest.raises(ValueError):
        generuj_twarze(
            katalog=tmp_path / "sandbox",
            osoby=osoby,
            zdjec_na_osobe=zdjec,
            rozmiar=rozmiar,
        )


def test_nieparzysta_liczba_zdjec_zwraca_faktyczna(tmp_path):
    """Nieparzyste wejście jest zaokrąglane do pary — wynik podaje prawdę."""

    wynik = generuj_twarze(
        katalog=tmp_path / "sandbox",
        osoby=1,
        zdjec_na_osobe=3,
        seed=1,
        rozmiar=64,
    )
    assert wynik["zdjec_na_osobe"] == 4
    assert wynik["zdjecia"] == 4
