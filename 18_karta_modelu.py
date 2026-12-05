"""
Krok 16: karta modelu i audyt odpowiedzialnego AI.

DLA UCZNIOW - po co karta modelu?

Poprzednie skrypty odpowiadaly na osobne pytania: czy model rozpoznaje (07),
jak wypada na trudnych zdjeciach (09), czy odroznia zywa twarz (12-15) i jak
znosi znieksztalcenia (17). Kazdy raport zyje osobno. Ten skrypt zbiera je
w jeden dokument i dodaje to, czego nie ma w zadnym pojedynczym raporcie:
przeznaczenie, dane, ryzyka, checkliste odpowiedzialnego AI oraz rekomendacje.

Wynik:
    models/karta_modelu/karta_modelu.json
    models/karta_modelu/karta_modelu.md
    models/karta_modelu/wykresy/karta_gotowosc.png

Uzycie:
    python 18_karta_modelu.py
    python 18_karta_modelu.py --postep
    python 18_karta_modelu.py --bez-wykresow

Wazne: to dokument EDUKACYJNY. Nie jest certyfikatem ani zgoda na wdrozenie
systemu. Ma uczyc, ze wdrozenie modelu to nie tylko accuracy, ale tez zgoda,
prywatnosc, monitoring i procedura odwolawcza.
"""

from __future__ import annotations

# Ta linijka MUSI byc pierwszym kodem wykonywalnym w tym pliku - patrz
# szczegolowe wyjasnienie w common/uruchom_w_venv.py.
from common.uruchom_w_venv import przelacz_na_venv_jesli_trzeba

przelacz_na_venv_jesli_trzeba()

import argparse
import time
from pathlib import Path

from common.karta_modelu import (
    FOLDER_WYKRESOW,
    PLIK_JSON,
    PLIK_MARKDOWN,
    sprawdz_dane,
    sprawdz_model,
    sprawdz_prywatnosc,
    wczytaj_raporty,
    wykres_gotowosci,
    zapisz_karte,
    zbuduj_karte,
)

KORZEN_PROJEKTU = Path(__file__).resolve().parent

# Konsola Windows bywa w kodowaniu cp1250. Zamiast ryzykowac blad kodowania,
# zamieniamy polskie znaki na odpowiedniki ASCII - tak samo robia pozostale
# skrypty w projekcie.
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

    def dodaj(self, ile: int = 1) -> None:
        if not self.wlaczony:
            return
        self.zrobione += max(0, int(ile))
        print(f"[postep] {self.faza} {self.zrobione}", flush=True)


def parsuj_argumenty() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Karta modelu: zbiera raporty projektu i buduje audyt "
            "odpowiedzialnego AI."
        )
    )
    parser.add_argument(
        "--postep",
        action="store_true",
        help="wypisuje maszynowe linie postepu dla panelu GUI",
    )
    parser.add_argument(
        "--bez-wykresow",
        action="store_true",
        help="pomija rysowanie wykresu gotowosci",
    )
    return parser.parse_args()


def _procent(wartosc: float | None) -> str:
    return f"{wartosc:.1f}%" if wartosc is not None else "brak"


def main() -> None:
    argumenty = parsuj_argumenty()
    start = time.perf_counter()

    print("=" * 72)
    print("KARTA MODELU I AUDYT ODPOWIEDZIALNEGO AI (KROK 16)")
    print("=" * 72)

    postep = Postep(argumenty.postep)
    postep.start("audyt", 4)

    model = sprawdz_model()
    postep.dodaj(1)
    dane = sprawdz_dane()
    postep.dodaj(1)
    zrodla = wczytaj_raporty()
    postep.dodaj(1)
    prywatnosc = sprawdz_prywatnosc()
    postep.dodaj(1)

    dostepne = sum(1 for wpis in zrodla if wpis["dostepny"])
    print(f"[info] Osoby w modelu: {_ascii(', '.join(model.get('osoby') or []) or 'brak')}")
    print(f"[info] Zrodla raportow: {dostepne}/{len(zrodla)}")
    if model.get("blad"):
        print(f"[uwaga] {_ascii(model['blad'])}")
    if model.get("zgodnosc_wymiaru") is False:
        print(
            "[uwaga] Metadane wzorcow: wymiar_cech="
            f"{model.get('wymiar_z_metadanych')}, a prototypy maja "
            f"{model.get('wymiar_z_prototypow')} liczb."
        )
    for wpis in zrodla:
        if wpis["dostepny"]:
            znacznik = " (demo)" if wpis["demo"] else ""
            print(_ascii(f"[info] {wpis['nazwa']}: OK{znacznik}"))
        elif wpis["wymagane"]:
            print(_ascii(f"[uwaga] {wpis['nazwa']}: BRAK"))

    postep.start("raport", 1)
    karta = zbuduj_karte(
        model=model,
        dane=dane,
        zrodla=zrodla,
        prywatnosc=prywatnosc,
        czas_s=time.perf_counter() - start,
    )
    postep.dodaj(1)

    if not argumenty.bez_wykresow:
        postep.start("wykresy", 1)
        try:
            sciezka_wykresu = FOLDER_WYKRESOW / "karta_gotowosc.png"
            wykres_gotowosci(karta, sciezka_wykresu)
            karta["wykresy"]["gotowosc"] = sciezka_wykresu.name
            postep.dodaj(1)
        except ImportError:
            print("[uwaga] matplotlib niedostepny - pomijam wykres.")
            postep.dodaj(1)

    postep.start("zapis", 1)
    zapisz_karte(karta)
    postep.dodaj(1)

    gotowosc = karta.get("gotowosc") or {}
    ryzyka = karta.get("ryzyka") or []
    wysokie = [wpis for wpis in ryzyka if wpis.get("poziom") == "wysokie"]
    braki = [wpis for wpis in zrodla if wpis["wymagane"] and not wpis["dostepny"]]

    print("\n" + "=" * 72)
    print("PODSUMOWANIE AUDYTU")
    print("=" * 72)
    print(
        _ascii(
            f"  Gotowosc dokumentacyjna: {_procent(gotowosc.get('procent'))} "
            f"({gotowosc.get('poziom', 'brak')})"
        )
    )
    print(
        f"  Checklista: spelnione={gotowosc.get('spelnione', 0)}, "
        f"uwagi={gotowosc.get('uwagi', 0)}, braki={gotowosc.get('braki', 0)}"
    )
    print(f"  Ryzyka wysokie: {len(wysokie)}")
    for wpis in wysokie:
        print(f"    - {_ascii(wpis['ryzyko'])}")
    if braki:
        print("  Brakujace wymagane raporty:")
        for wpis in braki:
            print(f"    - {_ascii(wpis['nazwa'])}")
    print("=" * 72)
    for wniosek in karta.get("wnioski") or []:
        print(f"  - {_ascii(wniosek)}")
    print("=" * 72)
    print(f"[gotowe] JSON: {PLIK_JSON}")
    print(f"[gotowe] Markdown: {PLIK_MARKDOWN}")
    if karta.get("wykresy"):
        print(f"[gotowe] Wykres: {FOLDER_WYKRESOW / karta['wykresy']['gotowosc']}")
    print(
        "[uwaga] To dokument edukacyjny, nie certyfikat. Nie dopuszcza "
        "systemu do produkcji."
    )


if __name__ == "__main__":
    main()
