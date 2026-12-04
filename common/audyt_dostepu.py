"""Audyt decyzji kontroli dostępu (lokalna baza SQLite).

DLA UCZNIÓW - po co osobny audyt, skoro jest już rejestr obecności?

Rejestr obecności odpowiada na pytanie "kto był w szkole?". Audyt odpowiada
na inne pytanie: "jakie decyzje podjął system i dlaczego?". To ważne przy
systemach bezpieczeństwa:

  - przyznanie dostępu bez żywej twarzy może oznaczać błąd lub atak,
  - odmowa dostępu własnemu uczniowi może oznaczać zbyt ostry próg,
  - bez zapisu decyzji nie da się tego później sprawdzić ani poprawić.

Zapisujemy tylko tekst i liczby (bez zdjęć i embeddingów). To zasada
minimalizacji danych osobowych. Wpisy starsze niż 90 dni są usuwane
automatycznie, a cały audyt można wyczyścić z panelu.
"""

from __future__ import annotations

import sqlite3
import threading
import time
from datetime import date, datetime, timedelta
from pathlib import Path

KORZEN = Path(__file__).resolve().parent.parent
FOLDER_AUDYTU = KORZEN / "data" / "rejestr"
PLIK_AUDYTU = FOLDER_AUDYTU / "audyt_dostepu.db"

RETENCJA_DNI = 90
# Ta sama decyzja (osoba + status) nie jest zapisywana częściej niż co 15 s.
# Kamera liczy kilka klatek na sekundę, więc bez tego audyt puchłby od
# identycznych wpisów.
ODSTEP_ZAPISU_S = 15

ZRODLO_KAMERA = "kamera"
ZRODLO_CLI = "cli"
ZRODLO_PANEL = "panel"


def dzisiaj() -> str:
    return date.today().isoformat()


class AudytDostepu:
    """Zapisuje i udostępnia decyzje kontroli dostępu."""

    def __init__(
        self,
        sciezka: Path | None = None,
        retencja_dni: int = RETENCJA_DNI,
    ) -> None:
        self.sciezka = Path(sciezka) if sciezka is not None else PLIK_AUDYTU
        self.retencja_dni = int(retencja_dni)
        self._zamek = threading.RLock()
        self._blad: str | None = None
        self._ostatni_zapis: dict[tuple[str, str], float] = {}
        self._ostatnie_czyszczenie = 0.0

        try:
            self.sciezka.parent.mkdir(parents=True, exist_ok=True)
            self._utworz_schemat()
            self.usun_starsze()
        except (OSError, sqlite3.Error) as blad:
            self._blad = f"Nie udało się otworzyć audytu: {blad}"

    # ----------------------------------------------------------- schemat
    def _polacz(self) -> sqlite3.Connection:
        baza = sqlite3.connect(str(self.sciezka), timeout=5.0)
        baza.row_factory = sqlite3.Row
        return baza

    def _utworz_schemat(self) -> None:
        baza = self._polacz()
        try:
            baza.execute("PRAGMA journal_mode=WAL")
            baza.executescript(
                """
                CREATE TABLE IF NOT EXISTS decyzje (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    czas TEXT NOT NULL,
                    data TEXT NOT NULL,
                    osoba TEXT NOT NULL,
                    status TEXT NOT NULL,
                    dostep INTEGER NOT NULL,
                    podobienstwo REAL,
                    zycie_wynik REAL,
                    metoda_zycia TEXT,
                    powod TEXT,
                    kamera INTEGER,
                    zrodlo TEXT NOT NULL DEFAULT 'kamera'
                );
                CREATE INDEX IF NOT EXISTS idx_decyzje_data
                    ON decyzje(data);
                CREATE INDEX IF NOT EXISTS idx_decyzje_status_data
                    ON decyzje(status, data);
                """
            )
            baza.commit()
        finally:
            baza.close()

    # ------------------------------------------------------------- zapis
    def zapisz(
        self,
        decyzja: dict,
        kamera: int | None = None,
        zrodlo: str = ZRODLO_KAMERA,
        wymus: bool = False,
    ) -> bool:
        """Dopisuje decyzję. Zwraca True, gdy wpis powstał.

        ``wymus=True`` pomija cooldown - używamy go np. przy ręcznym teście
        z CLI, gdzie chcemy zobaczyć każdą decyzję.
        """
        osoba = str(decyzja.get("osoba") or "?")
        status = str(decyzja.get("status") or "?")
        klucz = (osoba, status)
        teraz_monotonic = time.monotonic()
        if not wymus:
            ostatni = self._ostatni_zapis.get(klucz)
            if ostatni is not None and teraz_monotonic - ostatni < ODSTEP_ZAPISU_S:
                return False

        teraz = datetime.now().replace(microsecond=0)
        czas = teraz.isoformat(timespec="seconds")
        with self._zamek:
            try:
                baza = self._polacz()
                try:
                    baza.execute(
                        """
                        INSERT INTO decyzje
                            (czas, data, osoba, status, dostep, podobienstwo,
                             zycie_wynik, metoda_zycia, powod, kamera, zrodlo)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            czas,
                            czas[:10],
                            osoba,
                            status,
                            1 if decyzja.get("dostep") else 0,
                            _liczba(decyzja.get("podobienstwo")),
                            _liczba(decyzja.get("zycie_wynik")),
                            decyzja.get("metoda_zycia"),
                            decyzja.get("powod"),
                            None if kamera is None else int(kamera),
                            zrodlo,
                        ),
                    )
                    baza.commit()
                finally:
                    baza.close()
            except (OSError, sqlite3.Error) as blad:
                self._blad = f"Nie udało się zapisać decyzji: {blad}"
                return False

            self._ostatni_zapis[klucz] = teraz_monotonic
            self._moze_wyczyscic()
        return True

    def _moze_wyczyscic(self) -> None:
        teraz = time.monotonic()
        if teraz - self._ostatnie_czyszczenie < 3600:
            return
        self._ostatnie_czyszczenie = teraz
        try:
            self.usun_starsze()
        except (OSError, sqlite3.Error):
            pass

    # ------------------------------------------------------------- odczyt
    def ostatnie(self, limit: int = 30) -> list[dict]:
        limit = max(1, min(int(limit), 200))
        with self._zamek:
            baza = self._polacz()
            try:
                wiersze = baza.execute(
                    """
                    SELECT id, czas, data, osoba, status, dostep, podobienstwo,
                           zycie_wynik, metoda_zycia, powod, kamera, zrodlo
                    FROM decyzje
                    ORDER BY czas DESC, id DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
            finally:
                baza.close()
        return [dict(wiersz) for wiersz in wiersze]

    def statystyki(self, dni: int = 1) -> dict:
        """Liczy decyzje z ostatnich `dni` dni (domyślnie tylko dzisiaj)."""
        dni = max(1, int(dni))
        granica = (date.today() - timedelta(days=dni - 1)).isoformat()
        with self._zamek:
            baza = self._polacz()
            try:
                wiersze = baza.execute(
                    """
                    SELECT status, COUNT(*) AS liczba
                    FROM decyzje
                    WHERE data >= ?
                    GROUP BY status
                    """,
                    (granica,),
                ).fetchall()
            finally:
                baza.close()

        liczniki = {wiersz["status"]: int(wiersz["liczba"]) for wiersz in wiersze}
        return {
            "dni": dni,
            "od": granica,
            "przyznane": liczniki.get("przyznany", 0),
            "odrzucone_nieznana": liczniki.get("odrzucony_nieznana", 0),
            "odrzucone_atak": liczniki.get("odrzucony_atak", 0),
            "odrzucone_niepewne": liczniki.get("odrzucony_niepewny", 0),
            "razem": sum(liczniki.values()),
        }

    def status(self) -> dict:
        blad = self._blad
        try:
            with self._zamek:
                baza = self._polacz()
                try:
                    liczba_wpisow = int(
                        baza.execute("SELECT COUNT(*) FROM decyzje").fetchone()[0]
                    )
                    liczba_dzis = int(
                        baza.execute(
                            "SELECT COUNT(*) FROM decyzje WHERE data = ?",
                            (dzisiaj(),),
                        ).fetchone()[0]
                    )
                finally:
                    baza.close()
            statystyki_dzis = self.statystyki(1)
        except (OSError, sqlite3.Error) as blad_bazy:
            blad = f"Błąd audytu: {blad_bazy}"
            liczba_wpisow = 0
            liczba_dzis = 0
            statystyki_dzis = {
                "dni": 1,
                "od": dzisiaj(),
                "przyznane": 0,
                "odrzucone_nieznana": 0,
                "odrzucone_atak": 0,
                "odrzucone_niepewne": 0,
                "razem": 0,
            }

        try:
            plik = self.sciezka.relative_to(KORZEN).as_posix()
        except ValueError:
            plik = str(self.sciezka)

        return {
            "plik": plik,
            "liczba_wpisow": liczba_wpisow,
            "liczba_dzis": liczba_dzis,
            "statystyki_dzis": statystyki_dzis,
            "retencja_dni": self.retencja_dni,
            "odstep_s": ODSTEP_ZAPISU_S,
            "blad": blad,
        }

    # ---------------------------------------------------------- porzadki
    def usun_starsze(self, dni: int | None = None) -> int:
        dni = self.retencja_dni if dni is None else int(dni)
        if dni < 1:
            raise ValueError("Retencja musi wynosić co najmniej 1 dzień.")
        granica = (date.today() - timedelta(days=dni)).isoformat()
        with self._zamek:
            baza = self._polacz()
            try:
                wynik = baza.execute(
                    "DELETE FROM decyzje WHERE data < ?", (granica,)
                )
                baza.commit()
                return int(wynik.rowcount)
            finally:
                baza.close()

    def wyczysc(self) -> int:
        with self._zamek:
            baza = self._polacz()
            try:
                liczba = int(
                    baza.execute("SELECT COUNT(*) FROM decyzje").fetchone()[0]
                )
                baza.execute("DELETE FROM decyzje")
                baza.commit()
            finally:
                baza.close()
            self._ostatni_zapis.clear()
            return liczba


def _liczba(wartosc) -> float | None:
    """Zamienia wynik na liczbę albo None - audyt nie może się wywrócić."""
    if wartosc is None:
        return None
    try:
        return round(float(wartosc), 4)
    except (TypeError, ValueError):
        return None
