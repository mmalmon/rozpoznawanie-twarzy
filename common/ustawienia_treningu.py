"""Ustawienia treningu rozpoznawania twarzy (skrypt 03).

DLA UCZNIÓW - dlaczego osobny moduł?

Ten sam zestaw ustawień jest potrzebny w trzech miejscach:

1. w konsoli (`03_trenowanie_modelu.py --preset cpu`),
2. w panelu GUI (formularz przed kliknięciem „Uruchom trening”),
3. w metadanych zapisanych razem z wzorcami (`models/wzorce_osob.json`),
   żeby karta modelu mogła później powiedzieć, jak powstał model.

Trzymanie walidacji w jednym miejscu chroni przed sytuacją, w której GUI
pozwala wpisać wartość, której skrypt i tak nie przyjmie. Moduł nie importuje
PyTorcha ani OpenCV — jest lekki i można go bezpiecznie używać w testach.

WAŻNE: rozpoznawanie twarzy w tym projekcie NIE uczy sieci neuronowej.
MobileNetV3-Small jest zamrożony i tylko liczy embeddingi. Dlatego nie ma
pola „epoki” — trening to policzenie wektorów, zapisanie prototypów i
kalibracja progów. Iteracje pojawiają się dopiero w uczeniu antyspoofingu
(skrypt 14), które jest osobnym, prostym klasyfikatorem.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any, Mapping

# Domyślne wartości odpowiadają zachowaniu projektu sprzed dodania presetów.
DOMYSLNE_URZADZENIE = "auto"
DOMYSLNY_BATCH_SIZE = 32
DOMYSLNY_MARGINES_BEZPIECZENSTWA = 0.03
DOMYSLNE_WARIANTY_JASNOSCI = (0.65, 1.0, 1.4)
DOMYSLNY_MAKS_WZORCOW_NA_JASNOSC = 128
DOMYSLNA_LICZBA_WORKEROW = 2

URZADZENIA = ("auto", "cpu", "gpu")

# Zakresy są celowo szerokie, ale nie nieograniczone: mają chronić przed
# literówką (np. batch 32000) i przed wartościami, które nie mają sensu.
ZAKRESY = {
    "batch_size": (1, 512),
    "margines_bezpieczenstwa": (0.0, 0.5),
    "maks_wzorcow_na_jasnosc": (1, 2000),
    "liczba_workerow": (0, 16),
    "wariant_jasnosci": (0.2, 2.5),
    "maks_wariantow_jasnosci": 7,
}


@dataclass(frozen=True)
class UstawieniaTreningu:
    """Komplet ustawień przekazywanych do skryptu 03.

    ``warianty_jasnosci`` to krotka mnożników jasności. Każde zdjęcie jest
    liczone osobno dla każdego wariantu, więc 3 warianty oznaczają 3 razy
    więcej embeddingów (i 3 razy więcej prototypów na osobę, do limitu
    ``maks_wzorcow_na_jasnosc``).
    """

    urzadzenie: str = DOMYSLNE_URZADZENIE
    batch_size: int = DOMYSLNY_BATCH_SIZE
    margines_bezpieczenstwa: float = DOMYSLNY_MARGINES_BEZPIECZENSTWA
    warianty_jasnosci: tuple[float, ...] = DOMYSLNE_WARIANTY_JASNOSCI
    maks_wzorcow_na_jasnosc: int = DOMYSLNY_MAKS_WZORCOW_NA_JASNOSC
    liczba_workerow: int = DOMYSLNA_LICZBA_WORKEROW

    def do_json(self) -> dict[str, Any]:
        """Postać gotowa do JSON-a (krotka zamienia się na listę)."""
        return {
            "urzadzenie": self.urzadzenie,
            "batch_size": self.batch_size,
            "margines_bezpieczenstwa": self.margines_bezpieczenstwa,
            "warianty_jasnosci": list(self.warianty_jasnosci),
            "maks_wzorcow_na_jasnosc": self.maks_wzorcow_na_jasnosc,
            "liczba_workerow": self.liczba_workerow,
        }


# Gotowe szablony. „auto” zostawia dotychczasowe zachowanie: GPU, jeśli
# naprawdę działa, w przeciwnym razie CPU. „cpu” i „gpu” są jednoznaczne,
# dzięki czemu uczeń wie, na czym liczy i nie dostaje cichego fallbacku.
PRESETY_TRENINGU: dict[str, UstawieniaTreningu] = {
    "auto": UstawieniaTreningu(),
    "cpu": UstawieniaTreningu(
        urzadzenie="cpu",
        batch_size=16,
        liczba_workerow=2,
    ),
    "niski": UstawieniaTreningu(
        urzadzenie="cpu",
        batch_size=8,
        warianty_jasnosci=(0.8, 1.0, 1.2),
        maks_wzorcow_na_jasnosc=64,
        liczba_workerow=0,
    ),
    "gpu": UstawieniaTreningu(
        urzadzenie="gpu",
        batch_size=64,
        liczba_workerow=4,
    ),
}

OPISY_PRESETOW = {
    "auto": (
        "Automatyczny: użyj GPU, jeśli PyTorch naprawdę potrafi na nim liczyć; "
        "w razie problemu wróć na CPU."
    ),
    "cpu": (
        "CPU: mniejsza paczka zdjęć, działa bez karty NVIDIA. Wolniej, ale "
        "najbardziej przewidywalnie."
    ),
    "niski": (
        "Niskosprzętowy: mała paczka, mniej wariantów jasności i zero "
        "workerów. Dla komputerów z 4–8 GB RAM oraz lekcji bez kamery."
    ),
    "gpu": (
        "GPU: większa paczka i więcej workerów. Wymaga działającej CUDA; "
        "jeśli GPU nie jest dostępne, trening zakończy się czytelnym błędem."
    ),
    "manual": "Własny: wszystkie wartości ustawiasz ręcznie.",
}


def _liczba_calkowita(wartosc: Any, nazwa: str, minimum: int, maksimum: int) -> int:
    if isinstance(wartosc, bool):
        raise ValueError(f"{nazwa} musi być liczbą całkowitą.")
    try:
        liczba = int(wartosc)
    except (TypeError, ValueError) as blad:
        raise ValueError(f"{nazwa} musi być liczbą całkowitą.") from blad
    if str(wartosc).strip() not in (str(liczba), f"{liczba}.0"):
        # Chroni przed cichym obcięciem 3.7 -> 3, które w GUI wygląda jak bug.
        try:
            if float(wartosc) != liczba:
                raise ValueError(f"{nazwa} musi być liczbą całkowitą.")
        except (TypeError, ValueError) as blad:
            raise ValueError(f"{nazwa} musi być liczbą całkowitą.") from blad
    if not minimum <= liczba <= maksimum:
        raise ValueError(f"{nazwa} musi być w zakresie {minimum}-{maksimum}.")
    return liczba


def _liczba_zmiennoprzecinkowa(
    wartosc: Any, nazwa: str, minimum: float, maksimum: float
) -> float:
    if isinstance(wartosc, bool):
        raise ValueError(f"{nazwa} musi być liczbą.")
    try:
        liczba = float(wartosc)
    except (TypeError, ValueError) as blad:
        raise ValueError(f"{nazwa} musi być liczbą.") from blad
    if not math.isfinite(liczba):
        raise ValueError(f"{nazwa} musi być skończoną liczbą.")
    if not minimum <= liczba <= maksimum:
        raise ValueError(f"{nazwa} musi być w zakresie {minimum}-{maksimum}.")
    return liczba


def parsuj_warianty_jasnosci(wartosc: Any) -> tuple[float, ...]:
    """Zamienia „0.65, 1.0, 1.4” albo listę liczb na krotkę mnożników.

    Akceptujemy przecinek i średnik jako separator listy. Jeśli użyto
    średnika, przecinek może być separatorem dziesiętnym („0,65;1,4”).
    W zwykłym zapisie z przecinkami ułamki piszemy z kropką („0.65,1.4”),
    bo inaczej nie da się odróżnić separatora od ułamka.
    """

    if isinstance(wartosc, str):
        tekst = wartosc.strip()
        if not tekst:
            raise ValueError("Podaj co najmniej jeden wariant jasności.")
        separator = ";" if ";" in tekst else ","
        czesci = [czesci.strip() for czesci in tekst.split(separator)]
        if separator == ";":
            czesci = [czesc.replace(",", ".") for czesc in czesci]
    elif isinstance(wartosc, (list, tuple)):
        czesci = list(wartosc)
    else:
        czesci = [wartosc]

    if not czesci or any(str(czesc).strip() == "" for czesc in czesci):
        raise ValueError("Podaj co najmniej jeden wariant jasności.")

    minimum, maksimum = ZAKRESY["wariant_jasnosci"]
    warianty = tuple(
        _liczba_zmiennoprzecinkowa(czesc, "wariant jasności", minimum, maksimum)
        for czesc in czesci
    )
    if len(warianty) > ZAKRESY["maks_wariantow_jasnosci"]:
        raise ValueError(
            "Można podać najwyżej "
            f"{ZAKRESY['maks_wariantow_jasnosci']} wariantów jasności."
        )
    return warianty


def warianty_do_tekstu(warianty: tuple[float, ...]) -> str:
    """Format „0.65,1.0,1.4” używany w argumentach CLI."""
    return ",".join(f"{wartosc:g}" for wartosc in warianty)


def warianty_z_modelu(
    sciezka: Path, domyslne: tuple[float, ...] = DOMYSLNE_WARIANTY_JASNOSCI
) -> tuple[float, ...]:
    """Czyta listę wariantów jasności zapisaną przy wzorcach.

    Skrypty 07 i 08 muszą liczyć trening dokładnie tymi samymi wariantami,
    jakich użył skrypt 03. Starsze pliki wzorców nie mają tego pola — wtedy
    wracamy do historycznych trzech wariantów.
    """
    try:
        dane = json.loads(Path(sciezka).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return domyslne
    surowe = (dane.get("ustawienia_treningu") or {}).get("warianty_jasnosci")
    if not surowe:
        return domyslne
    try:
        return parsuj_warianty_jasnosci(surowe)
    except ValueError:
        return domyslne


def zbuduj_ustawienia(
    preset: str = "manual", nadpisania: Mapping[str, Any] | None = None
) -> UstawieniaTreningu:
    """Łączy preset z ręcznymi nadpisaniami i waliduje całość.

    ``preset`` może być nazwą z ``PRESETY_TRENINGU`` albo ``"manual"``.
    Wartości z ``nadpisania`` mają pierwszeństwo przed presetem — dzięki
    temu uczeń może wybrać „CPU”, a potem zmienić sam batch size.
    """

    nazwa_presetu = (preset or "manual").strip().lower()
    if nazwa_presetu not in (*PRESETY_TRENINGU, "manual"):
        dostepne = ", ".join((*PRESETY_TRENINGU, "manual"))
        raise ValueError(f"Nieznany preset „{preset}”. Dostępne: {dostepne}.")

    baza = PRESETY_TRENINGU.get(nazwa_presetu, UstawieniaTreningu())
    nadpisania = dict(nadpisania or {})
    znane_pola = {pole.name for pole in fields(UstawieniaTreningu)}
    nieznane = set(nadpisania) - znane_pola
    if nieznane:
        raise ValueError(
            "Nieznane ustawienie treningu: " + ", ".join(sorted(nieznane)) + "."
        )

    dane = baza.do_json()
    dane.update(nadpisania)

    urzadzenie = str(dane["urzadzenie"]).strip().lower()
    if urzadzenie == "cuda":
        urzadzenie = "gpu"
    if urzadzenie not in URZADZENIA:
        raise ValueError(
            "Urządzenie musi być jednym z: " + ", ".join(URZADZENIA) + "."
        )

    minimum_batch, maksimum_batch = ZAKRESY["batch_size"]
    minimum_margines, maksimum_margines = ZAKRESY["margines_bezpieczenstwa"]
    minimum_wzorcow, maksimum_wzorcow = ZAKRESY["maks_wzorcow_na_jasnosc"]
    minimum_workerow, maksimum_workerow = ZAKRESY["liczba_workerow"]

    return UstawieniaTreningu(
        urzadzenie=urzadzenie,
        batch_size=_liczba_calkowita(
            dane["batch_size"], "batch_size", minimum_batch, maksimum_batch
        ),
        margines_bezpieczenstwa=_liczba_zmiennoprzecinkowa(
            dane["margines_bezpieczenstwa"],
            "margines_bezpieczenstwa",
            minimum_margines,
            maksimum_margines,
        ),
        warianty_jasnosci=parsuj_warianty_jasnosci(dane["warianty_jasnosci"]),
        maks_wzorcow_na_jasnosc=_liczba_calkowita(
            dane["maks_wzorcow_na_jasnosc"],
            "maks_wzorcow_na_jasnosc",
            minimum_wzorcow,
            maksimum_wzorcow,
        ),
        liczba_workerow=_liczba_calkowita(
            dane["liczba_workerow"],
            "liczba_workerow",
            minimum_workerow,
            maksimum_workerow,
        ),
    )


def argumenty_cli(ustawienia: UstawieniaTreningu) -> list[str]:
    """Zamienia ustawienia na argumenty ``03_trenowanie_modelu.py``."""

    return [
        "--urzadzenie",
        ustawienia.urzadzenie,
        "--batch-size",
        str(ustawienia.batch_size),
        "--margines-bezpieczenstwa",
        f"{ustawienia.margines_bezpieczenstwa:g}",
        "--warianty-jasnosci",
        warianty_do_tekstu(ustawienia.warianty_jasnosci),
        "--maks-wzorcow-na-jasnosc",
        str(ustawienia.maks_wzorcow_na_jasnosc),
        "--workers",
        str(ustawienia.liczba_workerow),
    ]


def podsumowanie(ustawienia: UstawieniaTreningu) -> str:
    """Krótki opis do logu panelu i konsoli."""
    return (
        f"urządzenie={ustawienia.urzadzenie}, batch={ustawienia.batch_size}, "
        f"margines={ustawienia.margines_bezpieczenstwa:g}, "
        f"jasność={warianty_do_tekstu(ustawienia.warianty_jasnosci)}, "
        f"maks. prototypów/wariant={ustawienia.maks_wzorcow_na_jasnosc}, "
        f"workers={ustawienia.liczba_workerow}"
    )
