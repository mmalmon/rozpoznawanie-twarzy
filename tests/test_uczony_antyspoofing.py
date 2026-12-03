"""Testy uczonego antyspoofingu (krok 12).

Testy nie potrzebują kamery ani prawdziwych danych osobowych. Budujemy
sztuczne twarze, syntetyczne ataki i sprawdzamy matematykę, podział grup,
trening oraz zapis/odczyt modelu.
"""

from __future__ import annotations

import json

import cv2
import numpy as np
import pytest

from common.uczony_antyspoofing import (
    CECHY,
    BrakDanych,
    BrakModeluUczonego,
    audyt_zbioru,
    cechy_uczone,
    grupa_z_nazwy,
    metryki_binarne,
    ocen_zycie_uczony,
    podziel_probki,
    policz_probki,
    przygotuj_dane_demo,
    przewiduj,
    standaryzuj,
    status_modelu,
    trenuj,
    trenuj_logreg,
    wczytaj_model,
    zapisz_model,
)


def obraz_twarzy(seed: int = 0) -> np.ndarray:
    """Sztuczna 'twarz': tło, owal i kilka kontrastowych punktów."""
    rng = np.random.default_rng(seed)
    obraz = rng.integers(20, 80, (224, 224, 3), dtype=np.uint8)
    cv2.ellipse(obraz, (112, 112), (70, 90), 0, 0, 360, (150, 170, 200), -1)
    cv2.circle(obraz, (85, 95), 9, (30, 30, 30), -1)
    cv2.circle(obraz, (139, 95), 9, (30, 30, 30), -1)
    cv2.ellipse(obraz, (112, 145), (22, 9), 0, 0, 180, (40, 40, 120), 3)
    return obraz


def zapisz_sciezke(folder, nazwa: str, obraz: np.ndarray) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    assert cv2.imwrite(str(folder / nazwa), obraz)


# ------------------------------------------------------------------ cechy
def test_cechy_uczone_zwracaja_komplet_cech():
    cechy = cechy_uczone(obraz_twarzy())

    assert set(cechy) == set(CECHY)
    assert all(isinstance(cechy[nazwa], float) for nazwa in CECHY)
    assert 0.0 <= cechy["jasnosc"] <= 1.0
    assert 0.0 <= cechy["entropia"] <= 1.0
    assert cechy["ostrosc"] >= 0.0


def test_cechy_uczone_odrzucaja_zly_obraz():
    with pytest.raises(ValueError, match="trzy kanały"):
        cechy_uczone(np.zeros((64, 64), dtype=np.uint8))
    with pytest.raises(ValueError, match="za mała"):
        cechy_uczone(np.zeros((10, 10, 3), dtype=np.uint8))


def test_grupa_z_nazwy_laczy_warianty():
    assert grupa_z_nazwy("ala__live.jpg") == "ala"
    assert grupa_z_nazwy("ala__print.jpg") == "ala"
    assert grupa_z_nazwy("osoba_01__zywa_0001.jpg") == "osoba_01"
    assert grupa_z_nazwy("zywa_0001.jpg") == "zywa_0001"


# --------------------------------------------------------------- podział
def _probki_grup(liczba_grup: int = 20) -> list[dict]:
    probki = []
    for numer in range(liczba_grup):
        grupa = f"osoba_{numer:03d}"
        probki.append({"sciezka": f"{grupa}__live.jpg", "klasa": "zywe", "grupa": grupa})
        probki.append({"sciezka": f"{grupa}__print.jpg", "klasa": "atak", "grupa": grupa})
        probki.append({"sciezka": f"{grupa}__screen.jpg", "klasa": "atak", "grupa": grupa})
    return probki


def test_podzial_nie_rozdziela_grup_miedzy_zbiory():
    podzial = podziel_probki(_probki_grup(20), seed=7)

    gdzie: dict[str, str] = {}
    for nazwa, lista in podzial.items():
        assert lista
        assert {p["klasa"] for p in lista} == {"zywe", "atak"}
        for probka in lista:
            poprzedni = gdzie.get(probka["grupa"])
            assert poprzedni in (None, nazwa)
            gdzie[probka["grupa"]] = nazwa
    assert len(gdzie) == 20


def test_podzial_odrzuca_za_malo_grup():
    with pytest.raises(BrakDanych, match="grup"):
        podziel_probki(_probki_grup(3))


def test_policz_probki_na_pustym_folderze(tmp_path):
    stan = policz_probki(tmp_path)

    assert stan["zywe"] == 0
    assert stan["atak"] == 0
    assert stan["gotowe"] is False


# --------------------------------------------------------------- audyt zbioru
def _zapisz_grupe(folder, grupa: str, ile: int = 2, seed_baza: int = 0) -> None:
    for numer in range(ile):
        zapisz_sciezke(
            folder / "zywe",
            f"{grupa}__zywa_{numer:04d}.jpg",
            obraz_twarzy(seed_baza + numer),
        )
        zapisz_sciezke(
            folder / "atak",
            f"{grupa}__atak_{numer:04d}.jpg",
            obraz_twarzy(seed_baza + numer + 50),
        )


def test_audyt_zbioru_wykrywa_brak_grup_i_duplikaty(tmp_path):
    zapisz_sciezke(tmp_path / "zywe", "zywa_0000.jpg", obraz_twarzy(0))
    zapisz_sciezke(tmp_path / "zywe", "zywa_0001.jpg", obraz_twarzy(1))
    zapisz_sciezke(tmp_path / "atak", "atak_0000.jpg", obraz_twarzy(2))
    zapisz_sciezke(tmp_path / "atak", "atak_0001.jpg", obraz_twarzy(2))

    audyt = audyt_zbioru(tmp_path)

    assert audyt["gotowe"] is True
    assert audyt["gotowe_do_treningu"] is False
    assert audyt["grupy"] == 4
    assert audyt["z_grupami"] == 0
    assert audyt["duplikaty"] == 1
    assert any("nazwy grupy" in tekst for tekst in audyt["ostrzezenia"])
    assert any("Za mało różnych grup" in tekst for tekst in audyt["ostrzezenia"])


def test_audyt_zbioru_gotowy_do_treningu(tmp_path):
    for numer in range(6):
        _zapisz_grupe(tmp_path, f"osoba_{numer:02d}", seed_baza=numer * 100)

    audyt = audyt_zbioru(tmp_path)

    assert audyt["gotowe"] is True
    assert audyt["gotowe_do_treningu"] is True
    assert audyt["grupy"] == 6
    assert audyt["grupy_mieszane"] == 6
    assert audyt["z_grupami"] == audyt["razem"]
    assert audyt["duplikaty"] == 0
    assert audyt["ostrzezenia"] == []


# --------------------------------------------------------------- matematyka
def test_logreg_uczy_sie_prostego_rozdzielenia():
    rng = np.random.default_rng(3)
    X = np.vstack(
        [
            rng.normal(-2.0, 0.35, (60, 2)),
            rng.normal(2.0, 0.35, (60, 2)),
        ]
    )
    y = np.array([0] * 60 + [1] * 60)
    X_std, srednia, odchylenie = standaryzuj(X)

    wagi, bias = trenuj_logreg(X_std, y, alfa=0.0, iteracje=500)
    wyniki = przewiduj(X, wagi, bias, srednia, odchylenie)

    trafione = ((wyniki >= 0.5) == y).mean()
    assert trafione > 0.95


def test_logreg_waliduje_parametry():
    X = np.zeros((10, 2))
    y = np.array([0, 1] * 5)
    with pytest.raises(ValueError, match="X musi"):
        trenuj_logreg(X, y[:-1])
    with pytest.raises(BrakDanych):
        trenuj_logreg(X[:3], y[:3])


def test_metryki_binarne_znane_wartosci():
    y = np.array([1, 1, 1, 1, 0, 0, 0, 0])
    wyniki = np.array([0.9, 0.8, 0.7, 0.2, 0.6, 0.4, 0.3, 0.1])

    metryki = metryki_binarne(y, wyniki, 0.5, n_bootstrap=50)

    assert metryki["accuracy"] == pytest.approx(0.75)
    assert metryki["far"] == pytest.approx(0.25)
    assert metryki["frr"] == pytest.approx(0.25)
    assert metryki["auc"] == pytest.approx(0.8125)


def test_metryki_binarne_waliduja_wejscie():
    with pytest.raises(ValueError, match="Próg"):
        metryki_binarne(np.array([1, 0]), np.array([0.9, 0.1]), 1.5)
    with pytest.raises(BrakDanych):
        metryki_binarne(np.array([1, 1]), np.array([0.9, 0.8]), 0.5)


# --------------------------------------------------------- zapis i odczyt
def _model_na_dysku(sciezka):
    model = {
        "wersja": 1,
        "typ": "regresja_logistyczna",
        "wytrenowano": "2026-01-01T00:00:00",
        "zrodlo": "test",
        "cechy": list(CECHY),
        "srednia": [0.0] * len(CECHY),
        "odchylenie": [1.0] * len(CECHY),
        "wagi": [0.01] * len(CECHY),
        "bias": 0.0,
        "prog": 0.5,
        "dane": {},
        "metryki_test": {"accuracy": 0.9},
    }
    zapisz_model(model, sciezka)
    return model


def test_zapis_i_odczyt_modelu(tmp_path):
    sciezka = tmp_path / "model.json"
    _model_na_dysku(sciezka)

    model = wczytaj_model(sciezka)
    ocena = ocen_zycie_uczony(obraz_twarzy(), model=model)

    assert model["typ"] == "regresja_logistyczna"
    assert set(ocena) >= {"wynik", "zywa", "decyzja", "prog", "cechy"}
    assert 0.0 <= ocena["wynik"] <= 1.0
    assert ocena["metoda"] == "uczony"


def test_brak_modelu_jest_czytelnym_bledem(tmp_path):
    with pytest.raises(BrakModeluUczonego, match="Nie ma zapisanego modelu"):
        wczytaj_model(tmp_path / "brak.json")

    status = status_modelu(tmp_path / "brak.json")
    assert status["dostepny"] is False
    assert "Brak modelu" in status["komunikat"]


def test_model_json_jest_czytelny(tmp_path):
    sciezka = tmp_path / "model.json"
    _model_na_dysku(sciezka)

    with open(sciezka, "r", encoding="utf-8") as plik:
        dane = json.load(plik)
    assert dane["cechy"] == list(CECHY)
    assert len(dane["wagi"]) == len(CECHY)


# --------------------------------------------------------------- demo + trening
def _zrodlo_demo(folder, ile: int = 12) -> None:
    for numer in range(ile):
        zapisz_sciezke(folder, f"osoba_{numer:03d}.jpg", obraz_twarzy(numer))


def test_demo_tworzy_obie_klasy_i_grupy(tmp_path):
    zrodlo = tmp_path / "zrodlo"
    _zrodlo_demo(zrodlo, ile=6)

    stan = przygotuj_dane_demo(
        folder=tmp_path / "demo",
        zrodlo=zrodlo,
        maks_grup=4,
        seed=1,
        odswiez=True,
    )

    assert stan["zywe"] == 4
    assert stan["atak"] == 8
    assert stan["grupy"] == 4
    pliki_zywe = list((tmp_path / "demo" / "zywe").glob("*.jpg"))
    pliki_atak = list((tmp_path / "demo" / "atak").glob("*.jpg"))
    assert all("__live" in plik.name for plik in pliki_zywe)
    assert {plik.name.split("__")[1].split(".")[0] for plik in pliki_atak} == {
        "print",
        "screen",
    }


def test_trening_konczy_sie_raportem_i_modelem(tmp_path):
    zrodlo = tmp_path / "zrodlo"
    _zrodlo_demo(zrodlo, ile=14)
    demo = tmp_path / "demo"
    przygotuj_dane_demo(
        folder=demo, zrodlo=zrodlo, maks_grup=12, seed=2, odswiez=True
    )

    raport = trenuj(
        folder=demo,
        iteracje=120,
        augmentacja=0,
        n_bootstrap=50,
        zapisz=True,
        zrodlo="demo",
        folder_modelu=tmp_path / "model",
    )

    assert 0.0 <= raport["prog"] <= 1.0
    assert raport["dane"]["podzial"]["train"]["probki"] > 0
    assert len(raport["wspolczynniki"]) == len(CECHY)
    assert 0.0 <= raport["metryki_test"]["accuracy"] <= 1.0
    assert 0.0 <= raport["metryki_test"]["far"] <= 1.0
    assert 0.0 <= raport["metryki_test"]["frr"] <= 1.0
    assert raport["metryki_heurystyka_test"] is not None
    assert "demo" in " ".join(raport["ostrzezenia"]).lower()

    model = wczytaj_model(tmp_path / "model" / "model.json")
    assert model["typ"] == "regresja_logistyczna"
    assert len(model["wagi"]) == len(CECHY)

    status = status_modelu(tmp_path / "model" / "model.json")
    assert status["dostepny"] is True
    assert status["zrodlo"] == "demo"
    assert status["metryki_test"]["accuracy"] >= 0.0
