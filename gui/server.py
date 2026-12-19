"""Lokalny serwer Flask obsługujący panel GUI.

Serwer nasłuchuje WYŁĄCZNIE na 127.0.0.1 (loopback) i jest uruchamiany
wewnątrz okna desktopowego z gui/main.py. Przeglądarka ani internet nie mają
do niego dostępu z zewnątrz - to celowe, bo endpointy sterują kamerą,
zapisują zdjęcia twarzy i uruchamiają trening.

Endpointy:
  GET  /                          widok panelu
  GET  /video                     strumień MJPEG z kamery
  GET  /api/kamery                lista kamer (skanowanie w tle)
  POST /api/kamery/odswiez        ponowne skanowanie kamer
  GET  /api/status                stan kamery/trybu
  POST /api/start                 start podglądu (tryb, emocje, osoba, cel)
  POST /api/stop                  stop podglądu

  GET  /api/model                 stan silnika rozpoznawania
  POST /api/model/przygotuj       wczytanie modeli w tle
  POST /api/model/emocje          włącz/wyłącz emocje

  POST /api/zbieranie/start       start zbierania twarzy do data/raw
  POST /api/zbieranie/stop        stop zbierania

  GET  /api/trening/status        stan treningu (etap, %, log)
  POST /api/trening/start         uruchom 02 + 03
  POST /api/trening/stop          przerwij trening

  GET  /api/baza                  osoby, liczba zdjęć, informacje o modelu
  GET  /api/baza/<osoba>/zdjecie  przykładowe zdjęcie osoby
  POST /api/baza/usun             usuń osobę (opcjonalnie przetrenuj)

  GET  /api/ewaluacja/status      stan ewaluacji (etap, %, log)
  POST /api/ewaluacja/start       uruchom 07_ewaluacja.py
  POST /api/ewaluacja/stop        przerwij ewaluację
  GET  /api/ewaluacja/raport      ostatni raport JSON
  GET  /api/ewaluacja/wykres/<n>  wykres PNG z models/ewaluacja/wykresy
  GET  /api/ewaluacja/pomylka/<n> zdjęcie z galerii pomyłek

  GET  /api/eksperymenty/status      stan eksperymentów (etap, %, log)
  POST /api/eksperymenty/start       uruchom 08_eksperymenty.py
  POST /api/eksperymenty/stop        przerwij eksperymenty
  GET  /api/eksperymenty/raport      ostatni raport JSON
  GET  /api/eksperymenty/wykres/<n>  wykres PNG z models/eksperymenty/wykresy

  GET  /api/dziennik/lista            lista eksperymentów z wyniki/runs
  GET  /api/dziennik/run/<id>         szczegóły jednego eksperymentu
  GET  /api/dziennik/porownaj         tabela metryk kilku eksperymentów
  GET  /api/dziennik/artefakt/<id>/<plik>  artefakt (PNG/JSON) z runu

  GET  /api/odpornosc/status         stan testu odporności (etap, %, log)
  POST /api/odpornosc/start          uruchom 17_odpornosc.py
  POST /api/odpornosc/stop           przerwij test odporności
  GET  /api/odpornosc/raport         ostatni raport JSON
  GET  /api/odpornosc/wykres/<n>     wykres PNG z models/odpornosc/wykresy

  GET  /api/karta-modelu/status      stan audytu karty modelu (etap, %, log)
  POST /api/karta-modelu/start       uruchom 18_karta_modelu.py
  POST /api/karta-modelu/stop        przerwij audyt karty modelu
  GET  /api/karta-modelu/raport      ostatni raport JSON
  GET  /api/karta-modelu/markdown    treść karty w Markdown
  GET  /api/karta-modelu/pobierz     pobierz kartę jako plik .md
  GET  /api/karta-modelu/wykres/<n>  wykres PNG z models/karta_modelu/wykresy

  GET  /api/rejestr/status           stan rejestru obecności
  GET  /api/rejestr/dzien            frekwencja dnia (?data=RRRR-MM-DD)
  GET  /api/rejestr/ostatnie         ostatnie rozpoznania (?limit=30)
  POST /api/rejestr/wlacz           włącz/wyłącz zapis rozpoznań
  POST /api/rejestr/dopisz          ręcznie dopisz obecność
  POST /api/rejestr/usun-dzien      usuń wpisy dnia
  POST /api/rejestr/wyczysc         usuń cały rejestr
  GET  /api/rejestr/eksport         CSV z frekwencją dnia (?data=...)

  GET  /api/nauczyciel/raport       raport z quizów, laboratoriów i eksperymentów
                                   (?top=5&bez_runow=1)
  GET  /api/nauczyciel/raport.md    ten sam raport jako plik Markdown
  GET  /api/nauczyciel/raport.csv   podsumowanie ocen jako plik CSV

  POST /api/xai/wyjasnij            wyjaśnij decyzję dla twarzy o numerze
  GET  /api/xai/obraz/<nazwa>       wizualizacja mapy okluzji (PNG)
  GET  /api/xai/wzorzec?plik=...    zdjęcie treningowe użyte jako wzorzec

  GET  /api/antyspoofing/zbior      liczba próbek żywych twarzy i ataków
  POST /api/antyspoofing/zapisz     zapisz próbkę (klasa zywe/atak)
  POST /api/antyspoofing/prog       zmień próg decyzji „żywa twarz”
  POST /api/antyspoofing/ocen       oceń cały zbiór (raport + wykresy)
  GET  /api/antyspoofing/raport     ostatni raport JSON
  GET  /api/antyspoofing/wykres/<n> wykres PNG z models/antyspoofing
  GET  /api/antyspoofing/fuzja      status reguły fuzji (krok 13)
  GET  /api/antyspoofing/fuzja/status   stan kalibracji fuzji
  POST /api/antyspoofing/fuzja/start    uruchom 15 (opcjonalnie {"demo": true})
  POST /api/antyspoofing/fuzja/stop     przerwij kalibrację fuzji

  POST /api/test-zycia/reset         zacznij aktywny test życia od nowa
"""

from __future__ import annotations

import json
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import numpy as np
from flask import Flask, Response, jsonify, render_template, request, send_file

from common import eksperymenty as dziennik
from common.dane_osob import (
    FOLDER_PROCESSED,
    FOLDER_RAW,
    NAZWA_KLASY_NIEZNAJOMY,
    PLIK_WZORCOW,
    lista_osob,
    poprawna_nazwa,
    usun_dane_osoby,
)
from common.kontrola_dostepu import wczytaj_polityke, zapisz_polityke
from common.liveness import (
    DOMYSLNY_PROG as DOMYSLNY_PROG_ZYCIE,
    FOLDER_RAPORTU as FOLDER_RAPORTU_ZYCIE,
    PLIK_RAPORTU as PLIK_RAPORTU_ZYCIE,
    ocen_zbior as ocen_zbior_zycia,
    policz_zbior as policz_zbior_zycia,
)
from common.quizy import (
    eksport_csv as eksport_csv_quizow,
    lista_quizow,
    pytania_bez_odpowiedzi,
    sprawdz_odpowiedz as sprawdz_odpowiedz_quiz,
    wczytaj_wyniki as wczytaj_wyniki_quizow,
    zapisz_wynik as zapisz_wynik_quiz,
    znajdz_quiz,
)
from common.rejestr import RejestrObecnosci, poprawna_data
from common.sandbox import generuj_twarze, wczytaj_metryki
from common.ustawienia_antyspoofingu import (
    OPISY_PRESETOW as OPISY_PRESETOW_ANTYSPOOFINGU,
    PRESETY_ANTYSPOOFINGU,
    ZAKRESY as ZAKRESY_ANTYSPOOFINGU,
    UstawieniaAntyspoofingu,
    zbuduj_ustawienia as zbuduj_ustawienia_antyspoofingu,
)
from common.ustawienia_treningu import (
    OPISY_PRESETOW as OPISY_PRESETOW_TRENINGU,
    PRESETY_TRENINGU,
    ZAKRESY as ZAKRESY_TRENINGU,
    UstawieniaTreningu,
    zbuduj_ustawienia as zbuduj_ustawienia_treningu,
)
from common.xai import FOLDER_TRENINGU, FOLDER_XAI, KORZEN as KORZEN_PROJEKTU
from projekt import labs as laboratoria
from projekt import nauczyciel as raport_nauczyciela
from gui.camera_stream import (
    TRYB_DETEKCJA,
    TRYB_ZBIERANIE,
    TRYBY,
    StrumienKamery,
)
from gui.eksperymenty import (
    FOLDER_WYKRESOW as FOLDER_WYKRESOW_EKSPERYMENTOW,
    PLIK_RAPORTU as PLIK_RAPORTU_EKSPERYMENTOW,
    MenedzerEksperymentow,
)
from gui.ewaluacja import (
    FOLDER_POMYLEK,
    FOLDER_WYKRESOW,
    PLIK_RAPORTU,
    MenedzerEwaluacji,
)
from gui.fuzja_zycia import MenedzerFuzjiZycia, status_fuzji
from gui.karta_modelu import (
    FOLDER_WYKRESOW as FOLDER_WYKRESOW_KARTY,
    PLIK_JSON as PLIK_KARTY_JSON,
    PLIK_MARKDOWN as PLIK_KARTY_MARKDOWN,
    MenedzerKartyModelu,
)
from gui.odpornosc import (
    FOLDER_WYKRESOW as FOLDER_WYKRESOW_ODPORNOSCI,
    PLIK_RAPORTU as PLIK_RAPORTU_ODPORNOSCI,
    MenedzerOdpornosci,
)
from gui.rozpoznawanie import SilnikRozpoznawania
from gui.test_trudny import (
    FOLDER_WYKRESOW as FOLDER_WYKRESOW_TESTU_TRUDNEGO,
    PLIK_RAPORTU as PLIK_RAPORTU_TESTU_TRUDNEGO,
    MenedzerTestuTrudnego,
)
from gui.trening import MenedzerTreningu
from gui.uczony_antyspoofing import (
    MenedzerUczonegoAntyspoofingu,
    status_modelu_uczonego,
)

ROZSZERZENIA_ZDJEC = {".jpg", ".jpeg", ".png"}
ROZSZERZENIA_GRAFIK = {".png", ".jpg", ".jpeg", ".webp"}
FOLDER_SANDBOX = KORZEN_PROJEKTU / "data" / "sandbox"
PLIK_WYNIKOW_QUIZU = KORZEN_PROJEKTU / "data" / "quiz" / "wyniki.jsonl"
PLIK_WYNIKOW_LABOW = KORZEN_PROJEKTU / "data" / "lab" / "wyniki.jsonl"


def _bledy_pliku_wzorcow() -> str | None:
    """Szybki test czytelności pliku wzorców (bez wczytywania do silnika)."""
    if not PLIK_WZORCOW.exists():
        return "Brak wytrenowanych wzorców (models/wzorce_osob.json)."
    try:
        json.loads(PLIK_WZORCOW.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as blad:
        return f"Plik wzorców jest uszkodzony: {blad}"
    return None


def _opis_presetow(presety: dict, opisy: dict) -> dict:
    """Wspólny format presetów dla endpointów ustawień treningu."""
    return {
        nazwa: {
            "opis": opisy.get(nazwa, ""),
            "ustawienia": ustawienia.do_json(),
        }
        for nazwa, ustawienia in presety.items()
    }


def _nadpisania_z_zadania(dane: dict, pola: tuple[str, ...]) -> dict:
    """Zbiera ustawienia z zagnieżdżonego pola ``ustawienia`` i z płaskich pól.

    Dzięki temu API można wywołać zarówno z panelu (zagnieżdżone), jak i
    ręcznie (np. ``{"preset": "cpu", "batch_size": 8}``).
    """
    nadpisania = {
        pole: dane[pole] for pole in pola if pole in dane
    }
    zagniezdzone = dane.get("ustawienia")
    if isinstance(zagniezdzone, dict):
        nadpisania.update(zagniezdzone)
    return nadpisania


def _symulacja_progu(prog: float, separacja: float, seed: int = 42) -> dict:
    """Symuluje rozkłady podobieństw „swoi” i „obcy” oraz metryki progu.

    To celowo **symulacja edukacyjna**, a nie wynik prawdziwego modelu:
    pokazuje, jak próg zmienia FAR (fałszywe dopuszczenie obcego) i FRR
    (odrzucenie swojego). Dzięki stałemu seedowi wynik jest powtarzalny.
    """

    rng = np.random.default_rng(seed)
    n = 2000
    srednia_swoi = float(np.clip(0.55 + 0.20 * separacja, 0.0, 1.0))
    srednia_obcy = float(np.clip(0.45 - 0.20 * separacja, 0.0, 1.0))
    swoi = np.clip(rng.normal(srednia_swoi, 0.12, n), 0.0, 1.0)
    obcy = np.clip(rng.normal(srednia_obcy, 0.12, n), 0.0, 1.0)

    tp = int(np.sum(swoi >= prog))
    fn = n - tp
    fp = int(np.sum(obcy >= prog))
    tn = n - fp
    far = fp / n
    frr = fn / n
    accuracy = (tp + tn) / (2 * n)

    najlepszy = None
    for prog_badany in np.linspace(0.0, 1.0, 101):
        far_t = float(np.mean(obcy >= prog_badany))
        frr_t = float(np.mean(swoi < prog_badany))
        roznica = abs(far_t - frr_t)
        if najlepszy is None or roznica < najlepszy[0]:
            najlepszy = (roznica, float(prog_badany), far_t, frr_t)
    eer = (najlepszy[2] + najlepszy[3]) / 2 if najlepszy else 0.0

    bins = np.linspace(0.0, 1.0, 21)
    hist_swoi, _ = np.histogram(swoi, bins=bins)
    hist_obcy, _ = np.histogram(obcy, bins=bins)

    return {
        "prog": round(float(prog), 3),
        "separacja": round(float(separacja), 2),
        "seed": seed,
        "liczba_swoich": n,
        "liczba_obcych": n,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "far": round(far, 4),
        "frr": round(frr, 4),
        "accuracy": round(accuracy, 4),
        "eer": round(float(eer), 4),
        "histogram": {
            "bins": [round(float(x), 3) for x in bins],
            "swoi": hist_swoi.tolist(),
            "obcy": hist_obcy.tolist(),
        },
        "uwaga": (
            "To symulacja edukacyjna, nie wynik prawdziwego modelu. "
            "Pokazuje kompromis FAR/FRR, a nie skuteczność systemu."
        ),
    }


def _status_sandbox() -> dict:
    """Stan sandboxa: liczba danych i ostatni raport labu (bez wyjątków)."""
    raport = None
    plik_raportu = FOLDER_SANDBOX / "wyniki" / "lab_01.json"
    if plik_raportu.is_file():
        try:
            raport = json.loads(plik_raportu.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            raport = None
    raport_embeddingi = None
    plik_embeddingi = FOLDER_SANDBOX / "wyniki" / "lab_03.json"
    if plik_embeddingi.is_file():
        try:
            raport_embeddingi = json.loads(
                plik_embeddingi.read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError):
            raport_embeddingi = None
    try:
        metryki = wczytaj_metryki(FOLDER_SANDBOX)
    except (OSError, ValueError):
        metryki = []
    osoby = {
        str(wiersz.get("id_syntetyczne", ""))
        for wiersz in metryki
        if wiersz.get("id_syntetyczne")
    }
    return {
        "ok": True,
        "katalog": str(FOLDER_SANDBOX),
        "liczba_zdjec": len(metryki),
        "liczba_osob": len(osoby),
        "raport": raport,
        "macierz": (FOLDER_SANDBOX / "wyniki" / "lab_01_macierz.png").is_file(),
        "raport_embeddingi": raport_embeddingi,
        "embeddingi_png": (
            FOLDER_SANDBOX / "wyniki" / "lab_03_embeddingi.png"
        ).is_file(),
    }


def _zdjecia_osoby(osoba: str) -> list[Path]:
    folder = FOLDER_RAW / osoba
    if not folder.is_dir():
        return []
    pliki = [
        plik
        for plik in folder.iterdir()
        if plik.is_file() and plik.suffix.lower() in ROZSZERZENIA_ZDJEC
    ]
    return sorted(pliki, key=lambda plik: plik.name)


def _plik_ewaluacji(folder: Path, nazwa: str) -> Path | None:
    """Bezpiecznie zamienia nazwę z URL na plik wewnątrz podanego folderu."""
    if not nazwa:
        return None
    bezpieczna = Path(nazwa).name
    if Path(bezpieczna).suffix.lower() not in ROZSZERZENIA_GRAFIK:
        return None
    sciezka = folder / bezpieczna
    return sciezka if sciezka.is_file() else None


def _sciezka_wzorca(plik: str) -> Path | None:
    """Zamienia względną ścieżkę z pliku wzorców na bezpieczny plik zdjęcia.

    Metadane XAI zapisują ścieżki względem katalogu projektu, np.
    ``data/processed/train/gracjan/gracjan_0000.jpg``. Dopuszczamy wyłącznie
    pliki wewnątrz ``data/processed/train`` — nawet gdyby ktoś podmienił plik
    JSON, serwer nie może odczytać dowolnego pliku z dysku.
    """
    if not plik:
        return None
    kandydat = (KORZEN_PROJEKTU / Path(plik)).resolve()
    try:
        kandydat.relative_to(FOLDER_TRENINGU.resolve())
    except ValueError:
        return None
    if not kandydat.is_file():
        return None
    if kandydat.suffix.lower() not in ROZSZERZENIA_ZDJEC:
        return None
    return kandydat


def _opis_bazy() -> dict:
    osoby = lista_osob()
    wynik = []
    for osoba in osoby:
        zdjecia = _zdjecia_osoby(osoba)
        wynik.append(
            {
                "nazwa": osoba,
                "zdjecia": len(zdjecia),
                "przyklady": [
                    f"/api/baza/{osoba}/zdjecie?plik={plik.name}"
                    for plik in list(reversed(zdjecia))[:3]
                ],
            }
        )

    model: dict = {"istnieje": False, "osoby": [], "wymiar": None}
    if PLIK_WZORCOW.exists():
        try:
            dane = json.loads(PLIK_WZORCOW.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            model["blad"] = _bledy_pliku_wzorcow()
        else:
            model = {
                "istnieje": True,
                "osoby": sorted(dane.get("osoby", {})),
                "wymiar": dane.get("wymiar_cech"),
                "wersja": dane.get("wersja_przygotowania_obrazu"),
            }

    return {"osoby": wynik, "model": model}


def utworz_aplikacje(
    strumien: StrumienKamery,
    silnik: SilnikRozpoznawania,
    rejestr: RejestrObecnosci | None = None,
) -> Flask:
    """Tworzy aplikację Flask z endpointami panelu."""
    aplikacja = Flask(
        __name__,
        static_folder="static",
        template_folder="templates",
    )
    # Polskie znaki mają trafiać do JSON-a bez escapowania \uXXXX.
    aplikacja.json.ensure_ascii = False
    aplikacja.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0

    # Rejestr obecności jest lokalny (SQLite) i nie wymaga modelu.
    if rejestr is None:
        rejestr = RejestrObecnosci()
    aplikacja.rejestr = rejestr  # type: ignore[attr-defined]
    strumien.ustaw_rejestr(rejestr)

    def _po_treningu(sukces: bool) -> None:
        """Po udanym treningu przeładowujemy wzorce bez restartu panelu."""
        if not sukces:
            return
        try:
            silnik.przeladuj_wzorce()
        except Exception as blad:  # noqa: BLE001 - komunikat trafia do logu
            menedzer.dopisz_log(f"[uwaga] Nie udało się odświeżyć wzorców: {blad}")

    menedzer = MenedzerTreningu(po_zakonczeniu=_po_treningu)
    # Main.py używa tego przy zamykaniu okna, żeby zabić proces treningu.
    aplikacja.menedzer_treningu = menedzer  # type: ignore[attr-defined]

    menedzer_ewaluacji = MenedzerEwaluacji()
    aplikacja.menedzer_ewaluacji = menedzer_ewaluacji  # type: ignore[attr-defined]

    menedzer_eksperymentow = MenedzerEksperymentow()
    aplikacja.menedzer_eksperymentow = menedzer_eksperymentow  # type: ignore[attr-defined]

    menedzer_testu_trudnego = MenedzerTestuTrudnego()
    aplikacja.menedzer_testu_trudnego = menedzer_testu_trudnego  # type: ignore[attr-defined]

    menedzer_odpornosci = MenedzerOdpornosci()
    aplikacja.menedzer_odpornosci = menedzer_odpornosci  # type: ignore[attr-defined]

    menedzer_karty_modelu = MenedzerKartyModelu()
    aplikacja.menedzer_karty_modelu = menedzer_karty_modelu  # type: ignore[attr-defined]

    menedzer_uczonego = MenedzerUczonegoAntyspoofingu()
    aplikacja.menedzer_uczonego = menedzer_uczonego  # type: ignore[attr-defined]

    menedzer_fuzji = MenedzerFuzjiZycia()
    aplikacja.menedzer_fuzji = menedzer_fuzji  # type: ignore[attr-defined]

    @aplikacja.after_request
    def _naglowki(odpowiedz):
        odpowiedz.headers.setdefault("X-Content-Type-Options", "nosniff")
        if odpowiedz.mimetype == "application/json":
            odpowiedz.headers.setdefault("Cache-Control", "no-store")
        return odpowiedz

    @aplikacja.get("/")
    def index():
        return render_template("index.html")

    @aplikacja.get("/video")
    def video():
        return Response(
            strumien.strumien(),
            mimetype="multipart/x-mixed-replace; boundary=frame",
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate",
                "Pragma": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )

    # ------------------------------------------------------------- kamery
    @aplikacja.get("/api/kamery")
    def kamery():
        dane = strumien.kamery()
        if not dane["gotowe"]:
            # Pierwsze wejście na stronę uruchamia skanowanie w tle.
            strumien.odswiez_kamery_w_tle()
        return jsonify(dane)

    @aplikacja.post("/api/kamery/odswiez")
    def odswiez_kamery():
        if strumien.status()["dziala"]:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Najpierw zatrzymaj podgląd, żeby odświeżyć listę kamer.",
                    }
                ),
                409,
            )
        strumien.odswiez_kamery_w_tle()
        return jsonify({"ok": True})

    @aplikacja.get("/api/status")
    def status():
        return jsonify(strumien.status())

    # ------------------------------------------------------------- podglad
    @aplikacja.post("/api/start")
    def start():
        dane = request.get_json(silent=True) or {}
        try:
            indeks = int(dane.get("kamera", 0))
            prog = float(dane.get("prog", 0.6))
            proporcja = float(dane.get("proporcja", 0.5))
            cel = int(dane.get("cel", 0))
            prog_zycia = float(dane.get("prog_zycia", DOMYSLNY_PROG_ZYCIE))
        except (TypeError, ValueError):
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Parametry muszą być liczbami (kamera, próg, proporcja, cel).",
                    }
                ),
                400,
            )

        tryb = str(dane.get("tryb", TRYB_DETEKCJA))
        if tryb not in TRYBY:
            return (
                jsonify({"ok": False, "komunikat": f"Nieznany tryb: {tryb}."}),
                400,
            )
        osoba = str(dane.get("osoba", "")).strip()
        emocje = bool(dane.get("emocje", False))
        metoda_zycia = str(dane.get("metoda_zycia", "heurystyka")).strip()
        wymagaj_zycia = bool(dane.get("wymagaj_zycia", True))

        try:
            strumien.start(
                indeks,
                prog,
                proporcja,
                tryb=tryb,
                emocje=emocje,
                osoba=osoba,
                cel=cel,
                prog_zycia=prog_zycia,
                metoda_zycia=metoda_zycia,
                wymagaj_zycia=wymagaj_zycia,
            )
        except ValueError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 400
        except RuntimeError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 409

        return jsonify({"ok": True, "status": strumien.status()})

    @aplikacja.post("/api/stop")
    def stop():
        strumien.stop()
        return jsonify({"ok": True, "status": strumien.status()})

    # ------------------------------------------------------- model/emocje
    @aplikacja.get("/api/model")
    def model():
        return jsonify(silnik.status())

    @aplikacja.post("/api/model/przygotuj")
    def przygotuj_model():
        uruchomiono = silnik.przygotuj_w_tle()
        return jsonify({"ok": True, "uruchomiono": uruchomiono, "status": silnik.status()})

    @aplikacja.post("/api/model/emocje")
    def przelacz_emocje():
        dane = request.get_json(silent=True) or {}
        wlaczone = bool(dane.get("wlaczone", False))
        try:
            silnik.ustaw_emocje(wlaczone)
        except RuntimeError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 400
        strumien.ustaw_emocje(wlaczone)
        return jsonify({"ok": True, "status": silnik.status()})

    @aplikacja.post("/api/model/korekta")
    def korekta_progu():
        dane = request.get_json(silent=True) or {}
        try:
            korekta = float(dane.get("korekta", 0.0))
        except (TypeError, ValueError):
            return jsonify({"ok": False, "komunikat": "Korekta musi być liczbą."}), 400
        if not -0.5 <= korekta <= 0.5:
            return (
                jsonify(
                    {"ok": False, "komunikat": "Korekta musi mieścić się w zakresie -0,5 do 0,5."}
                ),
                400,
            )
        silnik.ustaw_korekte_progu(korekta)
        return jsonify({"ok": True, "status": silnik.status()})

    # ---------------------------------------------------------- zbieranie
    @aplikacja.post("/api/zbieranie/start")
    def zbieranie_start():
        dane = request.get_json(silent=True) or {}
        osoba = str(dane.get("osoba", "")).strip()
        if not osoba or not poprawna_nazwa(osoba):
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": (
                            "Podaj nazwę osoby: litery, cyfry, myślnik lub "
                            "podkreślenie (bez spacji i polskich znaków)."
                        ),
                    }
                ),
                400,
            )

        try:
            indeks = int(dane.get("kamera", 0))
            prog = float(dane.get("prog", 0.6))
            proporcja = float(dane.get("proporcja", 0.5))
            cel = int(dane.get("cel", 0))
            test_trudny = bool(dane.get("test_trudny", False))
        except (TypeError, ValueError):
            return (
                jsonify({"ok": False, "komunikat": "Parametry muszą być liczbami."}),
                400,
            )

        try:
            strumien.start(
                indeks,
                prog,
                proporcja,
                tryb=TRYB_ZBIERANIE,
                osoba=osoba,
                cel=cel,
                test_trudny=test_trudny,
            )
        except ValueError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 400
        except RuntimeError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 409

        return jsonify({"ok": True, "status": strumien.status()})

    @aplikacja.post("/api/zbieranie/stop")
    def zbieranie_stop():
        status = strumien.status()
        if status["tryb"] != TRYB_ZBIERANIE:
            return (
                jsonify({"ok": False, "komunikat": "Zbieranie nie jest uruchomione."}),
                409,
            )
        strumien.stop()
        return jsonify({"ok": True, "status": strumien.status()})

    # ------------------------------------------------------------ trening
    @aplikacja.get("/api/trening/ustawienia")
    def trening_ustawienia():
        return jsonify(
            {
                "ok": True,
                "domyslne": UstawieniaTreningu().do_json(),
                "presety": _opis_presetow(PRESETY_TRENINGU, OPISY_PRESETOW_TRENINGU),
                "zakresy": ZAKRESY_TRENINGU,
                "informacja": (
                    "Rozpoznawanie twarzy nie ma epok: MobileNetV3-Small jest "
                    "zamrożony, a trening liczy embeddingi, prototypy i próg. "
                    "Epoki występują tylko w klasycznym douczaniu sieci."
                ),
            }
        )

    @aplikacja.get("/api/trening/status")
    def trening_status():
        return jsonify(menedzer.status())

    @aplikacja.post("/api/trening/start")
    def trening_start():
        dane = request.get_json(silent=True) or {}
        try:
            ustawienia = zbuduj_ustawienia_treningu(
                dane.get("preset", "manual"),
                _nadpisania_z_zadania(
                    dane,
                    (
                        "urzadzenie",
                        "batch_size",
                        "margines_bezpieczenstwa",
                        "warianty_jasnosci",
                        "maks_wzorcow_na_jasnosc",
                        "liczba_workerow",
                    ),
                ),
            )
        except ValueError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 400
        try:
            menedzer.start(ustawienia)
        except RuntimeError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 409
        return jsonify({"ok": True, "status": menedzer.status()})

    @aplikacja.post("/api/trening/stop")
    def trening_stop():
        przerwano = menedzer.zatrzymaj()
        return jsonify(
            {"ok": True, "przerwano": przerwano, "status": menedzer.status()}
        )

    # ----------------------------------------------------------- sandbox
    @aplikacja.get("/api/sandbox/status")
    def sandbox_status():
        return jsonify(_status_sandbox())

    @aplikacja.post("/api/sandbox/generuj")
    def sandbox_generuj():
        dane = request.get_json(silent=True) or {}
        try:
            osoby = int(dane.get("osoby", 3))
            zdjec = int(dane.get("zdjec_na_osobe", 8))
            seed = int(dane.get("seed", 42))
            rozmiar = int(dane.get("rozmiar", 224))
        except (TypeError, ValueError):
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Parametry muszą być liczbami całkowitymi.",
                    }
                ),
                400,
            )
        if not 1 <= osoby <= 10:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Liczba osób musi być w zakresie 1-10.",
                    }
                ),
                400,
            )
        if not 2 <= zdjec <= 60:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": (
                            "Liczba zdjęć na osobę musi być w zakresie 2-60."
                        ),
                    }
                ),
                400,
            )
        if not 64 <= rozmiar <= 512:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": (
                            "Rozmiar obrazu musi być w zakresie 64-512 px."
                        ),
                    }
                ),
                400,
            )
        try:
            wynik = generuj_twarze(
                katalog=FOLDER_SANDBOX,
                osoby=osoby,
                zdjec_na_osobe=zdjec,
                seed=seed,
                rozmiar=rozmiar,
            )
        except (OSError, ValueError) as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 500
        return jsonify({"ok": True, "wynik": wynik, "status": _status_sandbox()})

    @aplikacja.post("/api/sandbox/lab")
    def sandbox_lab():
        skrypt = KORZEN_PROJEKTU / "scripts" / "lab_01_okulary.py"
        if not skrypt.is_file():
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Brak pliku scripts/lab_01_okulary.py.",
                    }
                ),
                500,
            )
        if not (FOLDER_SANDBOX / "metryki.csv").is_file():
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Najpierw wygeneruj dane sandbox.",
                    }
                ),
                400,
            )
        try:
            wynik = subprocess.run(
                [sys.executable, str(skrypt), "--dane", str(FOLDER_SANDBOX)],
                cwd=str(KORZEN_PROJEKTU),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=180,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as blad:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": f"Nie udało się uruchomić labu: {blad}",
                    }
                ),
                500,
            )
        if wynik.returncode != 0:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": (
                            "Lab 01 zakończył się błędem. Szczegóły w logu."
                        ),
                        "stdout": (wynik.stdout or "")[-4000:],
                        "stderr": (wynik.stderr or "")[-4000:],
                    }
                ),
                500,
            )
        return jsonify(
            {
                "ok": True,
                "raport": _status_sandbox().get("raport"),
                "stdout": (wynik.stdout or "")[-4000:],
                "status": _status_sandbox(),
            }
        )

    @aplikacja.get("/api/sandbox/macierz.png")
    def sandbox_macierz():
        plik = FOLDER_SANDBOX / "wyniki" / "lab_01_macierz.png"
        if not plik.is_file():
            return (
                jsonify({"ok": False, "komunikat": "Brak macierzy pomyłek."}),
                404,
            )
        return send_file(plik, mimetype="image/png", max_age=0)

    @aplikacja.get("/api/porownanie-modeli")
    def porownanie_modeli():
        from common.porownanie_modeli import porownaj_modele, wczytaj_dane

        prog = request.args.get("prog", default=0.6, type=float)
        if prog is None or not 0.05 <= prog <= 0.99:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Próg musi być liczbą w zakresie 0.05-0.99.",
                    }
                ),
                400,
            )
        try:
            X, y, klasy = wczytaj_dane(FOLDER_SANDBOX)
            wynik = porownaj_modele(X, y, prog=prog)
        except ValueError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 400
        except Exception as blad:  # noqa: BLE001 - panel nie może się wywrócić
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": f"Nie udało się porównać modeli: {blad}",
                    }
                ),
                500,
            )
        wynik["klasy"] = klasy
        return jsonify({"ok": True, "wynik": wynik})

    @aplikacja.post("/api/sandbox/lab3")
    def sandbox_lab3():
        skrypt = KORZEN_PROJEKTU / "scripts" / "lab_03_embeddingi.py"
        if not skrypt.is_file():
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Brak pliku scripts/lab_03_embeddingi.py.",
                    }
                ),
                500,
            )
        if not (FOLDER_SANDBOX / "metryki.csv").is_file():
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Najpierw wygeneruj dane sandbox.",
                    }
                ),
                400,
            )
        try:
            wynik = subprocess.run(
                [
                    sys.executable,
                    str(skrypt),
                    "--dane",
                    str(FOLDER_SANDBOX),
                    "--zrodlo",
                    "auto",
                ],
                cwd=str(KORZEN_PROJEKTU),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=300,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as blad:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": (
                            f"Nie udało się uruchomić wizualizacji: {blad}"
                        ),
                    }
                ),
                500,
            )
        if wynik.returncode != 0:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": (
                            "Lab 03 zakończył się błędem. Szczegóły w logu."
                        ),
                        "stdout": (wynik.stdout or "")[-4000:],
                        "stderr": (wynik.stderr or "")[-4000:],
                    }
                ),
                500,
            )
        return jsonify(
            {
                "ok": True,
                "raport": _status_sandbox().get("raport_embeddingi"),
                "stdout": (wynik.stdout or "")[-4000:],
                "status": _status_sandbox(),
            }
        )

    @aplikacja.get("/api/sandbox/embeddingi.png")
    def sandbox_embeddingi():
        plik = FOLDER_SANDBOX / "wyniki" / "lab_03_embeddingi.png"
        if not plik.is_file():
            return (
                jsonify({"ok": False, "komunikat": "Brak wizualizacji cech."}),
                404,
            )
        return send_file(plik, mimetype="image/png", max_age=0)

    # ------------------------------------------------- próg decyzyjny
    @aplikacja.get("/api/prog/symulacja")
    def prog_symulacja():
        try:
            prog = float(request.args.get("prog", 0.6))
            separacja = float(request.args.get("separacja", 1.0))
            seed = int(request.args.get("seed", 42))
        except (TypeError, ValueError):
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Parametry prog, separacja i seed muszą być liczbami.",
                    }
                ),
                400,
            )
        if not 0.0 <= prog <= 1.0:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Próg musi być w zakresie 0-1.",
                    }
                ),
                400,
            )
        if not 0.5 <= separacja <= 1.5:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Separacja musi być w zakresie 0.5-1.5.",
                    }
                ),
                400,
            )
        return jsonify({"ok": True, **_symulacja_progu(prog, separacja, seed)})

    # -------------------------------------------------------------- quiz
    @aplikacja.get("/api/quiz/lista")
    def quiz_lista():
        try:
            return jsonify({"ok": True, "quizy": lista_quizow()})
        except (OSError, ValueError) as blad:
            return (
                jsonify({"ok": False, "komunikat": str(blad)}),
                500,
            )

    @aplikacja.get("/api/quiz/<quiz_id>")
    def quiz_pobierz(quiz_id: str):
        try:
            quiz = znajdz_quiz(quiz_id)
        except (OSError, ValueError) as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 500
        if quiz is None:
            return (
                jsonify({"ok": False, "komunikat": "Nie ma takiego quizu."}),
                404,
            )
        return jsonify(
            {
                "ok": True,
                "id": quiz["id"],
                "tytul": quiz["tytul"],
                "opis": quiz.get("opis", ""),
                "pytania": pytania_bez_odpowiedzi(quiz),
            }
        )

    @aplikacja.post("/api/quiz/odpowiedz")
    def quiz_odpowiedz():
        dane = request.get_json(silent=True) or {}
        quiz_id = str(dane.get("quiz_id", "")).strip()
        pytanie_id = str(dane.get("pytanie_id", "")).strip()
        wybor = str(dane.get("wybor", "")).strip()
        if not quiz_id or not pytanie_id or not wybor:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Wymagane są quiz_id, pytanie_id i wybor.",
                    }
                ),
                400,
            )
        try:
            wynik = sprawdz_odpowiedz_quiz(quiz_id, pytanie_id, wybor)
        except KeyError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 404
        except (OSError, ValueError) as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 400
        return jsonify(wynik)

    @aplikacja.post("/api/quiz/zapisz")
    def quiz_zapisz():
        dane = request.get_json(silent=True) or {}
        try:
            rekord = zapisz_wynik_quiz(
                quiz_id=str(dane.get("quiz_id", "")).strip(),
                wynik=dane.get("wynik"),
                total=dane.get("total"),
                identyfikator=dane.get("identyfikator", ""),
                sciezka=PLIK_WYNIKOW_QUIZU,
                bledy=dane.get("bledy"),
            )
        except (TypeError, ValueError) as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 400
        return jsonify({"ok": True, "rekord": rekord})

    @aplikacja.get("/api/quiz/eksport.csv")
    def quiz_eksport():
        tekst = eksport_csv_quizow(PLIK_WYNIKOW_QUIZU)
        return Response(
            tekst,
            mimetype="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": (
                    "attachment; filename=wyniki_quizow.csv"
                )
            },
        )

    # --------------------------------------------------------- ewaluacja
    @aplikacja.get("/api/ewaluacja/status")
    def ewaluacja_status():
        return jsonify(menedzer_ewaluacji.status())

    @aplikacja.post("/api/ewaluacja/start")
    def ewaluacja_start():
        try:
            menedzer_ewaluacji.start()
        except RuntimeError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 409
        return jsonify({"ok": True, "status": menedzer_ewaluacji.status()})

    @aplikacja.post("/api/ewaluacja/stop")
    def ewaluacja_stop():
        przerwano = menedzer_ewaluacji.zatrzymaj()
        return jsonify(
            {
                "ok": True,
                "przerwano": przerwano,
                "status": menedzer_ewaluacji.status(),
            }
        )

    @aplikacja.get("/api/ewaluacja/raport")
    def ewaluacja_raport():
        if not PLIK_RAPORTU.is_file():
            return jsonify(
                {
                    "dostepny": False,
                    "komunikat": "Brak raportu. Uruchom ewaluację.",
                }
            )
        try:
            dane = json.loads(PLIK_RAPORTU.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as blad:
            return (
                jsonify(
                    {
                        "dostepny": False,
                        "komunikat": f"Raport jest uszkodzony: {blad}",
                    }
                ),
                500,
            )
        dane["dostepny"] = True
        try:
            dane["mtime"] = int(PLIK_RAPORTU.stat().st_mtime)
        except OSError:
            dane["mtime"] = 0
        return jsonify(dane)

    @aplikacja.get("/api/ewaluacja/wykres/<nazwa>")
    def ewaluacja_wykres(nazwa: str):
        sciezka = _plik_ewaluacji(FOLDER_WYKRESOW, nazwa)
        if sciezka is None:
            return jsonify({"ok": False, "komunikat": "Nie ma takiego wykresu."}), 404
        return send_file(sciezka, max_age=0)

    @aplikacja.get("/api/ewaluacja/pomylka/<nazwa>")
    def ewaluacja_pomylka(nazwa: str):
        sciezka = _plik_ewaluacji(FOLDER_POMYLEK, nazwa)
        if sciezka is None:
            return jsonify({"ok": False, "komunikat": "Nie ma takiego zdjęcia."}), 404
        return send_file(sciezka, max_age=0)

    # ------------------------------------------------------ eksperymenty
    @aplikacja.get("/api/eksperymenty/status")
    def eksperymenty_status():
        return jsonify(menedzer_eksperymentow.status())

    @aplikacja.post("/api/eksperymenty/start")
    def eksperymenty_start():
        try:
            menedzer_eksperymentow.start()
        except RuntimeError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 409
        return jsonify({"ok": True, "status": menedzer_eksperymentow.status()})

    @aplikacja.post("/api/eksperymenty/stop")
    def eksperymenty_stop():
        przerwano = menedzer_eksperymentow.zatrzymaj()
        return jsonify(
            {
                "ok": True,
                "przerwano": przerwano,
                "status": menedzer_eksperymentow.status(),
            }
        )

    @aplikacja.get("/api/eksperymenty/raport")
    def eksperymenty_raport():
        if not PLIK_RAPORTU_EKSPERYMENTOW.is_file():
            return jsonify(
                {
                    "dostepny": False,
                    "komunikat": "Brak raportu. Uruchom eksperymenty.",
                }
            )
        try:
            dane = json.loads(
                PLIK_RAPORTU_EKSPERYMENTOW.read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError) as blad:
            return (
                jsonify(
                    {
                        "dostepny": False,
                        "komunikat": f"Raport jest uszkodzony: {blad}",
                    }
                ),
                500,
            )
        dane["dostepny"] = True
        try:
            dane["mtime"] = int(PLIK_RAPORTU_EKSPERYMENTOW.stat().st_mtime)
        except OSError:
            dane["mtime"] = 0
        return jsonify(dane)

    @aplikacja.get("/api/eksperymenty/wykres/<nazwa>")
    def eksperymenty_wykres(nazwa: str):
        sciezka = _plik_ewaluacji(FOLDER_WYKRESOW_EKSPERYMENTOW, nazwa)
        if sciezka is None:
            return jsonify({"ok": False, "komunikat": "Nie ma takiego wykresu."}), 404
        return send_file(sciezka, max_age=0)

    # ---------------------------------------------------- dziennik runów
    # Dziennik (``wyniki/runs``) jest osobny od etapu 08 „Eksperymenty”:
    # etap 08 porównuje metody na jednym zbiorze, a dziennik zapisuje każde
    # uruchomienie laboratorium razem z seedem, metrykami i artefaktami.
    def _poprawny_id_runu(run_id: str) -> bool:
        """Blokuje przejście poza katalog runów (``../`` i ścieżki absolutne)."""

        if not run_id or run_id.startswith("."):
            return False
        return Path(run_id).name == run_id

    @aplikacja.get("/api/dziennik/lista")
    def dziennik_lista():
        folder = Path(dziennik.FOLDER_RUNOW)
        runs = dziennik.lista_runow(folder)
        try:
            opis_folderu = folder.relative_to(KORZEN_PROJEKTU).as_posix()
        except ValueError:
            opis_folderu = str(folder)
        return jsonify(
            {
                "ok": True,
                "runs": runs,
                "folder": opis_folderu,
                "dostepny": folder.is_dir(),
            }
        )

    @aplikacja.get("/api/dziennik/run/<run_id>")
    def dziennik_run(run_id: str):
        if not _poprawny_id_runu(run_id):
            return (
                jsonify({"ok": False, "komunikat": "Nieprawidłowy identyfikator runu."}),
                404,
            )
        try:
            run = dziennik.wczytaj_run(run_id, Path(dziennik.FOLDER_RUNOW))
        except FileNotFoundError:
            return (
                jsonify({"ok": False, "komunikat": f"Brak runa „{run_id}”."}),
                404,
            )
        except (OSError, json.JSONDecodeError) as blad:
            return (
                jsonify(
                    {"ok": False, "komunikat": f"Run jest uszkodzony: {blad}"}
                ),
                500,
            )
        return jsonify(
            {
                "ok": True,
                "run": run,
                "tekst": dziennik.formatuj_run(run),
            }
        )

    @aplikacja.get("/api/dziennik/porownaj")
    def dziennik_porownaj():
        surowe = request.args.getlist("ids") or request.args.getlist("id")
        # Wspieramy też ``?ids=a,b,c`` — wygodne z linku i z fetch().
        ids = [
            czesc.strip()
            for wartosc in surowe
            for czesc in str(wartosc).split(",")
            if czesc.strip()
        ]
        if len(ids) < 2:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Do porównania potrzebne są co najmniej dwa runy.",
                    }
                ),
                400,
            )
        if len(ids) > 6:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Porównuj najwyżej 6 runów naraz.",
                    }
                ),
                400,
            )
        if any(not _poprawny_id_runu(run_id) for run_id in ids):
            return (
                jsonify({"ok": False, "komunikat": "Nieprawidłowy identyfikator runu."}),
                400,
            )
        runy: list[dict] = []
        for run_id in ids:
            try:
                runy.append(
                    dziennik.wczytaj_run(run_id, Path(dziennik.FOLDER_RUNOW))
                )
            except FileNotFoundError:
                return (
                    jsonify({"ok": False, "komunikat": f"Brak runa „{run_id}”."}),
                    404,
                )
        return jsonify(
            {
                "ok": True,
                "runy": runy,
                "tabela": dziennik.formatuj_porownanie(runy),
            }
        )

    @aplikacja.get("/api/dziennik/artefakt/<run_id>/<nazwa>")
    def dziennik_artefakt(run_id: str, nazwa: str):
        if not _poprawny_id_runu(run_id) or Path(nazwa).name != nazwa:
            return (
                jsonify({"ok": False, "komunikat": "Nieprawidłowa ścieżka artefaktu."}),
                404,
            )
        if Path(nazwa).suffix.lower() not in ROZSZERZENIA_GRAFIK | {".json"}:
            return (
                jsonify({"ok": False, "komunikat": "Nieobsługiwany typ artefaktu."}),
                404,
            )
        folder = Path(dziennik.FOLDER_RUNOW) / run_id
        try:
            run = dziennik.wczytaj_run(run_id, Path(dziennik.FOLDER_RUNOW))
        except FileNotFoundError:
            return (
                jsonify({"ok": False, "komunikat": f"Brak runa „{run_id}”."}),
                404,
            )
        if nazwa not in (run.get("artefakty") or []):
            return (
                jsonify({"ok": False, "komunikat": "Ten plik nie jest artefaktem runu."}),
                404,
            )
        sciezka = folder / nazwa
        if not sciezka.is_file():
            return (
                jsonify({"ok": False, "komunikat": "Artefakt zniknął z dysku."}),
                404,
            )
        return send_file(sciezka, max_age=0)

    # -------------------------------------------------------- test trudny
    @aplikacja.get("/api/test-trudny/status")
    def test_trudny_status():
        return jsonify(menedzer_testu_trudnego.status())

    @aplikacja.post("/api/test-trudny/start")
    def test_trudny_start():
        try:
            menedzer_testu_trudnego.start()
        except RuntimeError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 409
        return jsonify({"ok": True, "status": menedzer_testu_trudnego.status()})

    @aplikacja.post("/api/test-trudny/stop")
    def test_trudny_stop():
        przerwano = menedzer_testu_trudnego.zatrzymaj()
        return jsonify(
            {
                "ok": True,
                "przerwano": przerwano,
                "status": menedzer_testu_trudnego.status(),
            }
        )

    @aplikacja.get("/api/test-trudny/raport")
    def test_trudny_raport():
        if not PLIK_RAPORTU_TESTU_TRUDNEGO.is_file():
            return jsonify(
                {
                    "dostepny": False,
                    "komunikat": "Brak raportu. Uruchom test trudny.",
                }
            )
        try:
            dane = json.loads(
                PLIK_RAPORTU_TESTU_TRUDNEGO.read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError) as blad:
            return (
                jsonify(
                    {
                        "dostepny": False,
                        "komunikat": f"Raport jest uszkodzony: {blad}",
                    }
                ),
                500,
            )
        dane["dostepny"] = True
        try:
            dane["mtime"] = int(PLIK_RAPORTU_TESTU_TRUDNEGO.stat().st_mtime)
        except OSError:
            dane["mtime"] = 0
        return jsonify(dane)

    @aplikacja.get("/api/test-trudny/wykres/<nazwa>")
    def test_trudny_wykres(nazwa: str):
        sciezka = _plik_ewaluacji(FOLDER_WYKRESOW_TESTU_TRUDNEGO, nazwa)
        if sciezka is None:
            return jsonify({"ok": False, "komunikat": "Nie ma takiego wykresu."}), 404
        return send_file(sciezka, max_age=0)

    # ------------------------------------------------------- odpornosc
    @aplikacja.get("/api/odpornosc/status")
    def odpornosc_status():
        return jsonify(menedzer_odpornosci.status())

    @aplikacja.post("/api/odpornosc/start")
    def odpornosc_start():
        try:
            menedzer_odpornosci.start()
        except RuntimeError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 409
        return jsonify({"ok": True, "status": menedzer_odpornosci.status()})

    @aplikacja.post("/api/odpornosc/stop")
    def odpornosc_stop():
        przerwano = menedzer_odpornosci.zatrzymaj()
        return jsonify(
            {
                "ok": True,
                "przerwano": przerwano,
                "status": menedzer_odpornosci.status(),
            }
        )

    @aplikacja.get("/api/odpornosc/raport")
    def odpornosc_raport():
        if not PLIK_RAPORTU_ODPORNOSCI.is_file():
            return jsonify(
                {
                    "dostepny": False,
                    "komunikat": "Brak raportu. Uruchom test odporności.",
                }
            )
        try:
            dane = json.loads(
                PLIK_RAPORTU_ODPORNOSCI.read_text(encoding="utf-8")
            )
        except (OSError, json.JSONDecodeError) as blad:
            return (
                jsonify(
                    {
                        "dostepny": False,
                        "komunikat": f"Raport jest uszkodzony: {blad}",
                    }
                ),
                500,
            )
        dane["dostepny"] = True
        try:
            dane["mtime"] = int(PLIK_RAPORTU_ODPORNOSCI.stat().st_mtime)
        except OSError:
            dane["mtime"] = 0
        return jsonify(dane)

    @aplikacja.get("/api/odpornosc/wykres/<nazwa>")
    def odpornosc_wykres(nazwa: str):
        sciezka = _plik_ewaluacji(FOLDER_WYKRESOW_ODPORNOSCI, nazwa)
        if sciezka is None:
            return jsonify({"ok": False, "komunikat": "Nie ma takiego wykresu."}), 404
        return send_file(sciezka, max_age=0)

    # ------------------------------------------------------ karta modelu
    @aplikacja.get("/api/karta-modelu/status")
    def karta_modelu_status():
        return jsonify(menedzer_karty_modelu.status())

    @aplikacja.post("/api/karta-modelu/start")
    def karta_modelu_start():
        try:
            menedzer_karty_modelu.start()
        except RuntimeError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 409
        return jsonify({"ok": True, "status": menedzer_karty_modelu.status()})

    @aplikacja.post("/api/karta-modelu/stop")
    def karta_modelu_stop():
        przerwano = menedzer_karty_modelu.zatrzymaj()
        return jsonify(
            {
                "ok": True,
                "przerwano": przerwano,
                "status": menedzer_karty_modelu.status(),
            }
        )

    @aplikacja.get("/api/karta-modelu/raport")
    def karta_modelu_raport():
        if not PLIK_KARTY_JSON.is_file():
            return jsonify(
                {
                    "dostepny": False,
                    "komunikat": "Brak karty modelu. Uruchom audyt.",
                }
            )
        try:
            dane = json.loads(PLIK_KARTY_JSON.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as blad:
            return (
                jsonify(
                    {
                        "dostepny": False,
                        "komunikat": f"Karta jest uszkodzona: {blad}",
                    }
                ),
                500,
            )
        dane["dostepny"] = True
        try:
            dane["mtime"] = int(PLIK_KARTY_JSON.stat().st_mtime)
        except OSError:
            dane["mtime"] = 0
        return jsonify(dane)

    @aplikacja.get("/api/karta-modelu/markdown")
    def karta_modelu_markdown():
        if not PLIK_KARTY_MARKDOWN.is_file():
            return jsonify(
                {
                    "dostepny": False,
                    "komunikat": "Brak pliku Markdown. Uruchom audyt.",
                }
            )
        try:
            tresc = PLIK_KARTY_MARKDOWN.read_text(encoding="utf-8")
            mtime = int(PLIK_KARTY_MARKDOWN.stat().st_mtime)
        except OSError as blad:
            return (
                jsonify(
                    {
                        "dostepny": False,
                        "komunikat": f"Nie można odczytać karty: {blad}",
                    }
                ),
                500,
            )
        return jsonify({"dostepny": True, "tresc": tresc, "mtime": mtime})

    @aplikacja.get("/api/karta-modelu/pobierz")
    def karta_modelu_pobierz():
        if not PLIK_KARTY_MARKDOWN.is_file():
            return jsonify({"ok": False, "komunikat": "Brak pliku karty."}), 404
        return send_file(
            PLIK_KARTY_MARKDOWN,
            as_attachment=True,
            download_name="karta_modelu.md",
            max_age=0,
        )

    @aplikacja.get("/api/karta-modelu/wykres/<nazwa>")
    def karta_modelu_wykres(nazwa: str):
        sciezka = _plik_ewaluacji(FOLDER_WYKRESOW_KARTY, nazwa)
        if sciezka is None:
            return jsonify({"ok": False, "komunikat": "Nie ma takiego wykresu."}), 404
        return send_file(sciezka, max_age=0)

    # -------------------------------------------------------------- rejestr
    def _blad_rejestru(blad: Exception):
        """Wspólny format błędu dla endpointów rejestru."""
        if isinstance(blad, ValueError):
            return jsonify({"ok": False, "komunikat": str(blad)}), 400
        return jsonify({"ok": False, "komunikat": f"Błąd rejestru: {blad}"}), 500

    @aplikacja.get("/api/rejestr/status")
    def rejestr_status():
        return jsonify(rejestr.status())

    @aplikacja.get("/api/rejestr/dzien")
    def rejestr_dzien():
        try:
            return jsonify(rejestr.dzien(request.args.get("data")))
        except (ValueError, OSError, sqlite3.Error) as blad:
            return _blad_rejestru(blad)

    @aplikacja.get("/api/rejestr/ostatnie")
    def rejestr_ostatnie():
        try:
            limit = int(request.args.get("limit", 30))
        except (TypeError, ValueError):
            return jsonify({"ok": False, "komunikat": "Limit musi być liczbą."}), 400
        try:
            return jsonify({"wpisy": rejestr.ostatnie(limit)})
        except (OSError, sqlite3.Error) as blad:
            return _blad_rejestru(blad)

    @aplikacja.post("/api/rejestr/wlacz")
    def rejestr_wlacz():
        dane = request.get_json(silent=True) or {}
        if "wlaczone" not in dane:
            return jsonify({"ok": False, "komunikat": "Podaj pole 'wlaczone'."}), 400
        try:
            stan = rejestr.ustaw_wlaczony(bool(dane.get("wlaczone")))
        except (OSError, sqlite3.Error) as blad:
            return _blad_rejestru(blad)
        return jsonify({"ok": True, "wlaczony": stan, "status": rejestr.status()})

    @aplikacja.post("/api/rejestr/dopisz")
    def rejestr_dopisz():
        dane = request.get_json(silent=True) or {}
        osoba = str(dane.get("osoba", "")).strip()
        if not osoba or not poprawna_nazwa(osoba):
            return jsonify({"ok": False, "komunikat": "Niepoprawna nazwa osoby."}), 400
        try:
            wpis = rejestr.dopisz(osoba, dane.get("data"))
        except (ValueError, OSError, sqlite3.Error) as blad:
            return _blad_rejestru(blad)
        return jsonify({"ok": True, "wpis": wpis, "status": rejestr.status()})

    @aplikacja.post("/api/rejestr/usun-dzien")
    def rejestr_usun_dzien():
        dane = request.get_json(silent=True) or {}
        data = str(dane.get("data", "")).strip()
        if not data:
            return jsonify({"ok": False, "komunikat": "Podaj datę."}), 400
        if dane.get("potwierdzenie") != data:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Brak potwierdzenia - wpisz datę, aby usunąć wpisy.",
                    }
                ),
                400,
            )
        try:
            liczba = rejestr.usun_dzien(data)
        except (ValueError, OSError, sqlite3.Error) as blad:
            return _blad_rejestru(blad)
        return jsonify(
            {"ok": True, "usunieto": liczba, "status": rejestr.status()}
        )

    @aplikacja.post("/api/rejestr/wyczysc")
    def rejestr_wyczysc():
        dane = request.get_json(silent=True) or {}
        if dane.get("potwierdzenie") != "WYCZYSC":
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Brak potwierdzenia - wpisz WYCZYSC, aby usunąć cały rejestr.",
                    }
                ),
                400,
            )
        try:
            liczba = rejestr.wyczysc()
        except (OSError, sqlite3.Error) as blad:
            return _blad_rejestru(blad)
        return jsonify(
            {"ok": True, "usunieto": liczba, "status": rejestr.status()}
        )

    @aplikacja.get("/api/rejestr/eksport")
    def rejestr_eksport():
        try:
            data = poprawna_data(request.args.get("data"))
            if data is None:
                raise ValueError("Data musi mieć format RRRR-MM-DD.")
            tresc = rejestr.eksport_csv(data)
        except (ValueError, OSError, sqlite3.Error) as blad:
            return _blad_rejestru(blad)
        return Response(
            tresc,
            content_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="frekwencja_{data}.csv"'
                )
            },
        )

    # ------------------------------------------- wyniki nauki (nauczyciel)
    def _parametry_raportu() -> tuple[int, bool]:
        """Czyta ``?top=`` i ``?bez_runow=``; zwraca ``(top, bez_runow)``."""
        surowy_top = request.args.get("top")
        if surowy_top in (None, ""):
            top = 5
        else:
            try:
                top = int(surowy_top)
            except (TypeError, ValueError):
                raise ValueError("Parametr top musi być liczbą całkowitą.") from None
            if top < 1:
                raise ValueError("Parametr top musi być większy od zera.")
            # Chronimy raport przed ogromnym zapytaniem o wszystkie błędy.
            top = min(top, 50)
        bez_runow = str(request.args.get("bez_runow", "")).strip().lower() in {
            "1",
            "true",
            "tak",
            "yes",
        }
        return top, bez_runow

    def _raport_z_zapytania():
        """Buduje raport albo zwraca gotową odpowiedź błędu (JSON)."""
        try:
            top, bez_runow = _parametry_raportu()
        except ValueError as blad:
            return None, (jsonify({"ok": False, "komunikat": str(blad)}), 400)
        try:
            # Brak plików nie jest błędem: to po prostu puste listy.
            wyniki = wczytaj_wyniki_quizow(PLIK_WYNIKOW_QUIZU)
            laby = laboratoria.wczytaj_wyniki(PLIK_WYNIKOW_LABOW)
            runy = [] if bez_runow else dziennik.lista_runow()
            raport = raport_nauczyciela.zbuduj_raport(
                wyniki, runy=runy, top_bledow=top, laby=laby
            )
        except Exception as blad:  # noqa: BLE001 - komunikat trafia do JSON-a
            return None, (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": f"Nie udało się zbudować raportu: {blad}",
                    }
                ),
                500,
            )
        return raport, None

    @aplikacja.get("/api/nauczyciel/raport")
    def nauczyciel_raport():
        raport, blad = _raport_z_zapytania()
        if blad is not None:
            return blad
        return jsonify({"ok": True, "raport": raport})

    @aplikacja.get("/api/nauczyciel/raport.md")
    def nauczyciel_raport_md():
        raport, blad = _raport_z_zapytania()
        if blad is not None:
            return blad
        try:
            tresc = raport_nauczyciela.formatuj_markdown(raport)
        except Exception as wyjatek:  # noqa: BLE001 - komunikat trafia do JSON-a
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": f"Nie udało się zbudować raportu: {wyjatek}",
                    }
                ),
                500,
            )
        return Response(
            tresc,
            content_type="text/markdown; charset=utf-8",
            headers={
                "Content-Disposition": 'attachment; filename="raport_nauczyciela.md"'
            },
        )

    @aplikacja.get("/api/nauczyciel/raport.csv")
    def nauczyciel_raport_csv():
        raport, blad = _raport_z_zapytania()
        if blad is not None:
            return blad
        try:
            tresc = raport_nauczyciela.eksport_csv(raport)
        except Exception as wyjatek:  # noqa: BLE001 - komunikat trafia do JSON-a
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": f"Nie udało się zbudować raportu: {wyjatek}",
                    }
                ),
                500,
            )
        return Response(
            tresc,
            content_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": 'attachment; filename="raport_nauczyciela.csv"'
            },
        )

    # ------------------------------------------------- kontrola dostępu
    @aplikacja.get("/api/kontrola/audyt")
    def kontrola_audyt():
        audyt = getattr(strumien, "audyt", None)
        if audyt is None:
            return jsonify(
                {
                    "ok": True,
                    "dostepny": False,
                    "komunikat": "Audyt decyzji nie jest podłączony do strumienia.",
                }
            )
        try:
            limit = int(request.args.get("limit", 30))
        except (TypeError, ValueError):
            limit = 30
        return jsonify(
            {
                "ok": True,
                "dostepny": True,
                "status": audyt.status(),
                "ostatnie": audyt.ostatnie(limit),
            }
        )

    @aplikacja.get("/api/kontrola/polityka")
    def kontrola_polityka():
        return jsonify({"ok": True, "polityka": wczytaj_polityke()})

    @aplikacja.post("/api/kontrola/polityka")
    def kontrola_polityka_zapisz():
        dane = request.get_json(silent=True) or {}
        try:
            polityka = zapisz_polityke(dane)
        except (OSError, ValueError) as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 400
        return jsonify({"ok": True, "polityka": polityka})

    @aplikacja.post("/api/kontrola/audyt/wyczysc")
    def kontrola_audyt_wyczysc():
        audyt = getattr(strumien, "audyt", None)
        if audyt is None:
            return (
                jsonify(
                    {"ok": False, "komunikat": "Audyt nie jest podłączony."}
                ),
                409,
            )
        dane = request.get_json(silent=True) or {}
        if str(dane.get("potwierdzenie", "")) != "WYCZYSC":
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Brak potwierdzenia - wpisz WYCZYSC, aby usunąć audyt.",
                    }
                ),
                400,
            )
        try:
            liczba = audyt.wyczysc()
        except (OSError, sqlite3.Error) as blad:
            return jsonify({"ok": False, "komunikat": f"Błąd audytu: {blad}"}), 500
        return jsonify(
            {"ok": True, "usunieto": liczba, "status": audyt.status()}
        )

    # --------------------------------------------------------- antyspoofing
    @aplikacja.get("/api/antyspoofing/zbior")
    def antyspoofing_zbior():
        dane = policz_zbior_zycia()
        dane["ok"] = True
        dane["prog_zycia"] = strumien.status()["prog_zycia"]
        return jsonify(dane)

    @aplikacja.post("/api/antyspoofing/zapisz")
    def antyspoofing_zapisz():
        dane = request.get_json(silent=True) or {}
        klasa = str(dane.get("klasa", "")).strip()
        grupa = str(dane.get("grupa", "")).strip() or None
        if klasa not in ("zywe", "atak"):
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Klasa próbki musi być 'zywe' albo 'atak'.",
                    }
                ),
                400,
            )
        try:
            probka = strumien.zapisz_probowke(klasa, grupa=grupa)
        except ValueError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 400
        except RuntimeError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 409
        except OSError as blad:
            return (
                jsonify(
                    {"ok": False, "komunikat": f"Nie udało się zapisać próbki: {blad}"}
                ),
                500,
            )

        return jsonify(
            {"ok": True, "probka": probka, "zbior": policz_zbior_zycia()}
        )

    @aplikacja.post("/api/antyspoofing/prog")
    def antyspoofing_prog():
        dane = request.get_json(silent=True) or {}
        try:
            prog = float(dane.get("prog", DOMYSLNY_PROG_ZYCIE))
        except (TypeError, ValueError):
            return jsonify({"ok": False, "komunikat": "Próg musi być liczbą."}), 400
        try:
            prog = strumien.ustaw_prog_zycia(prog)
        except ValueError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 400
        return jsonify({"ok": True, "prog_zycia": prog})

    @aplikacja.post("/api/zycie/metoda")
    def zycie_metoda():
        dane = request.get_json(silent=True) or {}
        metoda = str(dane.get("metoda", "")).strip()
        try:
            metoda = strumien.ustaw_metode_zycia(metoda)
        except ValueError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 400
        except RuntimeError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 409
        return jsonify({"ok": True, "metoda_zycia": metoda})

    @aplikacja.get("/api/antyspoofing/model")
    def antyspoofing_model():
        dane = status_modelu_uczonego()
        dane["ok"] = True
        return jsonify(dane)

    @aplikacja.get("/api/antyspoofing/fuzja")
    def antyspoofing_fuzja():
        dane = status_fuzji()
        dane["ok"] = True
        return jsonify(dane)

    @aplikacja.get("/api/antyspoofing/fuzja/status")
    def antyspoofing_fuzja_status():
        return jsonify(menedzer_fuzji.status())

    @aplikacja.post("/api/antyspoofing/fuzja/start")
    def antyspoofing_fuzja_start():
        dane = request.get_json(silent=True) or {}
        demo = bool(dane.get("demo"))
        try:
            menedzer_fuzji.start(demo=demo)
        except RuntimeError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 409
        return jsonify({"ok": True, "status": menedzer_fuzji.status()})

    @aplikacja.post("/api/antyspoofing/fuzja/stop")
    def antyspoofing_fuzja_stop():
        przerwano = menedzer_fuzji.zatrzymaj()
        return jsonify({"ok": True, "przerwano": przerwano})

    @aplikacja.get("/api/antyspoofing/trening/ustawienia")
    def antyspoofing_trening_ustawienia():
        return jsonify(
            {
                "ok": True,
                "domyslne": UstawieniaAntyspoofingu().do_json(),
                "presety": _opis_presetow(
                    PRESETY_ANTYSPOOFINGU, OPISY_PRESETOW_ANTYSPOOFINGU
                ),
                "zakresy": ZAKRESY_ANTYSPOOFINGU,
                "informacja": (
                    "To regresja logistyczna uczona gradientem w NumPy. "
                    "„Iteracje” to kroki gradientu, nie epoki sieci; obliczenia "
                    "zawsze odbywają się na CPU."
                ),
            }
        )

    @aplikacja.get("/api/antyspoofing/trening/status")
    def antyspoofing_trening_status():
        return jsonify(menedzer_uczonego.status())

    @aplikacja.post("/api/antyspoofing/trening/start")
    def antyspoofing_trening_start():
        dane = request.get_json(silent=True) or {}
        demo = bool(dane.get("demo"))
        try:
            ustawienia = zbuduj_ustawienia_antyspoofingu(
                dane.get("preset", "manual"),
                _nadpisania_z_zadania(
                    dane,
                    (
                        "iteracje",
                        "alfa",
                        "tempo",
                        "augmentacja",
                        "seed",
                        "n_bootstrap",
                    ),
                ),
            )
        except ValueError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 400
        try:
            menedzer_uczonego.start(demo=demo, ustawienia=ustawienia)
        except RuntimeError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 409
        return jsonify({"ok": True, "status": menedzer_uczonego.status()})

    @aplikacja.post("/api/antyspoofing/trening/stop")
    def antyspoofing_trening_stop():
        przerwano = menedzer_uczonego.zatrzymaj()
        return jsonify({"ok": True, "przerwano": przerwano})

    @aplikacja.post("/api/antyspoofing/ocen")
    def antyspoofing_ocen():
        dane = request.get_json(silent=True) or {}
        try:
            prog = float(dane.get("prog", strumien.status()["prog_zycia"]))
        except (TypeError, ValueError):
            return jsonify({"ok": False, "komunikat": "Próg musi być liczbą."}), 400

        try:
            raport = ocen_zbior_zycia(prog=prog, zapisz=True, n_bootstrap=400)
        except ValueError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 400
        except Exception as blad:  # noqa: BLE001 - błąd zapisu/wykresów w panelu
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": f"Nie udało się ocenić zbioru: {blad}",
                    }
                ),
                500,
            )
        return jsonify({"ok": True, "raport": raport})

    @aplikacja.get("/api/antyspoofing/raport")
    def antyspoofing_raport():
        if not PLIK_RAPORTU_ZYCIE.is_file():
            return jsonify(
                {
                    "dostepny": False,
                    "komunikat": "Brak raportu. Zbierz próbki i kliknij „Oceń zbiór”.",
                }
            )
        try:
            dane = json.loads(PLIK_RAPORTU_ZYCIE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as blad:
            return (
                jsonify(
                    {
                        "dostepny": False,
                        "komunikat": f"Raport jest uszkodzony: {blad}",
                    }
                ),
                500,
            )
        dane["dostepny"] = True
        try:
            dane["mtime"] = int(PLIK_RAPORTU_ZYCIE.stat().st_mtime)
        except OSError:
            dane["mtime"] = 0
        return jsonify(dane)

    @aplikacja.get("/api/antyspoofing/wykres/<nazwa>")
    def antyspoofing_wykres(nazwa: str):
        sciezka = _plik_ewaluacji(FOLDER_RAPORTU_ZYCIE, nazwa)
        if sciezka is None:
            return jsonify({"ok": False, "komunikat": "Nie ma takiego wykresu."}), 404
        return send_file(sciezka, max_age=0)

    # ------------------------------------------------- aktywny test życia
    @aplikacja.post("/api/test-zycia/reset")
    def test_zycia_reset():
        try:
            status = strumien.resetuj_test_zycia()
        except Exception as blad:  # noqa: BLE001 - komunikat trafia do panelu
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": f"Nie udało się zresetować testu: {blad}",
                    }
                ),
                500,
            )
        return jsonify({"ok": True, "status": status})

    # ----------------------------------------------------------------- xai
    @aplikacja.post("/api/xai/wyjasnij")
    def xai_wyjasnij():
        dane = request.get_json(silent=True) or {}
        try:
            indeks = int(dane.get("indeks", 0))
            top = int(dane.get("top", 5))
            siatka = int(dane.get("siatka", 6))
        except (TypeError, ValueError):
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Parametry XAI muszą być liczbami (indeks, top, siatka).",
                    }
                ),
                400,
            )

        if not 0 <= top <= 20:
            return jsonify({"ok": False, "komunikat": "TOP musi być w zakresie 0-20."}), 400
        if not 2 <= siatka <= 10:
            return (
                jsonify({"ok": False, "komunikat": "Siatka musi mieć 2-10 komórek."}),
                400,
            )

        try:
            wynik = strumien.wyjasnij(indeks, top=top, siatka=siatka)
        except ValueError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 400
        except RuntimeError as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 409
        except Exception as blad:  # noqa: BLE001 - błąd modelu pokazujemy w panelu
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": f"Nie udało się wyjaśnić decyzji: {blad}",
                    }
                ),
                500,
            )

        return jsonify(wynik)

    @aplikacja.get("/api/xai/obraz/<nazwa>")
    def xai_obraz(nazwa: str):
        sciezka = _plik_ewaluacji(FOLDER_XAI, nazwa)
        if sciezka is None:
            return jsonify({"ok": False, "komunikat": "Nie ma takiej wizualizacji."}), 404
        return send_file(sciezka, max_age=0)

    @aplikacja.get("/api/xai/wzorzec")
    def xai_wzorzec():
        sciezka = _sciezka_wzorca(request.args.get("plik", ""))
        if sciezka is None:
            return jsonify({"ok": False, "komunikat": "Nie ma takiego wzorca."}), 404
        return send_file(sciezka, max_age=0)

    # ---------------------------------------------------------------- baza
    @aplikacja.get("/api/baza")
    def baza():
        dane = _opis_bazy()
        dane["silnik"] = silnik.status()
        return jsonify(dane)

    @aplikacja.get("/api/baza/<osoba>/zdjecie")
    def zdjecie_osoby(osoba: str):
        if not poprawna_nazwa(osoba):
            return jsonify({"ok": False, "komunikat": "Niepoprawna nazwa osoby."}), 400

        zdjecia = _zdjecia_osoby(osoba)
        if not zdjecia:
            return jsonify({"ok": False, "komunikat": "Brak zdjęć tej osoby."}), 404

        zadany = request.args.get("plik", "")
        if zadany:
            # Path(...).name usuwa ewentualne "..\" - nie pozwalamy wyjść
            # poza folder osoby.
            nazwa = Path(zadany).name
            sciezka = FOLDER_RAW / osoba / nazwa
            if not sciezka.is_file():
                return jsonify({"ok": False, "komunikat": "Nie ma takiego zdjęcia."}), 404
        else:
            sciezka = zdjecia[-1]

        return send_file(sciezka, mimetype="image/jpeg", max_age=0)

    @aplikacja.post("/api/baza/usun")
    def usun_osobe():
        dane = request.get_json(silent=True) or {}
        osoba = str(dane.get("osoba", "")).strip()
        if not osoba or not poprawna_nazwa(osoba):
            return jsonify({"ok": False, "komunikat": "Niepoprawna nazwa osoby."}), 400
        if dane.get("potwierdzenie") != osoba:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Brak potwierdzenia - wpisz nazwę osoby, aby usunąć.",
                    }
                ),
                400,
            )

        status = strumien.status()
        if status["dziala"]:
            return (
                jsonify(
                    {
                        "ok": False,
                        "komunikat": "Najpierw zatrzymaj podgląd kamery (przycisk Stop).",
                    }
                ),
                409,
            )

        try:
            usun_dane_osoby(osoba)
        except (OSError, ValueError) as blad:
            return jsonify({"ok": False, "komunikat": str(blad)}), 500

        przetrenowano = False
        if bool(dane.get("przetrenuj", True)):
            pozostale = [
                folder
                for folder in FOLDER_RAW.iterdir()
                if folder.is_dir() and folder.name != NAZWA_KLASY_NIEZNAJOMY
            ] if FOLDER_RAW.exists() else []
            if pozostale:
                try:
                    menedzer.start()
                    przetrenowano = True
                except RuntimeError:
                    przetrenowano = False
            else:
                # Nie została żadna osoba - czyścimy model i podział danych.
                PLIK_WZORCOW.unlink(missing_ok=True)
                shutil.rmtree(FOLDER_PROCESSED, ignore_errors=True)

        return jsonify(
            {
                "ok": True,
                "przetrenowano": przetrenowano,
                "baza": _opis_bazy(),
            }
        )

    @aplikacja.errorhandler(404)
    def _brak_strony(blad):
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "komunikat": "Nie znaleziono endpointu."}), 404
        return "Nie znaleziono strony.", 404

    return aplikacja
