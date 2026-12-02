"""Krok 11: Aktywny test życia - mrugnięcie i obrót głowy.

DLA UCZNIÓW - czym różni się ten skrypt od 12_antyspoofing.py?

`12_antyspoofing.py` ocenia POJEDYNCZE zdjęcie. To szybkie, ale wydruk albo
ekran potrafią oszukać heurystykę. Tutaj patrzymy na SEKWENCJĘ klatek i
prosimy użytkownika o dwa zadania:

  1. mrugnięcie  - EAR (Eye Aspect Ratio) spada i wraca,
  2. obrót głowy - nos przesuwa się względem policzków.

Do znalezienia 468 punktów twarzy używamy gotowego modelu MediaPipe Face
Landmarker. Nie trenujemy go - ten etap uczy, jak połączyć gotowy model z
własną logiką i jak zbudować prostą maszynę stanów.

Użycie:
    # folder ze zdjęciami (np. klatki wyciągnięte z nagrania)
    python 13_aktywny_test_zycia.py --folder sciezka/do/klatek

    # nagranie wideo
    python 13_aktywny_test_zycia.py --wideo mrugniecie.mp4

    # kamera na żywo (okno z podglądem, q/ESC kończy)
    python 13_aktywny_test_zycia.py --kamera 0

Model `face_landmarker.task` pobierz osobno i zapisz w `common/modele/`.
Adres znajduje się w README (sekcja „Aktywny test życia”).

UWAGA: to test edukacyjny, a nie zabezpieczenie. Film przygotowany pod
konkretne zadania teoretycznie może oszukać taki test. Prawdziwe systemy
dodają losowe wyzwania, kamery IR i modele uczone na atakach.
"""

from __future__ import annotations

# Ta linijka MUSI byc pierwszym kodem wykonywalnym w tym pliku - patrz
# szczegolowe wyjasnienie w common/uruchom_w_venv.py.
from common.uruchom_w_venv import przelacz_na_venv_jesli_trzeba

przelacz_na_venv_jesli_trzeba()

import argparse
import time
from pathlib import Path

import cv2
import numpy as np

from common.active_liveness import (
    SCIEZKA_MODELU,
    STAN_GOTOWE,
    STAN_NIEUDANY,
    DetektorLandmarkow,
    TestAktywnegoZycia,
    decyzja_laczna,
    najwieksza_twarz,
    obrys_twarzy,
)
from common.camera import otworz_kamere
from common.imgio import wczytaj_obraz
from common.liveness import DOMYSLNY_PROG, ocen_zycie

ROZSZERZENIA = {".jpg", ".jpeg", ".png", ".bmp"}


def parsuj_argumenty() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Aktywny test życia: mrugnięcie i obrót głowy."
    )
    grupa = parser.add_mutually_exclusive_group(required=True)
    grupa.add_argument(
        "--folder",
        metavar="KATALOG",
        help="Folder ze zdjęciami ułożonymi w kolejności (klatki sekwencji).",
    )
    grupa.add_argument(
        "--wideo",
        metavar="PLIK",
        help="Nagranie wideo (mp4, avi, mov...).",
    )
    grupa.add_argument(
        "--kamera",
        type=int,
        metavar="INDEKS",
        help="Kamera na żywo (np. 0). Okno zamyka q lub ESC.",
    )
    parser.add_argument(
        "--model",
        metavar="PLIK",
        default=None,
        help=f"Ścieżka modelu (domyślnie {SCIEZKA_MODELU}).",
    )
    parser.add_argument(
        "--fps",
        type=float,
        default=10.0,
        metavar="FPS",
        help="Liczba klatek na sekundę dla folderu (domyślnie 10).",
    )
    parser.add_argument(
        "--prog",
        type=float,
        default=DOMYSLNY_PROG,
        metavar="P",
        help=f"Próg heurystyki pasywnej 0-1 (domyślnie {DOMYSLNY_PROG}).",
    )
    parser.add_argument(
        "--bez-pasywnej",
        action="store_true",
        help="Pomiń heurystykę pasywną (tylko mrugnięcie i obrót).",
    )
    parser.add_argument(
        "--podglad",
        action="store_true",
        help="Pokaż okno z podglądem (dla folderu i wideo).",
    )
    argumenty = parser.parse_args()

    if not 0.0 <= argumenty.prog <= 1.0:
        parser.error("--prog musi być w zakresie 0-1.")
    if argumenty.fps <= 0:
        parser.error("--fps musi być dodatnie.")
    if argumenty.kamera is not None and not 0 <= argumenty.kamera < 32:
        parser.error("--kamera musi być indeksem od 0 do 31.")
    return argumenty


def _pliki_folderu(folder: Path) -> list[Path]:
    if not folder.is_dir():
        raise SystemExit(f"[blad] Folder nie istnieje: {folder}")
    pliki = sorted(
        plik
        for plik in folder.iterdir()
        if plik.is_file() and plik.suffix.lower() in ROZSZERZENIA
    )
    if not pliki:
        raise SystemExit(
            f"[blad] W folderze {folder} nie ma zdjęć "
            f"({', '.join(sorted(ROZSZERZENIA))})."
        )
    return pliki


def _klatki_folderu(folder: Path, fps: float):
    pliki = _pliki_folderu(folder)
    for numer, plik in enumerate(pliki):
        obraz = wczytaj_obraz(plik)
        if obraz is None:
            print(f"[uwaga] Pomijam nieczytelny plik: {plik.name}")
            continue
        yield obraz, numer / fps, plik.name


def _klatki_wideo(sciezka: Path, fps_arg: float):
    if not sciezka.is_file():
        raise SystemExit(f"[blad] Nie ma pliku wideo: {sciezka}")
    przechwytywanie = cv2.VideoCapture(str(sciezka))
    if not przechwytywanie.isOpened():
        raise SystemExit(f"[blad] Nie można otworzyć wideo: {sciezka}")

    fps = float(przechwytywanie.get(cv2.CAP_PROP_FPS) or 0.0)
    if not 5.0 <= fps <= 120.0:
        fps = fps_arg
    print(f"[info] Wideo: {sciezka.name}, FPS: {fps:.1f}")
    numer = 0
    try:
        while True:
            czy_ok, obraz = przechwytywanie.read()
            if not czy_ok or obraz is None:
                break
            yield obraz, numer / fps, f"klatka {numer}"
            numer += 1
    finally:
        przechwytywanie.release()


def _klatki_kamery(indeks: int):
    kamera = otworz_kamere(indeks, szerokosc=1280, wysokosc=720)
    start = time.monotonic()
    try:
        while True:
            czy_ok, obraz = kamera.read()
            if not czy_ok or obraz is None:
                raise SystemExit("[blad] Nie udało się odczytać klatki z kamery.")
            yield obraz, time.monotonic() - start, "kamera"
    finally:
        kamera.release()


def _rysuj_podglad(obraz, wynik: dict, obrys, pasywna: dict | None) -> None:
    if obrys is not None:
        x, y, szerokosc, wysokosc = obrys
        kolor = (
            (0, 200, 0)
            if wynik["stan"] == STAN_GOTOWE
            else (0, 0, 220)
            if wynik["stan"] == STAN_NIEUDANY
            else (255, 160, 0)
        )
        cv2.rectangle(obraz, (x, y), (x + szerokosc, y + wysokosc), kolor, 2)

    pasek = obraz.copy()
    cv2.rectangle(pasek, (0, 0), (obraz.shape[1], 64), (0, 0, 0), -1)
    cv2.addWeighted(pasek, 0.55, obraz, 0.45, 0, obraz)
    cv2.putText(
        obraz,
        f"{wynik['etykieta']}  EAR {wynik['ear'] if wynik['ear'] is not None else '-'}",
        (14, 26),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 255, 255),
        2,
        cv2.LINE_AA,
    )
    cv2.putText(
        obraz,
        wynik["instrukcja"][:110],
        (14, 50),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (220, 220, 220),
        1,
        cv2.LINE_AA,
    )
    if pasywna is not None:
        cv2.putText(
            obraz,
            f"pasywna: {pasywna['wynik']:.2f}",
            (14, 82),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (0, 220, 255),
            1,
            cv2.LINE_AA,
        )


def _ocen_twarzy(obraz, twarz, prog: float, bez_pasywnej: bool):
    """Zwraca (obrys, ocena_pasywna) dla największej twarzy."""
    if twarz is None:
        return None, None
    try:
        obrys = obrys_twarzy(twarz, obraz.shape[1], obraz.shape[0])
    except ValueError:
        return None, None
    if bez_pasywnej:
        return obrys, None

    x, y, szerokosc, wysokosc = obrys
    wycinek = obraz[y : y + wysokosc, x : x + szerokosc]
    try:
        return obrys, ocen_zycie(wycinek, prog)
    except ValueError:
        return obrys, None


def _uruchom(argumenty: argparse.Namespace) -> int:
    model = Path(argumenty.model) if argumenty.model else None
    try:
        detektor = DetektorLandmarkow(model)
    except Exception as blad:  # noqa: BLE001 - czytelny komunikat w konsoli
        raise SystemExit(f"[blad] {blad}") from blad

    if argumenty.folder:
        folder = Path(argumenty.folder)
        print(f"[info] Folder: {folder}")
        klatki = _klatki_folderu(folder, argumenty.fps)
        podglad = argumenty.podglad
    elif argumenty.wideo:
        sciezka = Path(argumenty.wideo)
        klatki = _klatki_wideo(sciezka, argumenty.fps)
        podglad = argumenty.podglad
    else:
        print(f"[info] Kamera: {argumenty.kamera}")
        klatki = _klatki_kamery(argumenty.kamera)
        podglad = True

    test = TestAktywnegoZycia()
    poprzedni_stan = None
    ostatnia_pasywna = None
    wynik = test.snapshot()

    print("[info] Wykonaj zadania: patrz prosto, mrugnij, obróć głowę.")
    try:
        for obraz, czas, opis_klatki in klatki:
            twarze = detektor.wykryj(obraz)
            twarz = najwieksza_twarz(twarze)
            wynik = test.krok(twarz, teraz=czas)
            obrys, pasywna = _ocen_twarzy(
                obraz, twarz, argumenty.prog, argumenty.bez_pasywnej
            )
            if pasywna is not None:
                ostatnia_pasywna = pasywna

            if wynik["stan"] != poprzedni_stan:
                print(
                    f"[etap] {wynik['etykieta']}: {wynik['instrukcja']} "
                    f"({opis_klatki})"
                )
                poprzedni_stan = wynik["stan"]

            if podglad:
                _rysuj_podglad(obraz, wynik, obrys, pasywna)
                cv2.imshow("Aktywny test zycia", obraz)
                klawisz = cv2.waitKey(1) & 0xFF
                if klawisz in (27, ord("q")):
                    print("[info] Przerwano przez użytkownika.")
                    break

            if wynik["stan"] in (STAN_GOTOWE, STAN_NIEUDANY):
                break
    finally:
        detektor.zamknij()
        if podglad:
            cv2.destroyAllWindows()

    wynik = test.snapshot()
    print()
    if wynik["stan"] == STAN_GOTOWE and wynik["sukces"]:
        print("[wynik] Aktywny test: ZALICZONY (mrugnięcie + obrót głowy).")
    else:
        print("[wynik] Aktywny test: NIEZALICZONY.")
        if wynik["blad"]:
            print(f"[wynik] Powód: {wynik['blad']}")
        elif wynik["stan"] != STAN_NIEUDANY:
            print(
                "[wynik] Sekwencja zakończyła się przed wykonaniem obu zadań. "
                "Użyj dłuższego nagrania albo kamery na żywo."
            )

    if ostatnia_pasywna is not None:
        print(
            f"[pasywna] Wynik {ostatnia_pasywna['wynik']:.3f} "
            f"({ostatnia_pasywna['decyzja']})."
        )
    else:
        print("[pasywna] Brak oceny pasywnej (pominięta albo brak twarzy).")

    lacznie = decyzja_laczna(ostatnia_pasywna, wynik)
    print(f"[lacznie] {lacznie['status']}: {lacznie['opis']}")
    return 0 if wynik["sukces"] else 1


def main() -> None:
    argumenty = parsuj_argumenty()
    raise SystemExit(_uruchom(argumenty))


if __name__ == "__main__":
    main()
