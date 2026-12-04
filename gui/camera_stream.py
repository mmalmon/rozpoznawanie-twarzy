"""Strumień klatek z kamery dla panelu GUI (obraz MJPEG + statystyki).

Moduł jest niezależny od interfejsu: panel webowy tylko podłącza się do
obiektu `StrumienKamery` i pobiera z niego najnowszą klatkę JPEG.

Obsługiwane tryby pracy:
- `detekcja`     - same ramki wokół twarzy (szybkie, bez modeli AI),
- `rozpoznawanie`- ramki + imię i podobieństwo (korzysta z SilnikRozpoznawania),
- `zbieranie`    - zapisuje wycięte twarze 224x224 do data/raw/<osoba>/,
                    dokładnie tak jak skrypt 01_zbieranie_danych.py,
- `antyspoofing` - ocenia, czy twarz jest żywa, czy to zdjęcie/ekran
                    (heurystyka z common/liveness.py),
- `test_zycia`   - aktywny test: mrugnięcie i obrót głowy (MediaPipe Face
                    Landmarker) + ocena pasywna z common/liveness.py.

DLA UCZNIÓW - dlaczego rozpoznawanie działa w osobnym wątku?
Detekcja + policzenie embeddingu zajmuje kilkadziesiąt milisekund. Gdyby
robić to w tym samym wątku co odczyt kamery, podgląd "zamrażałby się" przy
każdej twarzy. Dlatego wątek kamery tylko PODAJE klatkę do analizy, a na
kolejnych klatkach rysuje ostatnie znane wyniki. Podgląd pozostaje płynny,
a etykiety mogą być opóźnione o ułamek sekundy.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor

import cv2

from common.active_liveness import (
    STAN_GOTOWE,
    STAN_NIEUDANY,
    DetektorLandmarkow,
    TestAktywnegoZycia,
    decyzja_laczna,
    najwieksza_twarz,
    obrys_twarzy,
)
from common.audyt_dostepu import AudytDostepu
from common.camera import otworz_kamere, wykryj_dostepne_kamery
from common.dane_osob import (
    FOLDER_RAW,
    FOLDER_RAW_TEST,
    nastepny_numer_zdjecia,
    poprawna_nazwa,
)
from common.face_detector import DetektorTwarzy, WykrytaTwarz
from common.fuzja_zycia import (
    status_reguly as status_fuzji,
    wczytaj_regule,
)
from common.imgio import zapisz_obraz
from common.kontrola_dostepu import (
    DOMYSLNA_POLITYKA,
    ODRZUCONY_ATAK,
    ODRZUCONY_NIEZNANA,
    ocen_zycie_metoda,
    podejmij_decyzje,
    podsumuj_decyzje,
)
from common.liveness import (
    DOMYSLNY_PROG as DOMYSLNY_PROG_ZYCIE,
    ocen_zycie,
    powody_decyzji,
    zapisz_probowke as zapisz_probowke_zbioru,
)
from common.rejestr import ZRODLO_KAMERA, RejestrObecnosci
from common.rozpoznawanie import NAZWA_NIEZNANEJ
from common.uczony_antyspoofing import (
    BrakModeluUczonego,
    status_modelu as status_modelu_uczonego,
    wczytaj_model,
)
from gui.rozpoznawanie import SilnikRozpoznawania

SZEROKOSC_KAMERY = 1280
WYSOKOSC_KAMERY = 720
JAKOSC_JPEG = 80
MAKS_INDEKS_KAMERY = 5

STAN_ZATRZYMANY = "zatrzymany"
STAN_URUCHAMIANIE = "uruchamianie"
STAN_DZIALA = "dziala"
STAN_BLAD = "blad"

TRYB_DETEKCJA = "detekcja"
TRYB_ROZPOZNAWANIE = "rozpoznawanie"
TRYB_ZBIERANIE = "zbieranie"
TRYB_ANTYSPOOFING = "antyspoofing"
TRYB_TEST_ZYCIE = "test_zycia"
# Krok 14: jedna decyzja łącząca rozpoznanie tożsamości i ocenę życia.
TRYB_KONTROLA = "kontrola"
TRYBY = (
    TRYB_DETEKCJA,
    TRYB_ROZPOZNAWANIE,
    TRYB_ZBIERANIE,
    TRYB_ANTYSPOOFING,
    TRYB_TEST_ZYCIE,
    TRYB_KONTROLA,
)

# Trzy metody oceny życia: ręczna heurystyka z kroku 10, model uczony
# z kroku 12 i fuzja obu sygnałów z kroku 13. Panel pozwala przełączać je
# bez restartu kamery.
METODA_HEURYSTYKA = "heurystyka"
METODA_UCZONY = "uczony"
METODA_FUZJA = "fuzja"
METODY_ZYCIE = (METODA_HEURYSTYKA, METODA_UCZONY, METODA_FUZJA)

GRANICA_FPS = 1.0

# Zapis twarzy najwyżej co tyle sekund (jak w skrypcie 01) - inaczej
# powstałoby kilkanaście niemal identycznych zdjęć na sekundę.
ODSTEP_ZAPISU = 0.3
ROZMIAR_ZDJECIA = (224, 224)

# Kolor ramki, gdy twarz jest znana / nieznana (BGR).
KOLOR_ROZPOZNANY = (0, 200, 0)
KOLOR_NIEZNANY = (0, 0, 220)
KOLOR_DETEKCJA = (0, 200, 0)
KOLOR_ZAPIS = (255, 160, 0)
KOLOR_ZYWY = (0, 200, 0)
KOLOR_PODEJRZANY = (0, 0, 220)

# Wygładzanie wyniku życia między klatkami. Pojedyncza klatka bywa gorsza
# (np. ruch głowy), więc pokazujemy średnią kroczącą - dzięki temu etykieta
# nie miga między "żywa" i "podejrzana" 30 razy na sekundę.
WYGLADZANIE_ZYCIE = 0.35

# Jak długo rysujemy ostatnie wyniki rozpoznawania (sekundy). Po tym czasie
# uznajemy je za nieaktualne i chowamy etykiety.
WAZNOSC_WYNIKOW = 1.5


class StrumienKamery:
    """Czyta klatki z kamery w wątku roboczym i udostępnia je jako JPEG.

    Wszystkie pola współdzielone między wątkami są chronione zamkiem, bo
    Flask obsługuje żądania w kilku wątkach naraz.
    """

    def __init__(
        self,
        silnik: SilnikRozpoznawania | None = None,
        rejestr: RejestrObecnosci | None = None,
        audyt: AudytDostepu | None = None,
    ) -> None:
        self._zamek = threading.Lock()
        self._stop = threading.Event()
        self._watek: threading.Thread | None = None
        self._silnik = silnik
        # Rejestr obecności jest opcjonalny: testy mogą go nie podawać.
        self._rejestr = rejestr
        self._blad_rejestru: str | None = None
        # Audyt decyzji kontroli dostępu (krok 14) jest opcjonalny.
        self._audyt = audyt
        self._blad_audytu: str | None = None

        self._klatka: bytes | None = None
        self._licznik_klatek = 0
        self._czasy_klatek: deque[float] = deque(maxlen=120)
        self._stan = STAN_ZATRZYMANY
        self._blad: str | None = None
        self._twarze = 0
        self._prog = 0.6
        self._proporcja = 0.5
        self._indeks_kamery = 0

        self._tryb = TRYB_DETEKCJA
        self._emocje = False
        self._osoba = ""
        self._cel = 0
        self._zapisane = 0
        self._ostatni_zapis = 0.0
        # Gdzie zapisywać zdjęcia: zwykły zbiór treningowy albo test trudny.
        self._folder_zapisu = FOLDER_RAW

        self._wyniki: list[dict] = []
        self._czas_wynikow = 0.0
        self._analiza_w_toku = False
        # Ostatnia CZYSTA klatka, na ktorej policzono wyniki rozpoznawania.
        # Trzymamy ja osobno, bo klatka wysylana do przegladarki ma juz
        # narysowane ramki i podpisy - XAI musi widziec to samo, co model.
        self._klatka_analizy = None
        # Antyspoofing: ostatnia ocena życia, jej czas i czysty wycinek twarzy,
        # z którego można zapisać próbkę (bez narysowanych ramek).
        self._prog_zycia = DOMYSLNY_PROG_ZYCIE
        self._zycie: dict | None = None
        self._czas_zycia = 0.0
        self._wycinek_zycia = None
        # Kontrola dostępu (krok 14): ostatnie decyzje dla wszystkich twarzy
        # na klatce oraz informacja, czy polityka wymaga żywej twarzy.
        self._decyzje: list[dict] = []
        self._czas_decyzji = 0.0
        self._wymagaj_zycia = True
        # Metoda oceny życia: heurystyka (krok 10), model uczony (krok 12)
        # albo fuzja obu sygnałów (krok 13).
        self._metoda_zycia = METODA_HEURYSTYKA
        self._model_uczony: dict | None = None
        self._regula_fuzji: dict | None = None
        # Aktywny test życia: model landmarków, maszyna stanów i ostatni
        # wynik (wraz z oceną pasywną i decyzją łączną).
        self._detektor_landmarkow: DetektorLandmarkow | None = None
        self._test_zycia = TestAktywnegoZycia()
        self._aktywne_zycie: dict | None = None
        self._czas_aktywnego = 0.0
        self._blad_aktywnego: str | None = None
        self._executor: ThreadPoolExecutor | None = None
        # Detektor dla trybów detekcja/zbieranie. Tworzymy go przy starcie,
        # bo wczytanie YuNet z dysku przy KAŻDEJ klatce zabijałoby wydajność.
        self._detektor: DetektorTwarzy | None = None

        # Lista kamer jest skanowana w tle, bo otwieranie kolejnych
        # urządzeń potrafi potrwać kilka sekund.
        self._kamery: list[dict] = []
        self._kamery_gotowe = False
        self._kamery_blad: str | None = None
        self._skan_w_toku = False

    # ------------------------------------------------------------- kamery
    def odswiez_kamery_w_tle(self) -> None:
        """Uruchamia skanowanie kamer w osobnym wątku (jedno naraz)."""
        with self._zamek:
            if self._skan_w_toku:
                return
            self._skan_w_toku = True
            self._kamery_gotowe = False
            self._kamery_blad = None

        watek = threading.Thread(
            target=self._skanuj_kamery, name="skan-kamer", daemon=True
        )
        watek.start()

    def _skanuj_kamery(self) -> None:
        try:
            znalezione = wykryj_dostepne_kamery(MAKS_INDEKS_KAMERY)
            lista = [
                {
                    "indeks": kamera.indeks,
                    "szerokosc": kamera.maks_szerokosc,
                    "wysokosc": kamera.maks_wysokosc,
                    "cztery_k": kamera.czy_prawdopodobnie_4k,
                }
                for kamera in znalezione
            ]
        except Exception as blad:  # noqa: BLE001 - błąd sprzętu pokazujemy w GUI
            with self._zamek:
                self._kamery_gotowe = True
                self._kamery_blad = str(blad)
                self._skan_w_toku = False
            return

        with self._zamek:
            self._kamery = lista
            self._kamery_gotowe = True
            self._skan_w_toku = False

    def kamery(self) -> dict:
        with self._zamek:
            return {
                "gotowe": self._kamery_gotowe,
                "blad": self._kamery_blad,
                "lista": list(self._kamery),
            }

    # --------------------------------------------------------- sterowanie
    def start(
        self,
        indeks: int,
        prog: float,
        proporcja: float,
        tryb: str = TRYB_DETEKCJA,
        emocje: bool = False,
        osoba: str = "",
        cel: int = 0,
        test_trudny: bool = False,
        prog_zycia: float = DOMYSLNY_PROG_ZYCIE,
        metoda_zycia: str = METODA_HEURYSTYKA,
        wymagaj_zycia: bool = True,
    ) -> None:
        """Otwiera kamerę i zaczyna przesyłać klatki.

        Kamerę otwieramy synchronicznie, żeby użytkownik od razu dostał
        informację, gdy urządzenie jest zajęte albo niedostępne.
        """
        if not 0 <= indeks < 32:
            raise ValueError("Indeks kamery musi być liczbą od 0 do 31.")
        if not 0.05 <= prog <= 0.99:
            raise ValueError("Próg pewności musi być w przedziale 0,05-0,99.")
        if not 0.1 <= proporcja <= 1.0:
            raise ValueError("Minimalna proporcja musi być w przedziale 0,1-1,0.")
        if not 0.0 <= prog_zycia <= 1.0:
            raise ValueError("Próg życia musi być liczbą od 0 do 1.")
        if metoda_zycia not in METODY_ZYCIE:
            raise ValueError(f"Nieznana metoda oceny życia: {metoda_zycia}.")
        if tryb not in TRYBY:
            raise ValueError(f"Nieznany tryb pracy: {tryb}.")

        if tryb == TRYB_TEST_ZYCIE and not DetektorLandmarkow.dostepny():
            raise RuntimeError(
                "Brak modelu Face Landmarker potrzebnego do aktywnego testu "
                "życia. Pobierz plik face_landmarker.task i zapisz go w "
                "common/modele/ (adres znajdziesz w README, sekcja "
                "„Aktywny test życia”)."
            )

        if tryb in (TRYB_ROZPOZNAWANIE, TRYB_KONTROLA):
            if self._silnik is None or not self._silnik.gotowy:
                raise RuntimeError(
                    "Model rozpoznawania jeszcze się wczytuje. Spróbuj za chwilę."
                )
            self._silnik.ustaw_emocje(bool(emocje) if tryb == TRYB_ROZPOZNAWANIE else False)

        if tryb == TRYB_ZBIERANIE:
            if not osoba or not poprawna_nazwa(osoba):
                raise ValueError(
                    "Podaj nazwę osoby (litery, cyfry, myślnik lub podkreślenie)."
                )
            if cel < 0:
                raise ValueError("Cel musi być liczbą nieujemną (0 = bez limitu).")

        # Restart: zatrzymujemy poprzedni podgląd, jeśli jeszcze działa.
        self.stop()

        # Model uczony i regułę fuzji ładujemy PRZED otwarciem kamery. Gdy
        # pliku brak, użytkownik dostaje czytelny komunikat, a urządzenie
        # zostaje wolne.
        model_uczony = None
        regula_fuzji = None
        if metoda_zycia in (METODA_UCZONY, METODA_FUZJA):
            try:
                model_uczony = wczytaj_model()
            except BrakModeluUczonego as blad:
                raise RuntimeError(str(blad)) from blad
            except (OSError, ValueError) as blad:
                raise RuntimeError(
                    f"Nie można wczytać modelu uczonego: {blad}"
                ) from blad
        if metoda_zycia == METODA_FUZJA:
            try:
                regula_fuzji = wczytaj_regule()
            except BrakModeluUczonego as blad:
                raise RuntimeError(str(blad)) from blad
            except (OSError, ValueError) as blad:
                raise RuntimeError(
                    f"Nie można wczytać reguły fuzji: {blad}"
                ) from blad

        try:
            kamera = otworz_kamere(
                indeks, szerokosc=SZEROKOSC_KAMERY, wysokosc=WYSOKOSC_KAMERY
            )
        except Exception as blad:  # noqa: BLE001 - komunikat trafia do GUI
            with self._zamek:
                self._stan = STAN_BLAD
                self._blad = str(blad)
            raise RuntimeError(str(blad)) from blad

        # Model landmarków ładujemy tylko w trybie aktywnego testu. Gdyby
        # MediaPipe albo plik modelu były uszkodzone, zwalniamy kamerę i
        # pokazujemy czytelny błąd zamiast zostawiać urządzenie zajęte.
        detektor_landmarkow = None
        if tryb == TRYB_TEST_ZYCIE:
            try:
                detektor_landmarkow = DetektorLandmarkow()
            except Exception as blad:  # noqa: BLE001 - komunikat trafia do GUI
                kamera.release()
                with self._zamek:
                    self._stan = STAN_BLAD
                    self._blad = str(blad)
                raise RuntimeError(str(blad)) from blad

        with self._zamek:
            self._indeks_kamery = indeks
            self._prog = prog
            self._proporcja = proporcja
            self._tryb = tryb
            self._emocje = bool(emocje)
            self._osoba = osoba.strip()
            self._cel = int(cel)
            self._prog_zycia = float(prog_zycia)
            self._metoda_zycia = metoda_zycia
            self._wymagaj_zycia = bool(wymagaj_zycia)
            self._model_uczony = model_uczony
            self._regula_fuzji = regula_fuzji
            self._zycie = None
            self._czas_zycia = 0.0
            self._wycinek_zycia = None
            self._decyzje = []
            self._czas_decyzji = 0.0
            self._zapisane = 0
            self._ostatni_zapis = 0.0
            self._folder_zapisu = FOLDER_RAW_TEST if test_trudny else FOLDER_RAW
            self._stan = STAN_URUCHAMIANIE
            self._blad = None
            self._klatka = None
            self._twarze = 0
            self._licznik_klatek = 0
            self._czasy_klatek.clear()
            self._wyniki = []
            self._czas_wynikow = 0.0
            self._analiza_w_toku = False
            self._klatka_analizy = None
            self._zycie = None
            self._czas_zycia = 0.0
            self._wycinek_zycia = None
            self._detektor_landmarkow = detektor_landmarkow
            self._test_zycia.reset()
            self._aktywne_zycie = None
            self._czas_aktywnego = 0.0
            self._blad_aktywnego = None
            self._detektor = (
                DetektorTwarzy(prog_yunet=prog)
                if tryb in (TRYB_DETEKCJA, TRYB_ZBIERANIE, TRYB_ANTYSPOOFING)
                else None
            )
            self._executor = ThreadPoolExecutor(
                max_workers=1, thread_name_prefix="rozpoznawanie"
            )

        self._stop.clear()
        self._watek = threading.Thread(
            target=self._petla,
            args=(kamera,),
            name="kamera-gui",
            daemon=True,
        )
        self._watek.start()

    # --------------------------------------------------------------- petla
    def _petla(self, kamera) -> None:
        """Czyta klatki, rysuje wyniki i zapisuje gotowy JPEG."""
        try:
            while not self._stop.is_set():
                czy_odczytano, klatka = kamera.read()
                if not czy_odczytano or klatka is None:
                    raise RuntimeError("Nie udało się odczytać klatki z kamery.")

                # Odbicie lustrzane - użytkownik widzi siebie naturalnie.
                klatka = cv2.flip(klatka, 1)

                with self._zamek:
                    tryb = self._tryb

                if tryb == TRYB_ROZPOZNAWANIE:
                    self._obsluz_rozpoznawanie(klatka)
                elif tryb == TRYB_ZBIERANIE:
                    self._obsluz_zbieranie(klatka)
                elif tryb == TRYB_ANTYSPOOFING:
                    self._obsluz_antyspoofing(klatka)
                elif tryb == TRYB_TEST_ZYCIE:
                    self._obsluz_test_zycia(klatka)
                elif tryb == TRYB_KONTROLA:
                    self._obsluz_kontrole(klatka)
                else:
                    self._obsluz_detekcje(klatka)

                czy_ok, bufor = cv2.imencode(
                    ".jpg", klatka, [int(cv2.IMWRITE_JPEG_QUALITY), JAKOSC_JPEG]
                )
                if not czy_ok:
                    raise RuntimeError("Nie udało się zakodować klatki do JPEG.")

                teraz = time.monotonic()
                with self._zamek:
                    self._klatka = bufor.tobytes()
                    self._licznik_klatek += 1
                    self._czasy_klatek.append(teraz)
                    self._stan = STAN_DZIALA
        except Exception as blad:  # noqa: BLE001 - błąd pokazujemy w panelu
            with self._zamek:
                self._stan = STAN_BLAD
                self._blad = str(blad)
                self._klatka = None
                self._twarze = 0
        finally:
            try:
                kamera.release()
            finally:
                with self._zamek:
                    if self._stan != STAN_BLAD:
                        self._stan = STAN_ZATRZYMANY
                    self._klatka = None
                    self._wyniki = []
                    self._klatka_analizy = None
                    self._zycie = None
                    self._czas_zycia = 0.0
                    self._wycinek_zycia = None

    # ------------------------------------------------------------- tryby
    def _obsluz_detekcje(self, klatka) -> None:
        """Klasyczna detekcja: ramka + procent pewności."""
        with self._zamek:
            detektor = self._detektor
            proporcja = self._proporcja

        if detektor is None:
            return
        twarze = self._filtruj_proporcje(detektor.wykryj(klatka), proporcja)

        for twarz in twarze:
            etykieta = f"twarz {twarz.pewnosc * 100:.0f}%"
            self._rysuj_twarz(klatka, twarz, etykieta, KOLOR_DETEKCJA)

        with self._zamek:
            self._twarze = len(twarze)

    def _obsluz_rozpoznawanie(self, klatka) -> None:
        """Podaje klatkę do analizy, rysuje ostatnie gotowe wyniki."""
        with self._zamek:
            zajety = self._analiza_w_toku
            executor = self._executor
            if not zajety and executor is not None:
                self._analiza_w_toku = True
                klatka_do_analizy = klatka.copy()

        if not zajety and executor is not None:
            try:
                executor.submit(self._analizuj_w_tle, klatka_do_analizy)
            except RuntimeError:
                # Executor mógł zostać zamknięty równolegle przez stop().
                with self._zamek:
                    self._analiza_w_toku = False

        with self._zamek:
            wyniki = self._wyniki
            czas_wynikow = self._czas_wynikow
            emocje_wlaczone = self._emocje

        if time.monotonic() - czas_wynikow > WAZNOSC_WYNIKOW:
            return

        for wynik in wyniki:
            osoba = wynik.get("osoba", NAZWA_NIEZNANEJ)
            podobienstwo = float(wynik.get("podobienstwo", 0.0))
            etykieta = f"{osoba} ({podobienstwo * 100:.0f}%)"
            if emocje_wlaczone and wynik.get("emocja"):
                etykieta += f" | {wynik['emocja']} {wynik['pewnosc_emocji'] * 100:.0f}%"

            kolor = (
                KOLOR_NIEZNANY
                if osoba == NAZWA_NIEZNANEJ
                else KOLOR_ROZPOZNANY
            )
            twarz = WykrytaTwarz(
                int(wynik["x"]),
                int(wynik["y"]),
                int(wynik["szerokosc"]),
                int(wynik["wysokosc"]),
            )
            self._rysuj_twarz(klatka, twarz, etykieta, kolor)

    def _analizuj_w_tle(self, klatka) -> None:
        """Wątek analizy: rozpoznaje twarze i zapisuje gotowe wyniki."""
        try:
            if self._silnik is None:
                raise RuntimeError("Brak silnika rozpoznawania.")
            wyniki = self._silnik.analizuj(klatka)
        except Exception as blad:  # noqa: BLE001 - pokazujemy błąd w statusie
            with self._zamek:
                if self._stan != STAN_ZATRZYMANY:
                    self._stan = STAN_BLAD
                    self._blad = f"Błąd rozpoznawania: {blad}"
                self._analiza_w_toku = False
            return

        with self._zamek:
            self._wyniki = wyniki
            self._czas_wynikow = time.monotonic()
            self._twarze = len(wyniki)
            self._analiza_w_toku = False
            # Zapisujemy dokladnie te klatke, ktora wlasnie przeanalizowano.
            # Jest to kopia sprzed rysowania ramek, wiec XAI nie zobaczy
            # sztucznych linii dodanych tylko dla czlowieka.
            self._klatka_analizy = klatka
            tryb = self._tryb
            kamera = self._indeks_kamery
            rejestr = self._rejestr

        # Rejestr prowadzimy TYLKO w trybie rozpoznawania: w detekcji nie znamy
        # nazwisk, a przy zbieraniu zdjęć nie chcemy zaśmiecać frekwencji.
        if tryb == TRYB_ROZPOZNAWANIE and rejestr is not None:
            self._zapisz_do_rejestru(wyniki, kamera, rejestr)

    def _zapisz_do_rejestru(
        self, wyniki: list[dict], kamera: int, rejestr: RejestrObecnosci
    ) -> None:
        """Dopisuje rozpoznane osoby do rejestru obecności.

        Rejestr zapisuje najwyżej jedno rozpoznanie osoby na 5 minut, więc
        wołanie tej metody przy każdej klatce jest tanie. Błąd zapisu (np.
        zablokowany plik bazy) trafia do statusu i NIE przerywa rozpoznawania.
        """
        for wynik in wyniki:
            osoba = str(wynik.get("osoba") or "")
            if not osoba or osoba == NAZWA_NIEZNANEJ:
                continue
            try:
                rejestr.zapisz(
                    osoba,
                    wynik.get("podobienstwo"),
                    kamera=kamera,
                    zrodlo=ZRODLO_KAMERA,
                )
            except Exception as blad:  # noqa: BLE001 - rejestr nie może zabić kamery
                with self._zamek:
                    self._blad_rejestru = f"Nie udało się zapisać do rejestru: {blad}"
                return

        with self._zamek:
            self._blad_rejestru = None

    # ------------------------------------------------ kontrola dostępu
    def _obsluz_kontrole(self, klatka) -> None:
        """Tryb kontroli dostępu: rozpoznanie + życie = jedna decyzja.

        Analiza jest droższa niż w antyspoofingu (embedding + ocena życia),
        więc - podobnie jak w rozpoznawaniu - liczymy ją w osobnym wątku.
        Wątek kamery tylko rysuje ostatnie gotowe decyzje.
        """
        with self._zamek:
            zajety = self._analiza_w_toku
            executor = self._executor
            if not zajety and executor is not None:
                self._analiza_w_toku = True
                klatka_do_analizy = klatka.copy()

        if not zajety and executor is not None:
            try:
                executor.submit(self._analizuj_kontrole_w_tle, klatka_do_analizy)
            except RuntimeError:
                with self._zamek:
                    self._analiza_w_toku = False

        with self._zamek:
            decyzje = list(self._decyzje)
            czas_decyzji = self._czas_decyzji

        if not decyzje or time.monotonic() - czas_decyzji > WAZNOSC_WYNIKOW:
            return

        for decyzja in decyzje:
            twarz = WykrytaTwarz(
                int(decyzja.get("x", 0)),
                int(decyzja.get("y", 0)),
                int(decyzja.get("szerokosc", 0)),
                int(decyzja.get("wysokosc", 0)),
            )
            if decyzja.get("dostep"):
                etykieta = (
                    f"DOSTEP: {decyzja.get('osoba', '?')} "
                    f"{float(decyzja.get('podobienstwo', 0.0)) * 100:.0f}%"
                )
                kolor = KOLOR_ZYWY
            elif decyzja.get("status") == ODRZUCONY_ATAK:
                wynik_zycia = decyzja.get("zycie_wynik")
                etykieta = "ODMOWA: podejrzana twarz"
                if wynik_zycia is not None:
                    etykieta += f" {float(wynik_zycia) * 100:.0f}%"
                kolor = KOLOR_PODEJRZANY
            elif decyzja.get("status") == ODRZUCONY_NIEZNANA:
                etykieta = "ODMOWA: nieznana osoba"
                kolor = KOLOR_NIEZNANY
            else:
                etykieta = "ODMOWA: niepewny wynik"
                kolor = KOLOR_PODEJRZANY
            self._rysuj_twarz(klatka, twarz, etykieta, kolor)

    def _analizuj_kontrole_w_tle(self, klatka) -> None:
        """Wątek analizy kontroli dostępu: tożsamość + życie + audyt."""
        with self._zamek:
            silnik = self._silnik
            metoda = self._metoda_zycia
            prog = self._prog_zycia
            model = self._model_uczony
            regula = self._regula_fuzji
            wymagaj = self._wymagaj_zycia
            kamera = self._indeks_kamery
            audyt = self._audyt
            rejestr = self._rejestr

        if silnik is None:
            with self._zamek:
                self._analiza_w_toku = False
            return

        try:
            wyniki = silnik.analizuj(klatka)
        except Exception as blad:  # noqa: BLE001 - błąd pokazujemy w statusie
            with self._zamek:
                if self._stan != STAN_ZATRZYMANY:
                    self._stan = STAN_BLAD
                    self._blad = f"Błąd kontroli dostępu: {blad}"
                self._analiza_w_toku = False
            return

        polityka = dict(DOMYSLNA_POLITYKA)
        polityka["wymagaj_zycia"] = wymagaj
        polityka["metoda_zycia"] = metoda
        polityka["prog_zycia"] = prog

        decyzje: list[dict] = []
        for wynik in wyniki:
            wycinek = self._wytnij_twarz(klatka, wynik)
            ocena = None
            if wycinek is not None and wycinek.size:
                ocena = self._ocen_zycie_wycinek(
                    wycinek, prog, metoda, model, regula
                )
            decyzja = podejmij_decyzje(
                wynik.get("osoba", NAZWA_NIEZNANEJ),
                wynik.get("podobienstwo", 0.0),
                ocena,
                polityka,
                prog_zycia=prog,
            )
            for klucz in ("x", "y", "szerokosc", "wysokosc"):
                decyzja[klucz] = int(wynik.get(klucz, 0))
            decyzje.append(decyzja)

        if audyt is not None:
            try:
                for decyzja in decyzje:
                    audyt.zapisz(decyzja, kamera=kamera, zrodlo=ZRODLO_KAMERA)
                with self._zamek:
                    self._blad_audytu = None
            except Exception as blad:  # noqa: BLE001 - audyt nie może zabić kamery
                with self._zamek:
                    self._blad_audytu = f"Nie udało się zapisać audytu: {blad}"

        if rejestr is not None:
            for decyzja in decyzje:
                if not decyzja.get("dostep"):
                    continue
                try:
                    rejestr.zapisz(
                        decyzja.get("osoba", ""),
                        decyzja.get("podobienstwo"),
                        kamera=kamera,
                        zrodlo=ZRODLO_KAMERA,
                    )
                except Exception as blad:  # noqa: BLE001 - rejestr nie może zabić kamery
                    with self._zamek:
                        self._blad_rejestru = (
                            f"Nie udało się zapisać do rejestru: {blad}"
                        )
                    break

        with self._zamek:
            self._wyniki = wyniki
            self._decyzje = decyzje
            self._czas_decyzji = time.monotonic()
            self._czas_wynikow = time.monotonic()
            self._twarze = len(wyniki)
            self._analiza_w_toku = False
            self._klatka_analizy = klatka

    @staticmethod
    def _wytnij_twarz(klatka, wynik: dict):
        """Wycina twarz z CZYSTEJ klatki na podstawie współrzędnych wyniku."""
        try:
            x = max(0, int(wynik["x"]))
            y = max(0, int(wynik["y"]))
            szerokosc = int(wynik["szerokosc"])
            wysokosc = int(wynik["wysokosc"])
        except (KeyError, TypeError, ValueError):
            return None
        if szerokosc <= 0 or wysokosc <= 0:
            return None
        x2 = min(klatka.shape[1], x + szerokosc)
        y2 = min(klatka.shape[0], y + wysokosc)
        if x2 <= x or y2 <= y:
            return None
        return klatka[y:y2, x:x2]

    def _obsluz_zbieranie(self, klatka) -> None:
        """Wykrywa twarze i cyklicznie zapisuje największą z nich."""
        with self._zamek:
            osoba = self._osoba
            cel = self._cel
            zapisane = self._zapisane
            ostatni_zapis = self._ostatni_zapis
            detektor = self._detektor
            folder_bazowy = self._folder_zapisu

        if not osoba or detektor is None:
            return

        twarze = detektor.wykryj(klatka)

        if not twarze:
            with self._zamek:
                self._twarze = 0
            return

        # Największa twarz = najbliżej kamery = osoba pozująca do zdjęć.
        twarz = max(twarze, key=lambda t: t.w * t.h)

        teraz = time.monotonic()
        if teraz - ostatni_zapis >= ODSTEP_ZAPISU:
            # WAŻNE: wycinamy twarz z CZYSTEJ klatki, zanim narysujemy
            # ramki. Inaczej do zbioru treningowego trafiłyby zdjęcia
            # z zielonymi/niebieskimi prostokątami i podpisem "zapis: ...",
            # a sieć uczyłaby się tych narysowanych linii.
            wycinek = twarz.wytnij(klatka)
            if wycinek.size > 0:
                wycinek = cv2.resize(wycinek, ROZMIAR_ZDJECIA)

                folder = folder_bazowy / osoba
                folder.mkdir(parents=True, exist_ok=True)
                numer = nastepny_numer_zdjecia(folder, osoba)
                sciezka = folder / f"{osoba}_{numer:04d}.jpg"
                if zapisz_obraz(sciezka, wycinek):
                    with self._zamek:
                        self._zapisane += 1
                        self._ostatni_zapis = teraz
                        zapisane = self._zapisane
                    if cel and zapisane >= cel:
                        # Osiągnięto cel - kończymy zbieranie (stop() woła GUI,
                        # więc tutaj tylko zatrzymujemy pętlę).
                        self._stop.set()

        # Ramki rysujemy dopiero po zapisaniu zdjęcia - są tylko dla oka.
        for inna in twarze:
            self._rysuj_twarz(klatka, inna, "", KOLOR_DETEKCJA, grubosc=1)
        self._rysuj_twarz(
            klatka,
            twarz,
            f"zapis: {zapisane}/{cel}" if cel else f"zapisano: {zapisane}",
            KOLOR_ZAPIS,
        )

        with self._zamek:
            self._twarze = len(twarze)

    def _ocen_zycie_wycinek(
        self,
        wycinek,
        prog: float,
        metoda: str,
        model: dict | None,
        regula: dict | None,
    ) -> dict | None:
        """Wspólna ocena życia dla antyspoofingu i kontroli dostępu.

        Zwraca None, gdy kadr jest za mały albo brakuje modelu. Dzięki temu
        oba tryby zachowują się identycznie i nie kopiują logiki progów.
        """
        try:
            ocena = ocen_zycie_metoda(
                wycinek, metoda, prog, model=model, regula=regula
            )
        except ValueError:
            return None

        if ocena.get("metoda") == METODA_HEURYSTYKA:
            ocena.setdefault("podejrzenia", {})
        else:
            ocena["podejrzenia"] = {}
            if metoda == METODA_FUZJA:
                ocena["powody"] = [
                    "Fuzja łączy heurystykę (ostrość, piki widma) z modelem "
                    "uczonym (14 cech). Waga obu sygnałów została dobrana na "
                    "walidacji, a próg na tym samym zbiorze."
                ]
            else:
                ocena["powody"] = [
                    "Model uczony łączy 14 cech obrazu (ostrość, widmo, "
                    "kolor, kontrast). Wynik to prawdopodobieństwo klasy „żywa”."
                ]
        return ocena

    def _obsluz_antyspoofing(self, klatka) -> None:
        """Ocenia, czy największa twarz jest żywa, i rysuje wynik.

        Analiza jest tania (kilkanaście milisekund), więc liczymy ją w tym
        samym wątku co podgląd. Wynik wygładzamy między klatkami, żeby
        etykieta nie migała przy każdym ruchu głowy.
        """
        with self._zamek:
            detektor = self._detektor
            proporcja = self._proporcja
            prog = self._prog_zycia
            metoda = self._metoda_zycia
            model = self._model_uczony
            regula = self._regula_fuzji
            poprzednie = self._zycie
            czas_poprzedniego = self._czas_zycia

        if detektor is None:
            return

        twarze = self._filtruj_proporcje(detektor.wykryj(klatka), proporcja)
        if not twarze:
            with self._zamek:
                self._twarze = 0
                self._zycie = None
                self._czas_zycia = 0.0
                self._wycinek_zycia = None
            return

        # Największa twarz = osoba najbliżej kamery = ta, którą oceniamy.
        twarz = max(twarze, key=lambda t: t.w * t.h)
        wycinek = twarz.wytnij(klatka)
        if wycinek.size == 0:
            return

        ocena = self._ocen_zycie_wycinek(wycinek, prog, metoda, model, regula)
        if ocena is None:
            # Zbyt mała twarz - pomijamy tę klatkę, podgląd działa dalej.
            return

        teraz = time.monotonic()
        surowy = float(ocena["wynik"])
        wynik = surowy
        if poprzednie and teraz - czas_poprzedniego <= WAZNOSC_WYNIKOW:
            wynik = (
                WYGLADZANIE_ZYCIE * surowy
                + (1.0 - WYGLADZANIE_ZYCIE) * float(poprzednie["wynik"])
            )
        prog_oceny = float(ocena.get("prog", prog))
        ocena["wynik_surowy"] = ocena["wynik"]
        ocena["wynik"] = round(wynik, 4)
        ocena["zywa"] = wynik >= prog_oceny
        ocena["decyzja"] = "zywa" if ocena["zywa"] else "podejrzana"
        if ocena.get("metoda") == METODA_HEURYSTYKA:
            ocena["powody"] = powody_decyzji(ocena["podejrzenia"], ocena["zywa"])
        ocena["x"] = int(twarz.x)
        ocena["y"] = int(twarz.y)
        ocena["szerokosc"] = int(twarz.w)
        ocena["wysokosc"] = int(twarz.h)

        with self._zamek:
            self._zycie = ocena
            self._czas_zycia = teraz
            self._wycinek_zycia = wycinek.copy()
            self._twarze = len(twarze)

        # Ramki rysujemy po zapisaniu czystej klatki - są tylko dla oka.
        for inna in twarze:
            if inna is not twarz:
                self._rysuj_twarz(klatka, inna, "", KOLOR_DETEKCJA, grubosc=1)
        etykieta = (
            f"zywa {ocena['wynik'] * 100:.0f}%"
            if ocena["zywa"]
            else f"podejrzana {ocena['wynik'] * 100:.0f}%"
        )
        self._rysuj_twarz(
            klatka,
            twarz,
            etykieta,
            KOLOR_ZYWY if ocena["zywa"] else KOLOR_PODEJRZANY,
        )

    def _obsluz_test_zycia(self, klatka) -> None:
        """Prowadzi aktywny test: mrugnięcie, obrót i decyzja łączna.

        MediaPipe zwraca 468 punktów twarzy. Z nich liczymy EAR (mrugnięcie)
        i przesunięcie nosa (obrót). Dodatkowo wycinamy twarz i uruchamiamy
        heurystykę pasywną z etapu 10 - dopiero oba wyniki dają „żywą”.
        """
        with self._zamek:
            detektor = self._detektor_landmarkow
            test = self._test_zycia
            prog = self._prog_zycia

        if detektor is None:
            return

        start = time.perf_counter()
        try:
            twarze = detektor.wykryj(klatka)
        except Exception as blad:  # noqa: BLE001 - błąd modelu pokazujemy w GUI
            with self._zamek:
                self._blad_aktywnego = f"Błąd detektora landmarków: {blad}"
            return

        twarz = najwieksza_twarz(twarze)
        wynik = test.krok(twarz)
        wynik["czas_ms"] = int((time.perf_counter() - start) * 1000)

        pasywna = None
        obrys = None
        if twarz is not None:
            try:
                obrys = obrys_twarzy(twarz, klatka.shape[1], klatka.shape[0])
                x, y, szerokosc, wysokosc = obrys
                wycinek = klatka[y : y + wysokosc, x : x + szerokosc]
                pasywna = ocen_zycie(wycinek, prog)
            except ValueError:
                # Zbyt mała twarz albo zły wycinek - aktywny test działa dalej.
                pasywna = None

        wynik["pasywna"] = pasywna
        wynik["lacznie"] = decyzja_laczna(pasywna, wynik)

        with self._zamek:
            self._aktywne_zycie = wynik
            self._czas_aktywnego = time.monotonic()
            self._blad_aktywnego = None
            self._twarze = len(twarze)

        # Ramki i podpisy rysujemy po zapisaniu czystego wyniku - są tylko
        # dla oka i nie trafiają do żadnych obliczeń.
        if obrys is not None:
            if wynik["stan"] == STAN_GOTOWE:
                kolor = KOLOR_ZYWY
            elif wynik["stan"] == STAN_NIEUDANY:
                kolor = KOLOR_PODEJRZANY
            else:
                kolor = KOLOR_ZAPIS
            self._rysuj_obrys(klatka, obrys, wynik["etykieta"], kolor)

        etykieta = wynik["etykieta"]
        if wynik["ear"] is not None:
            etykieta += f"  EAR {wynik['ear']:.2f}"
        if wynik["yaw"] is not None:
            etykieta += f"  YAW {wynik['yaw']:+.2f}"
        self._rysuj_pasek_gora(klatka, etykieta, wynik["instrukcja"])

    @staticmethod
    def _rysuj_obrys(
        klatka,
        obrys: tuple[int, int, int, int],
        etykieta: str,
        kolor: tuple[int, int, int],
    ) -> None:
        x, y, szerokosc, wysokosc = obrys
        cv2.rectangle(klatka, (x, y), (x + szerokosc, y + wysokosc), kolor, 2)
        if etykieta:
            cv2.putText(
                klatka,
                etykieta,
                (x, max(18, y - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                kolor,
                2,
                cv2.LINE_AA,
            )

    @staticmethod
    def _rysuj_pasek_gora(klatka, etykieta: str, instrukcja: str) -> None:
        """Rysuje półprzezroczysty pasek z aktualnym poleceniem."""
        wysokosc, szerokosc = klatka.shape[:2]
        pasek = klatka.copy()
        cv2.rectangle(pasek, (0, 0), (szerokosc, 58), (0, 0, 0), -1)
        cv2.addWeighted(pasek, 0.55, klatka, 0.45, 0, klatka)
        cv2.putText(
            klatka,
            etykieta,
            (14, 24),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )
        cv2.putText(
            klatka,
            instrukcja[:110],
            (14, 48),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (220, 220, 220),
            1,
            cv2.LINE_AA,
        )

    # ------------------------------------------------------------ pomocnicze
    @staticmethod
    def _filtruj_proporcje(
        twarze: list[WykrytaTwarz], proporcja: float
    ) -> list[WykrytaTwarz]:
        """Odrzuca twarze o nierealnych proporcjach (jak w detektorze GUI)."""
        wynik = []
        for twarz in twarze:
            if twarz.h <= 0:
                continue
            stosunek = twarz.w / twarz.h
            if proporcja <= stosunek <= 1.0 / proporcja:
                wynik.append(twarz)
        return wynik

    @staticmethod
    def _rysuj_twarz(
        klatka,
        twarz: WykrytaTwarz,
        etykieta: str,
        kolor: tuple[int, int, int],
        grubosc: int = 2,
    ) -> None:
        x, y, szerokosc, wysokosc = twarz.x, twarz.y, twarz.w, twarz.h
        cv2.rectangle(
            klatka, (x, y), (x + szerokosc, y + wysokosc), kolor, grubosc
        )
        if not etykieta:
            return
        cv2.putText(
            klatka,
            etykieta,
            (x, max(18, y - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            kolor,
            2,
            cv2.LINE_AA,
        )

    def ustaw_emocje(self, wlaczone: bool) -> None:
        """Włącza/wyłącza etykiety emocji na podglądzie (model w silniku)."""
        with self._zamek:
            self._emocje = bool(wlaczone)

    def ustaw_prog_zycia(self, prog: float) -> float:
        """Zmienia próg decyzji „żywa twarz” bez restartu kamery.

        Wynik z poprzednich klatek jest odrzucany, żeby nowy próg zadziałał
        natychmiast, a nie dopiero po wygaśnięciu wygładzania.
        """
        if not 0.0 <= prog <= 1.0:
            raise ValueError("Próg życia musi być liczbą od 0 do 1.")
        with self._zamek:
            self._prog_zycia = float(prog)
            self._zycie = None
            self._czas_zycia = 0.0
        return float(prog)

    def ustaw_metode_zycia(self, metoda: str) -> str:
        """Przełącza metodę oceny życia bez restartu kamery.

        ``heurystyka`` korzysta z reguł z kroku 10, ``uczony`` z modelu
        zapisanego przez skrypt 14, a ``fuzja`` łączy oba sygnały według
        reguły z kroku 13. Gdy brakuje pliku, rzucamy czytelny błąd.
        """
        if metoda not in METODY_ZYCIE:
            raise ValueError(f"Nieznana metoda oceny życia: {metoda}.")
        model = None
        regula = None
        if metoda in (METODA_UCZONY, METODA_FUZJA):
            try:
                model = wczytaj_model()
            except BrakModeluUczonego as blad:
                raise RuntimeError(str(blad)) from blad
            except (OSError, ValueError) as blad:
                raise RuntimeError(
                    f"Nie można wczytać modelu uczonego: {blad}"
                ) from blad
        if metoda == METODA_FUZJA:
            try:
                regula = wczytaj_regule()
            except BrakModeluUczonego as blad:
                raise RuntimeError(str(blad)) from blad
            except (OSError, ValueError) as blad:
                raise RuntimeError(
                    f"Nie można wczytać reguły fuzji: {blad}"
                ) from blad
        with self._zamek:
            self._metoda_zycia = metoda
            self._model_uczony = model
            self._regula_fuzji = regula
            self._zycie = None
            self._czas_zycia = 0.0
        return metoda

    def resetuj_test_zycia(self) -> dict:
        """Zeruje aktywny test bez restartu kamery.

        Używane przez przycisk „Zacznij od nowa” w panelu. Kolejna klatka z
        twarzą rozpocznie kalibrację od początku.
        """
        with self._zamek:
            self._test_zycia.reset()
            self._aktywne_zycie = None
            self._czas_aktywnego = 0.0
            self._blad_aktywnego = None
        return self.status()

    def zapisz_probowke(self, klasa: str, grupa: str | None = None) -> dict:
        """Zapisuje ostatnią wykrytą twarz do zbioru próbek antyspoofingu.

        ``klasa`` to "zywe" albo "atak", a ``grupa`` to nazwa źródła (np.
        ``osoba_01``). Używamy CZYSTEGO wycinka twarzy (sprzed narysowania
        ramek), żeby do zbioru nie trafiły zielone/czerwone prostokąty -
        inaczej heurystyka uczyłaby się własnych podpisów.
        """
        with self._zamek:
            tryb = self._tryb
            wycinek = self._wycinek_zycia
            czas = self._czas_zycia

        if tryb != TRYB_ANTYSPOOFING:
            raise RuntimeError(
                "Zapisywanie próbek jest dostępne tylko w trybie Antyspoofing."
            )
        if wycinek is None or time.monotonic() - czas > WAZNOSC_WYNIKOW:
            raise RuntimeError(
                "Brak aktualnej twarzy w kadrze. Poczekaj, aż twarz będzie "
                "wyraźnie widoczna, i spróbuj ponownie."
            )

        return zapisz_probowke_zbioru(wycinek, klasa, grupa=grupa)

    def ustaw_rejestr(self, rejestr: RejestrObecnosci | None) -> None:
        """Podłącza albo odpina rejestr obecności używany przy rozpoznawaniu."""
        with self._zamek:
            self._rejestr = rejestr
            self._blad_rejestru = None

    def ustaw_audyt(self, audyt: AudytDostepu | None) -> None:
        """Podłącza albo odpina audyt decyzji kontroli dostępu."""
        with self._zamek:
            self._audyt = audyt
            self._blad_audytu = None

    @property
    def audyt(self) -> AudytDostepu | None:
        with self._zamek:
            return self._audyt

    def wyjasnij(self, indeks: int, top: int = 5, siatka: int = 6) -> dict:
        """Wyjaśnia decyzję dla twarzy o podanym numerze z ostatniego wyniku.

        Numer odpowiada kolejności twarzy w liście ``wyniki`` (tak samo jak
        w panelu: „Twarz 1”, „Twarz 2”...). Metoda korzysta z ostatniej
        czystej klatki analizy, a nie z podglądu z narysowanymi ramkami.
        """
        with self._zamek:
            tryb = self._tryb
            klatka = self._klatka_analizy
            wyniki = list(self._wyniki)
            silnik = self._silnik

        if tryb != TRYB_ROZPOZNAWANIE:
            raise RuntimeError(
                "Wyjaśnianie jest dostępne tylko w trybie Rozpoznawanie."
            )
        if silnik is None or klatka is None or not wyniki:
            raise RuntimeError(
                "Brak aktualnego wyniku rozpoznawania. "
                "Poczekaj, aż w kadrze pojawi się twarz."
            )
        if not 0 <= indeks < len(wyniki):
            raise ValueError("Nie ma twarzy o podanym numerze.")

        return silnik.wyjasnij(klatka, wyniki[indeks], top=top, siatka=siatka)

    def stop(self) -> None:
        """Zatrzymuje wątek kamery i zwalnia urządzenie."""
        self._stop.set()
        watek = self._watek
        if watek is not None and watek.is_alive():
            watek.join(timeout=5.0)

        # Detektor landmarków zwalniamy dopiero po zatrzymaniu wątku kamery,
        # bo MediaPipe nie jest bezpieczny wątkowo.
        with self._zamek:
            detektor_landmarkow = self._detektor_landmarkow
            self._detektor_landmarkow = None
        if detektor_landmarkow is not None:
            detektor_landmarkow.zamknij()

        with self._zamek:
            executor = self._executor
            self._executor = None
            self._analiza_w_toku = False

        if executor is not None:
            # wait=False: nie blokujemy Stop, gdy trwa pojedyncza analiza.
            executor.shutdown(wait=False, cancel_futures=True)

        with self._zamek:
            self._watek = None
            if self._stan != STAN_BLAD:
                self._stan = STAN_ZATRZYMANY
            self._klatka = None
            self._twarze = 0
            self._wyniki = []
            self._detektor = None
            self._klatka_analizy = None
            self._zycie = None
            self._czas_zycia = 0.0
            self._wycinek_zycia = None
            self._decyzje = []
            self._czas_decyzji = 0.0
            self._blad_audytu = None
            self._aktywne_zycie = None
            self._czas_aktywnego = 0.0
            self._blad_aktywnego = None
            self._czasy_klatek.clear()

    # ---------------------------------------------------------- odczyt
    def klatka(self) -> bytes | None:
        with self._zamek:
            return self._klatka

    def status(self) -> dict:
        # Status modelu i reguły fuzji czytamy poza zamkiem - to operacje
        # na plikach.
        model_status = status_modelu_uczonego()
        fuzja_status = status_fuzji()
        with self._zamek:
            teraz = time.monotonic()
            if self._stan in (STAN_ZATRZYMANY, STAN_BLAD):
                fps = 0.0
            else:
                ostatnie = [t for t in self._czasy_klatek if teraz - t <= GRANICA_FPS]
                fps = len(ostatnie) / GRANICA_FPS if ostatnie else 0.0

            return {
                "stan": self._stan,
                "blad": self._blad,
                "dziala": self._stan in (STAN_URUCHAMIANIE, STAN_DZIALA),
                "fps": round(fps, 1),
                "twarze": self._twarze,
                "kamera": self._indeks_kamery,
                "prog": self._prog,
                "proporcja": self._proporcja,
                "klatki": self._licznik_klatek,
                "tryb": self._tryb,
                "emocje": self._emocje,
                "osoba": self._osoba,
                "cel": self._cel,
                "zapisane": self._zapisane,
                "test_trudny": self._folder_zapisu == FOLDER_RAW_TEST,
                "rejestr": self._rejestr is not None,
                "rejestr_wlaczony": bool(
                    self._rejestr is not None and self._rejestr.wlaczony
                ),
                "rejestr_blad": self._blad_rejestru,
                "wyniki": list(self._wyniki),
                "wyniki_aktualne": bool(self._wyniki)
                and (teraz - self._czas_wynikow <= WAZNOSC_WYNIKOW),
                "prog_zycia": self._prog_zycia,
                "metoda_zycia": self._metoda_zycia,
                "metody_zycia": list(METODY_ZYCIE),
                "model_uczony": model_status,
                "fuzja": fuzja_status,
                "zycie": self._zycie,
                "zycie_aktualne": self._zycie is not None
                and (teraz - self._czas_zycia <= WAZNOSC_WYNIKOW),
                "test_zycia": self._aktywne_zycie,
                "test_zycia_aktualne": self._aktywne_zycie is not None
                and (teraz - self._czas_aktywnego <= WAZNOSC_WYNIKOW),
                "test_zycia_dostepny": DetektorLandmarkow.dostepny(),
                "test_zycia_blad": self._blad_aktywnego,
                # Krok 14: ostatnie decyzje kontroli dostępu i podsumowanie.
                "decyzje": list(self._decyzje),
                "decyzje_aktualne": bool(self._decyzje)
                and (teraz - self._czas_decyzji <= WAZNOSC_WYNIKOW),
                "kontrola_podsumowanie": podsumuj_decyzje(self._decyzje),
                "wymagaj_zycia": self._wymagaj_zycia,
                "audyt": self._audyt is not None,
                "audyt_blad": self._blad_audytu,
            }

    def strumien(self):
        """Generator klatek w formacie MJPEG (multipart/x-mixed-replace)."""
        ostatni_licznik = -1
        while True:
            if self._stop.is_set():
                return

            with self._zamek:
                klatka = self._klatka
                licznik = self._licznik_klatek
                stan = self._stan

            if klatka is None:
                if stan in (STAN_BLAD, STAN_ZATRZYMANY):
                    return
                time.sleep(0.05)
                continue

            # Czekamy na nową klatkę - nie wysyłamy w kółko tej samej.
            if licznik == ostatni_licznik:
                time.sleep(0.01)
                continue
            ostatni_licznik = licznik

            naglowek = (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n"
                b"Content-Length: " + str(len(klatka)).encode("ascii") + b"\r\n\r\n"
            )
            yield naglowek + klatka + b"\r\n"
