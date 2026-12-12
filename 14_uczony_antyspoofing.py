"""Krok 12: Uczony antyspoofing - model uczy sie na przykladach.

DLA UCZNIOW - dlaczego po heurystyce (krok 10) trenujemy jeszcze model?

Heurystyka mowi: "wydruk jest rozmyty, ekran zostawia siatke". To prawda,
ale reguly i progi ktos wybral recznie. Uczony model dostaje przyklady obu
klas i sam dobiera wagi cech. Ten skrypt uczy regresje logistyczna - prosty,
czytelny klasyfikator, ktorego wspolczynniki mozna obejrzec na wykresie.

Skrypt przechodzi caly proces uczenia:
  1. dzieli dane CALYMI GRUPAMI (warianty jednego zdjecia razem),
  2. liczy cechy i augmentuje tylko zbior treningowy,
  3. uczy model i wybiera prog na walidacji,
  4. mierzy wynik na tescie i porownuje z heurystyka z kroku 10.

Uzycie:
    # trening na wlasnych probkach z data/liveness
    python 14_uczony_antyspoofing.py --trening

    # brak probek? zbuduj jawnie oznaczony zbior demo i trenuj
    python 14_uczony_antyspoofing.py --demo

    # ocena zapisanego modelu na folderze ze zdjeciami
    python 14_uczony_antyspoofing.py --ocen --folder data/liveness

    # szybki trening na presecie (pojedyncze flagi nadpisuja preset)
    python 14_uczony_antyspoofing.py --demo --preset szybki --iteracje 300

    # pojedyncze zdjecie
    python 14_uczony_antyspoofing.py --zdjecie twarz.jpg

UWAGA: tryb --demo tworzy syntetyczne ataki (wydruk/ekran) z gotowych zdjec.
To pozwala przejsc caly proces bez danych osobowych, ale NIE jest dowodem
skutecznosci w prawdziwym swiecie. Prawdziwe wnioski wymagaja probek
zebranych kamera w panelu (zakladka "Zywa twarz").
"""

from __future__ import annotations

# Ta linijka MUSI byc pierwszym kodem wykonywalnym w tym pliku - patrz
# szczegolowe wyjasnienie w common/uruchom_w_venv.py.
from common.uruchom_w_venv import przelacz_na_venv_jesli_trzeba

przelacz_na_venv_jesli_trzeba()

import argparse
from pathlib import Path

import numpy as np

from common.imgio import wczytaj_obraz
from common.liveness import FOLDER_PROBEK, KLASY, ROZSZERZENIA, ocen_zycie
from common.ustawienia_antyspoofingu import PRESETY_ANTYSPOOFINGU, zbuduj_ustawienia
from common.uczony_antyspoofing import (
    DOMYSLNA_ALFA,
    DOMYSLNA_AUGMENTACJA,
    DOMYSLNE_ITERACJE,
    DOMYSLNE_TEMPO,
    DOMYSLNY_SEED,
    FOLDER_DEMO,
    FOLDER_MODELU,
    PLIK_MODELU,
    PLIK_RAPORTU,
    BrakDanych,
    BrakModeluUczonego,
    audyt_zbioru,
    ocen_zycie_uczony,
    policz_probki,
    przygotuj_dane_demo,
    trenuj,
    wczytaj_model,
    zapisz_model,
)


def parsuj_argumenty(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Uczony antyspoofing: trening i ocena modelu zywej twarzy."
    )
    tryb = parser.add_mutually_exclusive_group(required=True)
    tryb.add_argument(
        "--trening",
        action="store_true",
        help="Trenuj model na probkach z data/liveness.",
    )
    tryb.add_argument(
        "--demo",
        action="store_true",
        help="Zbuduj syntetyczny zbior demo i trenuj (bez danych osobowych).",
    )
    tryb.add_argument(
        "--ocen",
        action="store_true",
        help="Ocen zapisany model na folderze ze zdjeciami.",
    )
    tryb.add_argument(
        "--zdjecie",
        metavar="PLIK",
        help="Ocen pojedyncze zdjecie zapisanym modelem.",
    )
    tryb.add_argument(
        "--sprawdz",
        action="store_true",
        help="Sprawdz zbior probek: liczby, grupy, duplikaty i ostrzezenia.",
    )
    parser.add_argument(
        "--folder",
        metavar="KATALOG",
        help="Folder probek (zywe/atak) albo folder zdjec do oceny.",
    )
    parser.add_argument(
        "--model",
        metavar="PLIK",
        default=None,
        help=f"Sciezka modelu (domyslnie {PLIK_MODELU}).",
    )
    parser.add_argument(
        "--prog",
        type=float,
        default=None,
        metavar="P",
        help="Prog decyzyjny 0-1 (domyslnie prog zapisany w modelu).",
    )
    parser.add_argument(
        "--preset",
        choices=[*PRESETY_ANTYSPOOFINGU, "manual"],
        default=None,
        metavar="NAZWA",
        help=(
            "Gotowy zestaw ustawien treningu "
            f"({', '.join([*PRESETY_ANTYSPOOFINGU, 'manual'])}). "
            "Pojedyncze wartosci ponizej nadpisuja preset. "
            "Bez tej flagi dziala jak dotychczas (preset domyslny/manual)."
        ),
    )
    # Domyslne wartosci (default=None) pozwalaja odroznic "uzytkownik nie podal"
    # od "uzytkownik podal wartosc rowna domyslnej" - dzieki temu preset i
    # reczne nadpisania laczy zbuduj_ustawienia(), a zachowanie bez --preset
    # pozostaje identyczne jak wczesniej.
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        metavar="N",
        help=f"Ziarno losowania podzialu (domyslnie {DOMYSLNY_SEED}).",
    )
    parser.add_argument(
        "--iteracje",
        type=int,
        default=None,
        metavar="N",
        help=f"Liczba krokow gradientu (domyslnie {DOMYSLNE_ITERACJE}).",
    )
    parser.add_argument(
        "--alfa",
        type=float,
        default=None,
        metavar="A",
        help=f"Regularyzacja L2 (domyslnie {DOMYSLNA_ALFA}).",
    )
    parser.add_argument(
        "--tempo",
        type=float,
        default=None,
        metavar="T",
        help=(
            "Tempo uczenia (wielkosc kroku gradientu, "
            f"domyslnie {DOMYSLNE_TEMPO})."
        ),
    )
    parser.add_argument(
        "--augmentacja",
        type=int,
        default=None,
        metavar="N",
        help=(
            "Ile dodatkowych wariantow na zdjecie treningowe "
            f"(domyslnie {DOMYSLNA_AUGMENTACJA})."
        ),
    )
    parser.add_argument(
        "--n-bootstrap",
        type=int,
        default=None,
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
        help="Nie zapisuj modelu ani raportu (tylko pokaz wynik).",
    )
    parser.add_argument(
        "--postep",
        action="store_true",
        help="Wysylaj maszynowe linie [postep] dla panelu GUI.",
    )
    argumenty = parser.parse_args(argv)

    if argumenty.prog is not None and not 0.0 <= argumenty.prog <= 1.0:
        parser.error("--prog musi byc w zakresie 0-1.")

    # Preset (albo "manual", gdy --preset nie podano) + reczne nadpisania.
    # Bez --preset i bez flag recznych daje to dokladnie dotychczasowe
    # wartosci domyslne, wiec stare komendy dzialaja bez zmian.
    nadpisania = {
        nazwa: wartosc
        for nazwa, wartosc in {
            "seed": argumenty.seed,
            "iteracje": argumenty.iteracje,
            "alfa": argumenty.alfa,
            "tempo": argumenty.tempo,
            "augmentacja": argumenty.augmentacja,
            "n_bootstrap": argumenty.n_bootstrap,
        }.items()
        if wartosc is not None
    }
    try:
        ustawienia = zbuduj_ustawienia(argumenty.preset or "manual", nadpisania)
    except ValueError as blad:
        parser.error(str(blad))
    argumenty.seed = ustawienia.seed
    argumenty.iteracje = ustawienia.iteracje
    argumenty.alfa = ustawienia.alfa
    argumenty.tempo = ustawienia.tempo
    argumenty.augmentacja = ustawienia.augmentacja
    argumenty.n_bootstrap = ustawienia.n_bootstrap
    return argumenty


def _postep_demo():
    """Postęp budowy zbioru demo: funkcja dwuargumentowa dla generatora."""

    def raportuj(zrobione: int, wszystkie: int) -> None:
        print(f"[postep-start] demo {wszystkie}", flush=True)
        print(f"[postep] demo {zrobione}", flush=True)

    return raportuj


def _postep_treningu():
    """Postęp treningu: funkcja (etap, zrobione, wszystkie) dla ``trenuj``."""

    def raportuj(etap: str, zrobione: int, wszystkie: int) -> None:
        print(f"[postep-start] {etap} {wszystkie}", flush=True)
        print(f"[postep] {etap} {zrobione}", flush=True)

    return raportuj


def _wypisz_metryki(raport: dict) -> None:
    metryki = raport["metryki_test"]
    ci = (metryki.get("przedzialy_ufnosci") or {})

    def przedzial(klucz: str) -> str:
        wartosc = ci.get(klucz)
        if not wartosc:
            return ""
        return f"  (CI {wartosc[0]:.3f}-{wartosc[1]:.3f})"

    dane = raport["dane"]
    print()
    print(
        f"[dane] zywe={dane['zywe']}, ataki={dane['atak']}, "
        f"grupy={dane['grupy']}, zrodlo={raport['zrodlo']}"
    )
    for nazwa, czesc in dane["podzial"].items():
        print(
            f"[dane] {nazwa:<5} probki={czesc['probki']:<4} "
            f"zywe={czesc['zywe']:<4} ataki={czesc['atak']}"
        )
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
        print(
            f"[metryki] EER: {metryki['eer']:.3f}  "
            f"(przy progu {metryki['prog_eer']:.2f})"
        )
    if metryki["auc"] is not None:
        print(f"[metryki] AUC: {metryki['auc']:.3f}{przedzial('auc')}")

    heur = raport.get("metryki_heurystyka_test")
    if heur:
        print()
        print("[porownanie] ten sam zbior testowy:")
        print(
            f"  model     accuracy {heur_wartosc(metryki, 'accuracy')}  "
            f"FAR {heur_wartosc(metryki, 'far')}  "
            f"FRR {heur_wartosc(metryki, 'frr')}"
        )
        print(
            f"  heurystyka accuracy {heur_wartosc(heur, 'accuracy')}  "
            f"FAR {heur_wartosc(heur, 'far')}  "
            f"FRR {heur_wartosc(heur, 'frr')}"
        )

    print()
    print("[cechy] najwazniejsze wagi (dodatnia = zywa, ujemna = atak):")
    for wpis in raport["wspolczynniki"][:6]:
        print(f"  {wpis['cecha']:<10} {wpis['waga']:+.4f}")

    if raport["bledy"]:
        print("[bledy] Najciekawsze pomylki na tescie:")
        for wpis in raport["bledy"]:
            print(
                f"  {wpis['typ']:<24} wynik {wpis['wynik']:.3f}  {wpis['plik']}"
            )
    else:
        print("[bledy] Brak pomylek przy tym progu.")

    if raport["ostrzezenia"]:
        print("[uwaga] Ostrzezenia:")
        for ostrzezenie in raport["ostrzezenia"]:
            print(f"  - {_ascii(ostrzezenie)}")


def heur_wartosc(metryki: dict, klucz: str) -> str:
    wartosc = metryki.get(klucz)
    return f"{wartosc:.3f}" if isinstance(wartosc, (int, float)) else "-"


def _uruchom_trening(argumenty: argparse.Namespace, demo: bool) -> int:
    folder = Path(argumenty.folder) if argumenty.folder else None

    if demo:
        cel = folder or FOLDER_DEMO
        print(f"[info] Buduje zbior demo w: {cel}")
        postep = _postep_demo() if argumenty.postep else None
        try:
            stan = przygotuj_dane_demo(
                folder=cel,
                maks_grup=argumenty.maks_grup or 120,
                seed=argumenty.seed,
                odswiez=argumenty.odswiez,
                postep=postep,
            )
        except BrakDanych as blad:
            raise SystemExit(f"[blad] {blad}") from blad
        print(
            f"[info] Demo gotowe: zywe={stan['zywe']}, ataki={stan['atak']}, "
            f"grupy={stan.get('grupy', '?')}"
        )
        folder = cel

    baza = folder or FOLDER_PROBEK
    liczby = policz_probki(baza)
    print(
        f"[info] Probki: {baza} -> zywe={liczby['zywe']}, "
        f"ataki={liczby['atak']}, razem={liczby['razem']}"
    )
    if not liczby["gotowe"]:
        raise SystemExit(
            "[blad] Brak probek obu klas. Zbierz je w panelu (Zywa twarz) "
            "albo uruchom: python 14_uczony_antyspoofing.py --demo"
        )

    postep = _postep_treningu() if argumenty.postep else None
    try:
        raport = trenuj(
            folder=baza,
            seed=argumenty.seed,
            alfa=argumenty.alfa,
            iteracje=argumenty.iteracje,
            tempo=argumenty.tempo,
            augmentacja=argumenty.augmentacja,
            n_bootstrap=argumenty.n_bootstrap,
            zapisz=not argumenty.bez_zapisu,
            zrodlo="demo" if demo else "real",
            postep=postep,
        )
    except (BrakDanych, ValueError) as blad:
        raise SystemExit(f"[blad] {blad}") from blad

    _wypisz_metryki(raport)
    print()
    print(f"[info] Czas: {raport['czas_s']} s")
    if not argumenty.bez_zapisu:
        print(f"[gotowe] Model JSON: {PLIK_MODELU}")
        print(f"[gotowe] Raport JSON: {PLIK_RAPORTU}")
        for nazwa, plik in (raport.get("wykresy") or {}).items():
            print(f"[gotowe] Wykres ({nazwa}): {FOLDER_MODELU / plik}")
    return 0


def _ocen_zdjecie(sciezka: Path, argumenty: argparse.Namespace) -> int:
    model_sciezka = Path(argumenty.model) if argumenty.model else None
    try:
        model = wczytaj_model(model_sciezka)
    except BrakModeluUczonego as blad:
        raise SystemExit(f"[blad] {blad}") from blad

    obraz = wczytaj_obraz(sciezka)
    if obraz is None:
        raise SystemExit(f"[blad] Nie mozna wczytac zdjecia: {sciezka}")

    # Dla duzych zdjec wycinamy najwieksza twarz, zeby tlo nie zaburzalo cech.
    if max(obraz.shape[:2]) > 320:
        from common.face_detector import DetektorTwarzy
        from common.liveness import wycinek_twarzy

        obraz = wycinek_twarzy(obraz, DetektorTwarzy())

    try:
        ocena = ocen_zycie_uczony(obraz, prog=argumenty.prog, model=model)
    except ValueError as blad:
        raise SystemExit(f"[blad] {blad}") from blad

    print(f"[wynik] Zdjecie: {sciezka}")
    print(
        f"[wynik] Model uczony: {ocena['wynik']:.3f} "
        f"(prog {ocena['prog']:.2f})"
    )
    print(f"[wynik] Decyzja: {ocena['decyzja']} (czas {ocena['czas_ms']} ms)")
    print(
        "[cechy] "
        + "  ".join(
            f"{nazwa}={wartosc:.4f}" for nazwa, wartosc in ocena["cechy"].items()
        )
    )

    # Dla porownania ta sama twarz przez heurystyke z kroku 10.
    try:
        heur = ocen_zycie(obraz)
        print(
            f"[porownanie] heurystyka: {heur['wynik']:.3f} "
            f"(prog {heur['prog']:.2f}) -> {heur['decyzja']}"
        )
    except ValueError:
        pass
    return 0


def _ocen_folder(folder: Path, argumenty: argparse.Namespace) -> int:
    if not folder.is_dir():
        raise SystemExit(f"[blad] Folder nie istnieje: {folder}")

    model_sciezka = Path(argumenty.model) if argumenty.model else None
    try:
        model = wczytaj_model(model_sciezka)
    except BrakModeluUczonego as blad:
        raise SystemExit(f"[blad] {blad}") from blad

    # Folder może mieć podfoldery zywe/atak (jak data/liveness) albo być
    # płaskim folderem zdjęć. W drugim przypadku tylko wypisujemy wyniki.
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
                    ocena = ocen_zycie_uczony(obraz, prog=argumenty.prog, model=model)
                except ValueError:
                    continue
                wyniki[klasa].append(ocena["wynik"])
        if not wyniki["zywe"] or not wyniki["atak"]:
            raise SystemExit(
                "[blad] Potrzebne sa zdjecia w obu podfolderach: zywe i atak."
            )

        prog = float(argumenty.prog if argumenty.prog is not None else model["prog"])
        zywe = np.asarray(wyniki["zywe"])
        ataki = np.asarray(wyniki["atak"])
        print(f"[info] Model: {model_sciezka or PLIK_MODELU}")
        print(f"[info] Prog: {prog:.2f}")
        print(
            f"[wynik] Zywe:  {len(zywe)} probek, "
            f"odrzucone {int((zywe < prog).sum())} (FRR {float((zywe < prog).mean()):.3f})"
        )
        print(
            f"[wynik] Ataki: {len(ataki)} probek, "
            f"przepuszczone {int((ataki >= prog).sum())} (FAR {float((ataki >= prog).mean()):.3f})"
        )
        return 0

    pliki = sorted(
        plik
        for plik in folder.iterdir()
        if plik.is_file() and plik.suffix.lower() in ROZSZERZENIA
    )
    if not pliki:
        raise SystemExit(f"[blad] W folderze {folder} nie ma zdjec.")

    print(f"[info] Model: {model_sciezka or PLIK_MODELU}")
    for plik in pliki:
        obraz = wczytaj_obraz(plik)
        if obraz is None:
            continue
        try:
            ocena = ocen_zycie_uczony(obraz, prog=argumenty.prog, model=model)
        except ValueError:
            continue
        print(
            f"[wynik] {plik.name:<32} {ocena['wynik']:.3f}  "
            f"{ocena['decyzja']}"
        )
    return 0


def _ascii(tekst: str) -> str:
    """Zamienia polskie litery na ASCII - konsola Windows bywa zawodna."""
    mapa = str.maketrans(
        "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ",
        "acelnoszzACELNOSZZ",
    )
    return str(tekst).translate(mapa)


def _sprawdz_zbior(argumenty: argparse.Namespace) -> int:
    folder = Path(argumenty.folder) if argumenty.folder else FOLDER_PROBEK
    audyt = audyt_zbioru(folder)

    print(f"[zbior] Folder: {_ascii(audyt['folder'])}")
    print(
        f"[zbior] Zywe: {audyt['zywe']}, ataki: {audyt['atak']}, "
        f"razem: {audyt['razem']}"
    )
    print(
        f"[zbior] Grupy: {audyt['grupy']} "
        f"(mieszane: {audyt['grupy_mieszane']}, "
        f"z nazwa: {audyt['z_grupami']}/{audyt['razem']})"
    )
    print(f"[zbior] Duplikaty: {audyt['duplikaty']}")

    if audyt["grupy_szczegoly"]:
        print("[grupy]")
        for wpis in audyt["grupy_szczegoly"]:
            print(
                f"  {_ascii(wpis['grupa']):<28} zywe={wpis['zywe']:<4} "
                f"atak={wpis['atak']:<4}"
            )

    if audyt["ostrzezenia"]:
        print("[uwaga]")
        for ostrzezenie in audyt["ostrzezenia"]:
            print(f"  - {_ascii(ostrzezenie)}")
    else:
        print("[ok] Zbior wyglada dobrze.")

    gotowe = "tak" if audyt["gotowe_do_treningu"] else "nie"
    print(f"[wynik] Gotowe do treningu: {gotowe}")
    return 0


def main() -> None:
    argumenty = parsuj_argumenty()

    if argumenty.sprawdz:
        raise SystemExit(_sprawdz_zbior(argumenty))

    if argumenty.zdjecie:
        raise SystemExit(_ocen_zdjecie(Path(argumenty.zdjecie), argumenty))

    if argumenty.ocen:
        folder = Path(argumenty.folder) if argumenty.folder else FOLDER_PROBEK
        raise SystemExit(_ocen_folder(folder, argumenty))

    raise SystemExit(_uruchom_trening(argumenty, demo=bool(argumenty.demo)))


if __name__ == "__main__":
    main()
