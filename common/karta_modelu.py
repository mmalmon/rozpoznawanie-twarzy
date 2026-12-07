"""Karta modelu i audyt odpowiedzialnego AI (Krok 16).

DLA UCZNIÓW: po co jeszcze jedna karta, skoro mamy raporty?

Poprzednie kroki odpowiadały na wąskie pytania: *czy model rozpoznaje?*
(07), *jak wypada na trudnych zdjęciach?* (09), *czy odróżnia żywą twarz?*
(12–15), *jak znosi zniekształcenia?* (17). Każdy raport żyje osobno i łatwo
zgubić całościowy obraz.

Karta modelu to jeden dokument, który zbiera te wyniki i dodaje to, czego
nie ma w żadnym pojedynczym raporcie:

  - **przeznaczenie** — do czego model wolno używać, a do czego nie,
  - **dane** — kto i ile zdjęć widział model,
  - **metryki** — najważniejsze liczby z każdego etapu,
  - **ryzyka** — co może pójść źle i jak to ograniczamy,
  - **checklista odpowiedzialnego AI** — co jest zrobione, co wymaga uwagi,
  - **ograniczenia i rekomendacje** — uczciwy opis tego, czego projekt
    jeszcze nie potrafi.

To nie jest dokument urzędowy ani certyfikat. To narzędzie dydaktyczne:
uczy, że wdrożenie modelu to nie tylko accuracy, ale też zgoda, prywatność,
monitoring i procedura odwoławcza.

Moduł czyta wyłącznie pliki JSON i liczy pliki na dysku — nie ładuje sieci
ani nie potrzebuje GPU. Dzięki temu audyt jest szybki i bezpieczny.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

KORZEN_PROJEKTU = Path(__file__).resolve().parent.parent
FOLDER_MODELI = KORZEN_PROJEKTU / "models"
FOLDER_KARTY = FOLDER_MODELI / "karta_modelu"
FOLDER_WYKRESOW = FOLDER_KARTY / "wykresy"
PLIK_JSON = FOLDER_KARTY / "karta_modelu.json"
PLIK_MARKDOWN = FOLDER_KARTY / "karta_modelu.md"

PLIK_WZORCOW = FOLDER_MODELI / "wzorce_osob.json"
FOLDER_PRZETWORZONE = KORZEN_PROJEKTU / "data" / "processed"
FOLDER_ZYCIE = KORZEN_PROJEKTU / "data" / "liveness"
PLIK_GITIGNORE = KORZEN_PROJEKTU / ".gitignore"

WERSJA_KARTY = 1

# Te same rozszerzenia co w common/embeddingi.py. Trzymamy je lokalnie,
# żeby audyt nie importował PyTorcha tylko po to, by policzyć pliki.
ROZSZERZENIA_OBRAZOW = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

KOLEJNOSC_KATEGORII = (
    "Dane",
    "Model",
    "Bezpieczeństwo",
    "Prywatność",
    "Człowiek w pętli",
    "Eksploatacja",
    "Dokumentacja",
)

ETYKIETY_STATUSU = {
    "spelnione": "Spełnione",
    "uwaga": "Uwaga",
    "brak": "Brak",
    "nie_dotyczy": "Nie dotyczy",
}

# Źródła, które karta próbuje zebrać. Kolejność ma znaczenie: od najbardziej
# podstawowych metryk do najbardziej szczegółowych.
ZRODLA = (
    {
        "klucz": "ewaluacja",
        "nazwa": "Ewaluacja (07)",
        "sciezki": (FOLDER_MODELI / "ewaluacja" / "raport_ewaluacji.json",),
        "opis": "Podstawowe metryki na zbiorze testowym.",
        "wymagane": True,
    },
    {
        "klucz": "test_trudny",
        "nazwa": "Test trudny (09)",
        "sciezki": (FOLDER_MODELI / "test_trudny" / "raport_test_trudny.json",),
        "opis": "Ten sam model na zdjęciach z innych warunków.",
        "wymagane": True,
    },
    {
        "klucz": "eksperymenty",
        "nazwa": "Eksperymenty (08)",
        "sciezki": (FOLDER_MODELI / "eksperymenty" / "raport_eksperymentow.json",),
        "opis": "Wpływ liczby zdjęć, jasności, k w k-NN i progu.",
        "wymagane": False,
    },
    {
        "klucz": "antyspoofing",
        "nazwa": "Antyspoofing (12)",
        "sciezki": (FOLDER_MODELI / "antyspoofing" / "raport_antyspoofing.json",),
        "opis": "Heurystyka życia na próbkach żywych twarzy i ataków.",
        "wymagane": True,
    },
    {
        "klucz": "antyspoofing_uczony",
        "nazwa": "Uczony antyspoofing (14)",
        "sciezki": (
            FOLDER_MODELI / "antyspoofing_uczony" / "raport_uczony_antyspoofing.json",
            FOLDER_MODELI / "fuzja_zycia" / "demo" / "raport_uczony_antyspoofing.json",
        ),
        "opis": "Model uczony odróżniania żywych twarzy od ataków.",
        "wymagane": False,
    },
    {
        "klucz": "fuzja_zycia",
        "nazwa": "Fuzja życia (15)",
        "sciezki": (
            FOLDER_MODELI / "fuzja_zycia" / "raport_fuzja_zycia.json",
            FOLDER_MODELI / "fuzja_zycia" / "demo" / "raport_fuzja_zycia.json",
        ),
        "opis": "Połączenie heurystyki i modelu uczonego.",
        "wymagane": False,
    },
    {
        "klucz": "odpornosc",
        "nazwa": "Test odporności (17)",
        "sciezki": (FOLDER_MODELI / "odpornosc" / "raport_odpornosc.json",),
        "opis": "Wpływ ciemności, rozmycia, JPEG, szumu i innych zaburzeń.",
        "wymagane": True,
    },
)


# =========================================================================
# Wczytywanie raportów
# =========================================================================
def _wzgledna(sciezka: Path) -> str:
    try:
        return str(sciezka.relative_to(KORZEN_PROJEKTU))
    except ValueError:
        return sciezka.name


def _czy_demo(sciezka: Path, dane: dict) -> bool:
    """Rozpoznaje raport policzony na danych demo.

    Sprawdzamy trzy miejsca, bo raporty powstawały w różnych krokach:
    ścieżkę pliku, pole `zrodlo` i pole `dane.folder`.
    """
    if "demo" in sciezka.parts:
        return True
    if dane.get("demo") is True:
        return True
    zrodlo = str(dane.get("zrodlo") or "").lower()
    folder = str((dane.get("dane") or {}).get("folder") or "").lower()
    return "demo" in zrodlo or "demo" in folder


def wczytaj_raporty(zrodla=ZRODLA) -> list[dict]:
    """Czyta dostępne raporty i zwraca ich metadane razem z treścią JSON.

    Brak pliku nie jest błędem — to ważna informacja audytowa. Dlatego każdy
    wpis ma pole `dostepny`, a nie rzuca wyjątkiem.
    """
    wynik: list[dict] = []
    for zrodlo in zrodla:
        wpis = {
            "klucz": zrodlo["klucz"],
            "nazwa": zrodlo["nazwa"],
            "opis": zrodlo.get("opis", ""),
            "wymagane": bool(zrodlo.get("wymagane")),
            "dostepny": False,
            "sciezka": None,
            "wzgledna_sciezka": None,
            "wygenerowano": None,
            "demo": False,
            "blad": "Brak pliku raportu.",
            "dane": None,
        }
        for sciezka in zrodlo.get("sciezki", ()):
            if not sciezka.is_file():
                continue
            try:
                dane = json.loads(sciezka.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as blad:
                wpis["blad"] = f"Nie można odczytać {sciezka.name}: {blad}"
                continue
            wpis.update(
                {
                    "dostepny": True,
                    "sciezka": str(sciezka),
                    "wzgledna_sciezka": _wzgledna(sciezka),
                    "wygenerowano": dane.get("wygenerowano"),
                    "demo": _czy_demo(sciezka, dane),
                    "blad": None,
                    "dane": dane,
                }
            )
            break
        wynik.append(wpis)
    return wynik


def _zrodlo(zrodla: list[dict], klucz: str) -> dict | None:
    return next((wpis for wpis in zrodla if wpis["klucz"] == klucz), None)


# =========================================================================
# Model i dane
# =========================================================================
def sprawdz_model(sciezka: Path = PLIK_WZORCOW) -> dict:
    """Sprawdza plik wzorców: osoby, progi, liczbę i wymiar prototypów."""
    wynik = {
        "dostepny": False,
        "blad": None,
        "osoby": [],
        "progi": {},
        "liczba_prototypow": {},
        "wymiar_z_prototypow": None,
        "wymiar_z_metadanych": None,
        "zgodnosc_wymiaru": None,
        "wersja_przygotowania_obrazu": None,
        "ustawienia_treningu": None,
        "mtime": None,
        "rozmiar_bajtow": None,
    }
    if not sciezka.is_file():
        wynik["blad"] = "Brak pliku models/wzorce_osob.json. Najpierw uruchom trening (03)."
        return wynik

    try:
        dane = json.loads(sciezka.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as blad:
        wynik["blad"] = f"Plik wzorców jest uszkodzony: {blad}"
        return wynik

    osoby = dane.get("osoby") or {}
    wynik["dostepny"] = True
    wynik["wersja_przygotowania_obrazu"] = dane.get("wersja_przygotowania_obrazu")
    wynik["ustawienia_treningu"] = dane.get("ustawienia_treningu")
    wynik["wymiar_z_metadanych"] = dane.get("wymiar_cech")
    try:
        wynik["mtime"] = datetime.fromtimestamp(sciezka.stat().st_mtime).isoformat(
            timespec="seconds"
        )
        wynik["rozmiar_bajtow"] = sciezka.stat().st_size
    except OSError:
        pass

    wymiary: dict[str, int | None] = {}
    for nazwa, wpis in osoby.items():
        prototypy = wpis.get("prototypy") or []
        wynik["osoby"].append(nazwa)
        try:
            wynik["progi"][nazwa] = round(float(wpis.get("prog_podobienstwa")), 4)
        except (TypeError, ValueError):
            wynik["progi"][nazwa] = None
        wynik["liczba_prototypow"][nazwa] = len(prototypy)
        pierwszy = prototypy[0] if prototypy else None
        wymiary[nazwa] = len(pierwszy) if isinstance(pierwszy, list) else None

    wynik["osoby"].sort()
    wymiary_rozne = {wymiar for wymiar in wymiary.values() if wymiar is not None}
    if len(wymiary_rozne) == 1:
        wynik["wymiar_z_prototypow"] = wymiary_rozne.pop()
    elif len(wymiary_rozne) > 1:
        wynik["blad"] = "Prototypy różnych osób mają różne wymiary."

    wynik["zgodnosc_wymiaru"] = (
        wynik["wymiar_z_prototypow"] is not None
        and wynik["wymiar_z_metadanych"] == wynik["wymiar_z_prototypow"]
    )
    return wynik


def policz_zdjecia(folder: Path) -> dict[str, int]:
    """Liczy zdjęcia w podfolderach-klasach (np. train/gracjan)."""
    if not folder.is_dir():
        return {}
    wynik: dict[str, int] = {}
    for podfolder in sorted(folder.iterdir()):
        if not podfolder.is_dir() or podfolder.name.startswith("."):
            continue
        wynik[podfolder.name] = sum(
            1
            for plik in podfolder.iterdir()
            if plik.is_file() and plik.suffix.lower() in ROZSZERZENIA_OBRAZOW
        )
    return wynik


def _policz_klasy(folder: Path) -> dict[str, int]:
    return {
        klasa: (
            sum(
                1
                for plik in (folder / klasa).iterdir()
                if plik.is_file() and plik.suffix.lower() in ROZSZERZENIA_OBRAZOW
            )
            if (folder / klasa).is_dir()
            else 0
        )
        for klasa in ("zywe", "atak")
    }


def sprawdz_dane(
    folder_przetworzone: Path = FOLDER_PRZETWORZONE,
    folder_zycia: Path = FOLDER_ZYCIE,
) -> dict:
    """Liczy zdjęcia w podziale train/val/test oraz próbki życia."""
    podzial = {
        nazwa: policz_zdjecia(folder_przetworzone / nazwa)
        for nazwa in ("train", "val", "test")
    }
    zycie = {
        "prawdziwe": _policz_klasy(folder_zycia),
        "demo": _policz_klasy(folder_zycia / "demo"),
    }
    return {
        "podzial": podzial,
        "suma": {
            nazwa: sum(podzial[nazwa].values()) for nazwa in podzial
        },
        "zycie": zycie,
        "test_osoby": sorted(podzial["test"].keys()),
    }


# =========================================================================
# Prywatność
# =========================================================================
def sprawdz_prywatnosc() -> dict:
    """Sprawdza, czy w projekcie są mechanizmy ochrony danych osobowych."""
    tresc_gitignore = ""
    if PLIK_GITIGNORE.is_file():
        try:
            tresc_gitignore = PLIK_GITIGNORE.read_text(encoding="utf-8")
        except OSError:
            tresc_gitignore = ""

    retencja: dict[str, int] = {}
    try:
        from common.rejestr import RETENCJA_DNI as retencja_rejestru

        retencja["rejestr_dni"] = int(retencja_rejestru)
    except Exception:  # noqa: BLE001 - audyt nie może się wywrócić
        retencja["rejestr_dni"] = 0
    try:
        from common.audyt_dostepu import RETENCJA_DNI as retencja_audytu

        retencja["audyt_dni"] = int(retencja_audytu)
    except Exception:  # noqa: BLE001
        retencja["audyt_dni"] = 0

    return {
        "gitignore_chroni_dane": (
            "data/raw/*" in tresc_gitignore and "models/*" in tresc_gitignore
        ),
        "plik_usuwania": (KORZEN_PROJEKTU / "06_usun_dane_osoby.py").is_file(),
        "modul_usuwania": (KORZEN_PROJEKTU / "common" / "dane_osob.py").is_file(),
        "rejestr": (KORZEN_PROJEKTU / "common" / "rejestr.py").is_file(),
        "audyt": (KORZEN_PROJEKTU / "common" / "audyt_dostepu.py").is_file(),
        "retencja": retencja,
    }


# =========================================================================
# Metryki z raportów
# =========================================================================
def _liczba(wartosc) -> float | None:
    if wartosc is None or isinstance(wartosc, bool):
        return None
    try:
        return float(wartosc)
    except (TypeError, ValueError):
        return None


def _normalizuj_metryki(metryki: dict) -> dict:
    """Ujednolica nazwy: accuracy może być otwarta albo zamknięta."""
    accuracy = metryki.get("accuracy")
    if accuracy is None:
        accuracy = metryki.get("accuracy_otwarta")
    if accuracy is None:
        accuracy = metryki.get("accuracy_zamknieta")
    return {
        "accuracy": _liczba(accuracy),
        "far": _liczba(metryki.get("far")),
        "frr": _liczba(metryki.get("frr")),
        "eer": _liczba(metryki.get("eer")),
        "auc": _liczba(metryki.get("auc")),
    }


def _metryki_ogolne(dane: dict) -> dict:
    for klucz in ("metryki_test", "metryki", "prototypy"):
        wartosc = dane.get(klucz)
        if isinstance(wartosc, dict):
            if klucz == "prototypy":
                wartosc = wartosc.get("metryki")
            if isinstance(wartosc, dict):
                return wartosc
    return {}


def zbuduj_metryki(zrodla: list[dict]) -> list[dict]:
    """Zbiera po jednym wierszu metryk z każdego dostępnego raportu."""
    wynik: list[dict] = []
    for wpis in zrodla:
        if not wpis["dostepny"] or not isinstance(wpis.get("dane"), dict):
            continue
        dane = wpis["dane"]
        klucz = wpis["klucz"]
        opis = wpis.get("opis", "")

        if klucz == "ewaluacja":
            prototypy = dane.get("prototypy") or {}
            metryki = dict(prototypy.get("metryki") or {})
            # EER i AUC są zapisane obok metryk, a nie w środku słownika.
            for nazwa in ("eer", "auc"):
                if nazwa in prototypy:
                    metryki.setdefault(nazwa, prototypy[nazwa])
            opis = "Prototypy na zbiorze testowym"
        elif klucz == "odpornosc":
            warianty = dane.get("warianty") or []
            bazowy = next(
                (w for w in warianty if w.get("nazwa") == "oryginal"),
                warianty[0] if warianty else {},
            )
            metryki = bazowy.get("metryki") or {}
            najgorszy = None
            for wariant in warianty:
                if wariant.get("nazwa") == "oryginal":
                    continue
                delta = (wariant.get("delta") or {}).get("accuracy_otwarta")
                if delta is None:
                    continue
                if najgorszy is None or delta < najgorszy[0]:
                    najgorszy = (delta, wariant.get("etykieta") or wariant.get("nazwa"))
            opis = "Wariant oryginalny"
            if najgorszy is not None:
                opis += f"; największy spadek: {najgorszy[1]} ({najgorszy[0]:+.1%})"
        elif klucz == "eksperymenty":
            continue
        else:
            metryki = _metryki_ogolne(dane)

        znormalizowane = _normalizuj_metryki(metryki)
        if not any(wartosc is not None for wartosc in znormalizowane.values()):
            continue
        wynik.append(
            {
                "klucz": klucz,
                "zrodlo": wpis["nazwa"],
                "data": wpis.get("wygenerowano"),
                "demo": bool(wpis.get("demo")),
                "opis": opis,
                **znormalizowane,
            }
        )
    return wynik


# =========================================================================
# Checklista odpowiedzialnego AI
# =========================================================================
def _pozycja(
    kategoria: str,
    nazwa: str,
    status: str,
    opis: str,
    dowod: str = "",
    waga: int = 1,
) -> dict:
    if status not in ETYKIETY_STATUSU:
        raise ValueError(f"Nieznany status checklisty: {status}")
    return {
        "kategoria": kategoria,
        "nazwa": nazwa,
        "status": status,
        "etykieta_statusu": ETYKIETY_STATUSU[status],
        "opis": opis,
        "dowod": dowod,
        "waga": max(1, int(waga)),
    }


def _status(warunek: bool, uwaga: bool = False) -> str:
    if warunek:
        return "spelnione"
    return "uwaga" if uwaga else "brak"


def zbuduj_checkliste(
    model: dict,
    dane: dict,
    zrodla: list[dict],
    prywatnosc: dict | None = None,
) -> list[dict]:
    """Buduje listę kontrolną: co jest zrobione, co wymaga uwagi, czego brak."""
    if prywatnosc is None:
        prywatnosc = sprawdz_prywatnosc()

    ewaluacja = _zrodlo(zrodla, "ewaluacja")
    test_trudny = _zrodlo(zrodla, "test_trudny")
    odpornosc = _zrodlo(zrodla, "odpornosc")
    antyspoofing = _zrodlo(zrodla, "antyspoofing")
    uczony = _zrodlo(zrodla, "antyspoofing_uczony")
    fuzja = _zrodlo(zrodla, "fuzja_zycia")

    liczba_osob = len(model.get("osoby") or [])
    ma_ci = bool(
        ((ewaluacja or {}).get("dane") or {})
        .get("prototypy", {})
        .get("przedzialy_ufnosci")
    )
    fuzja_realna = bool(fuzja and fuzja.get("dostepny") and not fuzja.get("demo"))
    fuzja_demo = bool(fuzja and fuzja.get("dostepny") and fuzja.get("demo"))

    pozycje = [
        _pozycja(
            "Dane",
            "Zgoda i cel zbierania",
            "uwaga",
            "Projekt edukacyjny. Przed zbiórką zdjęć potrzebna jest świadoma "
            "zgoda, a w repozytorium nie ma podpisanych zgód (i nie powinno "
            "ich być). Prowadzący musi potwierdzić ten warunek poza kodem.",
            "Brak weryfikowalnego dokumentu w repozytorium.",
            waga=3,
        ),
        _pozycja(
            "Dane",
            "Minimalizacja i brak danych w repozytorium",
            _status(bool(prywatnosc.get("gitignore_chroni_dane"))),
            "Zdjęcia, modele i rejestry są wyłączone z repozytorium przez "
            ".gitignore. Do repozytorium trafia kod, a nie wizerunki osób.",
            "Wpis data/raw/* i models/* w .gitignore.",
            waga=3,
        ),
        _pozycja(
            "Dane",
            "Podział grupowy bez wycieku",
            _status(
                (KORZEN_PROJEKTU / "02_podzial_danych.py").is_file()
                and bool(ewaluacja and ewaluacja.get("dostepny"))
            ),
            "Wszystkie zdjęcia jednej osoby trafiają do jednego zbioru "
            "(train, val albo test). Dzięki temu test nie powtarza zdjęć, "
            "na których model się uczył.",
            "Skrypt 02_podzial_danych.py i raport ewaluacji.",
            waga=3,
        ),
        _pozycja(
            "Dane",
            "Reprezentatywność próby",
            "spelnione" if liczba_osob >= 10 else "uwaga" if liczba_osob >= 3 else "brak",
            f"Model obejmuje {liczba_osob} os. To za mało, by mówić o całej "
            "populacji. Wyniki opisują te konkretne osoby i warunki, a nie "
            "wszystkich ludzi.",
            f"Osoby w models/wzorce_osob.json: {', '.join(model.get('osoby') or []) or 'brak'}.",
            waga=3,
        ),
        _pozycja(
            "Model",
            "Wytrenowane wzorce",
            _status(bool(model.get("dostepny"))),
            "Plik wzorców zawiera prototypy i progi podobieństwa. Bez niego "
            "nie ma czego oceniać.",
            model.get("blad") or "models/wzorce_osob.json",
            waga=3,
        ),
        _pozycja(
            "Model",
            "Ewaluacja na zbiorze testowym",
            _status(bool(ewaluacja and ewaluacja.get("dostepny"))),
            "Metryki policzono na zdjęciach, których nie użyto do budowy "
            "wzorców ani do kalibracji progów.",
            (ewaluacja or {}).get("wzgledna_sciezka") or "Brak raportu 07.",
            waga=3,
        ),
        _pozycja(
            "Model",
            "Przedziały ufności",
            _status(ma_ci),
            "Każda metryka ma przedział ufności. Przy małej próbie przedział "
            "jest szeroki i to też jest ważna informacja.",
            "Pole przedzialy_ufnosci w raporcie ewaluacji." if ma_ci else "Brak CI.",
            waga=2,
        ),
        _pozycja(
            "Model",
            "Test trudny na innych warunkach",
            _status(bool(test_trudny and test_trudny.get("dostepny"))),
            "Zdjęcia z innego dnia, urządzenia i światła to najlepszy test "
            "generalizacji. Zniekształcenia syntetyczne (krok 17) go nie zastąpią.",
            (test_trudny or {}).get("wzgledna_sciezka") or "Brak raportu 09.",
            waga=3,
        ),
        _pozycja(
            "Model",
            "Test odporności na zniekształcenia",
            _status(bool(odpornosc and odpornosc.get("dostepny"))),
            "Sprawdza, jak szybko spada jakość przy ciemności, rozmyciu, "
            "kompresji i innych zaburzeniach.",
            (odpornosc or {}).get("wzgledna_sciezka") or "Brak raportu 17.",
            waga=2,
        ),
        _pozycja(
            "Bezpieczeństwo",
            "Antyspoofing: żywa twarz",
            _status(
                bool(
                    (antyspoofing and antyspoofing.get("dostepny"))
                    or (uczony and uczony.get("dostepny"))
                )
            ),
            "System powinien odróżniać prawdziwą twarz od zdjęcia lub ekranu. "
            "Samo rozpoznanie osoby tego nie zapewnia.",
            "Raporty 12 i/lub 14.",
            waga=3,
        ),
        _pozycja(
            "Bezpieczeństwo",
            "Fuzja sygnałów życia",
            "spelnione" if fuzja_realna else "uwaga" if fuzja_demo else "brak",
            "Połączenie heurystyki i modelu uczonego daje drugi niezależny "
            "sygnał. Wersja demo pokazuje mechanizm, ale nie jest dowodem "
            "skuteczności na prawdziwych atakach.",
            (fuzja or {}).get("wzgledna_sciezka") or "Brak raportu 15.",
            waga=2,
        ),
        _pozycja(
            "Bezpieczeństwo",
            "Audyt decyzji dostępu",
            _status(
                bool(prywatnosc.get("audyt"))
                and (KORZEN_PROJEKTU / "16_kontrola_dostepu.py").is_file(),
                uwaga=True,
            ),
            "Decyzje dostęp/odmowa powinny być zapisywane bez zdjęć, z datą "
            "i powodem. Audyt pozwala wykryć błąd lub atak po fakcie.",
            "common/audyt_dostepu.py i 16_kontrola_dostepu.py.",
            waga=2,
        ),
        _pozycja(
            "Prywatność",
            "Usuwanie danych osób",
            _status(
                bool(prywatnosc.get("plik_usuwania"))
                and bool(prywatnosc.get("modul_usuwania"))
            ),
            "Musi istnieć sposób usunięcia zdjęć i wzorców osoby, gdy cofnie "
            "zgodę. To warunek zgodności z zasadą prawa do usunięcia danych.",
            "06_usun_dane_osoby.py i common/dane_osob.py.",
            waga=3,
        ),
        _pozycja(
            "Prywatność",
            "Retencja rejestru i audytu",
            _status(
                (prywatnosc.get("retencja") or {}).get("rejestr_dni", 0) > 0
                and (prywatnosc.get("retencja") or {}).get("audyt_dni", 0) > 0
            ),
            "Wpisy w rejestrze obecności i audycie dostępu są automatycznie "
            "usuwane po 90 dniach. Długotrwałe przechowywanie zwiększa ryzyko.",
            str(prywatnosc.get("retencja") or {}),
            waga=2,
        ),
        _pozycja(
            "Człowiek w pętli",
            "Jawny próg decyzyjny",
            _status(bool(model.get("progi"))),
            "Próg podobieństwa jest zapisany i widoczny. Uczeń może sprawdzić, "
            "dlaczego system uznał twarz za znaną albo nieznaną.",
            str(model.get("progi") or {}),
            waga=2,
        ),
        _pozycja(
            "Człowiek w pętli",
            "Niepewność pokazana użytkownikowi",
            _status(ma_ci),
            "Panel i raporty pokazują przedziały ufności, a nie tylko jedną "
            "liczbę. To chroni przed nadinterpretacją wyniku.",
            "CI w raporcie ewaluacji." if ma_ci else "Brak CI.",
            waga=2,
        ),
        _pozycja(
            "Człowiek w pętli",
            "Procedura odwoławcza",
            "brak",
            "Brak formalnej ścieżki odwołania od decyzji systemu. W praktyce "
            "osoba odrzucona powinna móc poprosić człowieka o weryfikację.",
            "Do ustalenia przez prowadzącego.",
            waga=3,
        ),
        _pozycja(
            "Eksploatacja",
            "Monitoring dryfu",
            "brak",
            "Brak okresowego porównywania nowych danych z raportem. Model "
            "może tracić jakość, gdy zmieni się kamera, światło albo osoby.",
            "Rekomendacja: powtarzać ewaluację co miesiąc lub po zmianie danych.",
            waga=3,
        ),
        _pozycja(
            "Dokumentacja",
            "Karta modelu i ograniczenia",
            "spelnione",
            "Ten dokument opisuje przeznaczenie, dane, metryki, ryzyka i "
            "ograniczenia. Jest częścią projektu, a nie dodatkiem po fakcie.",
            "models/karta_modelu/karta_modelu.md",
            waga=2,
        ),
    ]
    return pozycje


def _oblicz_gotowosc(checklista: list[dict]) -> dict:
    kategorie: dict[str, dict] = {}
    for pozycja in checklista:
        if pozycja["status"] == "nie_dotyczy":
            continue
        nazwa = pozycja["kategoria"]
        kategoria = kategorie.setdefault(
            nazwa,
            {"waga": 0, "punkty": 0.0, "spelnione": 0, "uwagi": 0, "braki": 0},
        )
        waga = pozycja["waga"]
        kategoria["waga"] += waga
        if pozycja["status"] == "spelnione":
            kategoria["punkty"] += waga
            kategoria["spelnione"] += 1
        elif pozycja["status"] == "uwaga":
            kategoria["punkty"] += 0.5 * waga
            kategoria["uwagi"] += 1
        else:
            kategoria["braki"] += 1

    lista = []
    for nazwa in KOLEJNOSC_KATEGORII:
        if nazwa not in kategorie:
            continue
        kategoria = kategorie[nazwa]
        procent = (
            100.0 * kategoria["punkty"] / kategoria["waga"]
            if kategoria["waga"]
            else 0.0
        )
        lista.append(
            {
                "nazwa": nazwa,
                "procent": round(procent, 1),
                **{klucz: kategoria[klucz] for klucz in ("spelnione", "uwagi", "braki")},
            }
        )

    suma_wagi = sum(kategoria["waga"] for kategoria in kategorie.values())
    suma_punktow = sum(kategoria["punkty"] for kategoria in kategorie.values())
    procent = 100.0 * suma_punktow / suma_wagi if suma_wagi else 0.0
    poziom = "dobra" if procent >= 80 else "średnia" if procent >= 60 else "niska"
    return {
        "procent": round(procent, 1),
        "poziom": poziom,
        "kategorie": lista,
        "spelnione": sum(1 for p in checklista if p["status"] == "spelnione"),
        "uwagi": sum(1 for p in checklista if p["status"] == "uwaga"),
        "braki": sum(1 for p in checklista if p["status"] == "brak"),
    }


# =========================================================================
# Ryzyka
# =========================================================================
def _poziom_z_odsetka(wartosc: float | None) -> str:
    if wartosc is None:
        return "średnie"
    if wartosc >= 0.05:
        return "wysokie"
    if wartosc >= 0.01:
        return "średnie"
    return "niskie"


def zbuduj_ryzyka(
    model: dict,
    dane: dict,
    zrodla: list[dict],
    metryki: list[dict],
) -> list[dict]:
    """Lista ryzyk z poziomem i sposobem ograniczenia."""
    ewaluacja = next((m for m in metryki if m["klucz"] == "ewaluacja"), {})
    far = ewaluacja.get("far")
    frr = ewaluacja.get("frr")

    zycie_realne = any(
        wpis["dostepny"] and not wpis["demo"]
        for wpis in zrodla
        if wpis["klucz"] in ("antyspoofing", "antyspoofing_uczony", "fuzja_zycia")
    )
    liczba_osob = len(model.get("osoby") or [])

    ryzyka = [
        {
            "ryzyko": "Fałszywe dopuszczenie obcej osoby (FAR)",
            "poziom": _poziom_z_odsetka(far),
            "opis": (
                "System akceptuje osobę spoza bazy. To najgroźniejszy błąd "
                "w kontroli dostępu."
            ),
            "ograniczenie": (
                "Utrzymywać próg decyzyjny i sprawdzać FAR na nowych zdjęciach. "
                "Przy wzroście FAR obniżyć próg akceptacji."
            ),
        },
        {
            "ryzyko": "Odrzucenie własnej osoby (FRR)",
            "poziom": _poziom_z_odsetka(frr),
            "opis": (
                "System nie rozpoznaje osoby, która jest w bazie. Rośnie "
                "niezadowolenie i pokusa obniżenia progu."
            ),
            "ograniczenie": (
                "Zbierać więcej zdjęć w różnych warunkach i pokazywać "
                "użytkownikowi przedział ufności zamiast jednej liczby."
            ),
        },
        {
            "ryzyko": "Atak prezentacyjny (zdjęcie lub ekran)",
            "poziom": "średnie" if zycie_realne else "wysokie",
            "opis": (
                "Kamera widzi zdjęcie albo nagranie zamiast żywej twarzy. "
                "Samo rozpoznanie tego nie wykryje."
            ),
            "ograniczenie": (
                "Używać antyspoofingu i fuzji sygnałów; zbierać prawdziwe "
                "próbki ataków, a nie tylko demo."
            ),
        },
        {
            "ryzyko": "Zbyt mała i niereprezentatywna próba",
            "poziom": "wysokie" if liczba_osob < 10 else "średnie",
            "opis": (
                f"Model obejmuje {liczba_osob} os. Wynik nie przenosi się "
                "automatycznie na innych ludzi, kamery i oświetlenie."
            ),
            "ograniczenie": (
                "Traktować metryki jako opis tej próby; zbierać dane od "
                "większej liczby osób i w różnych warunkach."
            ),
        },
        {
            "ryzyko": "Dryf danych po wdrożeniu",
            "poziom": "średnie",
            "opis": (
                "Nowa kamera, inne światło albo zmiana wyglądu osób mogą "
                "obniżyć jakość bez żadnej widocznej awarii."
            ),
            "ograniczenie": (
                "Okresowo powtarzać ewaluację i porównywać wyniki z kartą "
                "modelu; zapisywać datę i warunki pomiaru."
            ),
        },
        {
            "ryzyko": "Nadużycie danych biometrycznych",
            "poziom": "średnie",
            "opis": (
                "Twarz jest daną osobową. Zbieranie bez zgody, długie "
                "przechowywanie lub brak usuwania narusza prywatność."
            ),
            "ograniczenie": (
                "Zgoda, minimalizacja, retencja 90 dni i możliwość usunięcia "
                "danych osoby (06_usun_dane_osoby.py)."
            ),
        },
        {
            "ryzyko": "Nadmierne zaufanie do automatycznej decyzji",
            "poziom": "średnie",
            "opis": (
                "Brak procedury odwoławczej oznacza, że błąd modelu staje się "
                "ostateczną decyzją."
            ),
            "ograniczenie": (
                "Zapewnić człowieka, do którego można się odwołać, i jawnie "
                "oznaczać decyzje automatyczne."
            ),
        },
    ]

    kolejnosc = {"wysokie": 0, "średnie": 1, "niskie": 2}
    ryzyka.sort(key=lambda wpis: kolejnosc.get(wpis["poziom"], 9))
    return ryzyka


# =========================================================================
# Wnioski i rekomendacje
# =========================================================================
def _brakujace(zrodla: list[dict]) -> list[str]:
    return [
        wpis["nazwa"]
        for wpis in zrodla
        if wpis.get("wymagane") and not wpis.get("dostepny")
    ]


def zbuduj_wnioski(
    model: dict,
    dane: dict,
    zrodla: list[dict],
    metryki: list[dict],
    gotowosc: dict,
) -> list[str]:
    dostepne = [wpis["nazwa"] for wpis in zrodla if wpis.get("dostepny")]
    brakujace = _brakujace(zrodla)
    wnioski = [
        f"Karta obejmuje {len(dostepne)} z {len(zrodla)} raportów projektu.",
    ]

    if brakujace:
        wnioski.append(
            "Brakuje wymaganych źródeł: " + ", ".join(brakujace) + ". "
            "Bez nich audyt jest niepełny."
        )
    else:
        wnioski.append(
            "Wszystkie wymagane raporty są dostępne. To dobry stan, ale nadal "
            "nie oznacza gotowości produkcyjnej."
        )

    ewaluacja = next((m for m in metryki if m["klucz"] == "ewaluacja"), None)
    if ewaluacja:
        wnioski.append(
            "Na zbiorze testowym prototypy osiągnęły accuracy "
            f"{_format_procent(ewaluacja.get('accuracy'))}, FAR "
            f"{_format_procent(ewaluacja.get('far'))} i FRR "
            f"{_format_procent(ewaluacja.get('frr'))}."
        )

    demo = [wpis["nazwa"] for wpis in zrodla if wpis.get("dostepny") and wpis.get("demo")]
    if demo:
        wnioski.append(
            "Raporty oznaczone jako demo: " + ", ".join(demo) + ". "
            "Pokazują mechanizm, ale nie są dowodem na prawdziwych danych."
        )

    if model.get("zgodnosc_wymiaru") is False:
        wnioski.append(
            "Metadane pliku wzorców są niespójne: pole wymiar_cech mówi "
            f"{model.get('wymiar_z_metadanych')}, a prototypy mają "
            f"{model.get('wymiar_z_prototypow')} liczb. To nie psuje "
            "rozpoznawania, ale wymaga poprawy w skrypcie 03."
        )

    if gotowosc.get("procent", 0) < 80:
        wnioski.append(
            "Gotowość dokumentacyjna jest "
            f"{_format_procent(gotowosc.get('procent', 0) / 100)}. "
            "Najpierw domknij pozycje oznaczone jako „Brak”, potem „Uwaga”."
        )

    wnioski.append(
        "To projekt edukacyjny, a nie system produkcyjny. Karta opisuje "
        "ograniczenia, zamiast je ukrywać."
    )
    return wnioski


def zbuduj_rekomendacje(
    model: dict,
    zrodla: list[dict],
    ryzyka: list[dict],
    gotowosc: dict,
) -> list[str]:
    rekomendacje: list[str] = []
    brakujace = {wpis["klucz"]: wpis["nazwa"] for wpis in zrodla if not wpis.get("dostepny")}

    if "test_trudny" in brakujace:
        rekomendacje.append(
            "Uruchom 09_test_trudny.py na zdjęciach z data/raw_test, aby "
            "sprawdzić generalizację na innych warunkach."
        )
    if "ewaluacja" in brakujace:
        rekomendacje.append("Uruchom 07_ewaluacja.py, aby mieć podstawowe metryki testowe.")
    if "odpornosc" in brakujace:
        rekomendacje.append("Uruchom 17_odpornosc.py, aby sprawdzić wrażliwość na zaburzenia.")
    if "antyspoofing" in brakujace and "antyspoofing_uczony" in brakujace:
        rekomendacje.append("Uruchom test życia (12 lub 14), aby dodać drugi sygnał bezpieczeństwa.")

    demo = [wpis["nazwa"] for wpis in zrodla if wpis.get("dostepny") and wpis.get("demo")]
    if demo:
        rekomendacje.append(
            "Zbierz prawdziwe próbki żywych twarzy i ataków, aby zastąpić "
            "raporty demo: " + ", ".join(demo) + "."
        )

    if model.get("zgodnosc_wymiaru") is False:
        rekomendacje.append(
            "Popraw zapis wymiaru cech w 03_trenowanie_modelu.py: użyj "
            "wymiaru pojedynczego prototypu, a nie liczby prototypów."
        )

    if any(wpis["poziom"] == "wysokie" for wpis in ryzyka):
        rekomendacje.append(
            "Najpierw zaadresuj ryzyka o poziomie „wysokie” — dotyczą one "
            "fałszywego dopuszczenia, ataków lub zbyt małej próby."
        )

    if gotowosc.get("procent", 0) < 80:
        rekomendacje.append(
            "Uzupełnij checklistę odpowiedzialnego AI przed pokazywaniem "
            "systemu jako „gotowego”."
        )

    rekomendacje.append(
        "Ustal prostą procedurę odwoławczą: osoba odrzucona przez system "
        "musi móc poprosić człowieka o weryfikację."
    )
    return rekomendacje


# =========================================================================
# Budowa karty
# =========================================================================
def _format_procent(wartosc: float | None) -> str:
    return f"{wartosc:.1%}" if wartosc is not None else "brak"


def zbuduj_karte(
    model: dict | None = None,
    dane: dict | None = None,
    zrodla: list[dict] | None = None,
    prywatnosc: dict | None = None,
    czas_s: float | None = None,
) -> dict:
    """Składa wszystkie sekcje w jeden słownik gotowy do zapisu JSON."""
    model = model if model is not None else sprawdz_model()
    dane = dane if dane is not None else sprawdz_dane()
    zrodla = zrodla if zrodla is not None else wczytaj_raporty()
    prywatnosc = prywatnosc if prywatnosc is not None else sprawdz_prywatnosc()

    metryki = zbuduj_metryki(zrodla)
    checklista = zbuduj_checkliste(model, dane, zrodla, prywatnosc)
    gotowosc = _oblicz_gotowosc(checklista)
    ryzyka = zbuduj_ryzyka(model, dane, zrodla, metryki)
    wnioski = zbuduj_wnioski(model, dane, zrodla, metryki, gotowosc)
    rekomendacje = zbuduj_rekomendacje(model, zrodla, ryzyka, gotowosc)

    liczba_osob = len(model.get("osoby") or [])
    liczba_zdjec_test = dane.get("suma", {}).get("test", 0)
    zycie_prawdziwe = dane.get("zycie", {}).get("prawdziwe", {})
    zycie_demo = dane.get("zycie", {}).get("demo", {})
    ma_prawdziwe_zycie = bool(
        zycie_prawdziwe.get("zywe") and zycie_prawdziwe.get("atak")
    )

    ostrzezenia = [
        "Karta opisuje projekt edukacyjny. Nie jest certyfikatem ani "
        "dokumentem dopuszczającym system do produkcji.",
        "Metryki pochodzą z małej, konkretnej próby osób i warunków. "
        "Nie przenoszą się automatycznie na innych ludzi.",
        "Ocena gotowości to procent pozycji checklisty, a nie ocena "
        "skuteczności modelu. Wysoki procent nie oznacza braku ryzyka.",
    ]
    if not ma_prawdziwe_zycie:
        ostrzezenia.append(
            "Brak prawdziwych próbek testu życia (żywe + atak). Wnioski o "
            "antyspoofingu opierają się na danych demo."
        )
    if model.get("zgodnosc_wymiaru") is False:
        ostrzezenia.append(
            "Pole wymiar_cech w models/wzorce_osob.json nie zgadza się z "
            "rzeczywistym wymiarem prototypów. To błąd metadanych."
        )

    odpornosc = _zrodlo(zrodla, "odpornosc")
    raport_odpornosci = (odpornosc or {}).get("dane") or {}
    limit_odpornosci = (raport_odpornosci.get("dane") or {}).get("limit_na_klase")
    if limit_odpornosci:
        ostrzezenia.append(
            "Raport odporności powstał na próbce (limit "
            f"{limit_odpornosci} zdjęć na klasę). To szybki screening, "
            "a nie pełny pomiar."
        )

    return {
        "wersja_karty": WERSJA_KARTY,
        "wygenerowano": datetime.now().isoformat(timespec="seconds"),
        "czas_s": round(czas_s, 1) if czas_s is not None else None,
        "identyfikacja": {
            "nazwa": "Rozpoznawanie twarzy — projekt edukacyjny",
            "typ": "embeddingi + prototypy (weryfikacja przez podobieństwo)",
            "backbone": "MobileNetV3-Small (wagi ImageNet)",
            "rozmiar_wejscia": 224,
            "wymiar_embeddingu": model.get("wymiar_z_prototypow"),
            "wymiar_w_metadanych": model.get("wymiar_z_metadanych"),
            "wersja_przygotowania_obrazu": model.get("wersja_przygotowania_obrazu"),
            "ustawienia_treningu": model.get("ustawienia_treningu") or {},
            "osoby": model.get("osoby") or [],
            "progi": model.get("progi") or {},
            "liczba_prototypow": model.get("liczba_prototypow") or {},
            "liczba_osob": liczba_osob,
            "liczba_zdjec_test": liczba_zdjec_test,
            "plik_wzorcow": _wzgledna(PLIK_WZORCOW),
            "mtime_wzorcow": model.get("mtime"),
        },
        "dane": {
            "podzial": dane.get("podzial") or {},
            "suma": dane.get("suma") or {},
            "test_osoby": dane.get("test_osoby") or [],
            "zycie": dane.get("zycie") or {},
            "prawdziwe_zycie": ma_prawdziwe_zycie,
        },
        "metryki": metryki,
        "zrodla": [
            {
                klucz: wpis[klucz]
                for klucz in (
                    "klucz",
                    "nazwa",
                    "opis",
                    "wymagane",
                    "dostepny",
                    "wzgledna_sciezka",
                    "wygenerowano",
                    "demo",
                    "blad",
                )
            }
            for wpis in zrodla
        ],
        "checklista": checklista,
        "ryzyka": ryzyka,
        "gotowosc": gotowosc,
        "wnioski": wnioski,
        "rekomendacje": rekomendacje,
        "ostrzezenia": ostrzezenia,
        "prywatnosc": prywatnosc,
        "wykresy": {},
    }


# =========================================================================
# Markdown
# =========================================================================
def _md(tekst) -> str:
    return str(tekst).replace("|", "\\|").replace("\n", " ")


def _md_procent(wartosc: float | None) -> str:
    return f"{wartosc:.1%}" if wartosc is not None else "—"


def _md_liczba(wartosc: float | None, miejsca: int = 3) -> str:
    return f"{wartosc:.{miejsca}f}" if wartosc is not None else "—"


def zbuduj_markdown(karta: dict) -> str:
    """Renderuje kartę do czytelnego Markdown (do repo lub wydruku)."""
    identyfikacja = karta.get("identyfikacja") or {}
    dane = karta.get("dane") or {}
    gotowosc = karta.get("gotowosc") or {}
    linie: list[str] = []

    linie.append("# Karta modelu — rozpoznawanie twarzy")
    linie.append("")
    linie.append(
        "> **To karta projektu edukacyjnego, nie certyfikat.** Opisuje, co "
        "model potrafi, czego nie potrafi i jakie ryzyka pozostają. "
        "Nie dopuszcza systemu do użycia produkcyjnego."
    )
    linie.append("")
    linie.append(f"Wygenerowano: **{karta.get('wygenerowano', '—')}**")
    if karta.get("czas_s") is not None:
        linie.append(f" Czas audytu: **{karta['czas_s']} s**")
    linie.append("")
    linie.append(
        f"Gotowość dokumentacyjna: **{gotowosc.get('procent', 0):.1f}%** "
        f"({gotowosc.get('poziom', 'brak')}). "
        f"Spełnione: {gotowosc.get('spelnione', 0)}, "
        f"uwagi: {gotowosc.get('uwagi', 0)}, "
        f"braki: {gotowosc.get('braki', 0)}."
    )
    linie.append("")

    # ---------------------------------------------------------- identyfikacja
    linie.append("## 1. Identyfikacja modelu")
    linie.append("")
    linie.append("| Pole | Wartość |")
    linie.append("| --- | --- |")
    for etykieta, klucz in (
        ("Nazwa", "nazwa"),
        ("Typ", "typ"),
        ("Backbone", "backbone"),
        ("Rozmiar wejścia", "rozmiar_wejscia"),
        ("Wymiar embeddingu", "wymiar_embeddingu"),
        ("Wersja przygotowania obrazu", "wersja_przygotowania_obrazu"),
        ("Liczba osób", "liczba_osob"),
        ("Liczba zdjęć testowych", "liczba_zdjec_test"),
    ):
        linie.append(f"| {etykieta} | {_md(identyfikacja.get(klucz, '—'))} |")
    linie.append("")

    # Ustawienia treningu: ważne, żeby karta mówiła wprost, że rozpoznawanie
    # nie ma epok. Inaczej czytelnik dopisze sobie „0 epok” i pomyśli, że
    # model w ogóle nie był trenowany.
    ustawienia = identyfikacja.get("ustawienia_treningu") or {}
    if ustawienia:
        linie.append("**Ustawienia treningu:**")
        linie.append("")
        linie.append("| Ustawienie | Wartość |")
        linie.append("| --- | --- |")
        etykiety_ustawien = (
            ("Tryb", "tryb"),
            ("Urządzenie", "urzadzenie_wykonane"),
            ("Preset", "preset"),
            ("Batch size", "batch_size"),
            ("Margines progu", "margines_bezpieczenstwa"),
            ("Warianty jasności", "warianty_jasnosci"),
            ("Maks. prototypów na wariant", "maks_wzorcow_na_jasnosc"),
            ("Workers", "liczba_workerow"),
            ("Epoki", "epoki"),
        )
        for etykieta, klucz in etykiety_ustawien:
            wartosc = ustawienia.get(klucz, "—")
            if wartosc is None:
                wartosc = "nie dotyczy (brak douczania sieci)"
            if isinstance(wartosc, list):
                wartosc = ", ".join(str(element) for element in wartosc)
            linie.append(f"| {etykieta} | {_md(wartosc)} |")
        linie.append("")

    osoby = identyfikacja.get("osoby") or []
    progi = identyfikacja.get("progi") or {}
    linie.append("**Osoby i progi:**")
    linie.append("")
    if osoby:
        linie.append("| Osoba | Próg | Liczba prototypów |")
        linie.append("| --- | ---: | ---: |")
        for osoba in osoby:
            linie.append(
                f"| {_md(osoba)} | {_md_liczba(progi.get(osoba), 2)} | "
                f"{identyfikacja.get('liczba_prototypow', {}).get(osoba, '—')} |"
            )
    else:
        linie.append("_Brak wytrenowanych wzorców._")
    linie.append("")

    # ------------------------------------------------------------------ dane
    linie.append("## 2. Dane")
    linie.append("")
    podzial = dane.get("podzial") or {}
    suma = dane.get("suma") or {}
    linie.append("| Zbiór | Zdjęcia |")
    linie.append("| --- | ---: |")
    for nazwa in ("train", "val", "test"):
        linie.append(f"| {nazwa} | {suma.get(nazwa, 0)} |")
    linie.append("")
    if podzial:
        linie.append("**Zdjęcia w podziale testowym:**")
        linie.append("")
        for klasa, liczba in sorted((podzial.get("test") or {}).items()):
            linie.append(f"- {_md(klasa)}: {liczba}")
        linie.append("")
    zycie = dane.get("zycie") or {}
    linie.append("**Test życia:**")
    linie.append("")
    for zbior in ("prawdziwe", "demo"):
        klasy = zycie.get(zbior) or {}
        linie.append(
            f"- {zbior}: żywe {klasy.get('zywe', 0)}, "
            f"atak {klasy.get('atak', 0)}"
        )
    linie.append("")
    if not dane.get("prawdziwe_zycie"):
        linie.append(
            "> Brak prawdziwych próbek „żywe + atak”. Wnioski o "
            "antyspoofingu dotyczą wyłącznie danych demo."
        )
        linie.append("")

    # --------------------------------------------------------------- metryki
    linie.append("## 3. Metryki")
    linie.append("")
    metryki = karta.get("metryki") or []
    if metryki:
        linie.append("| Źródło | Data | Accuracy | FAR | FRR | EER | AUC | Uwagi |")
        linie.append("| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |")
        for wpis in metryki:
            demo = " (demo)" if wpis.get("demo") else ""
            linie.append(
                f"| {_md(wpis.get('zrodlo', '—'))}{demo} | "
                f"{_md((wpis.get('data') or '—').replace('T', ' '))} | "
                f"{_md_procent(wpis.get('accuracy'))} | "
                f"{_md_procent(wpis.get('far'))} | "
                f"{_md_procent(wpis.get('frr'))} | "
                f"{_md_procent(wpis.get('eer'))} | "
                f"{_md_liczba(wpis.get('auc'))} | "
                f"{_md(wpis.get('opis', ''))} |"
            )
    else:
        linie.append("_Brak raportów z metrykami._")
    linie.append("")

    # ----------------------------------------------------------- checklista
    linie.append("## 4. Checklista odpowiedzialnego AI")
    linie.append("")
    linie.append("| Kategoria | Pozycja | Status | Opis |")
    linie.append("| --- | --- | --- | --- |")
    for pozycja in karta.get("checklista") or []:
        linie.append(
            f"| {_md(pozycja.get('kategoria', '—'))} | "
            f"{_md(pozycja.get('nazwa', '—'))} | "
            f"{_md(pozycja.get('etykieta_statusu', '—'))} | "
            f"{_md(pozycja.get('opis', ''))} |"
        )
    linie.append("")

    # --------------------------------------------------------------- ryzyka
    linie.append("## 5. Ryzyka")
    linie.append("")
    linie.append("| Ryzyko | Poziom | Ograniczenie |")
    linie.append("| --- | --- | --- |")
    for ryzyko in karta.get("ryzyka") or []:
        linie.append(
            f"| {_md(ryzyko.get('ryzyko', '—'))} | "
            f"{_md(ryzyko.get('poziom', '—'))} | "
            f"{_md(ryzyko.get('ograniczenie', ''))} |"
        )
    linie.append("")

    # ------------------------------------------------------------- źródła
    linie.append("## 6. Ślad audytowy")
    linie.append("")
    linie.append("| Źródło | Plik | Data | Status |")
    linie.append("| --- | --- | --- | --- |")
    for zrodlo in karta.get("zrodla") or []:
        status = "dostępny" if zrodlo.get("dostepny") else "brak"
        if zrodlo.get("demo"):
            status += " (demo)"
        if zrodlo.get("blad"):
            status += f": {zrodlo['blad']}"
        linie.append(
            f"| {_md(zrodlo.get('nazwa', '—'))} | "
            f"{_md(zrodlo.get('wzgledna_sciezka') or '—')} | "
            f"{_md((zrodlo.get('wygenerowano') or '—').replace('T', ' '))} | "
            f"{_md(status)} |"
        )
    linie.append("")

    # ------------------------------------------------------------ wnioski
    linie.append("## 7. Wnioski")
    linie.append("")
    for wniosek in karta.get("wnioski") or []:
        linie.append(f"- {wniosek}")
    linie.append("")

    linie.append("## 8. Rekomendacje")
    linie.append("")
    for rekomendacja in karta.get("rekomendacje") or []:
        linie.append(f"- {rekomendacja}")
    linie.append("")

    linie.append("## 9. Ostrzeżenia")
    linie.append("")
    for ostrzezenie in karta.get("ostrzezenia") or []:
        linie.append(f"- {ostrzezenie}")
    linie.append("")

    linie.append("---")
    linie.append("")
    linie.append(
        "Karta powstała w ramach kroku 16 projektu. Aby ją odświeżyć, "
        "uruchom `python 18_karta_modelu.py` lub panel → **Karta modelu**."
    )
    linie.append("")
    return "\n".join(linie)


# =========================================================================
# Zapis i wykres
# =========================================================================
def zapisz_karte(karta: dict) -> tuple[Path, Path]:
    """Zapisuje JSON i Markdown atomowo (najpierw plik tymczasowy)."""
    FOLDER_KARTY.mkdir(parents=True, exist_ok=True)
    for sciezka, tresc in (
        (PLIK_JSON, json.dumps(karta, ensure_ascii=False, indent=2)),
        (PLIK_MARKDOWN, zbuduj_markdown(karta)),
    ):
        tymczasowa = sciezka.with_suffix(sciezka.suffix + ".tmp")
        tymczasowa.write_text(tresc, encoding="utf-8")
        tymczasowa.replace(sciezka)
    return PLIK_JSON, PLIK_MARKDOWN


def wykres_gotowosci(karta: dict, sciezka: Path) -> None:
    """Poziome słupki: procent gotowości w każdej kategorii checklisty."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    kategorie = (karta.get("gotowosc") or {}).get("kategorie") or []
    etykiety = [wpis.get("nazwa", "—") for wpis in kategorie]
    wartosci = [wpis.get("procent", 0.0) for wpis in kategorie]
    kolory = [
        "#198754" if wartosc >= 80 else "#fd7e14" if wartosc >= 60 else "#dc3545"
        for wartosc in wartosci
    ]

    rysunek, os = plt.subplots(figsize=(8.5, 4.6))
    os.barh(etykiety, wartosci, color=kolory)
    os.set_xlim(0.0, 100.0)
    os.set_xlabel("gotowość dokumentacyjna (%)")
    os.set_title("Checklista odpowiedzialnego AI — według kategorii")
    os.grid(axis="x", alpha=0.25)
    for indeks, wartosc in enumerate(wartosci):
        os.text(
            wartosc + 1.0,
            indeks,
            f"{wartosc:.0f}%",
            va="center",
            fontsize=8,
        )
    rysunek.tight_layout()
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    rysunek.savefig(sciezka, dpi=140)
    plt.close(rysunek)
