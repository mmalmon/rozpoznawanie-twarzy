"""Testy ustawień treningu rozpoznawania (skrypt 03).

Nie importujemy PyTorcha ani OpenCV — moduł ustawień jest celowo lekki, więc
te testy działają w każdym środowisku CI.
"""

from __future__ import annotations

import json

import pytest

from common.ustawienia_treningu import (
    DOMYSLNE_WARIANTY_JASNOSCI,
    PRESETY_TRENINGU,
    UstawieniaTreningu,
    argumenty_cli,
    parsuj_warianty_jasnosci,
    podsumowanie,
    warianty_do_tekstu,
    warianty_z_modelu,
    zbuduj_ustawienia,
)


def test_domyslne_ustawienia_nie_zmieniaja_dotychczasowego_zachowania():
    ustawienia = UstawieniaTreningu()
    assert ustawienia.urzadzenie == "auto"
    assert ustawienia.batch_size == 32
    assert ustawienia.margines_bezpieczenstwa == 0.03
    assert ustawienia.warianty_jasnosci == DOMYSLNE_WARIANTY_JASNOSCI
    assert ustawienia.maks_wzorcow_na_jasnosc == 128
    assert ustawienia.liczba_workerow == 2


def test_preset_cpu_jest_oszczedny_i_jednoznaczny():
    ustawienia = zbuduj_ustawienia("cpu")
    assert ustawienia.urzadzenie == "cpu"
    assert ustawienia.batch_size == 16
    assert "cpu" in PRESETY_TRENINGU


def test_preset_gpu_jest_szybszy_i_jednoznaczny():
    ustawienia = zbuduj_ustawienia("gpu")
    assert ustawienia.urzadzenie == "gpu"
    assert ustawienia.batch_size == 64
    assert ustawienia.liczba_workerow == 4


def test_preset_niski_oszczedza_ram_i_watki():
    ustawienia = zbuduj_ustawienia("niski")
    assert ustawienia.urzadzenie == "cpu"
    assert ustawienia.batch_size == 8
    assert ustawienia.liczba_workerow == 0
    assert ustawienia.warianty_jasnosci == (0.8, 1.0, 1.2)
    assert ustawienia.maks_wzorcow_na_jasnosc == 64
    assert "niski" in PRESETY_TRENINGU


def test_reczne_wartosci_maja_pierwszenstwo_nad_presetem():
    ustawienia = zbuduj_ustawienia(
        "cpu", {"batch_size": 8, "margines_bezpieczenstwa": 0.1}
    )
    assert ustawienia.urzadzenie == "cpu"  # z presetu
    assert ustawienia.batch_size == 8  # z nadpisania
    assert ustawienia.margines_bezpieczenstwa == 0.1


def test_tryb_manual_uzywa_wartosci_domyslnych():
    assert zbuduj_ustawienia("manual") == UstawieniaTreningu()


def test_nieznany_preset_daje_czytelny_blad():
    with pytest.raises(ValueError, match="Nieznany preset"):
        zbuduj_ustawienia("kwantowy")


def test_cuda_jest_akceptowana_jako_alias_gpu():
    assert zbuduj_ustawienia("manual", {"urzadzenie": "CUDA"}).urzadzenie == "gpu"


def test_nieznane_ustawienie_jest_odrzucane():
    with pytest.raises(ValueError, match="Nieznane ustawienie"):
        zbuduj_ustawienia("manual", {"epoki": 10})


def test_urzadzenie_spoza_listy_jest_odrzucane():
    with pytest.raises(ValueError, match="Urządzenie"):
        zbuduj_ustawienia("manual", {"urzadzenie": "tpu"})


@pytest.mark.parametrize("batch", [0, -1, 513, 16.5, "duzo", True])
def test_batch_size_musi_byc_poprawna_liczba(batch):
    with pytest.raises(ValueError, match="batch_size"):
        zbuduj_ustawienia("manual", {"batch_size": batch})


@pytest.mark.parametrize("margines", [-0.1, 0.6, "abc", float("nan")])
def test_margines_musi_byc_w_zakresie(margines):
    with pytest.raises(ValueError, match="margines_bezpieczenstwa"):
        zbuduj_ustawienia("manual", {"margines_bezpieczenstwa": margines})


def test_warianty_jasnosci_przyjmuja_przecinki():
    assert parsuj_warianty_jasnosci("0.65,1.0,1.4") == (0.65, 1.0, 1.4)


def test_warianty_jasnosci_przyjmuja_sredniki_i_przecinek_dziesietny():
    assert parsuj_warianty_jasnosci("0,65; 1,0; 1,4") == (0.65, 1.0, 1.4)


def test_warianty_jasnosci_przyjmuja_liste_liczb():
    assert parsuj_warianty_jasnosci([0.5, 1, 1.5]) == (0.5, 1.0, 1.5)


@pytest.mark.parametrize("wartosc", ["", "  ", ",", "0.5,,1.0", []])
def test_pusta_lista_wariantow_jest_bledem(wartosc):
    with pytest.raises(ValueError, match="co najmniej jeden wariant"):
        parsuj_warianty_jasnosci(wartosc)


def test_za_duzo_wariantow_jest_bledem():
    with pytest.raises(ValueError, match="najwyżej"):
        parsuj_warianty_jasnosci("0.5,0.6,0.7,0.8,0.9,1.0,1.1,1.2")


def test_wariant_poza_zakresem_jest_bledem():
    with pytest.raises(ValueError, match="wariant jasności"):
        parsuj_warianty_jasnosci("0.65,9.0")


def test_warianty_do_tekstu_i_argumenty_cli():
    ustawienia = zbuduj_ustawienia(
        "manual", {"warianty_jasnosci": (0.5, 1.0, 1.5), "batch_size": 4}
    )
    assert warianty_do_tekstu(ustawienia.warianty_jasnosci) == "0.5,1,1.5"
    argumenty = argumenty_cli(ustawienia)
    assert argumenty[argumenty.index("--warianty-jasnosci") + 1] == "0.5,1,1.5"
    assert argumenty[argumenty.index("--batch-size") + 1] == "4"
    assert argumenty[argumenty.index("--urzadzenie") + 1] == "auto"


def test_do_json_zamienia_krotke_na_liste():
    dane = zbuduj_ustawienia("gpu").do_json()
    assert dane["warianty_jasnosci"] == [0.65, 1.0, 1.4]
    assert dane["urzadzenie"] == "gpu"
    # JSON musi się serializować bez własnych konwerterów.
    assert json.loads(json.dumps(dane))["batch_size"] == 64


def test_podsumowanie_zawiera_najwazniejsze_pola():
    tekst = podsumowanie(zbuduj_ustawienia("cpu"))
    assert "urządzenie=cpu" in tekst
    assert "batch=16" in tekst
    assert "workers=" in tekst


def test_warianty_z_modelu_czyta_zapisane_ustawienia(tmp_path):
    sciezka = tmp_path / "wzorce.json"
    sciezka.write_text(
        json.dumps({"ustawienia_treningu": {"warianty_jasnosci": [0.5, 1.0, 1.5]}}),
        encoding="utf-8",
    )
    assert warianty_z_modelu(sciezka) == (0.5, 1.0, 1.5)


def test_warianty_z_modelu_wraca_do_domyslnych_dla_starego_pliku(tmp_path):
    sciezka = tmp_path / "wzorce.json"
    sciezka.write_text(json.dumps({"osoby": {}}), encoding="utf-8")
    assert warianty_z_modelu(sciezka) == DOMYSLNE_WARIANTY_JASNOSCI


def test_warianty_z_modelu_ignoruje_uszkodzony_plik(tmp_path):
    sciezka = tmp_path / "wzorce.json"
    sciezka.write_text("{to nie json", encoding="utf-8")
    assert warianty_z_modelu(sciezka) == DOMYSLNE_WARIANTY_JASNOSCI
