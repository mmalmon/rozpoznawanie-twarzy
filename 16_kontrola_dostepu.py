"""Krok 14: kontrola dostepu - rozpoznanie + zycie = jedna decyzja.

Skrypt pokazuje, jak zlozyc w calosc trzy elementy wczesniejszych krokow:

  1. rozpoznawanie tozsamosci (kto to jest?),
  2. ocena zycia twarzy (czy to prawdziwa twarz?),
  3. polityka decyzyjna (co zrobic z tymi dwoma sygnalami?).

Najwazniejsza lekcja: samo rozpoznawanie NIE wystarcza. Zdjęcie kolegi
tez zostanie rozpoznane. Dopiero polaczenie tozsamosci z ocena zycia daje
sensowna bramke dostepu.

Uzycie:
    # pokaz polityke, status modeli i audytu
    python 16_kontrola_dostepu.py --status

    # symulacja decyzji bez kamery i bez zdjec (do lekcji)
    python 16_kontrola_dostepu.py --demo

    # ocena pojedynczego zdjecia (wymaga modelu rozpoznawania)
    python 16_kontrola_dostepu.py --zdjecie twarz.jpg --metoda-zycia fuzja

    # ostatnie decyzje zapisane przez panel/CLI
    python 16_kontrola_dostepu.py --audyt --limit 20

    # reczne ustawienie polityki
    python 16_kontrola_dostepu.py --ustaw-polityke --metoda-zycia fuzja \
        --prog-zycia 0.55 --min-podobienstwo 0.5

    # wyczyszczenie audytu (wymaga --tak)
    python 16_kontrola_dostepu.py --wyczysc --tak
"""

from __future__ import annotations

# Ta linijka MUSI byc pierwszym kodem wykonywalnym w tym pliku - patrz
# szczegolowe wyjasnienie w common/uruchom_w_venv.py.
from common.uruchom_w_venv import przelacz_na_venv_jesli_trzeba

przelacz_na_venv_jesli_trzeba()

import argparse
from pathlib import Path

from common.audyt_dostepu import AudytDostepu, PLIK_AUDYTU
from common.fuzja_zycia import status_reguly as status_fuzji
from common.imgio import wczytaj_obraz
from common.kontrola_dostepu import (
    METODY_ZYCIE,
    ODRZUCONY_ATAK,
    ODRZUCONY_NIEPEWNY,
    ODRZUCONY_NIEZNANA,
    PRZYZNANY,
    normalizuj_polityke,
    ocen_zycie_metoda,
    podejmij_decyzje,
    podsumuj_decyzje,
    wczytaj_polityke,
    zapisz_polityke,
)
from common.rozpoznawanie import NAZWA_NIEZNANEJ
from common.uczony_antyspoofing import (
    BrakModeluUczonego,
    status_modelu as status_modelu_uczonego,
    wczytaj_model,
)
from common.fuzja_zycia import wczytaj_regule


def _ascii(tekst: str) -> str:
    """Zamienia polskie litery na ASCII - konsola Windows bywa zawodna."""
    mapa = str.maketrans(
        "ąćęłńóśźżĄĆĘŁŃÓŚŹŻ",
        "acelnoszzACELNOSZZ",
    )
    return str(tekst).translate(mapa)


def _etykieta_ascii(status: str) -> str:
    """Czytelna etykieta bez polskich znakow - tylko do konsoli."""
    return {
        PRZYZNANY: "DOSTEP PRZYZNANY",
        ODRZUCONY_NIEZNANA: "ODMOWA - NIEZNANA OSOBA",
        ODRZUCONY_ATAK: "ODMOWA - PODEJRZANA TWARZ",
        ODRZUCONY_NIEPEWNY: "ODMOWA - NIEPEWNY WYNIK",
    }.get(status, status)


def parsuj_argumenty() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Kontrola dostepu: rozpoznanie + zycie = jedna decyzja (krok 14)."
    )
    tryb = parser.add_mutually_exclusive_group(required=True)
    tryb.add_argument(
        "--status",
        action="store_true",
        help="Pokaz polityke, status modeli zycia i audytu.",
    )
    tryb.add_argument(
        "--demo",
        action="store_true",
        help="Symulacja decyzji na przykladowych liczbach (bez kamery).",
    )
    tryb.add_argument(
        "--zdjecie",
        metavar="PLIK",
        help="Ocen pojedyncze zdjecie: rozpoznanie + zycie + decyzja.",
    )
    tryb.add_argument(
        "--audyt",
        action="store_true",
        help="Pokaz ostatnie decyzje i statystyki audytu.",
    )
    tryb.add_argument(
        "--ustaw-polityke",
        action="store_true",
        help="Zapisz polityke decyzyjna z podanych opcji.",
    )
    tryb.add_argument(
        "--wyczysc",
        action="store_true",
        help="Usun wszystkie wpisy audytu (wymaga --tak).",
    )

    parser.add_argument(
        "--metoda-zycia",
        choices=METODY_ZYCIE,
        default=None,
        help="Metoda oceny zycia (domyslnie z polityki).",
    )
    parser.add_argument(
        "--prog-zycia",
        type=float,
        default=None,
        metavar="P",
        help="Prog oceny zycia 0-1 (domyslnie z polityki).",
    )
    parser.add_argument(
        "--min-podobienstwo",
        type=float,
        default=None,
        metavar="P",
        help="Minimalne podobienstwo do znanej osoby 0-1.",
    )
    zycie = parser.add_mutually_exclusive_group()
    zycie.add_argument(
        "--wymagaj-zycia",
        dest="wymagaj_zycia",
        action="store_true",
        help="Wymagaj zywej twarzy (domyslne).",
    )
    zycie.add_argument(
        "--bez-zycia",
        dest="wymagaj_zycia",
        action="store_false",
        help="Wylacz warunek zycia (tylko do porownania na lekcji).",
    )
    parser.set_defaults(wymagaj_zycia=None)

    parser.add_argument(
        "--model",
        metavar="PLIK",
        default=None,
        help="Sciezka modelu uczonego (domyslnie models/uczony_antyspoofing).",
    )
    parser.add_argument(
        "--regula",
        metavar="PLIK",
        default=None,
        help="Sciezka reguly fuzji (domyslnie models/fuzja_zycia).",
    )
    parser.add_argument(
        "--zapisz-audyt",
        action="store_true",
        help="Zapisz wyliczone decyzje do audytu (demo/zdjecie).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=20,
        metavar="N",
        help="Ile ostatnich wpisow audytu pokazac (domyslnie 20).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        metavar="N",
        help="Ziarno losowania w trybie demo (domyslnie 42).",
    )
    parser.add_argument(
        "--tak",
        action="store_true",
        help="Potwierdzenie dla --wyczysc.",
    )
    argumenty = parser.parse_args()

    for nazwa, wartosc in (
        ("--prog-zycia", argumenty.prog_zycia),
        ("--min-podobienstwo", argumenty.min_podobienstwo),
    ):
        if wartosc is not None and not 0.0 <= wartosc <= 1.0:
            parser.error(f"{nazwa} musi byc w zakresie 0-1.")
    if argumenty.limit < 1:
        parser.error("--limit musi byc co najmniej 1.")
    return argumenty


def _polityka_z_argumentow(argumenty: argparse.Namespace, baza: dict | None = None) -> dict:
    """Laczy zapisana polityke z opcjami podanymi w konsoli."""
    polityka = normalizuj_polityke(baza or wczytaj_polityke())
    if argumenty.metoda_zycia is not None:
        polityka["metoda_zycia"] = argumenty.metoda_zycia
    if argumenty.prog_zycia is not None:
        polityka["prog_zycia"] = argumenty.prog_zycia
    if argumenty.min_podobienstwo is not None:
        polityka["min_podobienstwo"] = argumenty.min_podobienstwo
    if argumenty.wymagaj_zycia is not None:
        polityka["wymagaj_zycia"] = bool(argumenty.wymagaj_zycia)
    return normalizuj_polityke(polityka)


def _wczytaj_modele_zycia(metoda: str, argumenty: argparse.Namespace):
    """Wczytuje tylko te pliki, ktorych naprawde wymaga wybrana metoda."""
    model = None
    regula = None
    if metoda in ("uczony", "fuzja"):
        sciezka_modelu = Path(argumenty.model) if argumenty.model else None
        model = wczytaj_model(sciezka_modelu)
    if metoda == "fuzja":
        sciezka_reguly = Path(argumenty.regula) if argumenty.regula else None
        regula = wczytaj_regule(sciezka_reguly)
    return model, regula


def _pokaz_status(argumenty: argparse.Namespace) -> int:
    polityka = wczytaj_polityke()
    audyt = AudytDostepu()
    status_audytu = audyt.status()
    status_uczony = status_modelu_uczonego()
    status_regula = status_fuzji()

    print("[polityka] Plik: models/kontrola_dostepu/polityka.json")
    print(
        f"[polityka] Wymagaj zycia: "
        f"{'tak' if polityka['wymagaj_zycia'] else 'nie'}"
    )
    print(f"[polityka] Metoda zycia: {polityka['metoda_zycia']}")
    print(f"[polityka] Prog zycia: {polityka['prog_zycia']:.2f}")
    print(
        f"[polityka] Minimalne podobienstwo: "
        f"{polityka['min_podobienstwo']:.2f}"
    )
    print()
    print(
        f"[model] Uczony: {'dostepny' if status_uczony.get('dostepny') else 'brak'}"
    )
    if not status_uczony.get("dostepny"):
        print(f"[model] {_ascii(status_uczony.get('komunikat', ''))}")
    print(
        f"[fuzja] Regula: {'dostepna' if status_regula.get('dostepny') else 'brak'}"
    )
    if not status_regula.get("dostepny"):
        print(f"[fuzja] {_ascii(status_regula.get('komunikat', ''))}")
    print()
    print(f"[audyt] Plik: {status_audytu['plik']}")
    print(
        f"[audyt] Wpisy: {status_audytu['liczba_wpisow']} "
        f"(dzisiaj: {status_audytu['liczba_dzis']})"
    )
    statystyki = status_audytu["statystyki_dzis"]
    print(
        f"[audyt] Dzisiaj: przyznane={statystyki['przyznane']}, "
        f"nieznana={statystyki['odrzucone_nieznana']}, "
        f"atak={statystyki['odrzucone_atak']}, "
        f"niepewne={statystyki['odrzucone_niepewne']}"
    )
    if status_audytu.get("blad"):
        print(f"[audyt] Blad: {_ascii(status_audytu['blad'])}")
    return 0


def _demo(argumenty: argparse.Namespace) -> int:
    """Symulacja decyzji na liczbach - bez kamery, zdjec i modeli.

    Pokazujemy ten sam zestaw przypadkow w dwoch politykach:
      - "tylko rozpoznawanie" (bez warunku zycia),
      - "rozpoznawanie + zycie" (polityka z pliku/opcji).

    To najkrotsza droga, zeby zobaczyc, dlaczego zdjecie kolegi przechodzi
    przez sam rozpoznawacz, a zatrzymuje sie na kontroli zycia.
    """
    polityka = _polityka_z_argumentow(argumenty)
    # W demo pokazujemy tez prog podobienstwa, bo bez niego kazda twarz
    # "rozpoznana" przechodzi dalej. Na lekcji latwiej ustawic go jawnie.
    if argumenty.min_podobienstwo is None:
        polityka["min_podobienstwo"] = 0.5
    polityka = normalizuj_polityke(polityka)
    polityka_bez_zycia = dict(polityka)
    polityka_bez_zycia["wymagaj_zycia"] = False

    scenariusze = [
        ("Ala", 0.91, 0.88, "znana osoba, zywa twarz"),
        ("Ala", 0.90, 0.22, "znana osoba, zdjecie/ekran"),
        ("Ala", 0.89, None, "znana osoba, brak oceny zycia"),
        ("Ala", 0.42, 0.80, "zbyt niskie podobienstwo"),
        (NAZWA_NIEZNANEJ, 0.31, 0.90, "nieznana osoba"),
        ("Tomek", 0.86, 0.51, "znana osoba, graniczny wynik zycia"),
    ]

    print("[demo] Symulacja decyzji kontroli dostepu")
    print(
        f"[demo] Polityka: metoda={polityka['metoda_zycia']}, "
        f"prog_zycia={polityka['prog_zycia']:.2f}, "
        f"min_podobienstwo={polityka['min_podobienstwo']:.2f}"
    )
    print()
    print(
        f"{'osoba':<10} {'podob.':>7} {'zycie':>7}  "
        f"{'tylko rozpoznanie':<24} {'rozpoznanie + zycie':<24}"
    )
    print("-" * 86)

    decyzje = []
    decyzje_bez_zycia = []
    for osoba, podobienstwo, wynik_zycia, opis in scenariusze:
        ocena = None
        if wynik_zycia is not None:
            ocena = {
                "wynik": wynik_zycia,
                "zywa": wynik_zycia >= polityka["prog_zycia"],
                "prog": polityka["prog_zycia"],
                "metoda": polityka["metoda_zycia"],
            }
        decyzja = podejmij_decyzje(
            osoba, podobienstwo, ocena, polityka, prog_zycia=polityka["prog_zycia"]
        )
        decyzja["opis"] = opis
        decyzje.append(decyzja)

        decyzja_bez = podejmij_decyzje(
            osoba,
            podobienstwo,
            ocena,
            polityka_bez_zycia,
            prog_zycia=polityka["prog_zycia"],
        )
        decyzje_bez_zycia.append(decyzja_bez)

        zycie = "-" if wynik_zycia is None else f"{wynik_zycia:.2f}"
        print(
            f"{osoba:<10} {podobienstwo:>7.2f} {zycie:>7}  "
            f"{_etykieta_ascii(decyzja_bez['status']):<24} "
            f"{_etykieta_ascii(decyzja['status']):<24}"
        )

    print()
    podsumowanie = podsumuj_decyzje(decyzje)
    podsumowanie_bez = podsumuj_decyzje(decyzje_bez_zycia)
    print(
        f"[demo] Tylko rozpoznanie: przyznane={podsumowanie_bez['przyznane']}, "
        f"odmowy={podsumowanie_bez['razem'] - podsumowanie_bez['przyznane']}"
    )
    print(
        f"[demo] Rozpoznanie + zycie: przyznane={podsumowanie['przyznane']}, "
        f"odmowy={podsumowanie['razem'] - podsumowanie['przyznane']}"
    )

    print()
    print("[demo] Szczegoly decyzji z polityka zycia:")
    for decyzja in decyzje:
        print(
            f"  - {_ascii(decyzja['opis'])}: "
            f"{_etykieta_ascii(decyzja['status'])}"
        )
        print(f"    powod: {_ascii(decyzja['powod'])}")

    if argumenty.zapisz_audyt:
        audyt = AudytDostepu()
        zapisane = 0
        for decyzja in decyzje:
            if audyt.zapisz(decyzja, zrodlo="cli", wymus=True):
                zapisane += 1
        print()
        print(f"[audyt] Zapisano {zapisane} decyzji demonstracyjnych.")
    return 0


def _zdjecie(sciezka: Path, argumenty: argparse.Namespace) -> int:
    """Rozpoznaje osoby na zdjeciu i dokłada do kazdej ocene zycia."""
    obraz = wczytaj_obraz(sciezka)
    if obraz is None:
        raise SystemExit(f"[blad] Nie mozna wczytac zdjecia: {sciezka}")

    polityka = _polityka_z_argumentow(argumenty)
    metoda = polityka["metoda_zycia"]
    try:
        model, regula = _wczytaj_modele_zycia(metoda, argumenty)
    except BrakModeluUczonego as blad:
        raise SystemExit(f"[blad] {_ascii(str(blad))}") from blad

    # Ciezki import tylko wtedy, gdy naprawde oceniamy zdjecie.
    from gui.rozpoznawania import SilnikRozpoznawania

    silnik = SilnikRozpoznawania()
    print("[info] Wczytuje model rozpoznawania i wzorce (moze potrwac)...")
    silnik.przygotuj()
    if not silnik.gotowy:
        status = silnik.status()
        raise SystemExit(
            f"[blad] Model rozpoznawania nie jest gotowy: "
            f"{_ascii(status.get('blad') or 'brak wzorcow')}"
        )

    wyniki = silnik.analizuj(obraz)
    if not wyniki:
        raise SystemExit("[blad] Nie wykryto zadnej twarzy na zdjeciu.")

    print(f"[info] Zdjecie: {sciezka}")
    print(f"[info] Twarze: {len(wyniki)}")
    decyzje = []
    for numer, wynik in enumerate(wyniki, start=1):
        wycinek = _wytnij_twarz(obraz, wynik)
        ocena = None
        if wycinek is not None and wycinek.size:
            try:
                ocena = ocen_zycie_metoda(
                    wycinek, metoda, polityka["prog_zycia"], model=model, regula=regula
                )
            except ValueError:
                ocena = None

        decyzja = podejmij_decyzje(
            wynik.get("osoba", ""),
            wynik.get("podobienstwo", 0.0),
            ocena,
            polityka,
            prog_zycia=polityka["prog_zycia"],
        )
        decyzje.append(decyzja)

        print()
        print(
            f"[twarz {numer}] {_ascii(str(wynik.get('osoba', '?')))} "
            f"(podobienstwo {float(wynik.get('podobienstwo', 0.0)):.3f})"
        )
        if ocena is None:
            print("[zycie] Brak oceny (za maly kadr lub blad modelu).")
        else:
            print(
                f"[zycie] {ocena.get('metoda', metoda)}: "
                f"{float(ocena.get('wynik', 0.0)):.3f} "
                f"(prog {float(ocena.get('prog', polityka['prog_zycia'])):.2f}) "
                f"-> {'zywa' if ocena.get('zywa') else 'podejrzana'}"
            )
        print(f"[decyzja] {_etykieta_ascii(decyzja['status'])}")
        print(f"[powod] {_ascii(decyzja['powod'])}")

    print()
    podsumowanie = podsumuj_decyzje(decyzje)
    print(
        f"[podsumowanie] przyznane={podsumowanie['przyznane']}, "
        f"odmowy={podsumowanie['razem'] - podsumowanie['przyznane']}"
    )

    if argumenty.zapisz_audyt:
        audyt = AudytDostepu()
        zapisane = sum(
            1 for decyzja in decyzje if audyt.zapisz(decyzja, zrodlo="cli", wymus=True)
        )
        print(f"[audyt] Zapisano {zapisane} decyzji.")
    return 0


def _wytnij_twarz(obraz, wynik: dict):
    """Wycina twarz na podstawie wspolrzednych z wyniku rozpoznawania."""
    try:
        x = max(0, int(wynik["x"]))
        y = max(0, int(wynik["y"]))
        szerokosc = int(wynik["szerokosc"])
        wysokosc = int(wynik["wysokosc"])
    except (KeyError, TypeError, ValueError):
        return None
    if szerokosc <= 0 or wysokosc <= 0:
        return None
    x2 = min(obraz.shape[1], x + szerokosc)
    y2 = min(obraz.shape[0], y + wysokosc)
    if x2 <= x or y2 <= y:
        return None
    return obraz[y:y2, x:x2]


def _audyt(argumenty: argparse.Namespace) -> int:
    audyt = AudytDostepu()
    status = audyt.status()
    wpisy = audyt.ostatnie(argumenty.limit)

    print(f"[audyt] Plik: {status['plik']}")
    print(
        f"[audyt] Wpisy: {status['liczba_wpisow']} "
        f"(dzisiaj: {status['liczba_dzis']})"
    )
    statystyki = status["statystyki_dzis"]
    print(
        f"[audyt] Dzisiaj: przyznane={statystyki['przyznane']}, "
        f"nieznana={statystyki['odrzucone_nieznana']}, "
        f"atak={statystyki['odrzucone_atak']}, "
        f"niepewne={statystyki['odrzucone_niepewne']}"
    )
    if status.get("blad"):
        print(f"[audyt] Blad: {_ascii(status['blad'])}")
    if not wpisy:
        print("[audyt] Brak wpisow.")
        return 0

    print()
    print(
        f"{'czas':<20} {'osoba':<14} {'status':<24} "
        f"{'podob.':>7} {'zycie':>7} {'metoda':<10}"
    )
    print("-" * 88)
    for wpis in wpisy:
        podobienstwo = wpis.get("podobienstwo")
        zycie = wpis.get("zycie_wynik")
        print(
            f"{str(wpis.get('czas', '')):<20} "
            f"{_ascii(str(wpis.get('osoba', '?'))):<14} "
            f"{_etykieta_ascii(str(wpis.get('status', ''))):<24} "
            f"{'-' if podobienstwo is None else f'{float(podobienstwo):.2f}':>7} "
            f"{'-' if zycie is None else f'{float(zycie):.2f}':>7} "
            f"{str(wpis.get('metoda_zycia') or '-'):<10}"
        )
    return 0


def _ustaw_polityke(argumenty: argparse.Namespace) -> int:
    polityka = _polityka_z_argumentow(argumenty)
    zapisana = zapisz_polityke(polityka)
    print("[polityka] Zapisano:")
    print(f"  wymagaj_zycia: {'tak' if zapisana['wymagaj_zycia'] else 'nie'}")
    print(f"  metoda_zycia: {zapisana['metoda_zycia']}")
    print(f"  prog_zycia: {zapisana['prog_zycia']:.2f}")
    print(f"  min_podobienstwo: {zapisana['min_podobienstwo']:.2f}")
    return 0


def _wyczysc(argumenty: argparse.Namespace) -> int:
    if not argumenty.tak:
        raise SystemExit(
            "[blad] To usuwa caly audyt. Dodaj --tak, jesli naprawde chcesz."
        )
    audyt = AudytDostepu()
    liczba = audyt.wyczysc()
    print(f"[audyt] Usunieto {liczba} wpisow z {PLIK_AUDYTU}.")
    return 0


def main() -> None:
    argumenty = parsuj_argumenty()

    if argumenty.status:
        raise SystemExit(_pokaz_status(argumenty))
    if argumenty.demo:
        raise SystemExit(_demo(argumenty))
    if argumenty.zdjecie:
        raise SystemExit(_zdjecie(Path(argumenty.zdjecie), argumenty))
    if argumenty.audyt:
        raise SystemExit(_audyt(argumenty))
    if argumenty.ustaw_polityke:
        raise SystemExit(_ustaw_polityke(argumenty))
    if argumenty.wyczysc:
        raise SystemExit(_wyczysc(argumenty))
    raise SystemExit("[blad] Wybierz tryb: --status, --demo, --zdjecie, --audyt.")


if __name__ == "__main__":
    main()
