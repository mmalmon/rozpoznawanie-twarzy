"""Uruchamianie kalibracji fuzji (skrypt 15) z panelu GUI.

Panel nie łączy metod sam — uruchamia dokładnie ten sam skrypt, którego
używa się z konsoli (`15_fuzja_zycia.py --postep`), i czyta jego log oraz
maszynowe linie postępu. Dzięki temu wynik w panelu i w terminalu jest
identyczny.

DLA UCZNIÓW: dlaczego osobny proces?
Kalibracja liczy cechy dla wielu zdjęć, a w trybie demo dodatkowo trenuje
model 14. Jeśli zabraknie pamięci albo biblioteki, bezpieczniej jest, żeby
padł osobny proces — panel dalej działa i pokazuje czytelny komunikat.
"""

from __future__ import annotations

from pathlib import Path

from common.fuzja_zycia import FOLDER_FUZJI, PLIK_REGULY
from common.uczony_antyspoofing import FOLDER_MODELU, audyt_zbioru
from gui.ewaluacja import KORZEN_PROJEKTU, MenedzerEwaluacji

PLIK_MODELU = FOLDER_MODELU / "model.json"


class MenedzerFuzjiZycia(MenedzerEwaluacji):
    """Steruje kalibracją fuzji (15) i udostępnia stan dla API."""

    NAZWA = "Kalibracja fuzji"
    SKRYPT = KORZEN_PROJEKTU / "15_fuzja_zycia.py"
    OPIS_SKRYPTU = "15_fuzja_zycia.py"
    PLIK_RAPORTU = FOLDER_FUZJI / "raport_fuzja_zycia.json"
    ETAP_START = "Przygotowanie fuzji (15)"

    # Kalibracja na prawdziwych danych liczy cechy dla walidacji i testu.
    # W trybie demo dochodzi jeszcze budowa zbioru i trening modelu 14.
    WAGI_FAZ = {
        "demo": (0.0, 15.0),
        "cechy-trening": (15.0, 45.0),
        "trening": (45.0, 60.0),
        "cechy": (60.0, 95.0),
        "kalibracja": (95.0, 100.0),
    }

    def __init__(self, po_zakonczeniu=None) -> None:
        super().__init__(po_zakonczeniu)
        self._demo = False

    def start(self, demo: bool = False) -> None:
        """Uruchamia kalibrację. ``demo=True`` buduje dane i model demo."""
        self._demo = bool(demo)
        super().start()

    def _argumenty_skryptu(self) -> tuple[str, ...]:
        return ("--demo",) if self._demo else ("--kalibruj",)

    def _sprawdz_dane(self) -> str | None:
        if not self.SKRYPT.exists():
            return f"Brak pliku {self.OPIS_SKRYPTU}."
        if self._demo:
            # Tryb demo sam zbuduje dane i model z data/processed.
            return None
        if not PLIK_MODELU.is_file():
            return (
                "Brak modelu uczonego. Najpierw uruchom trening 14 "
                "(na próbkach albo demo), a potem skalibruj fuzję."
            )
        audyt = audyt_zbioru()
        if not audyt["gotowe"]:
            return (
                "Brak próbek w data/liveness (potrzebne obie klasy: zywe i atak). "
                "Zbierz je w panelu „Żywa twarz” albo uruchom kalibrację demo."
            )
        if not audyt["gotowe_do_treningu"]:
            powody = audyt["ostrzezenia"] or [
                "Za mało różnych grup do uczciwego podziału danych."
            ]
            return " ".join(powody) + " Zbierz więcej zróżnicowanych próbek."
        return None


def status_fuzji() -> dict:
    """Skrót dla panelu: czy reguła fuzji istnieje i jak wypadła."""
    from common.fuzja_zycia import status_reguly

    return status_reguly(PLIK_REGULY)


def sciezka_reguly() -> Path:
    return Path(PLIK_REGULY)
