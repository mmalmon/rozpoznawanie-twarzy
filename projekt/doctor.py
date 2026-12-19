"""``python -m projekt doctor`` — szybki przegląd środowiska przed lekcją.

DLA NAUCZYCIELA: ta komenda niczego nie instaluje i nie wymaga kamery.
Sprawdza wersję Pythona, najważniejsze importy, pliki modeli, katalog
``data/``, wolne miejsce na dysku, GPU (informacyjnie), kamerę
(informacyjnie — lekcja może iść w sandboxie bez kamery) oraz to, czy
``git status`` nie pokazuje plików z ``data/``/``models/`` (one nie mogą
trafić do repozytorium — zawierają wizerunek).

Wynik: kod wyjścia 0, gdy wszystko jest gotowe; 1, gdy któryś błąd jest
blokujący (za stary Python, brak instalacji, brak wymaganego modelu, za
mało miejsca, pliki z ``data/``/``models/`` w ``git status``).
"""

from __future__ import annotations

import importlib
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

# Minimalne wymagania i listy do sprawdzenia — jedno źródło prawdy dla
# komunikatów i testów.
WYMAGANY_PYTHON = (3, 10)
WYMAGANE_IMPORTY = (
    "numpy",
    "cv2",
    "PIL",
    "torch",
    "torchvision",
    "flask",
    "matplotlib",
    "sklearn",
)
WYMAGANY_MODEL = "face_detection_yunet_2023mar.onnx"
OPCJONALNE_MODELE = (
    "emotion-ferplus-8.onnx",  # emocje (opcjonalne, domyślnie wyłączone)
    "pose_landmarker_lite.task",  # gesty/poza (opcjonalnie)
    "face_landmarker.task",  # aktywny liveness (opcjonalnie)
)
MIN_WOLNEGO_BAJTOW = 2 * 1024 * 1024 * 1024  # 2 GiB

STATUS_OK = "ok"
STATUS_OSTRZEZENIE = "ostrzeżenie"
STATUS_BLAD = "błąd"


@dataclass(frozen=True)
class WynikSprawdzenia:
    """Jeden wiersz raportu doctor."""

    nazwa: str
    status: str
    szczegoly: str
    blokujacy: bool = False


def korzen_projektu() -> Path:
    """Katalog główny repozytorium (rodzic pakietu ``projekt/``)."""

    return Path(__file__).resolve().parent.parent


def sprawdz_python(wersja: tuple[int, ...] | None = None) -> WynikSprawdzenia:
    """Sprawdza, czy interpreter ma co najmniej Python 3.10."""

    wersja = tuple(wersja) if wersja is not None else sys.version_info[:3]
    tekst = ".".join(str(czesc) for czesc in wersja)
    wymagana = ".".join(str(czesc) for czesc in WYMAGANY_PYTHON)
    if wersja[:2] >= WYMAGANY_PYTHON:
        return WynikSprawdzenia(
            "Python", STATUS_OK, f"Python {tekst} (>= {wymagana})"
        )
    return WynikSprawdzenia(
        "Python",
        STATUS_BLAD,
        f"Python {tekst} jest za stary — wymagany >= {wymagana}. "
        "Zainstaluj nowszego Pythona i utwórz środowisko .venv.",
        blokujacy=True,
    )


def sprawdz_importy(
    importer: Callable[[str], object] | None = None,
) -> list[WynikSprawdzenia]:
    """Próbuje zaimportować biblioteki potrzebne projektowi."""

    importuj = importer or importlib.import_module
    wyniki: list[WynikSprawdzenia] = []
    for nazwa in WYMAGANE_IMPORTY:
        try:
            modul = importuj(nazwa)
        except Exception as blad:  # ImportError i błędy ładowania binarek
            wyniki.append(
                WynikSprawdzenia(
                    f"Import {nazwa}",
                    STATUS_BLAD,
                    f"Nie można zaimportować „{nazwa}”: {blad}. "
                    "Zainstaluj zależności: pip install -r requirements.txt",
                    blokujacy=True,
                )
            )
            continue
        wersja = str(getattr(modul, "__version__", "")).strip()
        suffix = f" (wersja {wersja})" if wersja else ""
        wyniki.append(
            WynikSprawdzenia(f"Import {nazwa}", STATUS_OK, f"OK{suffix}")
        )
    return wyniki


def sprawdz_modele(katalog: Path) -> list[WynikSprawdzenia]:
    """Sprawdza pliki w ``common/modele`` (jeden wymagany, reszta opcjonalna)."""

    wyniki: list[WynikSprawdzenia] = []
    wymagany = katalog / WYMAGANY_MODEL
    if wymagany.is_file():
        wyniki.append(
            WynikSprawdzenia(
                f"Model {WYMAGANY_MODEL}", STATUS_OK, f"Znaleziono: {wymagany}"
            )
        )
    else:
        wyniki.append(
            WynikSprawdzenia(
                f"Model {WYMAGANY_MODEL}",
                STATUS_BLAD,
                f"Brak wymaganego modelu {wymagany} — detekcja twarzy "
                "(YuNet) nie będzie działać. Pobierz go do common/modele "
                "zgodnie z README.",
                blokujacy=True,
            )
        )
    for nazwa in OPCJONALNE_MODELE:
        sciezka = katalog / nazwa
        if sciezka.is_file():
            wyniki.append(
                WynikSprawdzenia(
                    f"Model {nazwa} (opcjonalny)", STATUS_OK, "Znaleziono"
                )
            )
        else:
            wyniki.append(
                WynikSprawdzenia(
                    f"Model {nazwa} (opcjonalny)",
                    STATUS_OSTRZEZENIE,
                    "Brak — to tylko funkcja opcjonalna (np. emocje domyślnie "
                    "wyłączone), lekcja bez niej działa.",
                )
            )
    return wyniki


def sprawdz_katalogi(korzen: Path) -> list[WynikSprawdzenia]:
    """Sprawdza katalog ``data/`` (brak to ostrzeżenie, nie bloker)."""

    wyniki: list[WynikSprawdzenia] = []
    for nazwa in ("data",):
        katalog = korzen / nazwa
        if katalog.is_dir():
            wyniki.append(
                WynikSprawdzenia(
                    f"Katalog {nazwa}/", STATUS_OK, f"Istnieje: {katalog}"
                )
            )
        else:
            wyniki.append(
                WynikSprawdzenia(
                    f"Katalog {nazwa}/",
                    STATUS_OSTRZEZENIE,
                    f"Brak katalogu {katalog} — powstanie przy pierwszym "
                    "użyciu; to nie jest błąd blokujący.",
                )
            )
    return wyniki


def _wolne_gb(napis_bajtow: int) -> str:
    return f"{napis_bajtow / (1024 ** 3):.1f} GiB"


def sprawdz_miejsce(
    korzen: Path,
    prog_bajtow: int = MIN_WOLNEGO_BAJTOW,
    funkcja_dysk: Callable[[str], object] | None = None,
) -> WynikSprawdzenia:
    """Sprawdza, czy na dysku jest co najmniej 2 GiB wolnego miejsca."""

    pobierz = funkcja_dysk or shutil.disk_usage
    try:
        uzycie = pobierz(str(korzen))
        wolne = int(uzycie.free)  # type: ignore[attr-defined]
    except Exception as blad:
        return WynikSprawdzenia(
            "Wolne miejsce na dysku",
            STATUS_OSTRZEZENIE,
            f"Nie udało się sprawdzić wolnego miejsca: {blad}.",
        )
    if wolne >= prog_bajtow:
        return WynikSprawdzenia(
            "Wolne miejsce na dysku",
            STATUS_OK,
            f"Wolne miejsce: {_wolne_gb(wolne)} (wymagane min. "
            f"{_wolne_gb(prog_bajtow)}).",
        )
    return WynikSprawdzenia(
        "Wolne miejsce na dysku",
        STATUS_BLAD,
        f"Za mało wolnego miejsca: {_wolne_gb(wolne)} "
        f"(wymagane min. {_wolne_gb(prog_bajtow)}). Zwolnij miejsce "
        "albo przenieś projekt na inny dysk.",
        blokujacy=True,
    )


def sprawdz_gpu(
    importer: Callable[[str], object] | None = None,
) -> WynikSprawdzenia:
    """Informacyjnie sprawdza GPU przez PyTorch (brak GPU nie blokuje)."""

    importuj = importer or importlib.import_module
    try:
        torch = importuj("torch")
    except Exception:
        return WynikSprawdzenia(
            "GPU (informacyjnie)",
            STATUS_OSTRZEZENIE,
            "Nie można sprawdzić GPU (brak importu torch) — projekt "
            "działa na CPU, więc to nie jest blokada.",
        )
    cuda = getattr(torch, "cuda", None)
    dostepne = bool(cuda.is_available()) if cuda is not None else False
    if dostepne:
        urzadzenie = "?"
        try:
            urzadzenie = torch.cuda.get_device_name(0)  # type: ignore[attr-defined]
        except Exception:
            pass
        return WynikSprawdzenia(
            "GPU (informacyjnie)",
            STATUS_OK,
            f"Znaleziono GPU: {urzadzenie} — PyTorch może z niego korzystać.",
        )
    return WynikSprawdzenia(
        "GPU (informacyjnie)",
        STATUS_OK,
        "Brak dostępnego GPU — to normalne, projekt działa na CPU.",
    )


def sprawdz_kamera(
    importer: Callable[[str], object] | None = None,
    maks_indeksow: int = 3,
) -> WynikSprawdzenia:
    """Informacyjnie sprawdza kamerę (brak kamery nie blokuje lekcji).

    Próbuje otworzyć najwyżej trzy indeksy ``cv2.VideoCapture`` i od razu je
    zwalnia. Nie czyta klatek ani nie zapisuje obrazu. Brak kamery to
    ostrzeżenie, nie błąd: lekcję można poprowadzić w sandboxie.
    """

    importuj = importer or importlib.import_module
    nazwa = "Kamera (informacyjnie)"
    try:
        cv2 = importuj("cv2")
    except Exception:
        return WynikSprawdzenia(
            nazwa, STATUS_OSTRZEZENIE, "kamera: nie sprawdzono (brak opencv)"
        )
    video_capture = getattr(cv2, "VideoCapture", None)
    if video_capture is None:
        return WynikSprawdzenia(
            nazwa, STATUS_OSTRZEZENIE, "kamera: nie sprawdzono (brak opencv)"
        )
    for indeks in range(min(3, max(1, int(maks_indeksow)))):
        kamera = None
        try:
            kamera = video_capture(indeks)
            if bool(kamera.isOpened()):
                return WynikSprawdzenia(
                    nazwa, STATUS_OK, f"kamera: OK (indeks {indeks})"
                )
        except Exception:
            # Błąd jednego indeksu nie może przerwać sprawdzania kolejnych.
            pass
        finally:
            if kamera is not None:
                try:
                    kamera.release()
                except Exception:
                    pass
    return WynikSprawdzenia(
        nazwa,
        STATUS_OSTRZEZENIE,
        "kamera: brak (opcjonalna; lekcja może iść bez kamery, patrz sandbox)",
    )


def sprawdz_git(
    korzen: Path,
    runner: Callable[..., object] | None = None,
) -> WynikSprawdzenia:
    """Sprawdza, czy ``git status`` nie pokazuje ``data/`` ani ``models/``."""

    uruchom = runner or subprocess.run
    try:
        # ``safe.directory=*`` tylko dla tego odczytu: projekt bywa na dysku
        # sieciowym, gdzie Git zgłasza „dubious ownership”. Nie zmieniamy
        # globalnej konfiguracji użytkownika.
        wynik = uruchom(
            ["git", "-c", "safe.directory=*", "status", "--porcelain"],
            cwd=str(korzen),
            capture_output=True,
            text=True,
            timeout=10,
        )
    except Exception as blad:
        return WynikSprawdzenia(
            "git status (data/, models/)",
            STATUS_OSTRZEZENIE,
            f"Nie udało się uruchomić git status: {blad}. "
            "Jeśli to nie jest repozytorium Git, zignoruj to ostrzeżenie.",
        )
    if int(getattr(wynik, "returncode", 1)) != 0:
        stderr = str(getattr(wynik, "stderr", "") or "").strip()
        return WynikSprawdzenia(
            "git status (data/, models/)",
            STATUS_OSTRZEZENIE,
            "git status niedostępny (nie jest to repozytorium Git?)"
            + (f": {stderr}" if stderr else "."),
        )
    linie = [
        linia
        for linia in str(getattr(wynik, "stdout", "") or "").splitlines()
        if linia.strip()
    ]
    # Szukamy "data/" i "models/" po normalizacji separatorów
    # (Windows używa "\", git status zwykle "/").
    podejrzane = [
        linia
        for linia in linie
        if "data/" in linia.replace("\\", "/")
        or "models/" in linia.replace("\\", "/")
    ]
    if podejrzane:
        przyklad = "; ".join(podejrzane[:3])
        return WynikSprawdzenia(
            "git status (data/, models/)",
            STATUS_BLAD,
            "git status pokazuje pliki z data/ lub models/ — zawierają "
            "wizerunek/dane osobowe i NIE mogą trafić do repozytorium. "
            f"Przykłady: {przyklad}. Dodaj je do .gitignore i usuń z indeksu.",
            blokujacy=True,
        )
    return WynikSprawdzenia(
        "git status (data/, models/)",
        STATUS_OK,
        "git status jest czysty pod względem data/ i models/.",
    )


def zbierz_wyniki(
    korzen: Path | None = None,
    bez_kamery: bool = False,
) -> list[WynikSprawdzenia]:
    """Uruchamia wszystkie sprawdzenia i zwraca listę wyników.

    ``bez_kamery=True`` pomija otwieranie kamery (bywa wolne lub inwazyjne)
    i zostawia tylko informacyjny wiersz w raporcie.
    """

    korzen = korzen or korzen_projektu()
    wyniki: list[WynikSprawdzenia] = [sprawdz_python()]
    wyniki.extend(sprawdz_importy())
    wyniki.extend(sprawdz_modele(korzen / "common" / "modele"))
    wyniki.extend(sprawdz_katalogi(korzen))
    wyniki.append(sprawdz_miejsce(korzen))
    wyniki.append(sprawdz_gpu())
    if bez_kamery:
        wyniki.append(
            WynikSprawdzenia(
                "Kamera (informacyjnie)",
                STATUS_OK,
                "kamera: pominięto na życzenie (--bez-kamery).",
            )
        )
    else:
        wyniki.append(sprawdz_kamera())
    wyniki.append(sprawdz_git(korzen))
    return wyniki


def uruchom_doctor(
    korzen: Path | None = None,
    bez_kamery: bool = False,
) -> int:
    """Wypisuje raport i zwraca 0 (gotowe) albo 1 (błędy blokujące)."""

    wyniki = zbierz_wyniki(korzen, bez_kamery=bez_kamery)
    blokujace = [w for w in wyniki if w.blokujacy]
    print("=== projekt doctor — sprawdzenie środowiska ===")
    for wynik in wyniki:
        print(f"[{wynik.status}] {wynik.nazwa}: {wynik.szczegoly}")
    print()
    if blokujace:
        print(
            f"WYNIK: NIE GOTOWE — {len(blokujace)} błąd(-ów) blokujących. "
            "Napraw je powyżej i uruchom ponownie: python -m projekt doctor"
        )
        return 1
    print(
        "WYNIK: GOTOWE — środowisko wygląda dobrze. "
        "Następny krok: python -m projekt demo"
    )
    return 0
