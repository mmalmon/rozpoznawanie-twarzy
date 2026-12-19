"""Uruchamianie i sprawdzanie laboratoriów sandbox (B7).

DLA UCZNIÓW: zamiast szukać pliku JSON i ręcznie sprawdzać, czy wynik ma
sens, możesz uruchomić laboratorium i jego kontrolę jednym poleceniem::

    python -m projekt lab 1 --sprawdz

DLA NAUCZYCIELA: kontrola nie ocenia, czy wynik jest „dobry”. Sprawdza, czy
raport ma wymagane pola, czy metryki mieszczą się w zakresie 0–1 i czy
struktura danych jest spójna. Dzięki temu zepsuty laboratorium nie przejdzie
po cichu.

Każde sprawdzenie zapisuje się lokalnie w ``data/lab/wyniki.jsonl`` (jedna
linia JSON = jedno sprawdzenie), żeby ``python -m projekt nauczyciel`` mógł
pokazać postęp bez ręcznego zbierania kodów wyjścia. Uczeń może podać
pseudonim przez ``--uczen ID``; w CI przydaje się ``--bez-zapisu``.

Parametry specyficzne dla laboratorium przekazujesz po separatorze ``--``,
bez duplikowania ich listy w tym wrapperze::

    python -m projekt lab 2 --dane data/sandbox -- --epoki 5 --lr 0.01

Wszystko po ``--`` trafia do skryptu laboratorium w podanej kolejności.
Domyślnie laboratorium rysuje wykres; ``--bez-wykresu`` je wyłącza (np. w CI).
``--zapisz-run`` dopisuje eksperyment do dziennika ``wyniki/runs/``.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from common.eksperymenty import zapisz_run

KORZEN = Path(__file__).resolve().parents[1]
FOLDER_WYNIKOW = KORZEN / "data" / "lab"
PLIK_WYNIKOW = FOLDER_WYNIKOW / "wyniki.jsonl"


@dataclass(frozen=True)
class Laboratorium:
    """Opis jednego laboratorium i jego raportu."""

    numer: int
    nazwa: str
    skrypt: str
    raport: str
    sprawdz: Callable[[dict], list[str]]


def _w_zakresie(
    dane: dict,
    klucz: str,
    minimum: float,
    maksimum: float,
    bledy: list[str],
    gdzie: str = "",
) -> None:
    """Dodaje błąd, gdy brakuje klucza albo wartość jest poza zakresem."""

    if klucz not in dane:
        bledy.append(f"{gdzie}brak pola „{klucz}”")
        return
    try:
        wartosc = float(dane[klucz])
    except (TypeError, ValueError):
        bledy.append(f"{gdzie}„{klucz}” nie jest liczbą")
        return
    if not math.isfinite(wartosc) or not minimum <= wartosc <= maksimum:
        bledy.append(
            f"{gdzie}„{klucz}”={wartosc} poza zakresem {minimum}–{maksimum}"
        )


def _liczba_dodatnia(dane: dict, klucz: str, bledy: list[str]) -> None:
    if klucz not in dane:
        bledy.append(f"brak pola „{klucz}”")
        return
    try:
        wartosc = int(dane[klucz])
    except (TypeError, ValueError):
        bledy.append(f"„{klucz}” nie jest liczbą całkowitą")
        return
    if wartosc < 1:
        bledy.append(f"„{klucz}” musi być większe od zera")


def _sprawdz_lab_01(raport: dict) -> list[str]:
    bledy: list[str] = []
    _w_zakresie(raport, "accuracy", 0.0, 1.0, bledy)
    _liczba_dodatnia(raport, "liczba_zdjec", bledy)
    macierz = raport.get("macierz_pomylek")
    if not (
        isinstance(macierz, list)
        and len(macierz) == 2
        and all(isinstance(wiersz, list) and len(wiersz) == 2 for wiersz in macierz)
    ):
        bledy.append("„macierz_pomylek” musi być macierzą 2×2")
    return bledy


def _sprawdz_lab_02(raport: dict) -> list[str]:
    bledy: list[str] = []
    _w_zakresie(raport, "test_accuracy", 0.0, 1.0, bledy)
    _liczba_dodatnia(raport, "liczba_zdjec", bledy)

    historia = raport.get("historia")
    if not isinstance(historia, dict):
        bledy.append("brak słownika „historia”")
        return bledy

    dlugosci = []
    for klucz in ("train_loss", "val_loss", "train_acc", "val_acc"):
        wartosci = historia.get(klucz)
        if not isinstance(wartosci, list) or not wartosci:
            bledy.append(f"„historia.{klucz}” musi być niepustą listą")
            continue
        dlugosci.append(len(wartosci))
        if klucz.endswith("_loss"):
            try:
                liczby = [float(wartosc) for wartosc in wartosci]
            except (TypeError, ValueError):
                bledy.append(f"„historia.{klucz}” zawiera wartość nieliczbową")
            else:
                if not all(math.isfinite(wartosc) for wartosc in liczby):
                    bledy.append(f"„historia.{klucz}” zawiera nieliczbę")
    if dlugosci and len(set(dlugosci)) != 1:
        bledy.append("wszystkie serie w „historia” muszą mieć tę samą długość")
    return bledy


def _sprawdz_lab_03(raport: dict) -> list[str]:
    bledy: list[str] = []
    _w_zakresie(raport, "accuracy_1nn_loo", 0.0, 1.0, bledy)
    _liczba_dodatnia(raport, "liczba_zdjec", bledy)

    punkty = raport.get("punkty")
    if not isinstance(punkty, list) or not punkty:
        bledy.append("„punkty” musi być niepustą listą")
        return bledy
    try:
        oczekiwana = int(raport.get("liczba_zdjec", len(punkty)))
    except (TypeError, ValueError):
        bledy.append("„liczba_zdjec” nie jest liczbą całkowitą")
        oczekiwana = len(punkty)
    if len(punkty) != oczekiwana:
        bledy.append("liczba punktów nie zgadza się z „liczba_zdjec”")
    for numer, punkt in enumerate(punkty, start=1):
        if not isinstance(punkt, dict):
            bledy.append(f"punkt {numer} nie jest słownikiem")
        elif "x" not in punkt or "y" not in punkt:
            bledy.append(f"punkt {numer} nie ma współrzędnych x/y")
    return bledy


def _sprawdz_lab_04(raport: dict) -> list[str]:
    bledy: list[str] = []
    _w_zakresie(raport, "test_accuracy", 0.0, 1.0, bledy)

    atrybuty = raport.get("atrybuty")
    if not isinstance(atrybuty, dict) or not atrybuty:
        bledy.append("„atrybuty” musi być niepustym słownikiem")
        return bledy

    for atrybut, grupy in atrybuty.items():
        if not isinstance(grupy, dict) or not grupy:
            bledy.append(f"atrybut „{atrybut}” nie ma grup")
            continue
        for nazwa, metryki in grupy.items():
            if not isinstance(metryki, dict):
                bledy.append(f"{atrybut}/{nazwa}: metryki nie są słownikiem")
                continue
            _liczba_dodatnia(metryki, "n", bledy)
            _w_zakresie(metryki, "accuracy", 0.0, 1.0, bledy, f"{atrybut}/{nazwa}: ")
            _w_zakresie(metryki, "dol", 0.0, 1.0, bledy, f"{atrybut}/{nazwa}: ")
            _w_zakresie(metryki, "gora", 0.0, 1.0, bledy, f"{atrybut}/{nazwa}: ")
            if all(klucz in metryki for klucz in ("accuracy", "dol", "gora")):
                try:
                    dol = float(metryki["dol"])
                    accuracy = float(metryki["accuracy"])
                    gora = float(metryki["gora"])
                except (TypeError, ValueError):
                    bledy.append(
                        f"{atrybut}/{nazwa}: accuracy, dol i gora muszą być liczbami"
                    )
                else:
                    if not dol <= accuracy <= gora:
                        bledy.append(
                            f"{atrybut}/{nazwa}: accuracy poza przedziałem ufności"
                        )
    return bledy


def _sprawdz_lab_05(raport: dict) -> list[str]:
    bledy: list[str] = []
    wyniki = raport.get("wyniki")
    if not isinstance(wyniki, dict) or "czyste" not in wyniki:
        bledy.append("„wyniki” musi zawierać klucz „czyste”")
        return bledy

    for atak, metryki in wyniki.items():
        if not isinstance(metryki, dict):
            bledy.append(f"{atak}: metryki nie są słownikiem")
            continue
        _w_zakresie(metryki, "accuracy", 0.0, 1.0, bledy, f"{atak}: ")
        _w_zakresie(
            metryki, "odsetek_niepewnych", 0.0, 1.0, bledy, f"{atak}: "
        )
    if not raport.get("najgorszy_atak"):
        bledy.append("brak pola „najgorszy_atak”")
    return bledy


def _sprawdz_lab_06(raport: dict) -> list[str]:
    bledy: list[str] = []
    krzywa = raport.get("krzywa")
    if not isinstance(krzywa, list) or not krzywa:
        bledy.append("„krzywa” musi być niepustą listą")
        return bledy

    etykiety = []
    for numer, punkt in enumerate(krzywa, start=1):
        if not isinstance(punkt, dict):
            bledy.append(f"punkt {numer} nie jest słownikiem")
            continue
        if "etykiety" not in punkt:
            bledy.append(f"punkt {numer} nie ma pola „etykiety”")
        else:
            try:
                etykiety.append(int(punkt["etykiety"]))
            except (TypeError, ValueError):
                bledy.append(f"punkt {numer}: „etykiety” nie jest liczbą całkowitą")
        _w_zakresie(punkt, "losowo_accuracy", 0.0, 1.0, bledy, f"punkt {numer}: ")
        _w_zakresie(punkt, "aktywne_accuracy", 0.0, 1.0, bledy, f"punkt {numer}: ")

    if etykiety != sorted(etykiety):
        bledy.append("liczba etykiet w „krzywa” musi rosnąć")
    if len(etykiety) != len(set(etykiety)):
        bledy.append("liczba etykiet w „krzywa” nie może się powtarzać")
    if raport.get("wygrana") not in {"aktywne", "losowe", "remis"}:
        bledy.append("„wygrana” musi być aktywne, losowe albo remis")
    return bledy


LABORATORIA: dict[int, Laboratorium] = {
    1: Laboratorium(
        1, "okulary", "scripts/lab_01_okulary.py", "lab_01.json", _sprawdz_lab_01
    ),
    2: Laboratorium(
        2, "mała sieć", "scripts/lab_02_mala_siec.py", "lab_02.json", _sprawdz_lab_02
    ),
    3: Laboratorium(
        3,
        "embeddingi",
        "scripts/lab_03_embeddingi.py",
        "lab_03.json",
        _sprawdz_lab_03,
    ),
    4: Laboratorium(
        4, "bias", "scripts/lab_04_bias.py", "lab_04.json", _sprawdz_lab_04
    ),
    5: Laboratorium(
        5,
        "red team",
        "scripts/lab_05_red_team.py",
        "lab_05.json",
        _sprawdz_lab_05,
    ),
    6: Laboratorium(
        6,
        "aktywne uczenie",
        "scripts/lab_06_aktywne_uczenie.py",
        "lab_06.json",
        _sprawdz_lab_06,
    ),
}


def sprawdz_raport(numer: int, raport: dict) -> list[str]:
    """Zwraca listę problemów w raporcie laboratorium (pusta = OK)."""

    laboratorium = LABORATORIA.get(int(numer))
    if laboratorium is None:
        return [f"nieznane laboratorium: {numer}"]
    if not isinstance(raport, dict):
        return ["raport nie jest słownikiem"]
    return laboratorium.sprawdz(raport)


def _sciezka_raportu(laboratorium: Laboratorium, dane: Path) -> Path:
    return Path(dane) / "wyniki" / laboratorium.raport


def _czysty_uczen(uczen: object) -> str:
    """Skraca pseudonim ucznia, żeby jeden wpis nie rozdmuchał pliku."""

    tekst = " ".join(str(uczen or "").split())
    return tekst[:40]


_POLSKIE_LITERY = str.maketrans(
    {
        "ą": "a",
        "ć": "c",
        "ę": "e",
        "ł": "l",
        "ń": "n",
        "ó": "o",
        "ś": "s",
        "ź": "z",
        "ż": "z",
        "Ą": "A",
        "Ć": "C",
        "Ę": "E",
        "Ł": "L",
        "Ń": "N",
        "Ó": "O",
        "Ś": "S",
        "Ź": "Z",
        "Ż": "Z",
    }
)


def _slug_runu(nazwa: str) -> str:
    """Zamienia nazwę laboratorium w bezpieczny fragment identyfikatora runu."""

    tekst = str(nazwa).translate(_POLSKIE_LITERY).lower()
    tekst = re.sub(r"[^a-z0-9]+", "_", tekst).strip("_")
    return tekst or "lab"


def _nazwa_runu(laboratorium: Laboratorium) -> str:
    """Nazwa runu w dzienniku, np. ``lab_02_mala_siec``."""

    return f"lab_{laboratorium.numer:02d}_{_slug_runu(laboratorium.nazwa)}"


def zapisz_wynik(
    numer: int,
    nazwa: str,
    *,
    ok: bool,
    bledy: Sequence[str],
    raport: str,
    seed: int,
    dane: str,
    uczen: str = "",
    sciezka: Path | None = None,
) -> dict:
    """Dopisuje wynik sprawdzenia laboratorium do lokalnego JSONL.

    Zwraca zapisany rekord. ``uczen`` jest opcjonalnym pseudonimem; pusty
    oznacza wpis bez identyfikatora (tak jak w quizach).
    """

    rekord = {
        "czas": datetime.now().isoformat(timespec="seconds"),
        "lab": int(numer),
        "nazwa": str(nazwa),
        "seed": int(seed),
        "dane": str(dane),
        "ok": bool(ok),
        "bledy": [str(blad) for blad in bledy],
        "raport": str(raport),
        "uczen": _czysty_uczen(uczen),
    }
    cel = Path(sciezka or PLIK_WYNIKOW)
    cel.parent.mkdir(parents=True, exist_ok=True)
    with cel.open("a", encoding="utf-8") as plik:
        plik.write(json.dumps(rekord, ensure_ascii=False) + "\n")
    return rekord


def wczytaj_wyniki(sciezka: Path | None = None) -> list[dict]:
    """Czyta dziennik sprawdzeń labów; brak pliku to pusta lista.

    Plik czytamy jako ``utf-8-sig``, żeby BOM (np. z Notatnika) nie psuł
    pierwszej linii. Uszkodzoną linię JSON pomija z ostrzeżeniem na stderr,
    żeby jeden zły wpis nie zepsuł całego raportu nauczyciela.
    """

    sciezka = Path(sciezka or PLIK_WYNIKOW)
    if not sciezka.is_file():
        return []
    try:
        zawartosc = sciezka.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as blad:
        print(
            f"[ostrzeżenie] Nie można odczytać {sciezka}: {blad}",
            file=sys.stderr,
        )
        return []
    wyniki: list[dict] = []
    for numer, linia in enumerate(zawartosc.splitlines(), start=1):
        if not linia.strip():
            continue
        try:
            dane = json.loads(linia)
        except json.JSONDecodeError as blad:
            print(
                f"[ostrzeżenie] Pomijam uszkodzoną linię {numer} w {sciezka}: {blad}",
                file=sys.stderr,
            )
            continue
        if isinstance(dane, dict):
            wyniki.append(dane)
        else:
            print(
                f"[ostrzeżenie] Pomijam linię {numer} w {sciezka}: to nie obiekt JSON",
                file=sys.stderr,
            )
    return wyniki


def _uruchom_skrypt(
    laboratorium: Laboratorium,
    dane: Path,
    seed: int,
    cicho: bool = False,
    bez_wykresu: bool = False,
    dodatkowe: Sequence[str] = (),
) -> int:
    """Uruchamia skrypt laboratorium; zwraca jego kod wyjścia.

    ``dodatkowe`` to argumenty przekazane przez użytkownika po separatorze
    ``--``. Trafiają na koniec komendy w podanej kolejności, więc mogą
    nadpisać wartości domyślne skryptu (np. ``--epoki 5``).
    """

    komenda = [
        sys.executable,
        str(KORZEN / laboratorium.skrypt),
        "--dane",
        str(dane),
        "--seed",
        str(seed),
    ]
    if bez_wykresu:
        komenda.append("--bez-wykresu")
    komenda.extend(str(argument) for argument in dodatkowe)
    if not cicho:
        print(f"[lab {laboratorium.numer:02d}] Uruchamiam: {' '.join(komenda)}")
    wynik = subprocess.run(
        komenda,
        cwd=KORZEN,
        check=False,
        capture_output=cicho,
        text=True,
    )
    if wynik.returncode != 0 and cicho:
        print(wynik.stdout)
        print(wynik.stderr, file=sys.stderr)
    return int(wynik.returncode)


def _zapisz_run_labu(
    laboratorium: Laboratorium,
    *,
    dane: Path,
    seed: int,
    dodatkowe: Sequence[str],
    bez_wykresu: bool,
    ok: bool,
    bledy: Sequence[str],
    raport: Path | None,
    cicho: bool = False,
) -> Path | None:
    """Zapisuje run laboratorium w dzienniku eksperymentów.

    Błąd dziennika (np. brak miejsca) nie może zepsuć samego laboratorium,
    dlatego wyjątek jest tylko ostrzeżeniem. Zwraca katalog runu albo ``None``.
    """

    artefakty: list[Path] = []
    if raport is not None:
        try:
            if raport.is_file():
                artefakty.append(raport)
                dane_raportu = json.loads(raport.read_text(encoding="utf-8"))
                if isinstance(dane_raportu, dict) and dane_raportu.get("wykres"):
                    wykres = Path(str(dane_raportu["wykres"]))
                    if wykres.is_file():
                        artefakty.append(wykres)
        except (OSError, UnicodeDecodeError, ValueError):
            # Uszkodzony lub nieczytelny raport nie może przerwać laboratorium.
            pass

    try:
        cel = zapisz_run(
            _nazwa_runu(laboratorium),
            konfiguracja={
                "lab": laboratorium.numer,
                "seed": seed,
                "dane": str(dane),
                "parametry": [str(argument) for argument in dodatkowe],
                "wykres": not bez_wykresu,
            },
            metryki={
                "ok": bool(ok),
                "liczba_bledow": len(bledy),
                "bledy": [str(blad)[:160] for blad in list(bledy)[:10]],
            },
            artefakty=artefakty,
            notatki=(
                f"Laboratorium {laboratorium.numer:02d} ({laboratorium.nazwa}): "
                f"{'OK' if ok else 'błędy'}."
            ),
        )
    except Exception as blad:  # noqa: BLE001 - dziennik nie może psuć labu
        print(
            f"[ostrzeżenie] Nie zapisano runu laboratorium: {blad}",
            file=sys.stderr,
        )
        return None

    strumien = sys.stderr if cicho else sys.stdout
    print(f"[lab {laboratorium.numer:02d}] Run zapisany: {cel}", file=strumien)
    return cel


def uruchom_lab(argv: Sequence[str] | None = None) -> int:
    """CLI: ``python -m projekt lab <1-6> [--sprawdz] [-- --epoki 5]``."""

    parser = argparse.ArgumentParser(
        prog="python -m projekt lab",
        description="Uruchom laboratorium sandbox i opcjonalnie sprawdź raport.",
        epilog=(
            "Parametry specyficzne dla laboratorium przekaż po separatorze „--”, "
            "np. python -m projekt lab 2 --dane data/sandbox -- --epoki 5 --lr 0.01. "
            "Argumenty po „--” trafiają do skryptu w podanej kolejności. "
            "Wykres jest rysowany domyślnie; wyłącz go flagą --bez-wykresu. "
            "Flaga --zapisz-run dopisuje eksperyment do dziennika wyniki/runs/."
        ),
    )
    parser.add_argument(
        "numer",
        type=int,
        choices=sorted(LABORATORIA),
        help="Numer laboratorium 1–6.",
    )
    parser.add_argument(
        "--dane",
        default="data/sandbox",
        help="Katalog danych sandbox (domyślnie data/sandbox).",
    )
    parser.add_argument("--seed", type=int, default=42, help="Ziarno losowania.")
    parser.add_argument(
        "--sprawdz",
        action="store_true",
        help="Po uruchomieniu sprawdź strukturę raportu JSON.",
    )
    parser.add_argument(
        "--tylko-sprawdz",
        action="store_true",
        help="Sprawdź istniejący raport bez uruchamiania laboratorium.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="jako_json",
        help="Wypisz wynik sprawdzenia jako JSON.",
    )
    parser.add_argument(
        "--uczen",
        default="",
        metavar="ID",
        help="Opcjonalny pseudonim ucznia zapisany przy wyniku (bez imienia i nazwiska).",
    )
    parser.add_argument(
        "--bez-zapisu",
        action="store_true",
        help="Nie zapisuj wyniku do data/lab/wyniki.jsonl (np. w CI).",
    )
    parser.add_argument(
        "--bez-wykresu",
        action="store_true",
        help="Nie generuj wykresu PNG (przekazywane do skryptu laboratorium).",
    )
    parser.add_argument(
        "--zapisz-run",
        action="store_true",
        help="Zapisz eksperyment w dzienniku wyniki/runs/ po zakończeniu.",
    )
    lista = list(argv) if argv is not None else sys.argv[1:]
    dodatkowe: list[str] = []
    if "--" in lista:
        indeks = lista.index("--")
        lista, dodatkowe = lista[:indeks], lista[indeks + 1 :]
    argumenty = parser.parse_args(lista)

    if argumenty.sprawdz and argumenty.tylko_sprawdz:
        print("[błąd] Użyj --sprawdz albo --tylko-sprawdz, nie oba naraz.")
        return 2

    laboratorium = LABORATORIA[argumenty.numer]
    dane = Path(argumenty.dane)

    if not argumenty.tylko_sprawdz:
        kod = _uruchom_skrypt(
            laboratorium,
            dane,
            argumenty.seed,
            cicho=argumenty.jako_json,
            bez_wykresu=argumenty.bez_wykresu,
            dodatkowe=dodatkowe,
        )
        if kod != 0:
            if argumenty.zapisz_run:
                _zapisz_run_labu(
                    laboratorium,
                    dane=dane,
                    seed=argumenty.seed,
                    dodatkowe=dodatkowe,
                    bez_wykresu=argumenty.bez_wykresu,
                    ok=False,
                    bledy=[f"laboratorium zakończyło się kodem {kod}"],
                    raport=None,
                    cicho=argumenty.jako_json,
                )
            print(
                f"[lab {laboratorium.numer:02d}] Laboratorium zakończyło się "
                f"kodem {kod}."
            )
            return 1

    if not argumenty.sprawdz and not argumenty.tylko_sprawdz:
        if argumenty.zapisz_run:
            _zapisz_run_labu(
                laboratorium,
                dane=dane,
                seed=argumenty.seed,
                dodatkowe=dodatkowe,
                bez_wykresu=argumenty.bez_wykresu,
                ok=True,
                bledy=[],
                raport=_sciezka_raportu(laboratorium, dane),
                cicho=argumenty.jako_json,
            )
        return 0

    plik = _sciezka_raportu(laboratorium, dane)
    if not plik.is_file():
        bledy = [f"brak raportu: {plik}"]
    else:
        try:
            raport = json.loads(plik.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as blad:
            bledy = [f"nie można wczytać raportu: {blad}"]
        else:
            bledy = sprawdz_raport(argumenty.numer, raport)

    if argumenty.jako_json:
        print(
            json.dumps(
                {
                    "lab": argumenty.numer,
                    "nazwa": laboratorium.nazwa,
                    "ok": not bledy,
                    "bledy": bledy,
                    "raport": str(plik),
                },
                ensure_ascii=False,
            )
        )
    elif bledy:
        print(f"[lab {laboratorium.numer:02d}] Sprawdzenie: BŁĄD")
        for blad in bledy:
            print(f" - {blad}")
    else:
        print(f"[lab {laboratorium.numer:02d}] Sprawdzenie: OK ({laboratorium.nazwa})")

    if not argumenty.bez_zapisu:
        try:
            zapisz_wynik(
                argumenty.numer,
                laboratorium.nazwa,
                ok=not bledy,
                bledy=bledy,
                raport=str(plik),
                seed=argumenty.seed,
                dane=str(dane),
                uczen=argumenty.uczen,
                sciezka=PLIK_WYNIKOW,
            )
        except OSError as blad:
            print(
                f"[ostrzeżenie] Nie zapisano wyniku laboratorium: {blad}",
                file=sys.stderr,
            )

    if argumenty.zapisz_run:
        _zapisz_run_labu(
            laboratorium,
            dane=dane,
            seed=argumenty.seed,
            dodatkowe=dodatkowe,
            bez_wykresu=argumenty.bez_wykresu,
            ok=not bledy,
            bledy=bledy,
            raport=plik,
            cicho=argumenty.jako_json,
        )

    return 0 if not bledy else 1


if __name__ == "__main__":
    raise SystemExit(uruchom_lab())
