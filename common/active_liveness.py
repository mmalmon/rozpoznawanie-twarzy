"""Aktywny test życia: mrugnięcie + obrót głowy (MediaPipe Face Landmarker).

DLA UCZNIÓW - po co drugi test, skoro mamy już antyspoofing z kroku 10?

Heurystyka pasywna (``common/liveness.py``) patrzy na JEDNĄ klatkę: ostrość,
piki widma, kontrast. Dobry wydruk albo ekran potrafią ją oszukać, bo w jednej
klatce wyglądają podobnie do prawdziwej twarzy.

Test aktywny zadaje użytkownikowi dwa zadania, których nie da się wykonać
zdjęciem ani nagranym filmem bez wcześniejszego przygotowania:

1. **Mrugnij** - mierzymy EAR (Eye Aspect Ratio), czyli stosunek wysokości
   oka do jego szerokości. Przy mrugnięciu EAR wyraźnie spada i wraca.
2. **Obróć głowę** - mierzymy przesunięcie nosa względem policzków. Gdy
   twarz jest obrócona, nos przesuwa się na bok.

Dodatkowo łączymy wynik aktywny z pasywnym: dopiero oba zaliczone dają
decyzję "żywa". To pokazuje ważną zasadę bezpieczeństwa: **jeden sygnał to
za mało**.

Model MediaPipe Face Landmarker zwraca 468 punktów twarzy (landmarków).
Nie trenujemy go - to gotowy model ogólny. Nasz kod zamienia punkty na dwie
liczby (EAR i obrót) i prowadzi prostą maszynę stanów. Cała logika jest
testowalna bez kamery: testy podają sztuczne landmarki.

WAŻNE OGRANICZENIA:
  - To nadal test edukacyjny, a nie zabezpieczenie konta czy drzwi.
  - Film przygotowany pod konkretne zadania (np. nagranie mrugnięcia i obrotu)
    teoretycznie może oszukać test. Prawdziwe systemy dodają losowe wyzwania,
    analizę głębi, kamery IR i modele uczone na atakach.
  - Osoby z niektórymi schorzeniami oczu lub twarzy mogą mieć problem z
    wykonaniem zadania. System bezpieczeństwa powinien mieć alternatywę.
"""

from __future__ import annotations

import time
from pathlib import Path

import cv2
import numpy as np

KORZEN = Path(__file__).resolve().parent.parent
SCIEZKA_MODELU = KORZEN / "common" / "modele" / "face_landmarker.task"
URL_MODELU = (
    "https://storage.googleapis.com/mediapipe-models/face_landmarker/"
    "face_landmarker/float16/1/face_landmarker.task"
)

# Indeksy punktów twarzy z modelu MediaPipe Face Mesh.
# Każde oko opisujemy sześcioma punktami: kąciki + góra/dół.
OCZY = (
    (33, 160, 158, 133, 153, 144),  # oko po jednej stronie twarzy
    (362, 385, 387, 263, 373, 380),  # oko po drugiej stronie
)
LEWY_POLICZEK = 234
PRAWY_POLICZEK = 454
CZUBEK_NOSA = 1

# Progi domyślne. Po kalibracji część z nich jest dopasowywana do twarzy
# konkretnej osoby (nie każdy ma takie samo oko i taki sam nos).
PROG_EAR_ZAMKNIETE = 0.16
PROG_EAR_OTWARTE = 0.21
PROG_OBROTU = 0.14
KLATKI_KALIBRACJI = 12
KLATKI_OBROTU = 3
CZAS_NA_MRUGNIECIE = 8.0
CZAS_NA_OBROT = 8.0
CZAS_CALEGO_TESTU = 20.0
MAKS_ODSTEP_BEZ_TWARZY = 2.0

STAN_SZUKAM = "szukam_twarzy"
STAN_KALIBRACJA = "kalibracja"
STAN_MRUGNIJ = "mrugnij"
STAN_OBROC = "obroc"
STAN_GOTOWE = "gotowe"
STAN_NIEUDANY = "nieudany"

ETYKIETY = {
    STAN_SZUKAM: "Szukam twarzy",
    STAN_KALIBRACJA: "Kalibracja",
    STAN_MRUGNIJ: "Mrugnij",
    STAN_OBROC: "Obróć głowę",
    STAN_GOTOWE: "Test zaliczony",
    STAN_NIEUDANY: "Test nieudany",
}

INSTRUKCJE = {
    STAN_SZUKAM: "Ustaw twarz przodem do kamery i podejdź bliżej.",
    STAN_KALIBRACJA: "Patrz prosto w kamerę i nie mrugaj przez chwilę.",
    STAN_MRUGNIJ: "Mrugnij wyraźnie obydwoma oczami.",
    STAN_OBROC: "Obróć głowę w lewo albo w prawo o około 20-30 stopni.",
    STAN_GOTOWE: "Obydwa zadania zaliczone. To prawdopodobnie żywa twarz.",
    STAN_NIEUDANY: "Kliknij „Zacznij od nowa” i spróbuj jeszcze raz.",
}

ETAPY = {STAN_SZUKAM: 0, STAN_KALIBRACJA: 1, STAN_MRUGNIJ: 2, STAN_OBROC: 3, STAN_GOTOWE: 3, STAN_NIEUDANY: 3}
POSTEPY = {STAN_SZUKAM: 0.0, STAN_KALIBRACJA: 0.1, STAN_MRUGNIJ: 0.33, STAN_OBROC: 0.66, STAN_GOTOWE: 1.0, STAN_NIEUDANY: 1.0}


class BladDetektora(RuntimeError):
    """Brak modelu, brak MediaPipe albo inny problem z detektorem twarzy."""


def _punkty(landmarks) -> np.ndarray:
    """Zamienia landmarki MediaPipe (lub listę par) na tablicę N×2.

    Funkcje matematyczne przyjmują zarówno obiekty z atrybutami ``x``/``y``
    (tak zwraca MediaPipe), jak i zwykłe pary liczb. Dzięki temu testy nie
    muszą importować MediaPipe.
    """
    if landmarks is None:
        raise ValueError("Brak landmarków twarzy.")
    try:
        punkty = np.asarray(
            [[float(punkt.x), float(punkt.y)] for punkt in landmarks], dtype=float
        )
    except AttributeError:
        try:
            punkty = np.asarray(landmarks, dtype=float)[:, :2]
        except (TypeError, ValueError, IndexError) as blad:
            raise ValueError("Landmarki muszą być listą punktów (x, y).") from blad

    if punkty.ndim != 2 or punkty.shape[1] < 2:
        raise ValueError("Landmarki muszą być listą punktów (x, y).")
    if len(punkty) <= max(max(oko) for oko in OCZY):
        raise ValueError("Za mało punktów twarzy, żeby policzyć EAR i obrót.")
    return punkty


def wspolczynnik_oczu(landmarks) -> float:
    """Średni EAR obu oczu (Eye Aspect Ratio).

    Dla otwartego oka EAR wynosi zwykle 0,20-0,35, a przy mrugnięciu spada
    poniżej 0,10. Wzór:
        EAR = (|p2-p6| + |p3-p5|) / (2 * |p1-p4|)
    gdzie p1 i p4 to kąciki oka, a p2, p3, p5, p6 to punkty powiek.
    """
    punkty = _punkty(landmarks)
    wartosci = []
    for indeksy in OCZY:
        p1, p2, p3, p4, p5, p6 = (punkty[indeks] for indeks in indeksy)
        wysokosc = np.linalg.norm(p2 - p6) + np.linalg.norm(p3 - p5)
        szerokosc = 2.0 * np.linalg.norm(p1 - p4)
        wartosci.append(float(wysokosc / max(szerokosc, 1e-9)))
    return float(np.mean(wartosci))


def odchylenie_glowy(landmarks) -> float:
    """Przybliżony obrót głowy w poziomie (bez jednostek, około -0,5..0,5).

    Liczymy, jak daleko czubek nosa jest od środka między policzkami,
    w jednostkach szerokości twarzy. Wartość bliska 0 oznacza twarz przodem,
    a im większa wartość bezwzględna, tym mocniejszy obrót w bok.

    To nie jest dokładny kąt w stopniach - do testu wystarczy nam kierunek
    i siła ruchu. Prawdziwe systemy używają solvePnP i modelu 3D twarzy.
    """
    punkty = _punkty(landmarks)
    lewy = punkty[LEWY_POLICZEK, 0]
    prawy = punkty[PRAWY_POLICZEK, 0]
    nos = punkty[CZUBEK_NOSA, 0]
    szerokosc = abs(prawy - lewy)
    if szerokosc < 1e-6:
        raise ValueError("Twarz ma zerową szerokość - nie można ocenić obrotu.")
    return float((nos - (lewy + prawy) / 2.0) / szerokosc)


def cechy_twarzy(landmarks) -> dict:
    """Zwraca EAR i obrót głowy dla jednej twarzy."""
    return {
        "ear": round(wspolczynnik_oczu(landmarks), 4),
        "yaw": round(odchylenie_glowy(landmarks), 4),
    }


def obrys_twarzy(
    landmarks,
    szerokosc_obrazu: int,
    wysokosc_obrazu: int,
    margines: float = 0.08,
) -> tuple[int, int, int, int]:
    """Liczy prostokąt wokół twarzy na podstawie landmarków (x, y, w, h).

    ``margines`` powiększa prostokąt, żeby obejmował brodę i czoło, a nie
    tylko punkty twarzy. Współrzędne są przycinane do rozmiaru obrazu.
    """
    if szerokosc_obrazu <= 0 or wysokosc_obrazu <= 0:
        raise ValueError("Rozmiar obrazu musi być dodatni.")
    punkty = _punkty(landmarks)
    x_min, y_min = punkty.min(axis=0)
    x_max, y_max = punkty.max(axis=0)

    szerokosc = max(x_max - x_min, 1e-6)
    wysokosc = max(y_max - y_min, 1e-6)
    x_min -= szerokosc * margines
    x_max += szerokosc * margines
    y_min -= wysokosc * margines
    y_max += wysokosc * margines

    x = int(np.clip(x_min, 0.0, 1.0) * szerokosc_obrazu)
    y = int(np.clip(y_min, 0.0, 1.0) * wysokosc_obrazu)
    prawy = int(np.clip(x_max, 0.0, 1.0) * szerokosc_obrazu)
    dol = int(np.clip(y_max, 0.0, 1.0) * wysokosc_obrazu)
    return x, y, max(0, prawy - x), max(0, dol - y)


def najwieksza_twarz(twarze: list[np.ndarray]) -> np.ndarray | None:
    """Wybiera twarz o największym obrysie (osobę najbliżej kamery)."""
    if not twarze:
        return None

    def pole(twarz: np.ndarray) -> float:
        punkty = np.asarray(twarz)
        if punkty.size == 0:
            return 0.0
        return float(
            (punkty[:, 0].max() - punkty[:, 0].min())
            * (punkty[:, 1].max() - punkty[:, 1].min())
        )

    return max(twarze, key=pole)


class TestAktywnegoZycia:
    """Maszyna stanów: kalibracja → mrugnięcie → obrót głowy → wynik.

    Przykład użycia w pętli kamery::

        test = TestAktywnegoZycia()
        wynik = test.krok(landmarki_twarzy)   # None, gdy nie ma twarzy
        print(wynik["stan"], wynik["instrukcja"])

    ``teraz`` można podać ręcznie (sekundy). Dzięki temu testy i analiza
    nagrania nie zależą od zegara systemowego.
    """

    # Nazwa zaczyna się od "Test", więc pytest próbowałby uznać klasę za
    # zestaw testów. To klasa użytkowa, nie test - wyłączamy zbieranie.
    __test__ = False

    def __init__(
        self,
        prog_obrotu: float = PROG_OBROTU,
        czas_mrugniecia: float = CZAS_NA_MRUGNIECIE,
        czas_obrotu: float = CZAS_NA_OBROT,
        czas_calego: float = CZAS_CALEGO_TESTU,
        klatki_kalibracji: int = KLATKI_KALIBRACJI,
        klatki_obrotu: int = KLATKI_OBROTU,
    ) -> None:
        if not 0.0 < prog_obrotu <= 1.0:
            raise ValueError("Próg obrotu musi być w przedziale (0, 1].")
        if min(czas_mrugniecia, czas_obrotu, czas_calego) <= 0:
            raise ValueError("Czasy testu muszą być dodatnie.")
        if klatki_kalibracji < 3 or klatki_obrotu < 1:
            raise ValueError("Liczba klatek kalibracji musi być >= 3, obrotu >= 1.")

        self.prog_obrotu = float(prog_obrotu)
        self.czas_mrugniecia = float(czas_mrugniecia)
        self.czas_obrotu = float(czas_obrotu)
        self.czas_calego = float(czas_calego)
        self.klatki_kalibracji = int(klatki_kalibracji)
        self.klatki_obrotu = int(klatki_obrotu)
        self.reset()

    def reset(self, teraz: float | None = None) -> None:
        """Zeruje test. Kolejna klatka z twarzą rozpocznie kalibrację."""
        self._start: float | None = None
        self._czas_etapu: float | None = None
        self._stan = STAN_SZUKAM
        self._sukces = False
        self._blad: str | None = None
        self._ostatni_czas = float(teraz) if teraz is not None else time.monotonic()
        self._twarz_widoczna = False
        self._ostatni_brak_twarzy: float | None = None
        self._ostatnie_cechy: dict | None = None

        self._ear_bufor: list[float] = []
        self._yaw_bufor: list[float] = []
        self._ear_bazowy: float | None = None
        self._yaw_bazowy: float | None = None
        self._ear_zamkniete = PROG_EAR_ZAMKNIETE
        self._ear_otwarte = PROG_EAR_OTWARTE
        self._mrugniecie_widoczne = False
        self._mrugniecia = 0
        self._obrot_klatki = 0
        self._obrot_zaliczony = False

    def _niepowodzenie(self, powod: str) -> None:
        self._stan = STAN_NIEUDANY
        self._sukces = False
        self._blad = powod

    def krok(self, landmarks=None, teraz: float | None = None) -> dict:
        """Przetwarza jedną klatkę i zwraca aktualny stan testu.

        ``landmarks=None`` oznacza, że w kadrze nie ma twarzy. Taka klatka
        nie zeruje testu od razu - dajemy użytkownikowi chwilę na powrót do
        kadru, ale po ``MAKS_ODSTEP_BEZ_TWARZY`` sekundach uznajemy, że twarz
        zniknęła i można spróbować ponownie.
        """
        teraz = float(teraz) if teraz is not None else time.monotonic()
        self._ostatni_czas = teraz

        if self._stan in (STAN_GOTOWE, STAN_NIEUDANY):
            return self.snapshot()

        if landmarks is None:
            self._twarz_widoczna = False
            self._ostatnie_cechy = None
            if self._ostatni_brak_twarzy is None:
                self._ostatni_brak_twarzy = teraz
            elif (
                self._stan != STAN_SZUKAM
                and teraz - self._ostatni_brak_twarzy > MAKS_ODSTEP_BEZ_TWARZY
            ):
                self._niepowodzenie(
                    "Twarz zniknęła z kadru na dłużej niż 2 sekundy. "
                    "Ustaw twarz przodem do kamery i zacznij od nowa."
                )
            return self.snapshot()

        self._twarz_widoczna = True
        self._ostatni_brak_twarzy = None

        try:
            cechy = cechy_twarzy(landmarks)
        except ValueError as blad:
            self._niepowodzenie(str(blad))
            return self.snapshot()

        self._ostatnie_cechy = cechy

        if self._start is None:
            # Zegar testu startuje dopiero, gdy pojawi się twarz. Inaczej
            # użytkownik traciłby czas na szukanie kamery i ustawianie się.
            self._start = teraz
            self._czas_etapu = teraz
            self._stan = STAN_KALIBRACJA

        if teraz - self._start > self.czas_calego:
            self._niepowodzenie(
                "Test trwał zbyt długo. Kliknij „Zacznij od nowa” i spróbuj "
                "wykonać zadania szybciej."
            )
            return self.snapshot()

        if self._stan == STAN_KALIBRACJA:
            self._kalibruj(cechy, teraz)
        elif self._stan == STAN_MRUGNIJ:
            self._sprawdz_mrugniecie(cechy, teraz)
        elif self._stan == STAN_OBROC:
            self._sprawdz_obrot(cechy, teraz)

        return self.snapshot()

    def _kalibruj(self, cechy: dict, teraz: float) -> None:
        self._ear_bufor.append(cechy["ear"])
        self._yaw_bufor.append(cechy["yaw"])
        if len(self._ear_bufor) < self.klatki_kalibracji:
            return

        self._ear_bazowy = float(np.median(self._ear_bufor))
        self._yaw_bazowy = float(np.median(self._yaw_bufor))

        # Próg zamknięcia oka dopasowujemy do osoby: nie każdy ma takie samo
        # oko. 72% wartości otwartej to bezpieczny kompromis między czułością
        # a odpornością na naturalne mruganie powiekami.
        self._ear_zamkniete = float(
            np.clip(self._ear_bazowy * 0.72, 0.12, 0.20)
        )
        self._ear_otwarte = max(
            self._ear_zamkniete + 0.025,
            self._ear_bazowy * 0.88,
        )
        self._stan = STAN_MRUGNIJ
        self._czas_etapu = teraz
        self._mrugniecie_widoczne = False

    def _sprawdz_mrugniecie(self, cechy: dict, teraz: float) -> None:
        ear = cechy["ear"]
        if ear <= self._ear_zamkniete:
            self._mrugniecie_widoczne = True
        elif self._mrugniecie_widoczne and ear >= self._ear_otwarte:
            self._mrugniecia = 1
            self._stan = STAN_OBROC
            self._czas_etapu = teraz
            self._obrot_klatki = 0
            return

        if teraz - (self._czas_etapu or teraz) > self.czas_mrugniecia:
            self._niepowodzenie(
                "Nie wykryto mrugnięcia w wyznaczonym czasie. "
                "Spróbuj ponownie i mrugnij wyraźnie obydwoma oczami."
            )

    def _sprawdz_obrot(self, cechy: dict, teraz: float) -> None:
        yaw = cechy["yaw"]
        odchylenie = abs(yaw - (self._yaw_bazowy or 0.0))
        if odchylenie >= self.prog_obrotu:
            self._obrot_klatki += 1
        else:
            self._obrot_klatki = 0

        if self._obrot_klatki >= self.klatki_obrotu:
            self._obrot_zaliczony = True
            self._sukces = True
            self._stan = STAN_GOTOWE
            self._czas_etapu = teraz
            return

        if teraz - (self._czas_etapu or teraz) > self.czas_obrotu:
            self._niepowodzenie(
                "Nie wykryto obrotu głowy. Obróć głowę w lewo albo w prawo "
                "o około 20-30 stopni i przytrzymaj przez chwilę."
            )

    def snapshot(self) -> dict:
        """Zwraca stan gotowy do wysłania do GUI lub wydruku w CLI."""
        teraz = self._ostatni_czas
        czas = 0.0 if self._start is None else max(0.0, teraz - self._start)
        czas_etapu = (
            0.0 if self._czas_etapu is None else max(0.0, teraz - self._czas_etapu)
        )
        limit_etapu = {
            STAN_MRUGNIJ: self.czas_mrugniecia,
            STAN_OBROC: self.czas_obrotu,
        }.get(self._stan, self.czas_calego)
        return {
            "stan": self._stan,
            "etykieta": ETYKIETY[self._stan],
            "instrukcja": INSTRUKCJE[self._stan],
            "etap": ETAPY[self._stan],
            "postep": POSTEPY[self._stan],
            "sukces": self._sukces,
            "blad": self._blad,
            "twarz_widoczna": self._twarz_widoczna,
            "ear": None
            if self._ostatnie_cechy is None
            else self._ostatnie_cechy["ear"],
            "yaw": None
            if self._ostatnie_cechy is None
            else self._ostatnie_cechy["yaw"],
            "ear_bazowy": self._ear_bazowy,
            "yaw_bazowy": self._yaw_bazowy,
            "ear_zamkniete": round(self._ear_zamkniete, 4),
            "ear_otwarte": round(self._ear_otwarte, 4),
            "prog_obrotu": self.prog_obrotu,
            "mrugniecia": self._mrugniecia,
            "obrot_zaliczony": self._obrot_zaliczony,
            "czas_s": round(czas, 2),
            "czas_etapu_s": round(czas_etapu, 2),
            "pozostalo_s": round(max(0.0, limit_etapu - czas_etapu), 1),
        }


def decyzja_laczna(pasywna: dict | None, aktywna: dict | None) -> dict:
    """Łączy wynik heurystyki pasywnej z aktywnym testem życia.

    Zasada jest prosta: **oba testy muszą powiedzieć „tak”**. Jeśli aktywny
    test jeszcze trwa, nie ogłaszamy sukcesu - pokazujemy „w toku”.
    """
    if not aktywna:
        return {
            "status": "w_toku",
            "zywa": False,
            "opis": "Aktywny test jeszcze się nie rozpoczął.",
        }

    stan = aktywna.get("stan")
    if stan not in (STAN_GOTOWE, STAN_NIEUDANY):
        return {
            "status": "w_toku",
            "zywa": False,
            "opis": "Trwa aktywny test - wykonaj polecenie na ekranie.",
        }

    if stan == STAN_NIEUDANY or not aktywna.get("sukces"):
        return {
            "status": "odrzucona",
            "zywa": False,
            "opis": aktywna.get("blad")
            or "Aktywny test nie został zaliczony.",
        }

    if not pasywna:
        return {
            "status": "brak_pasywnej",
            "zywa": True,
            "opis": "Aktywny test zaliczony, ale nie udało się policzyć oceny pasywnej.",
        }

    if not pasywna.get("zywa"):
        return {
            "status": "odrzucona",
            "zywa": False,
            "opis": (
                "Aktywny test zaliczony, ale heurystyka pasywna uznała obraz "
                "za podejrzany (np. zbyt rozmyty albo z siatką ekranu)."
            ),
        }

    return {
        "status": "zywa",
        "zywa": True,
        "opis": "Zaliczone oba testy: aktywny (mrugnięcie + obrót) i pasywny.",
    }


class DetektorLandmarkow:
    """Cienka nakładka na MediaPipe Face Landmarker.

    MediaPipe importujemy dopiero w konstruktorze. Dzięki temu reszta projektu
    (i testy logiki) działa nawet na komputerze bez tej biblioteki.
    """

    def __init__(self, sciezka: Path | None = None) -> None:
        self.sciezka = Path(sciezka or SCIEZKA_MODELU)
        if not self.sciezka.is_file():
            raise BladDetektora(
                "Brak modelu Face Landmarker. Pobierz plik:\n"
                f"  {URL_MODELU}\n"
                f"i zapisz go jako: {self.sciezka}"
            )

        try:
            import mediapipe as mp
            from mediapipe.tasks.python import BaseOptions, vision
        except ImportError as blad:
            raise BladDetektora(
                "Nie można zaimportować MediaPipe. Zainstaluj je komendą "
                "`pip install mediapipe` i uruchom program ponownie."
            ) from blad

        self._mp = mp
        opcje = vision.FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=str(self.sciezka)),
            running_mode=vision.RunningMode.IMAGE,
            num_faces=1,
            min_face_detection_confidence=0.5,
            min_face_presence_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        try:
            self._model = vision.FaceLandmarker.create_from_options(opcje)
        except Exception as blad:  # noqa: BLE001 - komunikat dla użytkownika
            raise BladDetektora(
                f"Nie udało się wczytać modelu Face Landmarker: {blad}"
            ) from blad

    @staticmethod
    def dostepny(sciezka: Path | None = None) -> bool:
        """Sprawdza, czy plik modelu istnieje (bez ładowania MediaPipe)."""
        return Path(sciezka or SCIEZKA_MODELU).is_file()

    def wykryj(self, klatka_bgr: np.ndarray) -> list[np.ndarray]:
        """Zwraca listę twarzy; każda twarz to tablica N×3 (x, y, z)."""
        obraz = np.asarray(klatka_bgr)
        if obraz.ndim != 3 or obraz.shape[2] != 3:
            raise ValueError("Klatka musi być obrazem kolorowym (BGR).")
        if obraz.size == 0:
            return []

        rgb = cv2.cvtColor(obraz, cv2.COLOR_BGR2RGB)
        obraz_mp = self._mp.Image(
            image_format=self._mp.ImageFormat.SRGB,
            data=np.ascontiguousarray(rgb),
        )
        wynik = self._model.detect(obraz_mp)
        return [
            np.asarray([[punkt.x, punkt.y, punkt.z] for punkt in twarz], dtype=float)
            for twarz in wynik.face_landmarks
        ]

    def zamknij(self) -> None:
        """Zwalnia zasoby modelu (bezpieczne także przy braku modelu)."""
        model = getattr(self, "_model", None)
        if model is not None:
            try:
                model.close()
            finally:
                self._model = None
