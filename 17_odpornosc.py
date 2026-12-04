"""
Krok 15: test odporności rozpoznawania twarzy na zniekształcenia obrazu.

DLA UCZNIOW - po co stres-test modelu?

Krok 7 odpowiada na pytanie "jak dobrze model dziala teraz?". Ten skrypt
sprawdza, jak szybko ta jakosc spada, gdy obraz przestaje byc idealny:
jest ciemny, rozmyty, skompresowany albo twarz nie jest idealnie prosto.

Dla kazdego wariantu znieksztalcenia liczymy embeddingi od nowa, porownujemy
je z zapisanymi wzorcami (models/wzorce_osob.json) i mierzymy:
  - accuracy (zamknieta i otwarta),
  - FAR / FRR (wpuszczanie obcych / odrzucanie swoich),
  - EER i AUC,
  - SPADEK wzgledem wariantu "oryginal".

Opcjonalnie ten sam test przechodzi heurystyka zycia (krok 10), jesli sa
probki w data/liveness. Probki demo sa wyraznie oznaczone - to przyklad,
a nie wniosek z prawdziwych danych.

Wazna lekcja: znieksztalcenia sa SYNTETYCZNE. Pokazuja wrazliwosc modelu,
ale nie zastepuja zdjec z prawdziwie trudnych warunkow (krok 9).

Uzycie:
    python 17_odpornosc.py
    python 17_odpornosc.py --postep
    python 17_odpornosc.py --limit 10 --n-bootstrap 200
    python 17_odpornosc.py --bez-zycia

Wynik:
    models/odpornosc/raport_odpornosc.json
    models/odpornosc/wykresy/*.png
"""

from __future__ import annotations

# Ta linijka MUSI byc pierwszym kodem wykonywalnym w tym pliku - patrz
# szczegolowe wyjasnienie w common/uruchom_w_venv.py.
from common.uruchom_w_venv import przelacz_na_venv_jesli_trzeba

przelacz_na_venv_jesli_trzeba()

import argparse
import json
import time
from datetime import datetime
from pathlib import Path

import torch

from common.model import pobierz_urzadzenie, zbuduj_ekstraktor_cech
from common.odpornosc import (
    FOLDER_TESTOWY,
    FOLDER_WYKRESOW,
    NAZWA_ORYGINALU,
    PLIK_RAPORTU,
    WARIANTY,
    ocen_embeddingi,
    ocen_zycie_wariantu,
    policz_embeddingi_wariantu,
    wczytaj_probki,
    wczytaj_probki_zycia,
    wykres_metryk,
    wykres_spadku,
    wykres_zycia,
    zbuduj_wnioski,
)
from common.rozpoznawanie import wczytaj_wzorce

KORZEN_PROJEKTU = Path(__file__).resolve().parent
WERSJA_RAPORTU = 1

# Konsola Windows bywa w kodowaniu cp1250. Zamiast ryzykowac blad kodowania,
# zamieniamy polskie znaki i strzalki na ich odpowiedniki ASCII - tak samo
# robia pozostale skrypty w projekcie.
_TABELA_ASCII = str.maketrans(
    {
        "ą": "a", "ć": "c", "ę": "e", "ł": "l", "ń": "n", "ó": "o",
        "ś": "s", "ź": "z", "ż": "z",
        "Ą": "A", "Ć": "C", "Ę": "E", "Ł": "L", "Ń": "N", "Ó": "O",
        "Ś": "S", "Ź": "Z", "Ż": "Z",
        "→": "->", "„": '"', "”": '"', "–": "-", "—": "-",
    }
)


def _ascii(tekst: str) -> str:
    return str(tekst).translate(_TABELA_ASCII)


class Postep:
    """Wypisuje linie "[postep-start] faza total" i "[postep] faza zrobione"."""

    def __init__(self, wlaczony: bool) -> None:
        self.wlaczony = wlaczony
        self.faza = ""
        self.zrobione = 0
        self.total = 0

    def start(self, faza: str, total: int) -> None:
        self.faza = faza
        self.zrobione = 0
        self.total = max(0, int(total))
        if self.wlaczony:
            print(f"[postep-start] {faza} {self.total}", flush=True)

    def dodaj(self, ile: int) -> None:
        if not self.wlaczony:
            return
        self.zrobione += max(0, int(ile))
        print(f"[postep] {self.faza} {self.zrobione}", flush=True)


def parsuj_argumenty() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Test odpornosci: jak rozpoznawanie i test zycia znosza "
            "znieksztalcenia obrazu."
        )
    )
    parser.add_argument(
        "--batch-size", type=int, default=32, help="Ile zdjec naraz trafia do sieci"
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Maksymalna liczba zdjec na klase (0 = wszystkie)",
    )
    parser.add_argument(
        "--seed", type=int, default=42, help="Ziarno losowosci (powtarzalnosc)"
    )
    parser.add_argument(
        "--n-bootstrap",
        type=int,
        default=300,
        help="Ile razy losowac probe w przedzialach ufnosci",
    )
    parser.add_argument(
        "--postep",
        action="store_true",
        help="wypisuje maszynowe linie postepu dla panelu GUI",
    )
    parser.add_argument(
        "--bez-zycia",
        action="store_true",
        help="pomija czesc testu dotyczaca testu zycia",
    )
    return parser.parse_args()


def _roznica(wartosc: float | None, baza: float | None) -> float | None:
    if wartosc is None or baza is None:
        return None
    return round(float(wartosc) - float(baza), 4)


def _procent(wartosc: float | None) -> str:
    return f"{wartosc:.1%}" if wartosc is not None else "brak"


def _zapisz_raport(raport: dict) -> None:
    PLIK_RAPORTU.parent.mkdir(parents=True, exist_ok=True)
    sciezka_tymczasowa = PLIK_RAPORTU.with_suffix(".json.tmp")
    with open(sciezka_tymczasowa, "w", encoding="utf-8") as plik:
        json.dump(raport, plik, ensure_ascii=False, indent=2)
    sciezka_tymczasowa.replace(PLIK_RAPORTU)


def main() -> None:
    argumenty = parsuj_argumenty()
    start = time.perf_counter()

    print("=" * 72)
    print("TEST ODPORNOSCI ROZPOZNAWANIA TWARZY (KROK 15)")
    print("=" * 72)

    urzadzenie = pobierz_urzadzenie()
    ekstraktor = zbuduj_ekstraktor_cech().to(urzadzenie)
    wzorce = wczytaj_wzorce(urzadzenie=torch.device("cpu"))
    osoby = list(wzorce.keys())
    if not osoby:
        raise SystemExit("Plik wzorcow nie zawiera zadnej osoby.")

    try:
        probki, klasy = wczytaj_probki(
            FOLDER_TESTOWY,
            limit_na_klase=argumenty.limit if argumenty.limit > 0 else None,
        )
    except FileNotFoundError as blad:
        raise SystemExit(f"{blad}. Najpierw uruchom trening (skrypt 02).") from blad

    if not probki:
        raise SystemExit(
            f"Brak zdjec w {FOLDER_TESTOWY}. Uruchom trening (skrypt 02)."
        )

    prawdziwe = [klasy[etykieta] for _, etykieta in probki]
    liczba_znanych = sum(1 for nazwa in prawdziwe if nazwa in osoby)
    liczba_obcych = len(prawdziwe) - liczba_znanych
    if not liczba_znanych:
        raise SystemExit(
            "W zbiorze testowym nie ma zadnej osoby z pliku wzorcow. "
            f"Foldery: {klasy}. Nazwy musza byc takie same jak w bazie."
        )

    print(_ascii(f"[info] Osoby w modelu: {osoby}"))
    print(f"[info] Test: {FOLDER_TESTOWY}")
    print(
        f"[info] Zdjecia: {len(probki)} "
        f"(znani: {liczba_znanych}, obcy: {liczba_obcych})"
    )
    print(f"[info] Urzadzenie: {urzadzenie}")
    print(f"[info] Warianty: {len(WARIANTY)}")
    if liczba_obcych == 0:
        print(
            "[uwaga] Brak zdjec obcych - nie policze FAR, EER ani AUC. "
            "Dodaj folder 'nieznajomy' do data/processed/test."
        )

    postep = Postep(argumenty.postep)
    postep.start("embeddingi", len(probki) * len(WARIANTY))

    warianty: list[dict] = []
    for wariant in WARIANTY:
        print(_ascii(f"[info] Wariant: {wariant['etykieta']} ({wariant['nazwa']})"))
        start_wariantu = time.perf_counter()
        embeddingi, etykiety = policz_embeddingi_wariantu(
            ekstraktor,
            probki,
            wariant["nazwa"],
            urzadzenie,
            argumenty.batch_size,
            seed=argumenty.seed,
            postep=postep,
        )
        metryki = ocen_embeddingi(
            embeddingi,
            etykiety,
            klasy,
            wzorce,
            osoby,
            n_bootstrap=argumenty.n_bootstrap,
            seed=argumenty.seed,
            pelne_przedzialy=(wariant["nazwa"] == NAZWA_ORYGINALU),
        )
        warianty.append(
            {
                **wariant,
                "metryki": metryki,
                "czas_s": round(time.perf_counter() - start_wariantu, 1),
            }
        )

    bazowe = next(
        wpis["metryki"]
        for wpis in warianty
        if wpis["nazwa"] == NAZWA_ORYGINALU
    )
    for wpis in warianty:
        wpis["delta"] = {
            "accuracy_zamknieta": _roznica(
                wpis["metryki"]["accuracy_zamknieta"],
                bazowe["accuracy_zamknieta"],
            ),
            "accuracy_otwarta": _roznica(
                wpis["metryki"]["accuracy_otwarta"],
                bazowe["accuracy_otwarta"],
            ),
            "far": _roznica(wpis["metryki"]["far"], bazowe["far"]),
            "frr": _roznica(wpis["metryki"]["frr"], bazowe["frr"]),
        }

    # ---------------------------------------------------------- test zycia
    zycie: dict = {
        "dostepne": False,
        "powod": "Brak probek zywych twarzy i atakow w data/liveness.",
    }
    if not argumenty.bez_zycia:
        probki_zycia, zrodlo_zycia = wczytaj_probki_zycia()
        if probki_zycia["zywe"] and probki_zycia["atak"]:
            postep.start(
                "zycie", len(probki_zycia["zywe"]) + len(probki_zycia["atak"])
            )
            zycie = {
                "dostepne": True,
                "zrodlo": zrodlo_zycia,
                "demo": zrodlo_zycia == "demo",
                "warianty": [],
            }
            for wariant in WARIANTY:
                print(_ascii(f"[info] Test zycia: {wariant['etykieta']}"))
                ocena = ocen_zycie_wariantu(
                    probki_zycia,
                    wariant["nazwa"],
                    seed=argumenty.seed,
                )
                ocena.update(
                    {"nazwa": wariant["nazwa"], "etykieta": wariant["etykieta"]}
                )
                zycie["warianty"].append(ocena)
                postep.dodaj(
                    len(probki_zycia["zywe"]) + len(probki_zycia["atak"])
                )
            bazowy_zycia = zycie["warianty"][0]
            for wpis in zycie["warianty"]:
                wpis["delta_accuracy"] = _roznica(
                    wpis.get("accuracy"), bazowy_zycia.get("accuracy")
                )
        else:
            print("[uwaga] Brak probek testu zycia - pomijam ta czesc.")

    # ------------------------------------------------------------ wykresy
    postep.start("wykresy", 3)
    wykresy: dict[str, str] = {}
    FOLDER_WYKRESOW.mkdir(parents=True, exist_ok=True)
    try:
        wykresy["metryki"] = "odpornosc_metryki.png"
        wykres_metryk(warianty, FOLDER_WYKRESOW / wykresy["metryki"])
        postep.dodaj(1)

        wykresy["spadek_accuracy"] = "odpornosc_spadek.png"
        wykres_spadku(warianty, FOLDER_WYKRESOW / wykresy["spadek_accuracy"])
        postep.dodaj(1)

        if zycie.get("dostepne"):
            wykresy["zycie"] = "odpornosc_zycie.png"
            wykres_zycia(zycie, FOLDER_WYKRESOW / wykresy["zycie"])
        postep.dodaj(1)
    except ImportError:
        print("[uwaga] matplotlib niedostepny - pomijam wykresy.")

    # ---------------------------------------------------------- raport
    czas = time.perf_counter() - start
    ostrzezenia = [
        "Znieksztalcenia sa SYNTETYCZNE: nakladamy je programowo na zdjecia "
        "testowe. To kontrolowany eksperyment wrazliwosci, a nie zbior zdjec "
        "z prawdziwie trudnych warunkow.",
        "Progi podobienstwa pochodza z models/wzorce_osob.json i nie byly "
        "zmieniane dla zadnego wariantu. Mierzymy gotowy model, a nie "
        "dopasowujemy go do testu.",
        "Test jest maly (kilkadziesiat zdjec), wiec pojedyncza pomylka zmienia "
        "wynik o kilka punktow procentowych. Roznice 1-2 punktow nie sa "
        "dowodem na wyzszosc jednego wariantu.",
        "FAR, EER i AUC wymagaja zdjec osob spoza modelu (folder "
        "'nieznajomy'). Bez nich raport pokazuje tylko accuracy i FRR.",
    ]
    if zycie.get("dostepne") and zycie.get("demo"):
        ostrzezenia.append(
            "Czesc testu zycia korzysta z probek DEMO (data/liveness/demo). "
            "To przyklad dzialania, a nie wniosek z prawdziwych danych."
        )

    raport = {
        "wersja_raportu": WERSJA_RAPORTU,
        "wygenerowano": datetime.now().isoformat(timespec="seconds"),
        "czas_s": round(czas, 1),
        "urzadzenie": str(urzadzenie),
        "dane": {
            "zrodlo_testu": "data/processed/test",
            "osoby": osoby,
            "klasy": klasy,
            "zdjecia": len(probki),
            "zdjecia_znanych": liczba_znanych,
            "zdjecia_obcych": liczba_obcych,
            "limit_na_klase": argumenty.limit or None,
            "progi": {
                osoba: round(float(wzorce[osoba]["prog"]), 4) for osoba in osoby
            },
            "warianty": [wariant["nazwa"] for wariant in WARIANTY],
            "ostrzezenia": ostrzezenia,
        },
        "warianty": warianty,
        "zycie": zycie,
        "wnioski": zbuduj_wnioski(warianty, zycie),
        "wykresy": wykresy,
    }
    _zapisz_raport(raport)

    # ------------------------------------------------------ podsumowanie
    print("\n" + "=" * 72)
    print("PODSUMOWANIE: METRYKI NA ZDJECIACH TESTOWYCH")
    print("=" * 72)
    print("  wariant                 acc.zam.  acc.otw.     FAR       FRR    dAcc")
    print("-" * 72)
    for wpis in warianty:
        metryki = wpis["metryki"]
        delta = wpis["delta"]["accuracy_otwarta"]
        delta_tekst = f"{delta:+.1%}" if delta is not None else "brak"
        print(
            _ascii(
                f"  {wpis['etykieta']:<22} "
                f"{_procent(metryki['accuracy_zamknieta']):>8} "
                f"{_procent(metryki['accuracy_otwarta']):>9} "
                f"{_procent(metryki['far']):>8} "
                f"{_procent(metryki['frr']):>8} "
                f"{delta_tekst:>8}"
            )
        )
    if zycie.get("dostepne"):
        print("-" * 72)
        print("  TEST ZYCIA (heurystyka krok 10)")
        for wpis in zycie["warianty"]:
            print(
                _ascii(
                    f"  {wpis['etykieta']:<22} "
                    f"acc={_procent(wpis.get('accuracy')):>7} "
                    f"TPR={_procent(wpis.get('tpr')):>7} "
                    f"TNR={_procent(wpis.get('tnr')):>7}"
                )
            )
    print("=" * 72)
    for wniosek in raport["wnioski"]:
        print(_ascii(f"  - {wniosek}"))
    print("=" * 72)
    print(f"[gotowe] Raport: {PLIK_RAPORTU}")
    print(f"[gotowe] Wykresy: {FOLDER_WYKRESOW}")
    print(
        "[uwaga] To test symulowany. Prawdziwa odpornosc wymaga zdjec z innych "
        "warunkow - patrz 09_test_trudny.py."
    )


if __name__ == "__main__":
    main()
