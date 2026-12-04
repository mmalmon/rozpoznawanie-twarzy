"""Krok 13: fuzja dwóch metod - heurystyki i modelu uczonego.

DLA UCZNIÓW - po co łączyć dwie metody?

W kroku 10 zbudowaliśmy heurystykę (ostrość, piki FFT), a w kroku 12 model
uczony na 14 cechach. Każda metoda ma swoje słabości:

- heurystyka jest przejrzysta, ale jej progi wybraliśmy ręcznie,
- model uczony lepiej wykorzystuje dane, ale przy małym zbiorze bywa niestabilny.

Fuzja to prosta obserwacja: jeśli dwie metody patrzą na obraz trochę inaczej,
można połączyć ich wyniki. Zamiast zgadywać, która jest lepsza, uczymy się
wagi na **walidacji** i sprawdzamy wynik na **teście**. To ważna lekcja:
decyzję o połączeniu metod podejmujemy na danych, których model nie widział.

Reguła jest celowo prosta i czytelna:

    wynik = waga * heurystyka + (1 - waga) * model

Szukamy wagi, przy której na walidacji EER jest najmniejszy. Próg decyzyjny
wybieramy na walidacji, a wynik końcowy mierzymy tylko na teście.

WAŻNE: fuzja nie jest "magicznym połączeniem". Jeśli oba sygnały są bardzo
podobne (wysoka korelacja), fuzja niewiele da. Raport zawsze pokazuje
korelację i porównanie z pojedynczymi metodami.
"""

from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path

import numpy as np

from common.imgio import wczytaj_obraz
from common.liveness import FOLDER_PROBEK, ocen_zycie
from common.metryki import krzywa_i_eer
from common.uczony_antyspoofing import (
    BrakDanych,
    BrakModeluUczonego,
    DOMYSLNY_SEED,
    metryki_binarne,
    ocen_zycie_uczony,
    podziel_probki,
    wczytaj_model,
    wczytaj_probki,
)

KORZEN = Path(__file__).resolve().parent.parent
FOLDER_FUZJI = KORZEN / "models" / "fuzja_zycia"
PLIK_REGULY = FOLDER_FUZJI / "regula.json"
PLIK_RAPORTU = FOLDER_FUZJI / "raport_fuzja_zycia.json"

DOMYSLNA_WAGA = 0.5


def _zapisz_json(dane: dict, sciezka: Path) -> Path:
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    with open(sciezka, "w", encoding="utf-8") as plik:
        json.dump(dane, plik, ensure_ascii=False, indent=2)
        plik.write("\n")
    return sciezka


def _prog_na_walidacji(y: np.ndarray, wyniki: np.ndarray) -> float:
    """Próg, przy którym FAR i FRR są najbliżej siebie (EER)."""
    najlepszy = 0.5
    najlepszy_klucz = (1.0, 1.0)
    for prog in np.linspace(0.05, 0.95, 91):
        far = float(np.mean(wyniki[y == 0] >= prog))
        frr = float(np.mean(wyniki[y == 1] < prog))
        klucz = (abs(far - frr), far)
        if klucz < najlepszy_klucz:
            najlepszy_klucz = klucz
            najlepszy = float(prog)
    return round(najlepszy, 4)


def _eer(y: np.ndarray, wyniki: np.ndarray) -> float | None:
    krzywa = krzywa_i_eer(wyniki[y == 1], wyniki[y == 0])
    return None if krzywa is None else float(krzywa["eer"])


def dobierz_wage(
    y: np.ndarray,
    heurystyka: np.ndarray,
    uczony: np.ndarray,
    krok: float = 0.05,
) -> tuple[float, float, list[dict]]:
    """Szuka wagi fuzji na walidacji.

    Zwraca ``(waga_heurystyki, prog, tabela)``. Przy podobnym EER wolimy
    wagę bliższą 0,5, żeby nie odrzucać jednej metody bez powodu.
    """
    y = np.asarray(y, dtype=int)
    heurystyka = np.asarray(heurystyka, dtype=float)
    uczony = np.asarray(uczony, dtype=float)
    if len(y) != len(heurystyka) or len(y) != len(uczony):
        raise ValueError("Etykiety i wyniki muszą mieć tę samą długość.")
    if len(y) == 0 or y.min() == y.max():
        raise BrakDanych("Do kalibracji fuzji potrzebne są obie klasy.")

    tabela: list[dict] = []
    najlepsza: tuple[tuple[float, float, float], float, float] | None = None
    for waga in np.arange(0.0, 1.0 + krok / 2, krok):
        waga = round(float(waga), 4)
        wynik = waga * heurystyka + (1.0 - waga) * uczony
        prog = _prog_na_walidacji(y, wynik)
        far = float(np.mean(wynik[y == 0] >= prog))
        frr = float(np.mean(wynik[y == 1] < prog))
        accuracy = float(
            np.mean(np.where(y == 1, wynik >= prog, wynik < prog))
        )
        eer = _eer(y, wynik)
        tabela.append(
            {
                "waga_heurystyki": waga,
                "prog": prog,
                "accuracy": round(accuracy, 4),
                "far": round(far, 4),
                "frr": round(frr, 4),
                "eer": None if eer is None else round(eer, 4),
            }
        )
        # Najpierw EER, potem accuracy, potem waga blisko 0,5.
        klucz = (
            round(eer if eer is not None else 1.0, 4),
            -round(accuracy, 4),
            abs(waga - 0.5),
        )
        if najlepsza is None or klucz < najlepsza[0]:
            najlepsza = (klucz, waga, prog)

    if najlepsza is None:
        raise BrakDanych("Nie udało się dobrać wagi fuzji.")
    return najlepsza[1], najlepsza[2], tabela


def zbierz_wyniki(
    probki: list[dict],
    model: dict,
    postep=None,
) -> list[dict]:
    """Liczy heurystykę i model uczony dla tych samych próbek."""
    wiersze: list[dict] = []
    for numer, probka in enumerate(probki, start=1):
        obraz = wczytaj_obraz(probka["sciezka"])
        if obraz is None:
            continue
        try:
            heurystyka = float(ocen_zycie(obraz)["wynik"])
            uczony = float(ocen_zycie_uczony(obraz, model=model)["wynik"])
        except ValueError:
            continue
        wiersze.append(
            {
                "y": 1 if probka["klasa"] == "zywe" else 0,
                "heurystyka": heurystyka,
                "uczony": uczony,
                "meta": probka,
            }
        )
        if postep is not None:
            postep(numer, len(probki))
    if not wiersze:
        raise BrakDanych("Nie udało się policzyć cech dla żadnej próbki.")
    return wiersze


def _podzial_z_modelu(
    probki: list[dict],
    model: dict,
    seed: int,
) -> tuple[dict[str, list[dict]], bool]:
    """Odtwarza podział, na którym trenowano model.

    Model z kroku 12 zapisuje nazwy grup w ``podzial_grup``. Dzięki temu
    kalibracja fuzji nie ocenia modelu na zdjęciach, które widział podczas
    treningu. Starsze modele bez tej informacji dostają nowy podział i
    ostrzeżenie - to potencjalny przeciek.
    """
    mapowanie: dict[str, str] = {}
    for nazwa, grupy in (model.get("podzial_grup") or {}).items():
        for grupa in grupy:
            mapowanie[grupa] = nazwa

    if mapowanie:
        nieznane = sorted({p["grupa"] for p in probki if p["grupa"] not in mapowanie})
        if nieznane:
            raise BrakDanych(
                "Zbiór zmienił się od treningu modelu (nowe grupy: "
                + ", ".join(nieznane[:5])
                + ("..." if len(nieznane) > 5 else "")
                + "). Uruchom ponownie trening 14, a potem kalibrację fuzji."
            )
        podzial = {"train": [], "val": [], "test": []}
        for probka in probki:
            podzial[mapowanie[probka["grupa"]]].append(probka)
        if not all(podzial.values()):
            raise BrakDanych(
                "Model zapisał podział, ale któryś zbiór jest pusty. "
                "Przetrenuj model 14 na większym zbiorze."
            )
        return podzial, True

    return podziel_probki(probki, seed=seed), False


def _korelacja(heurystyka: np.ndarray, uczony: np.ndarray) -> float | None:
    if len(heurystyka) < 2:
        return None
    if float(np.std(heurystyka)) == 0.0 or float(np.std(uczony)) == 0.0:
        return None
    return round(float(np.corrcoef(heurystyka, uczony)[0, 1]), 4)


def _interpretacja_korelacji(korelacja: float | None) -> str:
    if korelacja is None:
        return "Za mało zróżnicowanych wyników, żeby ocenić korelację."
    if korelacja >= 0.8:
        return (
            "Sygnały są bardzo podobne. Fuzja może niewiele poprawić - "
            "obie metody mylą się na tych samych zdjęciach."
        )
    if korelacja >= 0.5:
        return (
            "Sygnały są umiarkowanie podobne. Fuzja może pomóc, ale "
            "nie oczekuj dużej różnicy."
        )
    return (
        "Sygnały patrzą na obraz inaczej. To dobra sytuacja dla fuzji - "
        "jedna metoda może łapać błędy drugiej."
    )


def _metryki_regul(
    y_val: np.ndarray,
    y_test: np.ndarray,
    wartosci_val: dict[str, np.ndarray],
    wartosci_test: dict[str, np.ndarray],
    waga: float,
    prog_fuzji: float,
    n_bootstrap: int,
) -> list[dict]:
    """Porównuje fuzję z pojedynczymi metodami i prostymi regułami."""
    fuzja_val = waga * wartosci_val["heurystyka"] + (1 - waga) * wartosci_val["uczony"]
    fuzja_test = waga * wartosci_test["heurystyka"] + (1 - waga) * wartosci_test["uczony"]
    reguly = {
        "heurystyka": (wartosci_val["heurystyka"], wartosci_test["heurystyka"]),
        "uczony": (wartosci_val["uczony"], wartosci_test["uczony"]),
        "fuzja": (fuzja_val, fuzja_test),
        "min": (
            np.minimum(wartosci_val["heurystyka"], wartosci_val["uczony"]),
            np.minimum(wartosci_test["heurystyka"], wartosci_test["uczony"]),
        ),
        "max": (
            np.maximum(wartosci_val["heurystyka"], wartosci_val["uczony"]),
            np.maximum(wartosci_test["heurystyka"], wartosci_test["uczony"]),
        ),
        "srednia": (
            (wartosci_val["heurystyka"] + wartosci_val["uczony"]) / 2,
            (wartosci_test["heurystyka"] + wartosci_test["uczony"]) / 2,
        ),
        "iloczyn": (
            wartosci_val["heurystyka"] * wartosci_val["uczony"],
            wartosci_test["heurystyka"] * wartosci_test["uczony"],
        ),
    }

    # Do tabeli porównawczej wystarczą punktowe metryki - nie liczymy
    # siedmiu pełnych bootstrapów, żeby kalibracja została szybka.
    bootstrap_tabeli = max(50, int(n_bootstrap) // 4)
    tabela = []
    for nazwa, (val, test) in reguly.items():
        prog = prog_fuzji if nazwa == "fuzja" else _prog_na_walidacji(y_val, val)
        metryki = metryki_binarne(
            y_test,
            test,
            prog,
            n_bootstrap=bootstrap_tabeli,
        )
        tabela.append(
            {
                "regula": nazwa,
                "prog": metryki["prog"],
                "accuracy": metryki["accuracy"],
                "far": metryki["far"],
                "frr": metryki["frr"],
                "eer": metryki["eer"],
                "auc": metryki["auc"],
            }
        )
    return tabela


def _bledy(
    y: np.ndarray,
    wynik: np.ndarray,
    meta: list[dict],
    prog: float,
) -> list[dict]:
    lista = []
    for etykieta, wartosc, probka in zip(y, wynik, meta):
        zywa = bool(wartosc >= prog)
        if zywa == bool(etykieta):
            continue
        lista.append(
            {
                "plik": probka["sciezka"].name,
                "klasa": "zywe" if etykieta == 1 else "atak",
                "wynik": round(float(wartosc), 4),
                "typ": "atak_przepuszczony" if etykieta == 0 else "zywa_odrzucona",
            }
        )
    return sorted(lista, key=lambda wpis: -wpis["wynik"])[:20]


def _ostrzezenia(
    dane: dict,
    metryki_fuzji: dict,
    metryki_heurystyki: dict,
    metryki_uczonego: dict,
    korelacja: float | None,
    zrodlo: str,
    uzyto_podzialu_modelu: bool,
) -> list[str]:
    ostrzezenia: list[str] = []
    if zrodlo == "demo":
        ostrzezenia.append(
            "Dane demo są syntetyczne. Wynik fuzji nie jest dowodem "
            "skuteczności w prawdziwym świecie."
        )
    if dane["test"] < 20:
        ostrzezenia.append(
            f"Mały zbiór testowy ({dane['test']} próbek). Przedziały ufności "
            "będą szerokie, a wynik może się zmienić po dodaniu zdjęć."
        )
    if not uzyto_podzialu_modelu:
        ostrzezenia.append(
            "Model nie zapisał swojego podziału grup. Użyto nowego podziału, "
            "więc możliwy jest przeciek danych. Przetrenuj model 14."
        )
    if korelacja is not None and korelacja >= 0.8:
        ostrzezenia.append(
            f"Korelacja sygnałów jest wysoka ({korelacja:.2f}). Fuzja może "
            "nie poprawić wyniku - sprawdź tabelę porównania."
        )
    najlepsza_pojedyncza = max(
        metryki_heurystyki["accuracy"], metryki_uczonego["accuracy"]
    )
    if metryki_fuzji["accuracy"] <= najlepsza_pojedyncza:
        ostrzezenia.append(
            "Fuzja nie poprawiła accuracy względem najlepszej pojedynczej "
            "metody. To ważny wynik: więcej sygnałów nie zawsze znaczy lepiej."
        )
    return ostrzezenia


def kalibruj(
    folder: Path | None = None,
    model_sciezka: Path | None = None,
    seed: int = DOMYSLNY_SEED,
    n_bootstrap: int = 200,
    zapisz: bool = True,
    postep=None,
    zrodlo: str = "real",
    folder_wyjscia: Path | None = None,
) -> dict:
    """Kalibruje wagę fuzji na walidacji i ocenia ją na teście.

    ``postep`` to opcjonalna funkcja ``postep(etap, zrobione, wszystkie)``.
    """
    baza = Path(folder or FOLDER_PROBEK)
    model = wczytaj_model(model_sciezka)
    probki = wczytaj_probki(baza)
    podzial, uzyto_podzialu = _podzial_z_modelu(probki, model, seed)

    val = zbierz_wyniki(
        podzial["val"],
        model,
        postep=(
            (lambda zrobione, wszystkie: postep("cechy", zrobione, wszystkie))
            if postep is not None
            else None
        ),
    )
    test = zbierz_wyniki(podzial["test"], model)

    y_val = np.asarray([w["y"] for w in val], dtype=int)
    h_val = np.asarray([w["heurystyka"] for w in val], dtype=float)
    m_val = np.asarray([w["uczony"] for w in val], dtype=float)
    y_test = np.asarray([w["y"] for w in test], dtype=int)
    h_test = np.asarray([w["heurystyka"] for w in test], dtype=float)
    m_test = np.asarray([w["uczony"] for w in test], dtype=float)
    meta_test = [w["meta"] for w in test]

    start = time.perf_counter()
    waga, prog, tabela_wag = dobierz_wage(y_val, h_val, m_val)
    wynik_test = waga * h_test + (1 - waga) * m_test
    metryki_fuzji = metryki_binarne(
        y_test, wynik_test, prog, n_bootstrap=n_bootstrap
    )

    prog_heurystyki = model.get("prog_heurystyki") or _prog_na_walidacji(y_val, h_val)
    metryki_heurystyki = metryki_binarne(
        y_test, h_test, prog_heurystyki, n_bootstrap=n_bootstrap
    )
    prog_uczonego = model.get("prog") or _prog_na_walidacji(y_val, m_val)
    metryki_uczonego = metryki_binarne(
        y_test, m_test, prog_uczonego, n_bootstrap=n_bootstrap
    )

    porownanie = _metryki_regul(
        y_val,
        y_test,
        {"heurystyka": h_val, "uczony": m_val},
        {"heurystyka": h_test, "uczony": m_test},
        waga,
        prog,
        n_bootstrap,
    )
    korelacja = _korelacja(h_test, m_test)

    dane = {
        "folder": str(baza),
        "train": len(podzial["train"]),
        "val": len(podzial["val"]),
        "test": len(podzial["test"]),
        "zywe": sum(1 for p in probki if p["klasa"] == "zywe"),
        "atak": sum(1 for p in probki if p["klasa"] == "atak"),
    }
    raport = {
        "wersja": 1,
        "wygenerowano": datetime.now().isoformat(timespec="seconds"),
        "czas_s": round(time.perf_counter() - start, 1),
        "zrodlo": zrodlo,
        "model": str(model_sciezka or "models/antyspoofing_uczony/model.json"),
        "model_wytrenowano": model.get("wytrenowano"),
        "dane": dane,
        "waga_heurystyki": waga,
        "waga_uczonego": round(1.0 - waga, 4),
        "prog": prog,
        "metryki_test": metryki_fuzji,
        "metryki_heurystyka_test": metryki_heurystyki,
        "metryki_uczony_test": metryki_uczonego,
        "porownanie_regul": porownanie,
        "korelacja": {
            "pearson": korelacja,
            "interpretacja": _interpretacja_korelacji(korelacja),
        },
        "przebieg_wag": tabela_wag,
        "bledy": _bledy(y_test, wynik_test, meta_test, prog),
        "ostrzezenia": _ostrzezenia(
            dane,
            metryki_fuzji,
            metryki_heurystyki,
            metryki_uczonego,
            korelacja,
            zrodlo,
            uzyto_podzialu,
        ),
        "wykresy": {},
    }

    regula = {
        "wersja": 1,
        "typ": "fuzja_liniowa",
        "wytrenowano": raport["wygenerowano"],
        "zrodlo": zrodlo,
        "waga_heurystyki": waga,
        "waga_uczonego": round(1.0 - waga, 4),
        "prog": prog,
        "model": raport["model"],
        "metryki_test": metryki_fuzji,
        "korelacja": korelacja,
    }

    if zapisz:
        cel = Path(folder_wyjscia or FOLDER_FUZJI)
        _zapisz_json(regula, cel / PLIK_REGULY.name)
        _zapisz_json(raport, cel / PLIK_RAPORTU.name)
        raport["wykresy"] = _zapisz_wykresy(
            raport,
            y_test,
            h_test,
            m_test,
            wynik_test,
            cel,
        )
        if raport["wykresy"]:
            _zapisz_json(raport, cel / PLIK_RAPORTU.name)

    return raport


def wczytaj_regule(sciezka: Path | None = None) -> dict:
    """Wczytuje regułę fuzji zapisaną przez kalibrację."""
    cel = Path(sciezka or PLIK_REGULY)
    if not cel.is_file():
        raise BrakModeluUczonego(
            "Brak reguły fuzji. Uruchom kalibrację: "
            "python 15_fuzja_zycia.py --demo "
            "(albo --kalibruj, jeśli masz wytrenowany model 14)."
        )
    with open(cel, "r", encoding="utf-8") as plik:
        return json.load(plik)


def status_reguly(sciezka: Path | None = None) -> dict:
    """Krótki status dla panelu: czy reguła fuzji istnieje i jak wypadła."""
    cel = Path(sciezka or PLIK_REGULY)
    if not cel.is_file():
        return {
            "dostepny": False,
            "sciezka": str(cel),
            "komunikat": "Brak reguły fuzji - uruchom kalibrację w panelu albo CLI.",
        }
    try:
        regula = wczytaj_regule(cel)
    except (OSError, ValueError, json.JSONDecodeError) as blad:
        return {
            "dostepny": False,
            "sciezka": str(cel),
            "komunikat": f"Nie można wczytać reguły fuzji: {blad}",
        }
    metryki = regula.get("metryki_test") or {}
    return {
        "dostepny": True,
        "sciezka": str(cel),
        "wytrenowano": regula.get("wytrenowano"),
        "zrodlo": regula.get("zrodlo"),
        "waga_heurystyki": regula.get("waga_heurystyki"),
        "waga_uczonego": regula.get("waga_uczonego"),
        "prog": regula.get("prog"),
        "korelacja": regula.get("korelacja"),
        "metryki_test": metryki,
    }


def ocen_fuzje(
    twarz_bgr: np.ndarray,
    model: dict | None = None,
    regula: dict | None = None,
    prog: float | None = None,
) -> dict:
    """Ocenia jedną twarz połączonym wynikiem heurystyki i modelu."""
    start = time.perf_counter()
    model = model or wczytaj_model()
    regula = regula or wczytaj_regule()
    heurystyka = float(ocen_zycie(twarz_bgr)["wynik"])
    uczony = float(ocen_zycie_uczony(twarz_bgr, model=model)["wynik"])
    waga = float(regula.get("waga_heurystyki", DOMYSLNA_WAGA))
    wynik = waga * heurystyka + (1.0 - waga) * uczony
    prog = float(regula.get("prog", 0.5) if prog is None else prog)
    if not 0.0 <= prog <= 1.0:
        raise ValueError("Próg decyzji musi być liczbą od 0 do 1.")
    zywa = wynik >= prog
    return {
        "wynik": round(wynik, 4),
        "zywa": zywa,
        "decyzja": "zywa" if zywa else "podejrzana",
        "prog": round(prog, 4),
        "metoda": "fuzja",
        "skladniki": {
            "heurystyka": round(heurystyka, 4),
            "uczony": round(uczony, 4),
        },
        "waga_heurystyki": round(waga, 4),
        "waga_uczonego": round(1.0 - waga, 4),
        "czas_ms": int((time.perf_counter() - start) * 1000),
    }


def _matplotlib():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def _zapisz_wykresy(
    raport: dict,
    y: np.ndarray,
    heurystyka: np.ndarray,
    uczony: np.ndarray,
    fuzja: np.ndarray,
    folder: Path | None = None,
) -> dict[str, str]:
    """Zapisuje cztery wykresy PNG. Brak matplotlib nie blokuje kalibracji."""
    try:
        plt = _matplotlib()
    except ImportError:
        print("[uwaga] matplotlib niedostępny - pomijam wykresy.")
        return {}

    cel = Path(folder or FOLDER_FUZJI)
    cel.mkdir(parents=True, exist_ok=True)
    wykresy: dict[str, str] = {}
    prog = float(raport["prog"])

    sciezka = cel / "rozklad_fuzji.png"
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(fuzja[y == 1], bins=20, alpha=0.7, label="żywe", color="#198754")
    ax.hist(fuzja[y == 0], bins=20, alpha=0.7, label="ataki", color="#dc3545")
    ax.axvline(prog, color="#0d6efd", linestyle="--", label=f"próg {prog:.2f}")
    ax.set_xlabel("wynik fuzji")
    ax.set_ylabel("liczba próbek")
    ax.set_title("Fuzja: rozkład wyników na teście")
    ax.legend()
    fig.tight_layout()
    fig.savefig(sciezka, dpi=120)
    plt.close(fig)
    wykresy["rozklad_fuzji"] = sciezka.name

    sciezka = cel / "przebieg_wag.png"
    tabela = raport["przebieg_wag"]
    wagi = [wpis["waga_heurystyki"] for wpis in tabela]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(wagi, [wpis["eer"] for wpis in tabela], label="EER")
    ax.plot(wagi, [wpis["accuracy"] for wpis in tabela], label="accuracy")
    ax.axvline(
        float(raport["waga_heurystyki"]),
        color="#0d6efd",
        linestyle="--",
        label=f"wybrana waga {raport['waga_heurystyki']:.2f}",
    )
    ax.set_xlabel("waga heurystyki (0 = sam model, 1 = sama heurystyka)")
    ax.set_ylabel("wartość")
    ax.set_title("Dobór wagi fuzji na walidacji")
    ax.legend()
    fig.tight_layout()
    fig.savefig(sciezka, dpi=120)
    plt.close(fig)
    wykresy["przebieg_wag"] = sciezka.name

    sciezka = cel / "porownanie_metod.png"
    metryki = raport["porownanie_regul"]
    etykiety = [wpis["regula"] for wpis in metryki]
    x = np.arange(len(etykiety))
    szerokosc = 0.35
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(
        x - szerokosc / 2,
        [wpis["accuracy"] for wpis in metryki],
        szerokosc,
        label="accuracy",
        color="#0d6efd",
    )
    ax.bar(
        x + szerokosc / 2,
        [wpis["far"] for wpis in metryki],
        szerokosc,
        label="FAR",
        color="#dc3545",
    )
    ax.set_xticks(x)
    ax.set_xticklabels(etykiety, rotation=25, ha="right")
    ax.set_ylim(0, 1)
    ax.set_title("Fuzja na tle innych reguł (test)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(sciezka, dpi=120)
    plt.close(fig)
    wykresy["porownanie_metod"] = sciezka.name

    sciezka = cel / "korelacja.png"
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.scatter(
        heurystyka[y == 1],
        uczony[y == 1],
        alpha=0.7,
        label="żywe",
        color="#198754",
    )
    ax.scatter(
        heurystyka[y == 0],
        uczony[y == 0],
        alpha=0.7,
        label="ataki",
        color="#dc3545",
    )
    ax.set_xlabel("wynik heurystyki")
    ax.set_ylabel("wynik modelu uczonego")
    ax.set_title("Czy metody się uzupełniają?")
    ax.legend()
    fig.tight_layout()
    fig.savefig(sciezka, dpi=120)
    plt.close(fig)
    wykresy["korelacja"] = sciezka.name

    return wykresy
