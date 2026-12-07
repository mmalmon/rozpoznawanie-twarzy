"""Uruchamianie treningu uczonego antyspoofingu (skrypt 14) z panelu GUI.

Panel nie uczy modelu sam — uruchamia dokładnie ten sam skrypt, którego
używa się z konsoli (`14_uczony_antyspoofing.py --postep`), i czyta jego log
oraz maszynowe linie postępu. Dzięki temu wynik w panelu i w terminalu jest
identyczny.

DLA UCZNIÓW: dlaczego osobny proces?
Trening liczy cechy dla setek zdjęć i wykonuje wiele kroków gradientu. Jeśli
zabraknie pamięci albo biblioteki, bezpieczniej jest, żeby padł osobny
proces — panel dalej działa i pokazuje czytelny komunikat.
"""

from __future__ import annotations

from pathlib import Path

from common.uczony_antyspoofing import (
    FOLDER_MODELU,
    PLIK_RAPORTU,
    audyt_zbioru,
)
from common.ustawienia_antyspoofingu import (
    UstawieniaAntyspoofingu,
    argumenty_cli,
    podsumowanie,
)
from gui.ewaluacja import KORZEN_PROJEKTU, MenedzerEwaluacji

PLIK_MODELU = FOLDER_MODELU / "model.json"


class MenedzerUczonegoAntyspoofingu(MenedzerEwaluacji):
    """Steruje treningiem modelu uczonego (14) i udostępnia stan dla API."""

    NAZWA = "Trening antyspoofingu"
    SKRYPT = KORZEN_PROJEKTU / "14_uczony_antyspoofing.py"
    OPIS_SKRYPTU = "14_uczony_antyspoofing.py"
    PLIK_RAPORTU = PLIK_RAPORTU
    ETAP_START = "Przygotowanie danych (14)"

    # Udział faz w pasku postępu. Budowa demo i liczenie cech to najdłuższa
    # część, sam gradient jest krótki.
    WAGI_FAZ = {
        "demo": (0.0, 20.0),
        "cechy-trening": (20.0, 65.0),
        "trening": (65.0, 92.0),
    }

    def __init__(self, po_zakonczeniu=None) -> None:
        super().__init__(po_zakonczeniu)
        self._demo = False
        self._ustawienia = UstawieniaAntyspoofingu()

    def start(
        self,
        demo: bool = False,
        ustawienia: UstawieniaAntyspoofingu | None = None,
    ) -> None:
        """Uruchamia trening. ``demo=True`` buduje syntetyczny zbiór."""
        self._demo = bool(demo)
        self._ustawienia = ustawienia or UstawieniaAntyspoofingu()
        super().start()
        self._dopisz_log(
            "[panel] Ustawienia antyspoofingu: "
            + podsumowanie(self._ustawienia)
        )

    def _argumenty_skryptu(self) -> tuple[str, ...]:
        tryb = ("--demo",) if self._demo else ("--trening",)
        return (*tryb, *argumenty_cli(self._ustawienia))

    def status(self) -> dict:
        dane = super().status()
        dane["ustawienia"] = self._ustawienia.do_json()
        return dane

    def _sprawdz_dane(self) -> str | None:
        if not self.SKRYPT.exists():
            return f"Brak pliku {self.OPIS_SKRYPTU}."
        if self._demo:
            # Tryb demo sam zbuduje dane z data/processed.
            return None
        audyt = audyt_zbioru()
        if not audyt["gotowe"]:
            return (
                "Brak próbek w data/liveness (potrzebne obie klasy: zywe i atak). "
                "Zbierz je w panelu „Żywa twarz” albo uruchom trening demo."
            )
        if not audyt["gotowe_do_treningu"]:
            powody = audyt["ostrzezenia"] or [
                "Za mało różnych grup do uczciwego podziału danych."
            ]
            return " ".join(powody) + " Zbierz więcej zróżnicowanych próbek."
        return None


def status_modelu_uczonego() -> dict:
    """Skrót dla panelu: czy model istnieje i jak wypadł na teście."""
    from common.uczony_antyspoofing import status_modelu

    return status_modelu(PLIK_MODELU)


def sciezka_modelu() -> Path:
    return Path(PLIK_MODELU)
