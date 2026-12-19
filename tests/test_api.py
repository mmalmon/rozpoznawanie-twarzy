"""Testy API panelu (gui/server.py) bez kamery i bez modeli.

Podstawiamy "udawany" strumień kamery i silnik rozpoznawania. Dzięki temu
sprawdzamy walidację parametrów i przepływ rejestru obecności w kilka
sekund, bez otwierania sprzętu ani GPU.
"""

from __future__ import annotations

import json
from datetime import date

import pytest

import gui.server as serwer
from common.audyt_dostepu import AudytDostepu
from common.rejestr import RejestrObecnosci
from gui.server import utworz_aplikacje


class FakeStrumien:
    """Minimalny interfejs StrumienKamery używany przez endpointy."""

    def __init__(self) -> None:
        self.rejestr = None
        self.audyt = None
        self.prog_zycia = 0.6
        self.uruchomienia: list[dict] = []
        self.zapisane_proby: list[str] = []

    def ustaw_rejestr(self, rejestr):
        self.rejestr = rejestr

    def status(self) -> dict:
        return {
            "dziala": False,
            "tryb": "detekcja",
            "prog_zycia": self.prog_zycia,
            "twarze": 0,
        }

    def kamery(self) -> dict:
        return {"gotowe": True, "kamery": []}

    def odswiez_kamery_w_tle(self) -> None:
        pass

    def start(self, indeks, prog, proporcja, **opcje) -> None:
        self.uruchomienia.append(
            {
                "indeks": indeks,
                "prog": prog,
                "proporcja": proporcja,
                **opcje,
            }
        )

    def stop(self) -> None:
        pass

    def ustaw_emocje(self, wlaczone: bool) -> None:
        pass

    def ustaw_prog_zycia(self, prog: float) -> float:
        if not 0.0 <= prog <= 1.0:
            raise ValueError("Próg życia musi być liczbą od 0 do 1.")
        self.prog_zycia = float(prog)
        return self.prog_zycia

    def zapisz_probowke(self, klasa: str, grupa: str | None = None) -> dict:
        self.zapisane_proby.append(klasa)
        return {
            "klasa": klasa,
            "grupa": grupa or "zywa_0000",
            "plik": "data/liveness/zywe/zywa_0000.jpg",
            "numer": 0,
        }

    def wyjasnij(self, indeks: int, top: int = 5, siatka: int = 6) -> dict:
        return {"ok": True, "indeks": indeks}

    def resetuj_test_zycia(self) -> dict:
        return self.status()


class FakeSilnik:
    """Minimalny interfejs SilnikRozpoznawania używany przez endpointy."""

    def __init__(self) -> None:
        self.korekta = 0.0

    def status(self) -> dict:
        return {
            "gotowy": False,
            "osoby": [],
            "emocje_wlaczone": False,
            "korekta_progu": self.korekta,
        }

    def przygotuj_w_tle(self) -> bool:
        return False

    def ustaw_emocje(self, wlaczone: bool) -> None:
        pass

    def ustaw_korekte_progu(self, korekta: float) -> None:
        self.korekta = korekta

    def przeladuj_wzorce(self) -> int:
        return 0


@pytest.fixture
def klient(tmp_path):
    rejestr = RejestrObecnosci(sciezka=tmp_path / "rejestr.db")
    aplikacja = utworz_aplikacje(FakeStrumien(), FakeSilnik(), rejestr)
    aplikacja.config.update(TESTING=True)
    return aplikacja.test_client()


@pytest.fixture
def strumien_i_klient(tmp_path):
    """Klient API z podłączonym audytem i dostępem do nagranych wywołań."""
    strumien = FakeStrumien()
    strumien.audyt = AudytDostepu(sciezka=tmp_path / "audyt.db")
    rejestr = RejestrObecnosci(sciezka=tmp_path / "rejestr.db")
    aplikacja = utworz_aplikacje(strumien, FakeSilnik(), rejestr)
    aplikacja.config.update(TESTING=True)
    return strumien, aplikacja.test_client()


def test_index_i_podstawowe_endpointy(klient):
    strona = klient.get("/")
    assert strona.status_code == 200
    assert strona.mimetype == "text/html"

    status = klient.get("/api/status")
    assert status.status_code == 200
    assert status.get_json()["tryb"] == "detekcja"

    kamery = klient.get("/api/kamery")
    assert kamery.status_code == 200
    assert kamery.get_json()["gotowe"] is True

    model = klient.get("/api/model")
    assert model.status_code == 200
    assert model.get_json()["gotowy"] is False


def test_start_waliduje_parametry_i_tryb(klient):
    zle_liczby = klient.post("/api/start", json={"kamera": "pierwsza"})
    assert zle_liczby.status_code == 400

    zly_tryb = klient.post("/api/start", json={"tryb": "nie-ma-takiego"})
    assert zly_tryb.status_code == 400

    dobry = klient.post(
        "/api/start",
        json={"kamera": 1, "tryb": "detekcja", "prog": 0.7, "prog_zycia": 0.55},
    )
    assert dobry.status_code == 200
    assert dobry.get_json()["ok"] is True

    stop = klient.post("/api/stop")
    assert stop.status_code == 200
    assert stop.get_json()["ok"] is True


def test_zbieranie_waliduje_nazwe_osoby(klient):
    zla = klient.post("/api/zbieranie/start", json={"osoba": "Ala Nowak"})
    assert zla.status_code == 400

    dobra = klient.post("/api/zbieranie/start", json={"osoba": "Ala"})
    assert dobra.status_code == 200
    assert dobra.get_json()["ok"] is True


def test_model_emocje_i_korekta_progu(klient):
    assert klient.post("/api/model/przygotuj").status_code == 200
    assert klient.post("/api/model/emocje", json={"wlaczone": True}).status_code == 200

    zla = klient.post("/api/model/korekta", json={"korekta": "duzo"})
    assert zla.status_code == 400

    poza_zakresem = klient.post("/api/model/korekta", json={"korekta": 0.9})
    assert poza_zakresem.status_code == 400

    dobra = klient.post("/api/model/korekta", json={"korekta": -0.2})
    assert dobra.status_code == 200
    assert dobra.get_json()["ok"] is True


def test_antyspoofing_fuzja_ma_status(klient):
    status = klient.get("/api/antyspoofing/fuzja")
    assert status.status_code == 200
    dane = status.get_json()
    assert dane["ok"] is True
    assert "dostepny" in dane

    kalibracja = klient.get("/api/antyspoofing/fuzja/status")
    assert kalibracja.status_code == 200
    assert "stan" in kalibracja.get_json()


def test_rejestr_pelny_przeplyw(klient):
    dzis = date.today().isoformat()

    status = klient.get("/api/rejestr/status")
    assert status.status_code == 200
    assert status.get_json()["liczba_wpisow"] == 0

    dopisanie = klient.post("/api/rejestr/dopisz", json={"osoba": "Ala"})
    assert dopisanie.status_code == 200
    assert dopisanie.get_json()["wpis"]["osoba"] == "Ala"

    zla_nazwa = klient.post("/api/rejestr/dopisz", json={"osoba": "Ala Nowak"})
    assert zla_nazwa.status_code == 400

    dzien = klient.get("/api/rejestr/dzien", query_string={"data": dzis})
    assert dzien.status_code == 200
    assert dzien.get_json()["obecni"][0]["osoba"] == "Ala"

    zly_limit = klient.get("/api/rejestr/ostatnie", query_string={"limit": "abc"})
    assert zly_limit.status_code == 400

    ostatnie = klient.get("/api/rejestr/ostatnie", query_string={"limit": 5})
    assert ostatnie.status_code == 200
    assert len(ostatnie.get_json()["wpisy"]) == 1

    eksport = klient.get("/api/rejestr/eksport", query_string={"data": dzis})
    assert eksport.status_code == 200
    assert eksport.mimetype == "text/csv"
    assert eksport.data.startswith(b"\xef\xbb\xbf")

    brak_potwierdzenia = klient.post(
        "/api/rejestr/usun-dzien", json={"data": dzis, "potwierdzenie": "nie"}
    )
    assert brak_potwierdzenia.status_code == 400

    usuniecie = klient.post(
        "/api/rejestr/usun-dzien", json={"data": dzis, "potwierdzenie": dzis}
    )
    assert usuniecie.status_code == 200
    assert usuniecie.get_json()["usunieto"] == 1

    zle_potwierdzenie = klient.post(
        "/api/rejestr/wyczysc", json={"potwierdzenie": "TAK"}
    )
    assert zle_potwierdzenie.status_code == 400

    wyczyszczenie = klient.post(
        "/api/rejestr/wyczysc", json={"potwierdzenie": "WYCZYSC"}
    )
    assert wyczyszczenie.status_code == 200


def test_antyspoofing_prog_i_zapis_proby(klient):
    zly_prog = klient.post("/api/antyspoofing/prog", json={"prog": "duzo"})
    assert zly_prog.status_code == 400

    poza_zakresem = klient.post("/api/antyspoofing/prog", json={"prog": 1.5})
    assert poza_zakresem.status_code == 400

    dobry_prog = klient.post("/api/antyspoofing/prog", json={"prog": 0.7})
    assert dobry_prog.status_code == 200
    assert dobry_prog.get_json()["prog_zycia"] == 0.7

    zla_klasa = klient.post("/api/antyspoofing/zapisz", json={"klasa": "cos"})
    assert zla_klasa.status_code == 400

    zapis = klient.post("/api/antyspoofing/zapisz", json={"klasa": "zywe"})
    assert zapis.status_code == 200
    assert zapis.get_json()["probka"]["klasa"] == "zywe"


def test_antyspoofing_zbior_raport_i_ocena(klient, monkeypatch, tmp_path):
    monkeypatch.setattr(
        serwer,
        "policz_zbior_zycia",
        lambda: {"zywe": 4, "atak": 3, "razem": 7, "gotowe": True},
    )
    zbior = klient.get("/api/antyspoofing/zbior")
    assert zbior.status_code == 200
    assert zbior.get_json()["razem"] == 7
    assert zbior.get_json()["prog_zycia"] == 0.6

    monkeypatch.setattr(serwer, "PLIK_RAPORTU_ZYCIE", tmp_path / "brak.json")
    raport = klient.get("/api/antyspoofing/raport")
    assert raport.status_code == 200
    assert raport.get_json()["dostepny"] is False

    monkeypatch.setattr(
        serwer,
        "ocen_zbior_zycia",
        lambda prog, zapisz, n_bootstrap: {"prog": prog, "accuracy": 1.0},
    )
    zly_prog = klient.post("/api/antyspoofing/ocen", json={"prog": "zly"})
    assert zly_prog.status_code == 400

    ocena = klient.post("/api/antyspoofing/ocen", json={"prog": 0.65})
    assert ocena.status_code == 200
    assert ocena.get_json()["raport"]["prog"] == 0.65


def test_reset_aktywnego_testu_zycia(klient):
    odpowiedz = klient.post("/api/test-zycia/reset")
    assert odpowiedz.status_code == 200
    dane = odpowiedz.get_json()
    assert dane["ok"] is True
    assert dane["status"]["tryb"] == "detekcja"


def test_odpornosc_status_raport_i_wykres(klient, monkeypatch, tmp_path):
    status = klient.get("/api/odpornosc/status")
    assert status.status_code == 200
    assert "stan" in status.get_json()

    monkeypatch.setattr(serwer, "PLIK_RAPORTU_ODPORNOSCI", tmp_path / "brak.json")
    raport = klient.get("/api/odpornosc/raport")
    assert raport.status_code == 200
    assert raport.get_json()["dostepny"] is False

    wykres = klient.get("/api/odpornosc/wykres/nie-ma.png")
    assert wykres.status_code == 404


def test_karta_modelu_status_raport_i_markdown(klient, monkeypatch, tmp_path):
    status = klient.get("/api/karta-modelu/status")
    assert status.status_code == 200
    assert "stan" in status.get_json()

    monkeypatch.setattr(serwer, "PLIK_KARTY_JSON", tmp_path / "brak.json")
    raport = klient.get("/api/karta-modelu/raport")
    assert raport.status_code == 200
    assert raport.get_json()["dostepny"] is False

    monkeypatch.setattr(serwer, "PLIK_KARTY_MARKDOWN", tmp_path / "brak.md")
    markdown = klient.get("/api/karta-modelu/markdown")
    assert markdown.status_code == 200
    assert markdown.get_json()["dostepny"] is False

    pobierz = klient.get("/api/karta-modelu/pobierz")
    assert pobierz.status_code == 404

    wykres = klient.get("/api/karta-modelu/wykres/nie-ma.png")
    assert wykres.status_code == 404


def test_wyjasnianie_wymaga_trybu_rozpoznawania(klient):
    # FakeStrumien.wyjasnij zawsze odpowiada, ale endpoint sprawdza parametry.
    zle = klient.post("/api/xai/wyjasnij", json={"indeks": "pierwszy"})
    assert zle.status_code == 400


def test_kontrola_polityka_get_i_zapis(klient, monkeypatch):
    polityka = {
        "wymagaj_zycia": True,
        "metoda_zycia": "fuzja",
        "prog_zycia": 0.55,
        "min_podobienstwo": 0.5,
    }
    monkeypatch.setattr(serwer, "wczytaj_polityke", lambda: dict(polityka))

    def fake_zapisz(dane):
        wynik = dict(polityka)
        wynik.update(dane)
        wynik["zapisano"] = "2026-01-01T00:00:00"
        return wynik

    monkeypatch.setattr(serwer, "zapisz_polityke", fake_zapisz)

    odczyt = klient.get("/api/kontrola/polityka")
    assert odczyt.status_code == 200
    assert odczyt.get_json()["polityka"]["metoda_zycia"] == "fuzja"

    zapis = klient.post(
        "/api/kontrola/polityka",
        json={"metoda_zycia": "uczony", "prog_zycia": 0.7},
    )
    assert zapis.status_code == 200
    assert zapis.get_json()["polityka"]["metoda_zycia"] == "uczony"
    assert zapis.get_json()["polityka"]["prog_zycia"] == 0.7


def test_kontrola_audyt_bez_podlaczenia(klient):
    dane = klient.get("/api/kontrola/audyt").get_json()

    assert dane["ok"] is True
    assert dane["dostepny"] is False
    assert "nie jest podłączony" in dane["komunikat"]


def test_kontrola_audyt_i_wyczysc(strumien_i_klient):
    strumien, klient = strumien_i_klient

    puste = klient.get("/api/kontrola/audyt")
    assert puste.status_code == 200
    assert puste.get_json()["dostepny"] is True
    assert puste.get_json()["status"]["liczba_wpisow"] == 0

    assert (
        strumien.audyt.zapisz(
            {
                "osoba": "Ala",
                "status": "przyznany",
                "dostep": True,
                "podobienstwo": 0.91,
                "zycie_wynik": 0.88,
                "metoda_zycia": "fuzja",
                "powod": "test",
            },
            kamera=0,
            zrodlo="cli",
            wymus=True,
        )
        is True
    )

    dane = klient.get("/api/kontrola/audyt", query_string={"limit": 5}).get_json()
    assert dane["status"]["liczba_wpisow"] == 1
    assert dane["ostatnie"][0]["osoba"] == "Ala"

    zle = klient.post(
        "/api/kontrola/audyt/wyczysc", json={"potwierdzenie": "nie"}
    )
    assert zle.status_code == 400

    dobre = klient.post(
        "/api/kontrola/audyt/wyczysc", json={"potwierdzenie": "WYCZYSC"}
    )
    assert dobre.status_code == 200
    assert dobre.get_json()["usunieto"] == 1
    assert dobre.get_json()["status"]["liczba_wpisow"] == 0


def test_start_kontrola_przekazuje_polityke(strumien_i_klient):
    strumien, klient = strumien_i_klient

    odpowiedz = klient.post(
        "/api/start",
        json={
            "kamera": 0,
            "tryb": "kontrola",
            "metoda_zycia": "fuzja",
            "prog_zycia": 0.62,
            "wymagaj_zycia": False,
        },
    )

    assert odpowiedz.status_code == 200
    uruchomienie = strumien.uruchomienia[-1]
    assert uruchomienie["tryb"] == "kontrola"
    assert uruchomienie["metoda_zycia"] == "fuzja"
    assert uruchomienie["prog_zycia"] == 0.62
    assert uruchomienie["wymagaj_zycia"] is False


# ------------------------------------------------------------- ustawienia treningu
def test_api_trening_ustawienia_zwraca_presety(klient):
    odpowiedz = klient.get("/api/trening/ustawienia")
    assert odpowiedz.status_code == 200
    dane = odpowiedz.get_json()
    assert dane["ok"] is True
    assert set(dane["presety"]) >= {"auto", "cpu", "gpu"}
    assert dane["domyslne"]["batch_size"] == 32
    assert dane["presety"]["cpu"]["ustawienia"]["urzadzenie"] == "cpu"
    assert "epok" in dane["informacja"].lower()


def test_api_trening_start_odrzuca_zle_ustawienia(klient):
    zly_batch = klient.post(
        "/api/trening/start",
        json={"preset": "manual", "ustawienia": {"batch_size": 0}},
    )
    assert zly_batch.status_code == 400
    assert zly_batch.get_json()["ok"] is False

    zly_preset = klient.post(
        "/api/trening/start", json={"preset": "kwantowy", "ustawienia": {}}
    )
    assert zly_preset.status_code == 400


def test_api_antyspoofing_ustawienia_zwraca_presety(klient):
    odpowiedz = klient.get("/api/antyspoofing/trening/ustawienia")
    assert odpowiedz.status_code == 200
    dane = odpowiedz.get_json()
    assert dane["ok"] is True
    assert set(dane["presety"]) >= {"domyslny", "szybki", "dokladny"}
    assert dane["domyslne"]["iteracje"] == 800
    assert dane["domyslne"]["epoki"] is None


def test_api_antyspoofing_start_odrzuca_zle_ustawienia(klient):
    zle = klient.post(
        "/api/antyspoofing/trening/start",
        json={"demo": False, "preset": "manual", "ustawienia": {"tempo": 0}},
    )
    assert zle.status_code == 400
    assert zle.get_json()["ok"] is False


# ------------------------------------------------------------------ sandbox
def test_api_sandbox_status(klient):
    odpowiedz = klient.get("/api/sandbox/status")
    assert odpowiedz.status_code == 200
    dane = odpowiedz.get_json()
    assert dane["ok"] is True
    assert "liczba_zdjec" in dane
    assert "liczba_osob" in dane
    assert "raport" in dane
    assert "raport_embeddingi" in dane
    assert "embeddingi_png" in dane


def test_api_sandbox_generuj_walidacja(klient):
    assert klient.post("/api/sandbox/generuj", json={"osoby": 0}).status_code == 400
    assert (
        klient.post("/api/sandbox/generuj", json={"zdjec_na_osobe": 1}).status_code
        == 400
    )
    assert klient.post("/api/sandbox/generuj", json={"rozmiar": 10}).status_code == 400


def test_api_sandbox_generuj_ok(klient, monkeypatch):
    wywolania: dict = {}

    def fake_generuj(**kwargs):
        wywolania.update(kwargs)
        return {
            "osoby": kwargs["osoby"],
            "zdjecia": 4,
            "katalog": str(kwargs["katalog"]),
        }

    monkeypatch.setattr(serwer, "generuj_twarze", fake_generuj)
    odpowiedz = klient.post(
        "/api/sandbox/generuj",
        json={"osoby": 2, "zdjec_na_osobe": 4, "seed": 1, "rozmiar": 96},
    )
    assert odpowiedz.status_code == 200
    dane = odpowiedz.get_json()
    assert dane["ok"] is True
    assert dane["wynik"]["osoby"] == 2
    assert wywolania["osoby"] == 2
    assert wywolania["zdjec_na_osobe"] == 4
    assert "status" in dane


def test_api_sandbox_lab_ok(klient, monkeypatch, tmp_path):
    katalog = tmp_path / "sandbox"
    (katalog / "wyniki").mkdir(parents=True)
    (katalog / "metryki.csv").write_text("osoba,plik\n", encoding="utf-8")
    raport = {
        "accuracy": 0.9,
        "precision_okulary": 0.9,
        "recall_okulary": 0.9,
        "f1_okulary": 0.9,
        "liczba_zdjec": 4,
        "liczba_osob": 2,
        "liczba_train": 3,
        "liczba_test": 1,
        "podzial": "grupowy",
        "macierz_pomylek": [[1, 0], [0, 1]],
    }
    (katalog / "wyniki" / "lab_01.json").write_text(
        json.dumps(raport), encoding="utf-8"
    )

    class Wynik:
        returncode = 0
        stdout = "ok"
        stderr = ""

    monkeypatch.setattr(serwer, "FOLDER_SANDBOX", katalog)
    monkeypatch.setattr(serwer.subprocess, "run", lambda *a, **k: Wynik())
    odpowiedz = klient.post("/api/sandbox/lab", json={})
    assert odpowiedz.status_code == 200
    dane = odpowiedz.get_json()
    assert dane["ok"] is True
    assert dane["raport"]["accuracy"] == 0.9


def test_api_sandbox_lab_bez_danych(klient, monkeypatch, tmp_path):
    katalog = tmp_path / "pusty"
    katalog.mkdir()
    monkeypatch.setattr(serwer, "FOLDER_SANDBOX", katalog)
    odpowiedz = klient.post("/api/sandbox/lab", json={})
    assert odpowiedz.status_code == 400
    assert odpowiedz.get_json()["ok"] is False


def test_api_sandbox_lab3_ok(klient, monkeypatch, tmp_path):
    katalog = tmp_path / "sandbox"
    (katalog / "wyniki").mkdir(parents=True)
    (katalog / "metryki.csv").write_text("osoba,plik\n", encoding="utf-8")
    raport = {
        "zrodlo": "piksele 32×32",
        "metoda": "pca",
        "liczba_zdjec": 4,
        "liczba_osob": 2,
        "accuracy_1nn_loo": 0.75,
        "liczba_pomylek": 1,
        "punkty": [],
        "uwaga": "test",
    }
    (katalog / "wyniki" / "lab_03.json").write_text(
        json.dumps(raport), encoding="utf-8"
    )

    class Wynik:
        returncode = 0
        stdout = "ok"
        stderr = ""

    monkeypatch.setattr(serwer, "FOLDER_SANDBOX", katalog)
    monkeypatch.setattr(serwer.subprocess, "run", lambda *a, **k: Wynik())
    odpowiedz = klient.post("/api/sandbox/lab3", json={})
    assert odpowiedz.status_code == 200
    dane = odpowiedz.get_json()
    assert dane["ok"] is True
    assert dane["raport"]["zrodlo"] == "piksele 32×32"
    assert dane["status"]["raport_embeddingi"]["accuracy_1nn_loo"] == 0.75


def test_api_sandbox_lab3_bez_danych(klient, monkeypatch, tmp_path):
    katalog = tmp_path / "pusty3"
    katalog.mkdir()
    monkeypatch.setattr(serwer, "FOLDER_SANDBOX", katalog)
    odpowiedz = klient.post("/api/sandbox/lab3", json={})
    assert odpowiedz.status_code == 400
    assert odpowiedz.get_json()["ok"] is False


# ------------------------------------------------------------- próg decyzyjny
def test_api_prog_symulacja(klient):
    odpowiedz = klient.get("/api/prog/symulacja?prog=0.6&separacja=1.0&seed=42")
    assert odpowiedz.status_code == 200
    dane = odpowiedz.get_json()
    assert dane["ok"] is True
    for klucz in ("far", "frr", "accuracy", "eer", "tp", "fp", "tn", "fn"):
        assert klucz in dane
    assert 0.0 <= dane["far"] <= 1.0
    assert 0.0 <= dane["frr"] <= 1.0
    assert 0.0 <= dane["accuracy"] <= 1.0
    assert len(dane["histogram"]["swoi"]) == 20
    assert len(dane["histogram"]["obcy"]) == 20


def test_api_prog_symulacja_walidacja(klient):
    assert klient.get("/api/prog/symulacja?prog=1.5").status_code == 400
    assert klient.get("/api/prog/symulacja?separacja=3").status_code == 400
    assert klient.get("/api/prog/symulacja?prog=abc").status_code == 400


def test_api_prog_wyzszy_prog_zmniejsza_far(klient):
    niski = klient.get(
        "/api/prog/symulacja?prog=0.2&separacja=1.0&seed=42"
    ).get_json()
    wysoki = klient.get(
        "/api/prog/symulacja?prog=0.9&separacja=1.0&seed=42"
    ).get_json()
    assert wysoki["far"] <= niski["far"]
    assert wysoki["frr"] >= niski["frr"]


# -------------------------------------------------------------------- quiz
def test_api_quiz_lista(klient):
    odpowiedz = klient.get("/api/quiz/lista")
    assert odpowiedz.status_code == 200
    dane = odpowiedz.get_json()
    assert dane["ok"] is True
    assert any(quiz["id"] == "podstawy" for quiz in dane["quizy"])


def test_api_quiz_pobierz_nie_ujawnia_odpowiedzi(klient):
    odpowiedz = klient.get("/api/quiz/podstawy")
    assert odpowiedz.status_code == 200
    dane = odpowiedz.get_json()
    assert dane["ok"] is True
    assert dane["pytania"]
    assert "poprawna" not in dane["pytania"][0]
    assert "wyjasnienie" not in dane["pytania"][0]


def test_api_quiz_odpowiedz(klient):
    dobra = klient.post(
        "/api/quiz/odpowiedz",
        json={"quiz_id": "podstawy", "pytanie_id": "p1", "wybor": "B"},
    )
    assert dobra.status_code == 200
    assert dobra.get_json()["poprawna"] is True

    zla = klient.post(
        "/api/quiz/odpowiedz",
        json={"quiz_id": "podstawy", "pytanie_id": "p1", "wybor": "A"},
    )
    assert zla.status_code == 200
    assert zla.get_json()["poprawna"] is False

    brak = klient.post(
        "/api/quiz/odpowiedz",
        json={"quiz_id": "podstawy", "pytanie_id": "p1", "wybor": "Z"},
    )
    assert brak.status_code == 400


def test_api_quiz_zapisz_i_eksport(klient, monkeypatch, tmp_path):
    plik = tmp_path / "wyniki.jsonl"
    monkeypatch.setattr(serwer, "PLIK_WYNIKOW_QUIZU", plik)
    odpowiedz = klient.post(
        "/api/quiz/zapisz",
        json={
            "quiz_id": "podstawy",
            "wynik": 7,
            "total": 9,
            "identyfikator": "grupa 1",
            "bledy": ["p2"],
        },
    )
    assert odpowiedz.status_code == 200
    assert odpowiedz.get_json()["rekord"]["bledy"] == ["p2"]
    assert odpowiedz.get_json()["ok"] is True
    assert plik.is_file()

    eksport = klient.get("/api/quiz/eksport.csv")
    assert eksport.status_code == 200
    tekst = eksport.get_data(as_text=True)
    assert "grupa 1" in tekst
    assert "podstawy" in tekst


def test_api_quiz_zapisz_zly_total(klient, monkeypatch, tmp_path):
    monkeypatch.setattr(serwer, "PLIK_WYNIKOW_QUIZU", tmp_path / "wyniki.jsonl")
    odpowiedz = klient.post(
        "/api/quiz/zapisz",
        json={"quiz_id": "podstawy", "wynik": 1, "total": 99},
    )
    assert odpowiedz.status_code == 400


def _zapisz_run(
    folder,
    run_id,
    *,
    metryki,
    nazwa="lab01",
    czas="2026-12-13T10:00:00",
    artefakty=(),
):
    """Tworzy minimalny run.json w podanym katalogu (bez Git i modeli)."""

    katalog = folder / run_id
    katalog.mkdir(parents=True, exist_ok=True)
    run = {
        "wersja": 1,
        "id": run_id,
        "nazwa": nazwa,
        "czas": czas,
        "git_commit": "abc1234",
        "konfiguracja": {"seed": 42},
        "metryki": metryki,
        "artefakty": list(artefakty),
        "notatki": "",
    }
    (katalog / "run.json").write_text(
        json.dumps(run, ensure_ascii=False), encoding="utf-8"
    )
    return run


def test_dziennik_lista_bez_katalogu(klient, monkeypatch, tmp_path):
    monkeypatch.setattr(serwer.dziennik, "FOLDER_RUNOW", tmp_path / "runs")
    odpowiedz = klient.get("/api/dziennik/lista")
    assert odpowiedz.status_code == 200
    dane = odpowiedz.get_json()
    assert dane["ok"] is True
    assert dane["runs"] == []
    assert dane["dostepny"] is False


def test_dziennik_lista_szczegoly_i_artefakt(klient, monkeypatch, tmp_path):
    folder = tmp_path / "runs"
    _zapisz_run(folder, "20261213_100000_lab01", metryki={"accuracy": 0.9})
    _zapisz_run(
        folder,
        "20261213_110000_lab03",
        metryki={"accuracy_1nn_loo": 0.75},
        nazwa="lab03",
        czas="2026-12-13T11:00:00",
        artefakty=("macierz.png",),
    )
    (folder / "20261213_110000_lab03" / "macierz.png").write_bytes(b"\x89PNG\r\n")
    monkeypatch.setattr(serwer.dziennik, "FOLDER_RUNOW", folder)

    lista = klient.get("/api/dziennik/lista").get_json()
    assert lista["ok"] is True
    assert [run["id"] for run in lista["runs"]] == [
        "20261213_110000_lab03",
        "20261213_100000_lab01",
    ]

    szczegoly = klient.get("/api/dziennik/run/20261213_110000_lab03")
    assert szczegoly.status_code == 200
    dane = szczegoly.get_json()
    assert dane["ok"] is True
    assert dane["run"]["nazwa"] == "lab03"
    assert "ID: 20261213_110000_lab03" in dane["tekst"]
    assert "accuracy_1nn_loo" in dane["tekst"]

    brak = klient.get("/api/dziennik/run/nie-ma")
    assert brak.status_code == 404

    # Próba wyjścia poza katalog runów nie może nic odczytać.
    assert klient.get("/api/dziennik/run/..").status_code == 404
    assert klient.get("/api/dziennik/run/.ukryty").status_code == 404

    artefakt = klient.get(
        "/api/dziennik/artefakt/20261213_110000_lab03/macierz.png"
    )
    assert artefakt.status_code == 200
    assert artefakt.mimetype == "image/png"

    nie_artefakt = klient.get(
        "/api/dziennik/artefakt/20261213_100000_lab01/run.json"
    )
    assert nie_artefakt.status_code == 404


def test_dziennik_porownaj(klient, monkeypatch, tmp_path):
    folder = tmp_path / "runs"
    _zapisz_run(folder, "run_a", metryki={"accuracy": 0.9, "f1_okulary": 0.8})
    _zapisz_run(
        folder,
        "run_b",
        metryki={"accuracy": 0.7, "f1_okulary": 0.6},
        czas="2026-12-13T11:00:00",
    )
    monkeypatch.setattr(serwer.dziennik, "FOLDER_RUNOW", folder)

    odpowiedz = klient.get("/api/dziennik/porownaj?ids=run_a,run_b")
    assert odpowiedz.status_code == 200
    dane = odpowiedz.get_json()
    assert dane["ok"] is True
    assert [run["id"] for run in dane["runy"]] == ["run_a", "run_b"]
    assert "accuracy" in dane["tabela"]
    assert "run_a" in dane["tabela"] and "run_b" in dane["tabela"]

    za_malo = klient.get("/api/dziennik/porownaj?ids=run_a")
    assert za_malo.status_code == 400

    brak = klient.get("/api/dziennik/porownaj?ids=run_a,nie-ma")
    assert brak.status_code == 404

    za_duzo = klient.get("/api/dziennik/porownaj?ids=a,b,c,d,e,f,g")
    assert za_duzo.status_code == 400


def test_api_porownanie_modeli(klient, monkeypatch, tmp_path):
    from common.sandbox import generuj_twarze

    katalog = tmp_path / "sandbox"
    generuj_twarze(
        katalog=katalog, osoby=3, zdjec_na_osobe=6, seed=2, rozmiar=64
    )
    monkeypatch.setattr(serwer, "FOLDER_SANDBOX", katalog)

    odpowiedz = klient.get("/api/porownanie-modeli?prog=0.5")
    assert odpowiedz.status_code == 200
    dane = odpowiedz.get_json()
    assert dane["ok"] is True
    wynik = dane["wynik"]
    assert wynik["klasy"] == ["osoba_01", "osoba_02", "osoba_03"]
    assert len(wynik["metody"]) == 3
    for metoda in wynik["metody"]:
        assert 0.0 <= metoda["accuracy"] <= 1.0
        assert len(metoda["macierz"]) == 3

    zly_prog = klient.get("/api/porownanie-modeli?prog=2")
    assert zly_prog.status_code == 400


def test_api_porownanie_modeli_bez_danych(klient, monkeypatch, tmp_path):
    monkeypatch.setattr(serwer, "FOLDER_SANDBOX", tmp_path / "brak")
    odpowiedz = klient.get("/api/porownanie-modeli")
    assert odpowiedz.status_code == 400
    assert "metryki" in odpowiedz.get_json()["komunikat"].lower()


# ------------------------------------------------------------ panel nauczyciela
def _zapisz_jsonl(plik, rekordy) -> None:
    """Zapisuje rekordy jako JSONL (bez zależności od banku quizów)."""

    plik.parent.mkdir(parents=True, exist_ok=True)
    linie = [json.dumps(rekord, ensure_ascii=False) for rekord in rekordy]
    plik.write_text("\n".join(linie) + "\n", encoding="utf-8")


def _podstaw_raport(monkeypatch, tmp_path, *, quizy=(), laby=(), runy=()):
    """Monkeypatchuje źródła raportu nauczyciela i zwraca ich ścieżki."""

    plik_quizow = tmp_path / "quiz" / "wyniki.jsonl"
    plik_labow = tmp_path / "lab" / "wyniki.jsonl"
    if quizy:
        _zapisz_jsonl(plik_quizow, quizy)
    if laby:
        _zapisz_jsonl(plik_labow, laby)
    monkeypatch.setattr(serwer, "PLIK_WYNIKOW_QUIZU", plik_quizow)
    monkeypatch.setattr(serwer, "PLIK_WYNIKOW_LABOW", plik_labow)
    monkeypatch.setattr(serwer.dziennik, "lista_runow", lambda *a, **k: list(runy))
    return plik_quizow, plik_labow


def test_api_nauczyciel_raport_bez_plikow(klient, monkeypatch, tmp_path):
    _podstaw_raport(monkeypatch, tmp_path)

    odpowiedz = klient.get("/api/nauczyciel/raport")
    assert odpowiedz.status_code == 200
    dane = odpowiedz.get_json()
    assert dane["ok"] is True
    raport = dane["raport"]
    assert raport["liczba_wynikow"] == 0
    assert raport["liczba_osob"] == 0
    assert raport["quizy"] == {}
    assert raport["osoby"] == {}
    assert raport["runy"] == []


def test_api_nauczyciel_raport_z_danych_quizow_i_labow(
    klient, monkeypatch, tmp_path
):
    _podstaw_raport(
        monkeypatch,
        tmp_path,
        quizy=[
            {"quiz": "podstawy", "procent": 77.8, "identyfikator": "ala",
             "bledy": ["p1", "p2"]},
            {"quiz": "podstawy", "procent": 100.0, "identyfikator": "ala",
             "bledy": []},
            {"quiz": "metryki", "procent": 50.0, "identyfikator": "bob",
             "bledy": ["m1"]},
        ],
        laby=[
            {"lab": 1, "uczen": "ala", "ok": True,
             "czas": "2026-01-01T10:00:00", "nazwa": "Pierwszy krok"},
            {"lab": 2, "uczen": "bob", "ok": False,
             "czas": "2026-01-01T10:00:00", "nazwa": "Drugi krok"},
        ],
    )

    raport = klient.get("/api/nauczyciel/raport").get_json()["raport"]

    assert raport["liczba_wynikow"] == 3
    assert raport["liczba_osob"] == 2
    assert raport["quizy"]["podstawy"]["liczba_wynikow"] == 2
    assert raport["quizy"]["podstawy"]["liczba_osob"] == 1
    assert raport["quizy"]["podstawy"]["sredni_procent"] == 88.9
    assert raport["osoby"]["ala"]["liczba_wynikow"] == 2
    assert raport["osoby"]["ala"]["sredni_procent"] == 88.9
    assert raport["osoby_quizy"]["bob"]["metryki"]["sredni_procent"] == 50.0
    assert [b["id"] for b in raport["typowe_bledy"]["podstawy"]] == ["p1", "p2"]

    laby = raport["laby"]
    assert laby["uczniowie"]["ala"]["1"]["ok"] is True
    assert laby["uczniowie"]["bob"]["2"]["ok"] is False
    assert laby["podsumowanie"]["1"]["nazwa"] == "Pierwszy krok"
    assert laby["podsumowanie"]["1"]["liczba_osob"] == 1
    assert laby["podsumowanie"]["1"]["liczba_ok"] == 1


def test_api_nauczyciel_raport_top_ogranicza_bledy(klient, monkeypatch, tmp_path):
    bledy = [f"q{numer:02d}" for numer in range(60)]
    _podstaw_raport(
        monkeypatch,
        tmp_path,
        quizy=[{"quiz": "podstawy", "procent": 0.0, "identyfikator": "ala",
                "bledy": bledy}],
    )

    domyslnie = klient.get("/api/nauczyciel/raport").get_json()["raport"]
    assert len(domyslnie["typowe_bledy"]["podstawy"]) == 5

    jeden = klient.get(
        "/api/nauczyciel/raport", query_string={"top": 1}
    ).get_json()["raport"]
    assert len(jeden["typowe_bledy"]["podstawy"]) == 1

    # 999 jest większe niż limit, ale endpoint przycina je do 50.
    wiele = klient.get(
        "/api/nauczyciel/raport", query_string={"top": 999}
    )
    assert wiele.status_code == 200
    assert len(wiele.get_json()["raport"]["typowe_bledy"]["podstawy"]) == 50


def test_api_nauczyciel_raport_top_walidacja(klient, monkeypatch, tmp_path):
    _podstaw_raport(monkeypatch, tmp_path)

    for zly in ("0", "abc"):
        odpowiedz = klient.get(
            "/api/nauczyciel/raport", query_string={"top": zly}
        )
        assert odpowiedz.status_code == 400
        assert odpowiedz.get_json()["ok"] is False


def test_api_nauczyciel_raport_bez_runow(klient, monkeypatch, tmp_path):
    runy = [{"id": "run_a", "nazwa": "lab01"}, {"id": "run_b", "nazwa": "lab03"}]
    _podstaw_raport(monkeypatch, tmp_path, runy=runy)

    z_runami = klient.get("/api/nauczyciel/raport").get_json()["raport"]
    assert [run["id"] for run in z_runami["runy"]] == ["run_a", "run_b"]

    bez = klient.get(
        "/api/nauczyciel/raport", query_string={"bez_runow": 1}
    ).get_json()["raport"]
    assert bez["runy"] == []


def test_api_nauczyciel_raport_nieoczekiwany_blad(klient, monkeypatch, tmp_path):
    _podstaw_raport(monkeypatch, tmp_path)

    def wybuch(*args, **kwargs):
        raise RuntimeError("baza padła")

    monkeypatch.setattr(serwer.raport_nauczyciela, "zbuduj_raport", wybuch)

    odpowiedz = klient.get("/api/nauczyciel/raport")
    assert odpowiedz.status_code == 500
    dane = odpowiedz.get_json()
    assert dane["ok"] is False
    assert "baza padła" in dane["komunikat"]


def test_api_nauczyciel_raport_markdown(klient, monkeypatch, tmp_path):
    _podstaw_raport(
        monkeypatch,
        tmp_path,
        quizy=[{"quiz": "podstawy", "procent": 50.0, "identyfikator": "ala",
                "bledy": ["p1"]}],
    )

    odpowiedz = klient.get("/api/nauczyciel/raport.md")
    assert odpowiedz.status_code == 200
    assert odpowiedz.mimetype == "text/markdown"
    assert "attachment" in odpowiedz.headers["Content-Disposition"]
    assert "Panel nauczyciela" in odpowiedz.get_data(as_text=True)


def test_api_nauczyciel_raport_csv(klient, monkeypatch, tmp_path):
    _podstaw_raport(
        monkeypatch,
        tmp_path,
        quizy=[{"quiz": "podstawy", "procent": 50.0, "identyfikator": "ala",
                "bledy": []}],
    )

    odpowiedz = klient.get("/api/nauczyciel/raport.csv")
    assert odpowiedz.status_code == 200
    assert odpowiedz.mimetype == "text/csv"
    assert "attachment" in odpowiedz.headers["Content-Disposition"]
    tekst = odpowiedz.get_data(as_text=True)
    assert tekst.splitlines()[0].startswith("identyfikator")
    assert "ala" in tekst
