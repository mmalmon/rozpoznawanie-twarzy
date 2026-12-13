"""Profil sprzętu i tryb niskosprzętowy (CPU, 8 GB RAM, bez kamery).

DLA NAUCZYCIELA: przed lekcją w pracowni szkolnej uruchom::

    python -m projekt sprzet

Komenda sprawdza RAM, liczbę rdzeni, wolne miejsce, GPU (informacyjnie)
i podpowiada, czy użyć presetu ``niski``. Nie otwiera kamery i nie wymaga
uprawnień administratora. Wszystko działa lokalnie.

DLA UCZNIÓW: „tryb niskosprzętowy” to nie gorsza wersja projektu, tylko
świadomy wybór: mniejsze paczki zdjęć, mniej wariantów jasności i brak
workerów. Dzięki temu trening kończy się na słabym laptopie zamiast
zabijać komputer.
"""

from __future__ import annotations

import importlib
import os
import shutil
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

PROG_RAM_NISKI_GB = 8.0
PROG_RDZENI_NISKI = 4
PROG_DYSK_GB = 2.0


@dataclass(frozen=True)
class ProfilSprzetu:
    """Najważniejsze informacje o komputerze, bez danych osobowych."""

    system: str
    cpu_count: int
    ram_gb: float | None
    gpu: bool
    wolne_dysk_gb: float | None
    kamera: bool | None = None

    def do_json(self) -> dict:
        return {
            "system": self.system,
            "cpu_count": self.cpu_count,
            "ram_gb": self.ram_gb,
            "gpu": self.gpu,
            "wolne_dysk_gb": self.wolne_dysk_gb,
            "kamera": self.kamera,
        }


def _ram_windows() -> float | None:
    """Całkowita pamięć RAM na Windows przez ``GlobalMemoryStatusEx``."""

    try:
        import ctypes

        class _MemoryStatus(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = _MemoryStatus()
        status.dwLength = ctypes.sizeof(_MemoryStatus)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return None
        return round(status.ullTotalPhys / (1024**3), 1)
    except Exception:
        return None


def _ram_unix() -> float | None:
    """Całkowita pamięć RAM na Linux/macOS przez ``os.sysconf``."""

    try:
        rozmiar = os.sysconf("SC_PAGE_SIZE")
        strony = os.sysconf("SC_PHYS_PAGES")
        return round(rozmiar * strony / (1024**3), 1)
    except (AttributeError, OSError, ValueError):
        return None


def wykryj_ram_gb(system: str | None = None) -> float | None:
    """Zwraca przybliżoną pamięć RAM w GiB albo ``None``, gdy się nie da."""

    system = (system or sys.platform).lower()
    if system.startswith("win"):
        return _ram_windows()
    return _ram_unix()


def wykryj_gpu(importer: Callable[[str], object] | None = None) -> bool:
    """Sprawdza GPU przez PyTorch; brak torch/GPU to ``False``, nie błąd."""

    importuj = importer or importlib.import_module
    try:
        torch = importuj("torch")
        cuda = getattr(torch, "cuda", None)
        return bool(cuda.is_available()) if cuda is not None else False
    except Exception:
        return False


def wykryj_wolny_dysk_gb(katalog: Path | None = None) -> float | None:
    """Wolne miejsce w katalogu projektu (GiB) albo ``None``."""

    try:
        uzycie = shutil.disk_usage(str(katalog or Path.cwd()))
        return round(uzycie.free / (1024**3), 1)
    except OSError:
        return None


def wykryj_profil(
    katalog: Path | None = None,
    system: str | None = None,
    importer: Callable[[str], object] | None = None,
    kamera: bool | None = None,
) -> ProfilSprzetu:
    """Składa profil sprzętu. Parametry pozwalają podmienić źródła w testach."""

    system = system or sys.platform
    return ProfilSprzetu(
        system=system,
        cpu_count=os.cpu_count() or 0,
        ram_gb=wykryj_ram_gb(system),
        gpu=wykryj_gpu(importer),
        wolne_dysk_gb=wykryj_wolny_dysk_gb(katalog),
        kamera=kamera,
    )


def czy_niskosprzetowy(profil: ProfilSprzetu) -> bool:
    """Czy komputer kwalifikuje się do trybu niskosprzętowego?

    Decyduje RAM, liczba rdzeni i wolne miejsce. Sam brak GPU to nie
    „niski sprzęt” — wtedy wystarczy preset ``cpu``. Dzięki temu mocny
    laptop bez karty graficznej nie dostaje niepotrzebnie najmniejszych
    paczek.
    """

    if profil.ram_gb is not None and profil.ram_gb < PROG_RAM_NISKI_GB:
        return True
    if profil.cpu_count and profil.cpu_count < PROG_RDZENI_NISKI:
        return True
    if profil.wolne_dysk_gb is not None and profil.wolne_dysk_gb < PROG_DYSK_GB:
        return True
    return False


def zalecenia(profil: ProfilSprzetu) -> dict:
    """Konkretne ustawienia i wskazówki dla nauczyciela."""

    niski = czy_niskosprzetowy(profil)
    if niski:
        preset = "niski"
    elif not profil.gpu:
        preset = "cpu"
    else:
        preset = "auto"
    uwagi: list[str] = []

    if not profil.gpu:
        uwagi.append(
            "Brak GPU: trening działa na CPU. Użyj presetu „cpu” albo "
            "„niski”, jeśli komputer ma mało RAM."
        )
    if profil.ram_gb is not None and profil.ram_gb < PROG_RAM_NISKI_GB:
        uwagi.append(
            f"RAM {profil.ram_gb:.1f} GiB (< {PROG_RAM_NISKI_GB:.0f} GiB): "
            "zamknij przeglądarkę i inne programy przed treningiem."
        )
    if profil.cpu_count and profil.cpu_count < PROG_RDZENI_NISKI:
        uwagi.append(
            f"Tylko {profil.cpu_count} rdzeni: ustaw liczbę workerów na 0."
        )
    if profil.wolne_dysk_gb is not None and profil.wolne_dysk_gb < PROG_DYSK_GB:
        uwagi.append(
            f"Wolne miejsce {profil.wolne_dysk_gb:.1f} GiB (< {PROG_DYSK_GB:.0f} "
            "GiB): usuń stare runy z katalogu wyniki/ przed lekcją."
        )
    if profil.kamera is False:
        uwagi.append(
            "Brak kamery: użyj danych syntetycznych (python -m projekt demo) "
            "zamiast lekcji na żywo."
        )
    if niski:
        uwagi.append(
            "Zalecany tryb: niski. Generuj mniej zdjęć (3 osoby x 12) "
            "i używaj laboratoriów na gotowych danych."
        )
    elif not profil.gpu:
        uwagi.append(
            "Komputer nadaje się do presetu „cpu”: wolniej, ale stabilnie."
        )
    else:
        uwagi.append(
            "Komputer wygląda dobrze: możesz użyć presetu „auto” albo „cpu”."
        )

    return {
        "tryb": "niski" if niski else "standardowy",
        "preset": preset,
        "sandbox_zamiast_kamery": bool(profil.kamera is False),
        "uwagi": uwagi,
    }


def formatuj_profil(profil: ProfilSprzetu, wskazowki: dict) -> str:
    """Czytelny raport tekstowy dla konsoli."""

    ram = f"{profil.ram_gb:.1f} GiB" if profil.ram_gb is not None else "nieznana"
    dysk = (
        f"{profil.wolne_dysk_gb:.1f} GiB"
        if profil.wolne_dysk_gb is not None
        else "nieznane"
    )
    gpu = "tak" if profil.gpu else "nie"
    kamera = (
        "nie sprawdzano"
        if profil.kamera is None
        else ("tak" if profil.kamera else "nie")
    )
    linie = [
        "=== projekt sprzet — profil komputera ===",
        f"System: {profil.system}",
        f"Rdzenie CPU: {profil.cpu_count}",
        f"RAM: {ram}",
        f"GPU (PyTorch): {gpu}",
        f"Wolne miejsce: {dysk}",
        f"Kamera: {kamera}",
        "",
        f"Tryb: {wskazowki['tryb']} (preset treningu: {wskazowki['preset']})",
        "",
        "Wskazówki:",
    ]
    linie.extend(f"- {uwaga}" for uwaga in wskazowki["uwagi"])
    linie.extend(
        [
            "",
            "Następny krok:",
            "  python -m projekt demo",
            "  python 03_trenowanie_modelu.py --preset "
            f"{wskazowki['preset']}",
            "",
        ]
    )
    return "\n".join(linie)
