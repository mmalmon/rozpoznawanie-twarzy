"""Krok 13: fuzja heurystyki i modelu uczonego.

Skrypt laczy dwa sygnaly z wczesniejszych krokow:

  - heurystyke z kroku 10 (ostrosc, piki FFT, ...),
  - model uczony z kroku 12 (14 cech, regresja logistyczna).

Na walidacji szuka wagi, przy ktorej polaczony wynik ma najmniejszy EER,
a potem sprawdza ten wynik na tescie. To pokazuje, ze o polaczeniu metod
decydujemy na danych, ktorych model nie widzial.

Uzycie:
    # demo bez danych osobowych (buduje dane, trenuje model i kalibruje fuzje)
    python 15_fuzja_zycia.py --demo

    # prawdziwe dane: najpierw uruchom trening 14
    python 15_fuzja_zycia.py --kalibruj

    # ocena zapisanej reguly na folderze zywe/atak
    python 15_fuzja_zycia.py --ocen --folder data/liveness

    # pojedyncze zdjecie
    python 15_fuzja_zycia.py --zdjecie twarz.jpg
"""

from __future__ import annotations

# Ta linijka MUSI byc pierwszym kodem wykonywalnym w tym pliku - patrz
# szczegolowe wyjasnienie w common/uruchom_w_venv.py.
from common.uruchom_w_venv import przelacz_na_venv_jesli_trzeba

przelacz_na_venv_jesli_trzeba()

import argparse
from pathlib import Path

import numpy as np

from common.fuzja_zycia import (
    FOLDER_FUZJI,
    PLIK_RAPORTU,
    PLIK_REGULY,
    kalibruj,
    ocen_fuzje,
    status_reguly,
    wczytaj_regule,
)
from common.imgio import wczytaj_obraz
from common.liveness import DOMYSLNY_PROG, FOLDER_PROBEK, KLASY, ROZSZERZENIA
from common.uczony_antyspoofing import (
    FOLDER_DEMO,
    PLIK_MODELU,
    BrakDanych,
    BrakModeluUczonego,
    metryki_binarne,
    przygotuj_dane_demo,
    trenuj,
    wczytaj_model,
)


def _ascii(tekst: str) -> str:
    """Zamienia polskie litery na ASCII - konsola Windows bywa zawodna."""
    mapa = str.maketrans(
        "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ",
        "acelnoszzACELNOSZZ",
    )
    return str(tekst).translate(mapa)


def parsuj_argumenty() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Fuzja heurystyki i modelu uczonego (krok 13)."
    )
    tryb = parser.add_mutually_exclusive_group(required=True)
    tryb.add_argument(
        "--kalibruj",
        action="store_true",
        help="Kalibruj fuzje na prawdziwych probkach z data/liveness.",
    )
    tryb.add_argument(
        "--demo",
        action="store_true",
        help="Zbuduj dane demo, wytrenuj model i skalibruj fuzje.",
    )
    tryb.add_argument(
        "--ocen",
        action="store_true",
        help="Ocen zapisana regule na folderze ze zdjeciami.",
    )
    tryb.add_argument(
        "--zdjecie",
        metavar="PLIK",
        help="Ocen pojedyncze zdjecie zapisana regula.",
    )
    tryb.add_argument(
        "--status",
        action="store_true",
        help="Pokaz status zapisanej reguly fuzji.",
    )
    parser.add_argument(
        "--folder",
        metavar="KATALOG",
        help="Folder probek (zywe/atak) albo zdjec do oceny.",
    )
    parser.add_argument(
        "--model",
        metavar="PLIK",
        default=None,
        help=f"Sciezka modelu uczonego (domyslnie {PLIK_MODELU}).",
    )
    parser.add_argument(
        "--regula",
        metavar="PLIK",
        default=None,
        help=f"Sciezka reguly fuzji (domyslnie {PLIK_REGULY}).",
    )
    parser.add_argument(
        "--wyjscie",
        metavar="KATALOG",
        default=None,
        help="Folder zapisu reguly i raportu (domyslnie models/fuzja_zycia).",
    )
    parser.add_argument(
        "--prog",
        type=float,
        default=None,
        metavar="P",
        help="Prog decyzyjny 0-1 (domyslnie prog z reguly).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        metavar="N",
        help="Ziarno podzialu, gdy model nie zapisal grup (domyslnie 42).",
    )
    parser.add_argument(
        "--n-bootstrap",
        type=int,
        default=200,
        metavar="N",
        help="Prob bootstrap dla przedzialow ufnosci (domyslnie 200).",
    )
    parser.add_argument(
        "--maks-grup",
        type=int,
        default=None,
        metavar="N",
        help="Limit zrodel w trybie demo (domyslnie 120).",
    )
    parser.add_argument(
        "--odswiez",
        action="store_true",
        help="Przebuduj zbior demo od zera.",
    )
    parser.add_argument(
        "--bez-zapisu",
        action="store_true",
        help="Nie zapisuj reguly ani raportu fuzji.",
    )
    parser.add_argument(
        "--postep",
        action="store_true",
        help="Wysylaj maszynowe linie [postep] dla panelu GUI.",
    )
    argumenty = parser.parse_args()

    if argumenty.prog is not None and not 0.0 <= argumenty.prog <= 1.0:
        parser.error("--prog musi byc w zakresie 0-1.")
    if argumenty.n_bootstrap < 50:
        parser.error("--n-bootstrap musi byc co najmniej 50.")
    return argumenty


def _postep_demo():
    def raportuj(zrobione: int, wszystkie: int) -> None:
        print(f"[postep-start] demo {wszystkie}", flush=True)
        print(f"[postep] demo {zrobione}", flush=True)

    return raportuj


def _postep_treningu():
    def raportuj(etap: str, zrobione: int, wszystkie: int) -> None:
        print(f"[postep-start] {etap} {wszystkie}", flush=True)
        print(f"[postep] {etap} {zrobione}", flush=True)

    return raportuj


def _postep_cech():
    def raportuj(zrobione: int, wszystkie: int) -> None:
        print(f"[postep-start] cechy {wszystkie}", flush=True)
        print(f"[postep] cechy {zrobione}", flush=True)

    return raportuj


def _wypisz_raport(raport: dict) -> None:
    dane = raport["dane"]
    metryki = raport["metryki_test"]
    ci = metryki.get("przedzialy_ufnosci") or {}

    def przedzial(klucz: str) -> str:
        wartosc = ci.get(klucz)
        if not wartosc:
            return ""
        return f"  (CI {wartosc[0]:.3f}-{wartosc[1]:.3f})"

    print()
    print(
        f"[dane] zywe={dane['zywe']}, ataki={dane['atak']}, "
        f"train={dane['train']}, val={dane['val']}, test={dane['test']}"
    )
    print(
        f"[fuzja] waga heurystyki={raport['waga_heurystyki']:.2f}, "
        f"waga modelu={raport['waga_uczonego']:.2f}, "
        f"prog={raport['prog']:.2f}"
    )
    print(f"[metryki] accuracy: {metryki['accuracy']:.3f}{przedzial('accuracy')}")
    print(
        f"[metryki] FAR: {metryki['far']:.3f}{przedzial('far')}  "
        f"({metryki['zaakceptowane_ataki']}/{metryki['liczba_atakow']})"
    )
    print(
        f"[metryki] FRR: {metryki['frr']:.3f}{przedzial('frr')}  "
        f"({metryki['odrzucone_zywe']}/{metryki['liczba_zywych']})"
    )
    if metryki["eer"] is not None:
        print(f"[metryki] EER: {metryki['eer']:.3f}")
    if metryki["auc"] is not None:
        print(f"[metryki] AUC: {metryki['auc']:.3f}{przedzial('auc')}")

    print()
    print("[porownanie] ten sam zbior testowy:")
    for wpis in raport["porownanie_regul"]:
        print(
            f"  {wpis['regula']:<12} accuracy {wpis['accuracy']:.3f}  "
            f"FAR {wpis['far']:.3f}  FRR {wpis['frr']:.3f}  "
            f"AUC {wpis['auc'] if wpis['auc'] is not None else '-'}"
        )

    korelacja = raport["korelacja"]
    print()
    print(f"[korelacja] Pearson: {korelacja['pearson']}")
    print(f"[korelacja] {_ascii(korelacja['interpretacja'])}")

    if raport["ostrzezenia"]:
        print("[uwaga]")
        for ostrzezenie in raport["ostrzezenia"]:
            print(f"  - {_ascii(ostrzezenie)}")
    else:
        print("[ok] Bez ostrzezen.")


def _przygotuj_demo(argumenty: argparse.Namespace) -> tuple[Path, Path, Path]:
    folder = Path(argumenty.folder) if argumenty.folder else FOLDER_DEMO
    cel = Path(argumenty.wyjscie) if argumenty.wyjscie else FOLDER_FUZJI / "demo"

    print(f"[info] Buduje zbior demo w: {folder}")
    stan = przygotuj_dane_demo(
        folder=folder,
        maks_grup=argumenty.maks_grup or 120,
        seed=argumenty.seed,
        odswiez=argumenty.odswiez,
        postep=_postep_demo() if argumenty.postep else None,
    )
    print(
        f"[info] Demo gotowe: zywe={stan['zywe']}, ataki={stan['atak']}, "
        f"grupy={stan.get('grupy', '?')}"
    )

    print("[info] Trenuje model demo (osobny folder, bez nadpisywania modelu realnego)...")
    trenuj(
        folder=folder,
        seed=argumenty.seed,
        n_bootstrap=min(50, argumenty.n_bootstrap),
        zapisz=True,
        zrodlo="demo",
        folder_modelu=cel,
        postep=_postep_treningu() if argumenty.postep else None,
    )
    return folder, cel / PLIK_MODELU.name, cel


def _kalibruj_demo(argumenty: argparse.Namespace) -> int:
    folder, model_path, cel = _przygotuj_demo(argumenty)
    raport = kalibruj(
        folder=folder,
        model_sciezka=model_path,
        seed=argumenty.seed,
        n_bootstrap=argumenty.n_bootstrap,
        zapisz=not argumenty.bez_zapisu,
        postep=_postep_cech() if argumenty.postep else None,
        zrodlo="demo",
        folder_wyjscia=cel,
    )
    if argumenty.postep:
        print("[postep-start] kalibracja 1", flush=True)
        print("[postep] kalibracja 1", flush=True)
    _wypisz_raport(raport)
    print()
    if not argumenty.bez_zapisu:
        print(f"[gotowe] Regula fuzji: {cel / PLIK_REGULY.name}")
        print(f"[gotowe] Raport fuzji: {cel / PLIK_RAPORTU.name}")
    return 0


def _kalibruj_realne(argumenty: argparse.Namespace) -> int:
    folder = Path(argumenty.folder) if argumenty.folder else FOLDER_PROBEK
    model_path = Path(argumenty.model) if argumenty.model else PLIK_MODELU
    if not model_path.is_file():
        raise SystemExit(
            "[blad] Brak modelu uczonego. Najpierw uruchom: "
            "python 14_uczony_antyspoofing.py --trening"
        )
    cel = Path(argumenty.wyjscie) if argumenty.wyjscie else FOLDER_FUZJI
    raport = kalibruj(
        folder=folder,
        model_sciezka=model_path,
        seed=argumenty.seed,
        n_bootstrap=argumenty.n_bootstrap,
        zapisz=not argumenty.bez_zapisu,
        postep=_postep_cech() if argumenty.postep else None,
        zrodlo="real",
        folder_wyjscia=cel,
    )
    if argumenty.postep:
        print("[postep-start] kalibracja 1", flush=True)
        print("[postep] kalibracja 1", flush=True)
    _wypisz_raport(raport)
    print()
    if not argumenty.bez_zapisu:
        print(f"[gotowe] Regula fuzji: {cel / PLIK_REGULY.name}")
        print(f"[gotowe] Raport fuzji: {cel / PLIK_RAPORTU.name}")
    return 0


def _ocen_zdjecie(sciezka: Path, argumenty: argparse.Namespace) -> int:
    model_sciezka = Path(argumenty.model) if argumenty.model else None
    regula_sciezka = Path(argumenty.regula) if argumenty.regula else None
    try:
        model = wczytaj_model(model_sciezka)
        regula = wczytaj_regule(regula_sciezka)
    except BrakModeluUczonego as blad:
        raise SystemExit(f"[blad] {blad}") from blad

    obraz = wczytaj_obraz(sciezka)
    if obraz is None:
        raise SystemExit(f"[blad] Nie mozna wczytac zdjecia: {sciezka}")
    if max(obraz.shape[:2]) > 320:
        from common.face_detector import DetektorTwarzy
        from common.liveness import wycinek_twarzy

        obraz = wycinek_twarzy(obraz, DetektorTwarzy())

    try:
        ocena = ocen_fuzje(obraz, model=model, regula=regula, prog=argumenty.prog)
    except ValueError as blad:
        raise SystemExit(f"[blad] {blad}") from blad

    print(f"[wynik] Zdjecie: {sciezka}")
    print(
        f"[wynik] Fuzja: {ocena['wynik']:.3f} (prog {ocena['prog']:.2f}) "
        f"-> {ocena['decyzja']}"
    )
    print(
        f"[skladniki] heurystyka={ocena['skladniki']['heurystyka']:.3f}  "
        f"model={ocena['skladniki']['uczony']:.3f}  "
        f"waga heurystyki={ocena['waga_heurystyki']:.2f}"
    )
    return 0


def _ocen_folder(folder: Path, argumenty: argparse.Namespace) -> int:
    if not folder.is_dir():
        raise SystemExit(f"[blad] Folder nie istnieje: {folder}")

    model_sciezka = Path(argumenty.model) if argumenty.model else None
    regula_sciezka = Path(argumenty.regula) if argumenty.regula else None
    try:
        model = wczytaj_model(model_sciezka)
        regula = wczytaj_regule(regula_sciezka)
    except BrakModeluUczonego as blad:
        raise SystemExit(f"[blad] {blad}") from blad

    podfoldery = {klasa: folder / klasa for klasa in KLASY}
    ma_klasy = all(katalog.is_dir() for katalog in podfoldery.values())

    if ma_klasy:
        wyniki = {klasa: [] for klasa in KLASY}
        for klasa, katalog in podfoldery.items():
            for plik in sorted(katalog.iterdir()):
                if not plik.is_file() or plik.suffix.lower() not in ROZSZERZENIA:
                    continue
                obraz = wczytaj_obraz(plik)
                if obraz is None:
                    continue
                try:
                    ocena = ocen_fuzje(
                        obraz,
                        model=model,
                        regula=regula,
                        prog=argumenty.prog,
                    )
                except ValueError:
                    continue
                wyniki[klasa].append(ocena["wynik"])
        if not wyniki["zywe"] or not wyniki["atak"]:
            raise SystemExit(
                "[blad] Potrzebne sa zdjecia w obu podfolderach: zywe i atak."
            )

        prog = float(argumenty.prog if argumenty.prog is not None else regula["prog"])
        y = np.asarray(
            [1] * len(wyniki["zywe"]) + [0] * len(wyniki["atak"]),
            dtype=int,
        )
        scores = np.asarray(wyniki["zywe"] + wyniki["atak"], dtype=float)
        metryki = metryki_binarne(
            y,
            scores,
            prog,
            n_bootstrap=argumenty.n_bootstrap,
        )
        print(f"[info] Regula: {regula_sciezka or PLIK_REGULY}")
        print(f"[info] Prog: {prog:.2f}")
        print(
            f"[wynik] Zywe: {len(wyniki['zywe'])} probek, "
            f"ataki: {len(wyniki['atak'])} probek"
        )
        print(
            f"[metryki] accuracy={metryki['accuracy']:.3f}  "
            f"FAR={metryki['far']:.3f}  FRR={metryki['frr']:.3f}  "
            f"AUC={metryki['auc'] if metryki['auc'] is not None else '-'}"
        )
        return 0

    pliki = sorted(
        plik
        for plik in folder.iterdir()
        if plik.is_file() and plik.suffix.lower() in ROZSZERZENIA
    )
    if not pliki:
        raise SystemExit(f"[blad] Brak zdjec w folderze: {folder}")
    print(f"[info] Regula: {regula_sciezka or PLIK_REGULY}")
    for plik in pliki:
        obraz = wczytaj_obraz(plik)
        if obraz is None:
            continue
        try:
            ocena = ocen_fuzje(obraz, model=model, regula=regula, prog=argumenty.prog)
        except ValueError:
            continue
        print(
            f"[wynik] {plik.name:<32} {ocena['wynik']:.3f}  "
            f"({ocena['skladniki']['heurystyka']:.3f} + "
            f"{ocena['skladniki']['uczony']:.3f})  {ocena['decyzja']}"
        )
    return 0


def _pokaz_status(sciezka: Path | None = None) -> int:
    status = status_reguly(sciezka)
    print(f"[status] Dostepna: {'tak' if status['dostepny'] else 'nie'}")
    print(f"[status] Plik: {_ascii(status['sciezka'])}")
    if not status["dostepny"]:
        print(f"[status] {_ascii(status['komunikat'])}")
        return 1
    print(
        f"[status] Waga heurystyki={status['waga_heurystyki']:.2f}, "
        f"prog={status['prog']:.2f}, zrodlo={status['zrodlo']}"
    )
    metryki = status.get("metryki_test") or {}
    if metryki:
        print(
            f"[status] accuracy={metryki.get('accuracy')}  "
            f"FAR={metryki.get('far')}  FRR={metryki.get('frr')}"
        )
    return 0


def main() -> None:
    argumenty = parsuj_argumenty()

    if argumenty.status:
        sciezka = Path(argumenty.regula) if argumenty.regula else None
        raise SystemExit(_pokaz_status(sciezka))
    if argumenty.zdjecie:
        raise SystemExit(_ocen_zdjecie(Path(argumenty.zdjecie), argumenty))
    if argumenty.ocen:
        folder = Path(argumenty.folder) if argumenty.folder else FOLDER_PROBEK
        raise SystemExit(_ocen_folder(folder, argumenty))
    if argumenty.demo:
        raise SystemExit(_kalibruj_demo(argumenty))
    raise SystemExit(_kalibruj_realne(argumenty))


if __name__ == "__main__":
    main()
