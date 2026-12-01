"""Krok 10: Antyspoofing - czy przed kamera jest ZYWA twarz?

DLA UCZNIOW - najwazniejsza lekcja tego etapu:

Rozpoznawanie twarzy odpowiada na pytanie "KTO to jest?". Nie sprawdza, czy
patrzy na prawdziwa twarz, czy na zdjecie tej osoby trzymane przed kamera.
Taki atak nazywa sie prezentacyjnym (presentation attack): wydruk, zdjecie
w telefonie, film na ekranie. System bez zabezpieczenia mozna oszukac w kilka
sekund - i wlasnie dlatego w prawdziwych systemach (np. odblokowanie telefonu)
jest osobny modul "liveness detection".

Ten skrypt NIE trenuje sieci neuronowej. Uzywa prostej, przejrzystej
heurystyki z common/liveness.py:

  1. OSTROSC - wariancja laplasjanu. Wydruk i poruszone zdjecie traca drobny
     detal, wiec ich ostrosc jest znacznie nizsza niz prawdziwej twarzy.
  2. PIKI WIDMA FFT - ekran lub siatka pikseli zostawiaja regularne prazki
     (moiré). Po odjeciu gladkiego tla widma zostaja wyrazne piki, ktorych
     zywa twarz nie ma.

Wynik "zycia" to 1 - najsilniejsze podejrzenie. Próg domyslny 0,6:
  wynik >= 0,6  -> "zywa",
  wynik <  0,6  -> "podejrzana".

Uzycie:
    # ocena jednego zdjecia
    python 12_antyspoofing.py --zdjecie moje_zdjecie.jpg

    # ocena zbioru probek zebranych w panelu (data/liveness)
    python 12_antyspoofing.py

    # ocena wlasnego folderu z podfolderami zywe/ i atak/
    python 12_antyspoofing.py --folder data/liveness --prog 0.65

Probki do oceny zbiera sie w panelu GUI (zakladka "Zywa twarz"): przycisk
zapisuje wycinek twarzy 224x224 do data/liveness/zywe/ albo data/liveness/atak/.
Mozna tez po prostu wrzucic wlasne zdjecia do tych folderow.

UWAGA: to heurystyka, a nie zabezpieczenie. Ostry ekran i dobre swiatlo moga
ja oszukac. Prawdziwe systemy uzywaja sieci neuronowych albo testu aktywnego
(mrugniecie, obrot glowy). Ten etap ma pokazac, ze "rozpoznawanie" i "zywa
twarz" to dwa rozne problemy.
"""

from __future__ import annotations

# Ta linijka MUSI byc pierwszym kodem wykonywalnym w tym pliku - patrz
# szczegolowe wyjasnienie w common/uruchom_w_venv.py.
from common.uruchom_w_venv import przelacz_na_venv_jesli_trzeba

przelacz_na_venv_jesli_trzeba()

import argparse
from pathlib import Path

from common.imgio import wczytaj_obraz
from common.liveness import (
    DOMYSLNY_PROG,
    FOLDER_PROBEK,
    FOLDER_RAPORTU,
    PLIK_RAPORTU,
    ocen_zbior,
    ocen_zycie,
    policz_zbior,
    wycinek_twarzy,
)


def parsuj_argumenty() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Antyspoofing: sprawdza, czy twarz jest zywa (heurystyka)."
    )
    grupa = parser.add_mutually_exclusive_group()
    grupa.add_argument(
        "--zdjecie",
        metavar="PLIK",
        help="Ocen jedno zdjecie (JPG/PNG).",
    )
    grupa.add_argument(
        "--folder",
        metavar="KATALOG",
        help=(
            "Ocen zbior z podfolderami 'zywe' i 'atak' "
            f"(domyslnie {FOLDER_PROBEK})."
        ),
    )
    parser.add_argument(
        "--prog",
        type=float,
        default=DOMYSLNY_PROG,
        metavar="P",
        help=f"Prog decyzji 0-1 (domyslnie {DOMYSLNY_PROG}).",
    )
    parser.add_argument(
        "--n-bootstrap",
        type=int,
        default=400,
        metavar="N",
        help="Liczba losowan bootstrap do przedzialow ufnosci (min. 50).",
    )
    parser.add_argument(
        "--bez-zapisu",
        action="store_true",
        help="Nie zapisuj raportu JSON ani wykresow (tylko wydruk w konsoli).",
    )
    argumenty = parser.parse_args()

    if not 0.0 <= argumenty.prog <= 1.0:
        parser.error("--prog musi byc w zakresie 0-1.")
    if argumenty.n_bootstrap < 50:
        parser.error("--n-bootstrap musi byc co najmniej 50.")
    return argumenty


def _wypisz_ocena(zdjecie: Path, ocena: dict) -> None:
    cechy = ocena["cechy"]
    podejrzenia = ocena["podejrzenia"]
    decyzja = "ZYWA" if ocena["zywa"] else "PODEJRZANA"

    print()
    print(f"[wynik] Zdjecie: {zdjecie}")
    print(f"[wynik] Wynik zycia: {ocena['wynik']:.3f} (prog {ocena['prog']:.2f})")
    print(f"[wynik] Decyzja: {decyzja} (czas {ocena['czas_ms']} ms)")
    print(
        "[cechy] ostrosc={ostrosc:.1f}  szczegoly={szczegoly:.4f}  "
        "piki={piki:.2f}  piki_max={piki_max:.2f}  "
        "nasycenie={nasycenie:.3f}  kontrast={kontrast:.1f}".format(**cechy)
    )
    print(
        "[cechy] podejrzenie rozmycia={rozmycie:.2f}  "
        "podejrzenie siatki={siatka:.2f}".format(**podejrzenia)
    )
    for powod in ocena["powody"]:
        print(f"[powod] {powod}")


def _ocen_zdjecie(sciezka: Path, prog: float) -> None:
    obraz = wczytaj_obraz(sciezka)
    if obraz is None:
        raise SystemExit(f"[blad] Nie mozna wczytac zdjecia: {sciezka}")

    # Dla duzych zdjec najpierw wycinamy najwieksza twarz - inaczej tlo
    # (np. monitor za osoba) zaburzyloby cechy obrazu.
    detektor = None
    if max(obraz.shape[:2]) > 320:
        from common.face_detector import DetektorTwarzy

        detektor = DetektorTwarzy()

    try:
        ocena = ocen_zycie(wycinek_twarzy(obraz, detektor), prog)
    except ValueError as blad:
        raise SystemExit(f"[blad] {blad}") from blad

    _wypisz_ocena(sciezka, ocena)


def _wypisz_metryki(raport: dict) -> None:
    metryki = raport["metryki"]
    ci = metryki.get("przedzialy_ufnosci") or {}
    ci_metryk = ci.get("metryki") or {}

    def przedzial(klucz: str) -> str:
        wartosc = ci_metryk.get(klucz)
        if not wartosc:
            return ""
        return f"  (CI {wartosc[0]:.3f}-{wartosc[1]:.3f})"

    print()
    print("[dane] " + ", ".join(
        f"{klasa}={raport['dane'][klasa]}" for klasa in ("zywe", "atak")
    ) + f", razem={raport['dane']['razem']}")
    print(f"[metryki] prog decyzji: {metryki['prog']:.2f}")
    print(f"[metryki] accuracy: {metryki['accuracy']:.3f}{przedzial('accuracy')}")
    print(
        f"[metryki] FAR (ataki przepuszczone): {metryki['far']:.3f}"
        f"{przedzial('far')}  "
        f"({metryki['zaakceptowane_ataki']}/{metryki['liczba_atakow']})"
    )
    print(
        f"[metryki] FRR (zywe odrzucone):     {metryki['frr']:.3f}"
        f"{przedzial('frr')}  "
        f"({metryki['odrzucone_zywe']}/{metryki['liczba_zywych']})"
    )
    if metryki["eer"] is not None:
        print(f"[metryki] EER: {metryki['eer']:.3f}  (przy progu {metryki['prog_eer']:.2f})")
    if metryki["auc"] is not None:
        print(f"[metryki] AUC: {metryki['auc']:.3f}{przedzial('auc')}")

    print("[cechy] srednie wartosci (zywe vs ataki):")
    for nazwa in ("ostrosc", "szczegoly", "piki", "piki_max", "nasycenie", "kontrast"):
        zywe = raport["cechy"]["zywe"][nazwa]
        atak = raport["cechy"]["atak"][nazwa]
        print(
            f"  {nazwa:<10} zywe {zywe['srednia']:9.3f}  atak {atak['srednia']:9.3f}"
        )

    print("[progi] co by bylo przy innym progu (FAR / FRR):")
    for wpis in raport["przebieg_progow"]:
        print(
            f"  prog {wpis['prog']:.2f}  FAR {wpis['far']:.3f}  "
            f"FRR {wpis['frr']:.3f}  accuracy {wpis['accuracy']:.3f}"
        )

    if raport["bledy"]:
        print("[bledy] Najciekawsze pomylki:")
        for wpis in raport["bledy"]:
            print(
                f"  {wpis['typ']:<24} wynik {wpis['wynik']:.3f}  {wpis['plik']}"
            )
    else:
        print("[bledy] Brak pomylek przy tym progu.")

    if raport["ostrzezenia"]:
        print("[uwaga] Ostrzezenia:")
        for ostrzezenie in raport["ostrzezenia"]:
            print(f"  - {ostrzezenie}")

    if raport["dane"]["pominiete"]:
        print(f"[uwaga] Pominiete pliki: {', '.join(raport['dane']['pominiete'])}")


def _ocen_folder(folder: Path, argumenty: argparse.Namespace) -> None:
    print(f"[info] Zbior probek: {folder}")
    liczby = policz_zbior(folder)
    print(
        f"[info] Zywe: {liczby['zywe']}, ataki: {liczby['atak']}, "
        f"razem: {liczby['razem']}"
    )

    ostatni = -1

    def postep(zrobione: int, wszystkie: int) -> None:
        nonlocal ostatni
        procent = int(zrobione * 100 / max(1, wszystkie))
        if procent >= ostatni + 10 or zrobione == wszystkie:
            ostatni = procent - procent % 10
            print(f"[postep] {zrobione}/{wszystkie} ({procent}%)", flush=True)

    try:
        raport = ocen_zbior(
            folder if argumenty.folder else None,
            prog=argumenty.prog,
            zapisz=not argumenty.bez_zapisu,
            n_bootstrap=argumenty.n_bootstrap,
            postep=postep,
        )
    except ValueError as blad:
        raise SystemExit(f"[blad] {blad}") from blad

    _wypisz_metryki(raport)

    print(f"[info] Czas oceny: {raport['czas_s']} s")
    if not argumenty.bez_zapisu:
        print(f"[gotowe] Raport JSON: {PLIK_RAPORTU}")
        for nazwa, plik in (raport.get("wykresy") or {}).items():
            print(f"[gotowe] Wykres ({nazwa}): {FOLDER_RAPORTU / plik}")


def main() -> None:
    argumenty = parsuj_argumenty()

    if argumenty.zdjecie:
        _ocen_zdjecie(Path(argumenty.zdjecie), argumenty.prog)
        return

    folder = Path(argumenty.folder) if argumenty.folder else FOLDER_PROBEK
    if not folder.is_dir():
        raise SystemExit(
            f"[blad] Folder nie istnieje: {folder}\n"
            "Zbierz probki w panelu (zakladka 'Zywa twarz') albo podaj --folder."
        )
    _ocen_folder(folder, argumenty)


if __name__ == "__main__":
    main()
