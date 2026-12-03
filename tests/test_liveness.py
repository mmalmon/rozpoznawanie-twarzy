"""Testy antyspoofingu (common/liveness.py).

Testy nie potrzebują kamery ani prawdziwych twarzy. Używamy małych,
sztucznych obrazów: ostrej "żywej" powierzchni i jednolitej "wydrukowanej"
plamy. Sprawdzamy przede wszystkim umowę funkcji (zakresy, decyzje, błędy),
a nie konkretny wynik na zdjęciu ucznia.
"""

from __future__ import annotations

import numpy as np
import pytest

from common.imgio import zapisz_obraz
from common.liveness import (
    DOMYSLNY_PROG,
    KLASY,
    PROG_OSTROSCI_DUZA,
    PROG_OSTROSCI_MALA,
    PROG_PIKOW_DUZA,
    PROG_PIKOW_MALA,
    PROG_PIKOW_MAX_DUZA,
    PROG_PIKOW_MAX_MALA,
    _podejrzenie_rozmycia,
    _podejrzenie_siatki,
    cechy_zycia,
    ocen_zbior,
    ocen_zycie,
    policz_zbior,
    powody_decyzji,
    wycinek_twarzy,
    zapisz_probowke,
)


def obraz_ostry(rozmiar: int = 64, seed: int = 1) -> np.ndarray:
    """Kolorowy szum - dużo drobnych zmian jasności, czyli dużo "detalu"."""
    generator = np.random.default_rng(seed)
    return generator.integers(0, 256, (rozmiar, rozmiar, 3), dtype=np.uint8)


def obraz_rozmyty(rozmiar: int = 64, wartosc: int = 128) -> np.ndarray:
    """Jednolita plama - brak szczegółów, jak na źle oświetlonym wydruku."""
    return np.full((rozmiar, rozmiar, 3), wartosc, dtype=np.uint8)


# ------------------------------------------------------------------- cechy
def test_cechy_zycia_zwracaja_komplet_zakresow():
    cechy = cechy_zycia(obraz_ostry())

    assert set(cechy) == {
        "ostrosc",
        "szczegoly",
        "piki",
        "piki_max",
        "nasycenie",
        "kontrast",
    }
    assert cechy["ostrosc"] >= 0
    assert 0.0 <= cechy["szczegoly"] <= 1.0
    assert 0.0 <= cechy["nasycenie"] <= 1.0
    assert cechy["kontrast"] >= 0


def test_cechy_zycia_odrzucaja_zly_ksztalt_i_maly_obraz():
    with pytest.raises(ValueError, match="trzy kanały"):
        cechy_zycia(np.zeros((64, 64), dtype=np.uint8))
    with pytest.raises(ValueError, match="za mała"):
        cechy_zycia(np.zeros((8, 8, 3), dtype=np.uint8))


def test_cechy_zycia_sa_powtarzalne():
    obraz = obraz_ostry()
    assert cechy_zycia(obraz) == cechy_zycia(obraz)


# --------------------------------------------------------------- podejrzenia
def test_podejrzenie_rozmycia_ma_sensowne_granice():
    assert _podejrzenie_rozmycia(PROG_OSTROSCI_MALA) == pytest.approx(1.0)
    assert _podejrzenie_rozmycia(PROG_OSTROSCI_DUZA) == pytest.approx(0.0)
    assert _podejrzenie_rozmycia(1e-9) == pytest.approx(1.0)
    assert _podejrzenie_rozmycia(10_000) == pytest.approx(0.0)


def test_podejrzenie_siatki_ma_sensowne_granice():
    assert _podejrzenie_siatki(PROG_PIKOW_MALA, PROG_PIKOW_MAX_MALA) == pytest.approx(0.0)
    assert _podejrzenie_siatki(PROG_PIKOW_DUZA, PROG_PIKOW_MAX_DUZA) == pytest.approx(1.0)
    assert _podejrzenie_siatki(0.0, 0.0) == pytest.approx(0.0)


# ------------------------------------------------------------------- decyzja
def test_ocen_zycie_zwraca_spojny_wynik():
    wynik = ocen_zycie(obraz_ostry())

    assert set(wynik) == {
        "wynik",
        "zywa",
        "decyzja",
        "prog",
        "podejrzenia",
        "cechy",
        "powody",
        "czas_ms",
    }
    assert 0.0 <= wynik["wynik"] <= 1.0
    assert wynik["prog"] == DOMYSLNY_PROG
    assert wynik["zywa"] is (wynik["wynik"] >= DOMYSLNY_PROG)
    assert wynik["decyzja"] == ("zywa" if wynik["zywa"] else "podejrzana")
    assert wynik["wynik"] == pytest.approx(
        1.0 - max(wynik["podejrzenia"].values()), abs=0.0001
    )
    assert wynik["powody"]


def test_ocen_zycie_odrzuca_zly_prog():
    for prog in (-0.1, 1.1):
        with pytest.raises(ValueError, match="od 0 do 1"):
            ocen_zycie(obraz_ostry(), prog=prog)


def test_rozmyty_obraz_wypada_podejrzanie():
    wynik = ocen_zycie(obraz_rozmyty())
    assert wynik["wynik"] < 0.5
    assert wynik["zywa"] is False
    assert wynik["podejrzenia"]["rozmycie"] >= 0.5


def test_powody_decyzji_dla_zywej_i_podejrzanej():
    zywa = powody_decyzji({"rozmycie": 0.0, "siatka": 0.0}, zywa=True)
    assert len(zywa) == 1
    assert "heurystyka" in zywa[0]

    podejrzana = powody_decyzji({"rozmycie": 0.9, "siatka": 0.8}, zywa=False)
    assert len(podejrzana) == 2

    niejasna = powody_decyzji({"rozmycie": 0.1, "siatka": 0.1}, zywa=False)
    assert len(niejasna) == 1
    assert "progu" in niejasna[0]


# ------------------------------------------------------------ wycinek twarzy
class _FakeTwarz:
    def __init__(self, w: int, h: int) -> None:
        self.w = w
        self.h = h

    def wytnij(self, obraz: np.ndarray, margines: float = 0.2) -> np.ndarray:
        return obraz[: self.h, : self.w]


class _FakeDetektor:
    def __init__(self, twarze: list[_FakeTwarz]) -> None:
        self._twarze = twarze

    def wykryj(self, obraz: np.ndarray) -> list[_FakeTwarz]:
        return self._twarze


def test_wycinek_twarzy_wybiera_najwieksza_twarz():
    obraz = np.zeros((400, 400, 3), dtype=np.uint8)
    detektor = _FakeDetektor([_FakeTwarz(20, 20), _FakeTwarz(80, 90)])

    wycinek = wycinek_twarzy(obraz, detektor)

    assert wycinek.shape == (90, 80, 3)


def test_wycinek_twarzy_bez_twarzy_i_dla_malego_obrazu():
    obraz = np.zeros((400, 400, 3), dtype=np.uint8)
    assert wycinek_twarzy(obraz, _FakeDetektor([])) is obraz

    maly = np.zeros((100, 100, 3), dtype=np.uint8)
    assert wycinek_twarzy(maly, _FakeDetektor([_FakeTwarz(10, 10)])) is maly
    assert wycinek_twarzy(obraz, None) is obraz


# ------------------------------------------------------------- zbior probek
def test_zapisz_probowke_i_policz_zbior(tmp_path):
    pierwsza = zapisz_probowke(obraz_ostry(), "zywe", folder=tmp_path)
    druga = zapisz_probowke(obraz_ostry(seed=2), "zywe", folder=tmp_path)
    atak = zapisz_probowke(obraz_rozmyty(), "atak", folder=tmp_path)

    assert pierwsza["numer"] == 0
    assert druga["numer"] == 1
    assert atak["numer"] == 0
    assert (tmp_path / "zywe" / "zywa_0000.jpg").is_file()
    assert (tmp_path / "atak" / "atak_0000.jpg").is_file()

    zbior = policz_zbior(tmp_path)
    assert zbior["zywe"] == 2
    assert zbior["atak"] == 1
    assert zbior["razem"] == 3
    assert zbior["gotowe"] is True


def test_zapisz_probowke_z_grupa_numeruje_osobno(tmp_path):
    pierwsza = zapisz_probowke(obraz_ostry(), "zywe", folder=tmp_path, grupa="Osoba 1")
    druga = zapisz_probowke(obraz_ostry(seed=2), "zywe", folder=tmp_path, grupa="osoba_1")
    atak = zapisz_probowke(obraz_rozmyty(), "atak", folder=tmp_path, grupa="osoba_1")

    assert pierwsza["grupa"] == "osoba_1"
    assert pierwsza["numer"] == 0
    assert druga["numer"] == 1
    assert atak["numer"] == 0
    assert (tmp_path / "zywe" / "osoba_1__zywa_0000.jpg").is_file()
    assert (tmp_path / "zywe" / "osoba_1__zywa_0001.jpg").is_file()
    assert (tmp_path / "atak" / "osoba_1__atak_0000.jpg").is_file()


def test_zapisz_probowke_waliduje_klase_i_obraz(tmp_path):
    with pytest.raises(ValueError, match="Klasa próbki"):
        zapisz_probowke(obraz_ostry(), "nieznana", folder=tmp_path)
    with pytest.raises(ValueError, match="trzy kanały"):
        zapisz_probowke(np.zeros((64, 64), dtype=np.uint8), "zywe", folder=tmp_path)
    with pytest.raises(ValueError, match="Nazwa grupy"):
        zapisz_probowke(obraz_ostry(), "zywe", folder=tmp_path, grupa="!!!")


def test_policz_zbior_liczy_grupy(tmp_path):
    zapisz_probowke(obraz_ostry(), "zywe", folder=tmp_path, grupa="osoba_1")
    zapisz_probowke(obraz_rozmyty(), "atak", folder=tmp_path, grupa="osoba_1")
    zapisz_probowke(obraz_ostry(seed=2), "zywe", folder=tmp_path, grupa="osoba_2")
    zapisz_probowke(obraz_ostry(seed=3), "zywe", folder=tmp_path)

    zbior = policz_zbior(tmp_path)
    assert zbior["grupy"] == 3
    assert zbior["grupy_mieszane"] == 1
    assert zbior["grupy_zywe"] == 3
    assert zbior["grupy_atak"] == 1
    assert zbior["bez_grup"] == 1


def test_policz_zbior_dla_pustego_folderu(tmp_path):
    zbior = policz_zbior(tmp_path / "brak")
    assert zbior["zywe"] == 0
    assert zbior["atak"] == 0
    assert zbior["gotowe"] is False


# --------------------------------------------------------------- ocena zbioru
def _zbior_testowy(folder, ile: int = 2) -> None:
    for numer in range(ile):
        zapisz_obraz(
            folder / "zywe" / f"zywa_{numer:04d}.jpg",
            obraz_ostry(seed=10 + numer),
        )
        zapisz_obraz(
            folder / "atak" / f"atak_{numer:04d}.jpg",
            obraz_rozmyty(wartosc=100 + numer),
        )


def test_ocen_zbior_zwraca_raport_bez_zapisu(tmp_path, monkeypatch):
    import common.liveness as liveness

    # Małe obrazy nie wymagają detektora; podmieniamy go, żeby test nie
    # zależał od plików modeli YuNet/Haar dostępnych w danym środowisku.
    monkeypatch.setattr(liveness, "_wczytaj_detektor", lambda: None)
    _zbior_testowy(tmp_path)

    raport = ocen_zbior(tmp_path, prog=0.6, zapisz=False, n_bootstrap=50)

    assert raport["dane"]["zywe"] == 2
    assert raport["dane"]["atak"] == 2
    assert raport["dane"]["razem"] == 4
    assert raport["metryki"]["prog"] == 0.6
    assert 0.0 <= raport["metryki"]["accuracy"] <= 1.0
    assert 0.0 <= raport["metryki"]["far"] <= 1.0
    assert 0.0 <= raport["metryki"]["frr"] <= 1.0
    assert len(raport["przebieg_progow"]) == 13
    assert raport["wykresy"] == {}
    assert raport["mtime"] == 0
    assert raport["ostrzezenia"]


def test_ocen_zbior_wymaga_obu_klas_i_dobrego_progu(tmp_path):
    zapisz_obraz(tmp_path / "zywe" / "zywa_0000.jpg", obraz_ostry())

    with pytest.raises(ValueError, match="Brak próbek"):
        ocen_zbior(tmp_path, zapisz=False)

    _zbior_testowy(tmp_path)
    with pytest.raises(ValueError, match="od 0 do 1"):
        ocen_zbior(tmp_path, prog=2.0, zapisz=False)


def test_klasy_sa_stale():
    # Kolejność klas wpływa na raport i nazwy folderów - pilnujemy kontraktu.
    assert KLASY == ("zywe", "atak")
