"""Syntetyczne twarze do nauki AI — bez osób rzeczywistych.

DLA UCZNIÓW: ten moduł rysuje proste, wymyślone twarze (owal, oczy, nos,
usta, czasem okulary lub czapkę). Nie są to zdjęcia ludzi, więc można ich
używać na lekcji bez zgód i bez kamery. Każda twarz ma metadane w
``metryki.csv``: kto to jest (syntetyczne ID), czy ma okulary, czapkę,
uśmiech i jaką jasność.

DLA NAUCZYCIELA: generator tworzy **pary** „ta sama twarz ± okulary”.
Każda syntetyczna osoba ma stałe proporcje twarzy (szerokość, rozstaw oczu,
nos, usta), dzięki czemu lab 02 może uczyć się rozpoznawania tożsamości.
Pary „± okulary” pozwalają labowi 01 odróżnić efekt okularów od tła.

Uruchomienie::

    python -m common.sandbox --katalog data/sandbox --osoby 3 --zdjec 24

Moduł nie importuje PyTorcha, OpenCV ani kamery — jest lekki i bezpieczny.
"""

from __future__ import annotations

import argparse
import csv
import random
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance

__all__ = ["CechyOsoby", "generuj_twarze", "wczytaj_metryki"]

# Neutralna paleta — nie kodujemy koloru skóry jako etykiety osoby.
TLA = (
    (245, 240, 230),
    (230, 240, 245),
    (240, 230, 245),
    (235, 245, 235),
    (250, 235, 235),
)
TWARZ = (225, 200, 175)
TWARZ_OBRYS = (120, 100, 80)
OKO = (40, 40, 40)
NOS = (150, 120, 100)
USTA = (120, 60, 60)
OKULARY = (25, 35, 60)
CZAPKA = (70, 90, 140)
CZAPKA_CIEMNA = (45, 60, 100)
JASNOSCI = (0.75, 0.9, 1.0, 1.1, 1.25)
KOLUMNY = (
    "osoba",
    "plik",
    "okulary",
    "czapka",
    "usmiech",
    "jasnosc",
    "id_syntetyczne",
    "seed",
)


@dataclass(frozen=True)
class CechyOsoby:
    """Stałe proporcje twarzy dla jednej syntetycznej osoby."""

    twarz_szer: float
    twarz_wys: float
    oczy_odstep: float
    oczy_rozmiar: float
    nos_dlugosc: float
    usta_szer: float


def _losuj_cechy_osoby(losowy: random.Random) -> CechyOsoby:
    """Losuje geometrię twarzy, która pozostaje stała dla całej osoby."""

    return CechyOsoby(
        twarz_szer=losowy.uniform(0.24, 0.32),
        twarz_wys=losowy.uniform(0.33, 0.41),
        oczy_odstep=losowy.uniform(0.09, 0.13),
        oczy_rozmiar=losowy.uniform(0.028, 0.042),
        nos_dlugosc=losowy.uniform(0.02, 0.05),
        usta_szer=losowy.uniform(0.05, 0.09),
    )


def _rysuj_twarz(
    rysownik: ImageDraw.ImageDraw,
    rozmiar: int,
    cechy: CechyOsoby,
    *,
    czapka: bool,
    usmiech: bool,
    przesuniecie: int,
) -> None:
    """Rysuje bazową twarz (bez okularów)."""

    szerokosc = rozmiar
    wysokosc = rozmiar
    cx = szerokosc // 2 + przesuniecie
    cy = int(wysokosc * 0.56)
    tw = int(szerokosc * cechy.twarz_szer)
    th = int(wysokosc * cechy.twarz_wys)
    grubosc = max(1, rozmiar // 140)

    rysownik.ellipse(
        (cx - tw, cy - th, cx + tw, cy + th),
        fill=TWARZ,
        outline=TWARZ_OBRYS,
        width=grubosc,
    )

    eye_dx = int(szerokosc * cechy.oczy_odstep)
    eye_y = cy - int(wysokosc * 0.10)
    eye_r = max(2, int(szerokosc * cechy.oczy_rozmiar))
    for strona in (-1, 1):
        ex = cx + strona * eye_dx
        rysownik.ellipse(
            (ex - eye_r, eye_y - eye_r, ex + eye_r, eye_y + eye_r),
            fill=OKO,
        )

    nos_dlugosc = max(2, int(wysokosc * cechy.nos_dlugosc))
    rysownik.line(
        (cx, eye_y + eye_r, cx - int(szerokosc * 0.02), eye_y + eye_r + nos_dlugosc),
        fill=NOS,
        width=max(1, rozmiar // 160),
    )

    usta_y = cy + int(wysokosc * 0.10)
    usta_szer = int(szerokosc * cechy.usta_szer)
    if usmiech:
        rysownik.arc(
            (
                cx - usta_szer,
                usta_y - int(wysokosc * 0.04),
                cx + usta_szer,
                usta_y + int(wysokosc * 0.04),
            ),
            10,
            170,
            fill=USTA,
            width=max(2, rozmiar // 100),
        )
    else:
        rysownik.line(
            (cx - usta_szer, usta_y, cx + usta_szer, usta_y),
            fill=USTA,
            width=max(2, rozmiar // 100),
        )

    if czapka:
        rysownik.rectangle(
            (
                cx - int(szerokosc * 0.30),
                cy - int(wysokosc * 0.45),
                cx + int(szerokosc * 0.30),
                cy - int(wysokosc * 0.35),
            ),
            fill=CZAPKA,
        )
        rysownik.rectangle(
            (
                cx - int(szerokosc * 0.20),
                cy - int(wysokosc * 0.51),
                cx + int(szerokosc * 0.20),
                cy - int(wysokosc * 0.41),
            ),
            fill=CZAPKA_CIEMNA,
        )


def _rysuj_okulary(
    rysownik: ImageDraw.ImageDraw,
    rozmiar: int,
    cechy: CechyOsoby,
    przesuniecie: int,
) -> None:
    """Dorysowuje okulary dopasowane do geometrii twarzy."""

    szerokosc = rozmiar
    wysokosc = rozmiar
    cx = szerokosc // 2 + przesuniecie
    cy = int(wysokosc * 0.56)
    eye_dx = int(szerokosc * cechy.oczy_odstep)
    eye_y = cy - int(wysokosc * 0.10)
    lens_w = max(4, int(szerokosc * (cechy.oczy_odstep + 0.012)))
    lens_h = int(wysokosc * 0.075)
    grubosc = max(2, rozmiar // 90)

    for strona in (-1, 1):
        ex = cx + strona * eye_dx
        rysownik.rectangle(
            (ex - lens_w, eye_y - lens_h, ex + lens_w, eye_y + lens_h),
            outline=OKULARY,
            width=grubosc,
        )
    rysownik.line(
        (cx - eye_dx + lens_w, eye_y, cx + eye_dx - lens_w, eye_y),
        fill=OKULARY,
        width=grubosc,
    )
    rysownik.line(
        (
            cx - eye_dx - lens_w,
            eye_y,
            cx - int(szerokosc * 0.28),
            eye_y - int(wysokosc * 0.02),
        ),
        fill=OKULARY,
        width=max(1, rozmiar // 120),
    )
    rysownik.line(
        (
            cx + eye_dx + lens_w,
            eye_y,
            cx + int(szerokosc * 0.28),
            eye_y - int(wysokosc * 0.02),
        ),
        fill=OKULARY,
        width=max(1, rozmiar // 120),
    )


def generuj_twarze(
    katalog: Path = Path("data/sandbox"),
    osoby: int = 3,
    zdjec_na_osobe: int = 24,
    seed: int = 42,
    rozmiar: int = 224,
) -> dict[str, object]:
    """Generuje syntetyczne twarze i zapisuje je w ``katalog``.

    Każda osoba ma parzystą liczbę zdjęć: połowa bez okularów, połowa w
    okularach, w parach o identycznym tle, jasności i uśmiechu. Dzięki temu
    laboratorium może porównywać wpływ okularów, a nie tła.

    Zwraca podsumowanie: katalog, liczbę osób, faktyczną liczbę zdjęć na
    osobę (po zaokrągleniu do par), liczbę zdjęć i ścieżkę do CSV.
    """

    if osoby < 1:
        raise ValueError("Liczba osób musi być co najmniej 1.")
    if zdjec_na_osobe < 2:
        raise ValueError("Potrzebne są co najmniej 2 zdjęcia na osobę (para).")
    if rozmiar < 64:
        raise ValueError("Rozmiar obrazu musi wynosić co najmniej 64 px.")

    if zdjec_na_osobe % 2:
        zdjec_na_osobe += 1

    katalog = Path(katalog)
    katalog.mkdir(parents=True, exist_ok=True)
    losowy = random.Random(seed)
    wiersze: list[dict[str, object]] = []

    for numer_osoby in range(1, osoby + 1):
        osoba = f"osoba_{numer_osoby:02d}"
        id_syntetyczne = f"SYN-{numer_osoby:02d}"
        folder = katalog / "raw" / osoba
        folder.mkdir(parents=True, exist_ok=True)
        cechy = _losuj_cechy_osoby(losowy)

        for numer_pary in range(zdjec_na_osobe // 2):
            tlo = losowy.choice(TLA)
            jasnosc = losowy.choice(JASNOSCI)
            czapka = losowy.random() < 0.30
            usmiech = losowy.random() < 0.50
            przesuniecie = losowy.choice(
                (-int(rozmiar * 0.04), 0, int(rozmiar * 0.04))
            )

            baza = Image.new("RGB", (rozmiar, rozmiar), tlo)
            _rysuj_twarz(
                ImageDraw.Draw(baza),
                rozmiar,
                cechy,
                czapka=czapka,
                usmiech=usmiech,
                przesuniecie=przesuniecie,
            )
            baza = ImageEnhance.Brightness(baza).enhance(jasnosc)

            for okulary in (False, True):
                obraz = baza.copy()
                if okulary:
                    _rysuj_okulary(
                        ImageDraw.Draw(obraz), rozmiar, cechy, przesuniecie
                    )

                indeks = numer_pary * 2 + int(okulary)
                nazwa = f"{osoba}_{indeks:04d}.jpg"
                obraz.save(folder / nazwa, format="JPEG", quality=95)
                wiersze.append(
                    {
                        "osoba": osoba,
                        "plik": f"raw/{osoba}/{nazwa}",
                        "okulary": int(okulary),
                        "czapka": int(czapka),
                        "usmiech": int(usmiech),
                        "jasnosc": f"{jasnosc:.2f}",
                        "id_syntetyczne": id_syntetyczne,
                        "seed": seed,
                    }
                )

    plik_csv = katalog / "metryki.csv"
    with plik_csv.open("w", encoding="utf-8", newline="") as plik:
        zapis = csv.DictWriter(plik, fieldnames=KOLUMNY)
        zapis.writeheader()
        zapis.writerows(wiersze)

    return {
        "katalog": str(katalog),
        "osoby": osoby,
        "zdjec_na_osobe": zdjec_na_osobe,  # faktyczna, po zaokrągleniu do par
        "zdjecia": len(wiersze),
        "metryki": str(plik_csv),
    }


def wczytaj_metryki(katalog: Path = Path("data/sandbox")) -> list[dict[str, object]]:
    """Czyta ``metryki.csv`` i zwraca listę wierszy z gotową ścieżką obrazu.

    Kolumny liczbowe są konwertowane na ``int``/``float``, a ``sciezka``
    zawiera pełną ścieżkę do pliku (``katalog / plik``).
    """

    katalog = Path(katalog)
    plik_csv = katalog / "metryki.csv"
    if not plik_csv.is_file():
        raise FileNotFoundError(
            f"Brak pliku {plik_csv}. Najpierw uruchom generator: "
            "python -m common.sandbox"
        )

    wynik: list[dict[str, object]] = []
    with plik_csv.open("r", encoding="utf-8", newline="") as plik:
        for wiersz in csv.DictReader(plik):
            wiersz["okulary"] = int(wiersz.get("okulary", 0))
            wiersz["czapka"] = int(wiersz.get("czapka", 0))
            wiersz["usmiech"] = int(wiersz.get("usmiech", 0))
            wiersz["jasnosc"] = float(wiersz.get("jasnosc", 1.0))
            wiersz["seed"] = int(wiersz.get("seed", 0))
            wiersz["sciezka"] = katalog / str(wiersz["plik"])
            wynik.append(wiersz)
    return wynik


def main(argv: list[str] | None = None) -> int:
    """CLI: ``python -m common.sandbox``."""

    parser = argparse.ArgumentParser(
        description="Generuj syntetyczne twarze do nauki AI (bez osób rzeczywistych)."
    )
    parser.add_argument(
        "--katalog",
        default="data/sandbox",
        help="Katalog docelowy (domyślnie data/sandbox).",
    )
    parser.add_argument("--osoby", type=int, default=3, help="Liczba syntetycznych osób.")
    parser.add_argument(
        "--zdjec",
        dest="zdjec_na_osobe",
        type=int,
        default=24,
        help="Liczba zdjęć na osobę (parzysta; domyślnie 24).",
    )
    parser.add_argument("--seed", type=int, default=42, help="Ziarno losowania.")
    parser.add_argument("--rozmiar", type=int, default=224, help="Bok obrazu w px.")
    argumenty = parser.parse_args(argv)

    try:
        wynik = generuj_twarze(
            katalog=Path(argumenty.katalog),
            osoby=argumenty.osoby,
            zdjec_na_osobe=argumenty.zdjec_na_osobe,
            seed=argumenty.seed,
            rozmiar=argumenty.rozmiar,
        )
    except ValueError as blad:
        print(f"[błąd] {blad}")
        return 2

    print(
        "[sandbox] Gotowe: "
        f"{wynik['osoby']} osób, {wynik['zdjecia']} zdjęć, "
        f"metryki: {wynik['metryki']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
