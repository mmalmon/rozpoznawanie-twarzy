"""Uruchamianie testu odporności (skrypt 17) z panelu GUI.

Panel nie liczy metryk sam — uruchamia dokładnie ten sam skrypt, którego
używa się z konsoli (`17_odpornosc.py --postep`) i czyta jego log oraz
maszynowe linie postępu. Dzięki temu wynik w panelu i w terminalu jest
identyczny.

DLA UCZNIÓW: dlaczego osobny proces?
Test odporności liczy embeddingi dla wszystkich zdjęć testowych kilka razy
(dla każdego zniekształcenia). Jeśli zabraknie pamięci GPU albo biblioteki,
bezpieczniej jest, żeby padł osobny proces — panel dalej działa i pokazuje
czytelny komunikat.
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from collections import deque
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

KORZEN_PROJEKTU = Path(__file__).resolve().parent.parent
FOLDER_ODPORNOSCI = KORZEN_PROJEKTU / "models" / "odpornosc"
FOLDER_WYKRESOW = FOLDER_ODPORNOSCI / "wykresy"
PLIK_RAPORTU = FOLDER_ODPORNOSCI / "raport_odpornosc.json"

SKRYPT_ODPORNOSCI = KORZEN_PROJEKTU / "17_odpornosc.py"
PLIK_WZORCOW = KORZEN_PROJEKTU / "models" / "wzorce_osob.json"
FOLDER_TESTOWY = KORZEN_PROJEKTU / "data" / "processed" / "test"

STAN_BEZCZYNNY = "bezczynny"
STAN_DZIALA = "dziala"
STAN_GOTOWE = "gotowe"
STAN_BLAD = "blad"
STAN_PRZERWANY = "przerwany"

MAKS_LINII_LOGU = 500

# Udział faz w pasku postępu. Liczenie embeddingów to najdłuższa część,
# potem opcjonalny test życia, a na końcu wykresy i zapis raportu.
WAGI_FAZ = {
    "embeddingi": (0.0, 82.0),
    "zycie": (82.0, 92.0),
    "wykresy": (92.0, 99.0),
}


class MenedzerOdpornosci:
    """Steruje procesem testu odporności i udostępnia jego stan dla API."""

    def __init__(self, po_zakonczeniu: Callable[[bool], None] | None = None) -> None:
        self._zamek = threading.Lock()
        self._proces: subprocess.Popen | None = None
        self._watek: threading.Thread | None = None
        self._po_zakonczeniu = po_zakonczeniu

        self._stan = STAN_BEZCZYNNY
        self._etap = ""
        self._postep = 0.0
        self._blad: str | None = None
        self._log: deque[str] = deque(maxlen=MAKS_LINII_LOGU)
        self._czas_startu: float | None = None
        self._czas_konca: float | None = None

        self._faza = ""
        self._faza_total = 0

    # --------------------------------------------------------------- start
    def start(self) -> None:
        """Uruchamia test odporności w tle. Rzuca RuntimeError, gdy nie można."""
        with self._zamek:
            if self._stan == STAN_DZIALA:
                raise RuntimeError("Test odporności już trwa.")

        brak = self._sprawdz_dane()
        if brak:
            raise RuntimeError(brak)

        with self._zamek:
            self._stan = STAN_DZIALA
            self._etap = "Przygotowanie (17)"
            self._postep = 0.0
            self._blad = None
            self._log.clear()
            self._czas_startu = time.monotonic()
            self._czas_konca = None
            self._faza = ""
            self._faza_total = 0

        self._watek = threading.Thread(
            target=self._uruchom_test, name="odpornosc-gui", daemon=True
        )
        self._watek.start()

    def _sprawdz_dane(self) -> str | None:
        """Wczesna walidacja: lepiej powiedzieć od razu, czego brakuje."""
        if not SKRYPT_ODPORNOSCI.exists():
            return "Brak pliku 17_odpornosc.py."
        if not PLIK_WZORCOW.is_file():
            return (
                "Brak wytrenowanych wzorców (models/wzorce_osob.json). "
                "Najpierw uruchom trening."
            )
        if not FOLDER_TESTOWY.is_dir() or not any(
            podfolder.is_dir() and any(podfolder.iterdir())
            for podfolder in FOLDER_TESTOWY.iterdir()
        ):
            return (
                "Brak zbioru testowego (data/processed/test). "
                "Uruchom trening — skrypt 02 podzieli dane."
            )
        return None

    def _uruchom_test(self) -> None:
        sukces = False
        try:
            sukces = self._uruchom_skrypt()
            if sukces:
                self._aktualizuj(postep=100.0, etap="Zakończono")
                with self._zamek:
                    self._stan = STAN_GOTOWE
                    self._czas_konca = time.monotonic()
        finally:
            with self._zamek:
                self._proces = None
            if self._po_zakonczeniu is not None:
                try:
                    self._po_zakonczeniu(sukces)
                except Exception as blad:  # noqa: BLE001 - nie psujemy stanu
                    self._dopisz_log(f"[uwaga] Błąd po teście odporności: {blad}")

    def _przerwano(self) -> bool:
        with self._zamek:
            return self._stan == STAN_PRZERWANY

    def _uruchom_skrypt(self) -> bool:
        """Uruchamia 17 i czyta jego wyjście linia po linii."""
        if self._przerwano():
            return False

        srodowisko = os.environ.copy()
        srodowisko["PYTHONUNBUFFERED"] = "1"
        srodowisko["PYTHONIOENCODING"] = "utf-8"

        flagi = 0
        if os.name == "nt":
            flagi = getattr(subprocess, "CREATE_NO_WINDOW", 0)

        self._dopisz_log("[panel] Uruchamiam 17_odpornosc.py --postep")
        try:
            proces = subprocess.Popen(
                [sys.executable, str(SKRYPT_ODPORNOSCI), "--postep"],
                cwd=str(KORZEN_PROJEKTU),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                env=srodowisko,
                creationflags=flagi,
            )
        except OSError as blad:
            self._zakoncz_bledem(f"Nie udało się uruchomić 17_odpornosc.py: {blad}")
            return False

        with self._zamek:
            self._proces = proces

        assert proces.stdout is not None
        for linia in proces.stdout:
            linia = linia.rstrip()
            if not linia:
                continue
            if self._przerwano():
                continue
            if linia.startswith(("[postep-start] ", "[postep] ")):
                self._przetworz_linie_postepu(linia)
                continue
            self._dopisz_log(linia)

        kod = proces.wait()
        with self._zamek:
            self._proces = None

        if kod != 0:
            with self._zamek:
                przerwano = self._stan == STAN_PRZERWANY
            if przerwano:
                return False
            self._zakoncz_bledem(
                f"17_odpornosc.py zakończył się kodem {kod}. Szczegóły w logu."
            )
            return False
        return True

    # ------------------------------------------------------------ postep
    def _przetworz_linie_postepu(self, linia: str) -> None:
        """Zamienia maszynowe linie skryptu 17 na procent paska postępu."""
        if linia.startswith("[postep-start] "):
            czesci = linia[len("[postep-start] ") :].split()
            if len(czesci) == 2:
                try:
                    total = int(czesci[1])
                except ValueError:
                    return
                with self._zamek:
                    self._faza = czesci[0]
                    self._faza_total = max(0, total)
                return

        if linia.startswith("[postep] "):
            czesci = linia[len("[postep] ") :].split()
            if len(czesci) != 2:
                return
            try:
                zrobione = int(czesci[1])
            except ValueError:
                return

            with self._zamek:
                faza = self._faza
                total = self._faza_total
                if total <= 0 or faza not in WAGI_FAZ:
                    return
                poczatek, koniec = WAGI_FAZ[faza]
                ulamek = min(1.0, max(0.0, zrobione / total))
                postep = poczatek + ulamek * (koniec - poczatek)
            self._aktualizuj(postep=postep)

    # ----------------------------------------------------------- sterowanie
    def zatrzymaj(self) -> bool:
        """Przerywa test (zabija proces potomny). True = coś zatrzymano."""
        with self._zamek:
            proces = self._proces
            if self._stan != STAN_DZIALA:
                return False
            # Stan zmieniamy PRZED zabiciem procesu - wątek czytający log
            # przestaje dopisywać linie, a błąd kodu wyjścia nie nadpisze
            # informacji o przerwaniu.
            self._stan = STAN_PRZERWANY
            self._etap = "Przerwano"
            self._blad = "Test odporności został przerwany przez użytkownika."
            self._czas_konca = time.monotonic()

        if proces is not None and proces.poll() is None:
            try:
                proces.terminate()
                proces.wait(timeout=5)
            except (OSError, subprocess.TimeoutExpired):
                try:
                    proces.kill()
                except OSError:
                    pass

        self._dopisz_log("[panel] Test odporności przerwany przez użytkownika.")

        watek = self._watek
        if (
            watek is not None
            and watek.is_alive()
            and watek is not threading.current_thread()
        ):
            watek.join(timeout=10.0)
        return True

    # ---------------------------------------------------------------- stan
    def status(self) -> dict:
        with self._zamek:
            teraz = time.monotonic()
            if self._czas_startu is None:
                czas = 0.0
            else:
                koniec = self._czas_konca or teraz
                czas = max(0.0, koniec - self._czas_startu)

            raport_dostepny = PLIK_RAPORTU.exists()
            czas_raportu = None
            if raport_dostepny:
                try:
                    czas_raportu = datetime.fromtimestamp(
                        PLIK_RAPORTU.stat().st_mtime
                    ).isoformat(timespec="seconds")
                except OSError:
                    czas_raportu = None

            return {
                "stan": self._stan,
                "etap": self._etap,
                "postep": round(self._postep, 1),
                "blad": self._blad,
                "log": list(self._log)[-180:],
                "czas_s": round(czas, 1),
                "raport_dostepny": raport_dostepny,
                "czas_raportu": czas_raportu,
            }

    # ------------------------------------------------------------ pomocnicze
    def _aktualizuj(self, postep: float | None = None, etap: str | None = None) -> None:
        with self._zamek:
            if postep is not None:
                self._postep = min(100.0, max(0.0, postep))
            if etap is not None:
                self._etap = etap

    def _zakoncz_bledem(self, komunikat: str) -> None:
        with self._zamek:
            self._stan = STAN_BLAD
            self._blad = komunikat
            self._etap = "Błąd"
            self._czas_konca = time.monotonic()
        self._dopisz_log(f"[blad] {komunikat}")

    def _dopisz_log(self, linia: str) -> None:
        with self._zamek:
            self._log.append(linia)
