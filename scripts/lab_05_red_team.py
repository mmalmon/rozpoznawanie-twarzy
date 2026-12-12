"""Laboratorium 05 - red team: co sie stanie, gdy warunki sie zmienia?

DLA UCZNIOW: model nauczyl sie na czystych, syntetycznych twarzach. Tutaj
sprawdzamy go w trudniejszych warunkach: ciemno, jasno, rozmycie, szum,
slaba kompresja, zaslonieta twarz i mala rozdzielczosc. To symulacja, a nie
atak na prawdziwy system.

DLA NAUCZYCIELA: cwiczenie uczy myslenia o odpornosci i etyce. Ataki
wolno testowac tylko na wlasnych danych i za zgoda. Zasady etyki sa w
raporcie. Wynik nie dowodzi, ze system jest bezpieczny - pokazuje jedynie
mechanizm wrazliwosci modelu.

Uruchomienie::

    python -m common.sandbox --katalog data/sandbox --osoby 5 --zdjec 12
    python scripts/lab_05_red_team.py --dane data/sandbox

Wynik: JSON, PNG i raport Markdown w ``<dane>/wyniki/``. Bez kamery, GPU
i internetu.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.model_selection import train_test_split

KORZEN_PROJEKTU = Path(__file__).resolve().parents[1]
if str(KORZEN_PROJEKTU) not in sys.path:
    sys.path.insert(0, str(KORZEN_PROJEKTU))

from common.eksperymenty import zapisz_run
from common.red_team import (
    LISTA_ATAKOW,
    OPISY_ATAKOW,
    ZASADY_ETYKI,
    zastosuj_atak,
)
from common.sandbox import wczytaj_metryki

ROZMIAR_WEJSCIA = 32
PROG_NIEPEWNOSCI = 0.6


def _przygotuj(tablica: np.ndarray) -> np.ndarray:
    """Skaluje obraz do 32x32 i standaryzuje jak w labach 02-04."""

    obraz = Image.fromarray(tablica).convert("L").resize(
        (ROZMIAR_WEJSCIA, ROZMIAR_WEJSCIA)
    )
    dane = np.asarray(obraz, dtype=np.float32) / 255.0
    dane = (dane - dane.mean()) / (dane.std() + 1e-6)
    return dane.reshape(-1)


def _wczytaj_dane(katalog: Path) -> tuple[np.ndarray, np.ndarray, list[dict], list[str]]:
    """Zwraca cechy, etykiety, wiersze metadanych i nazwy klas."""

    try:
        metryki = wczytaj_metryki(katalog)
    except FileNotFoundError as blad:
        raise SystemExit(f"[blad] {blad}") from blad
    if not metryki:
        raise SystemExit(
            f"[blad] Brak danych w {katalog}. Uruchom: python -m common.sandbox"
        )

    klasy = sorted({str(wiersz["osoba"]) for wiersz in metryki})
    indeks = {nazwa: numer for numer, nazwa in enumerate(klasy)}
    cechy: list[np.ndarray] = []
    etykiety: list[int] = []
    for wiersz in metryki:
        sciezka = Path(wiersz["sciezka"])
        if not sciezka.is_file():
            raise SystemExit(f"[blad] Brak pliku obrazu: {sciezka}")
        with Image.open(sciezka) as obraz:
            tablica = np.asarray(obraz.convert("L"), dtype=np.uint8)
        cechy.append(_przygotuj(tablica))
        etykiety.append(indeks[str(wiersz["osoba"])])

    return (
        np.stack(cechy).astype(np.float32),
        np.asarray(etykiety, dtype=np.int64),
        metryki,
        klasy,
    )


def _ocena(
    model: LogisticRegression,
    cechy: np.ndarray,
    etykiety: np.ndarray,
) -> dict[str, float]:
    """Liczy accuracy, srednia pewnosc i odsetek niepewnych odpowiedzi."""

    przewidziane = model.predict(cechy).astype(int)
    prawdopodobienstwa = model.predict_proba(cechy)
    pewnosc = prawdopodobienstwa.max(axis=1)
    return {
        "accuracy": round(float(accuracy_score(etykiety, przewidziane)), 4),
        "srednia_pewnosc": round(float(pewnosc.mean()), 4),
        "odsetek_niepewnych": round(
            float((pewnosc < PROG_NIEPEWNOSCI).mean()), 4
        ),
    }


def _zapisz_wykres(wyniki: dict[str, dict], sciezka: Path) -> bool:
    """Rysuje porownanie accuracy dla czystych danych i atakow."""

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return False

    etykiety = ["czyste"] + [atak for atak in LISTA_ATAKOW if atak in wyniki]
    wartosci = [wyniki["czyste"]["accuracy"]] + [
        wyniki[atak]["accuracy"] for atak in etykiety[1:]
    ]
    fig, os = plt.subplots(figsize=(10, 4.5))
    kolory = ["#55a868"] + ["#c44e52"] * (len(etykiety) - 1)
    os.bar(etykiety, wartosci, color=kolory, alpha=0.9)
    os.set_ylim(0, 1.05)
    os.set_ylabel("Accuracy")
    os.set_title("Lab 05 - odpornosc modelu na zmiane warunkow")
    os.tick_params(axis="x", rotation=20)
    os.grid(axis="y", alpha=0.3)
    for numer, wartosc in enumerate(wartosci):
        os.text(numer, min(1.0, wartosc + 0.02), f"{wartosc:.2f}", ha="center")
    fig.tight_layout()
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sciezka, dpi=120)
    plt.close(fig)
    return True


def _raport_markdown(raport: dict) -> str:
    """Buduje raport z wynikami, zasadami etyki i pytaniami."""

    linie = [
        "# Lab 05 - red team na syntetycznych twarzach",
        "",
        f"- Dane: `{raport['dane']}`",
        f"- Liczba zdjec: {raport['liczba_zdjec']} "
        f"(test: {raport['liczba_test']})",
        f"- Accuracy na czystych danych: **{raport['wyniki']['czyste']['accuracy']:.3f}**",
        "",
        "## Wyniki atakow",
        "",
        "| Atak | Opis | Accuracy | Zmiana | Niepewne |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    czyste = raport["wyniki"]["czyste"]["accuracy"]
    for atak in LISTA_ATAKOW:
        if atak not in raport["wyniki"]:
            continue
        metryki = raport["wyniki"][atak]
        zmiana = metryki["accuracy"] - czyste
        linie.append(
            f"| {atak} | {OPISY_ATAKOW[atak]} | {metryki['accuracy']:.3f} | "
            f"{zmiana:+.3f} | {metryki['odsetek_niepewnych']:.0%} |"
        )

    linie.extend(
        [
            "",
            "## Zasady etyki",
            "",
        ]
    )
    linie.extend(f"- {zasada}" for zasada in ZASADY_ETYKI)
    linie.extend(
        [
            "",
            "## Pytania do dyskusji",
            "",
            "1. Ktory atak najbardziej psuje wyniki? Dlaczego?",
            "2. Czy model jest niepewny, czy pewnie sie myli?",
            "3. Co mozna zrobic, zeby system byl odporniejszy?",
            "4. Kiedy taka odpornosc jest potrzebna, a kiedy to przesada?",
            "5. Dlaczego nie wolno testowac atakow na cudzym systemie?",
            "",
            "## Ograniczenia",
            "",
            raport["uwaga"],
            "",
        ]
    )
    return "\n".join(linie)


def uruchom_lab(
    katalog: Path,
    seed: int = 42,
    test_size: float = 0.3,
    c: float = 1.0,
    bez_wykresu: bool = False,
    cicho: bool = False,
    zapisz_do_dziennika: bool = False,
) -> int:
    """Trenuje model na czystych danych i testuje go pod atakami."""

    if not 0.1 <= test_size <= 0.5:
        print("[blad] --test-size musi byc w zakresie 0.1-0.5.")
        return 2

    X, y, wiersze, klasy = _wczytaj_dane(Path(katalog))
    if len(klasy) < 2:
        print("[blad] Potrzebne sa co najmniej 2 syntetyczne osoby.")
        return 1
    najmniejsza = min(int((y == numer).sum()) for numer in range(len(klasy)))
    if najmniejsza < 3:
        print(
            "[blad] Za malo zdjec na osobe do podzialu train/test "
            "(potrzebne co najmniej 3). Uruchom: "
            "python -m common.sandbox --zdjec 12"
        )
        return 1

    X_train, X_test, y_train, y_test, _, indeksy_test = train_test_split(
        X,
        y,
        np.arange(len(y)),
        test_size=test_size,
        random_state=seed,
        stratify=y,
    )

    model = LogisticRegression(max_iter=2000, C=c)
    model.fit(X_train, y_train)

    wyniki: dict[str, dict[str, float]] = {
        "czyste": _ocena(model, X_test, y_test)
    }
    for atak in LISTA_ATAKOW:
        cechy_ataku: list[np.ndarray] = []
        for indeks in indeksy_test:
            wiersz = wiersze[int(indeks)]
            with Image.open(Path(wiersz["sciezka"])) as obraz:
                tablica = np.asarray(obraz.convert("L"), dtype=np.uint8)
            obraz_ataku = zastosuj_atak(tablica, atak, seed=seed)
            cechy_ataku.append(_przygotuj(obraz_ataku))
        cechy = np.stack(cechy_ataku).astype(np.float32)
        wyniki[atak] = _ocena(model, cechy, y_test)

    najgorszy = min(
        (atak for atak in LISTA_ATAKOW if atak in wyniki),
        key=lambda atak: wyniki[atak]["accuracy"],
        default=None,
    )
    czyste = wyniki["czyste"]["accuracy"]

    katalog_wynikow = Path(katalog) / "wyniki"
    katalog_wynikow.mkdir(parents=True, exist_ok=True)
    plik_json = katalog_wynikow / "lab_05.json"
    plik_png = katalog_wynikow / "lab_05_red_team.png"
    plik_md = katalog_wynikow / "lab_05_raport.md"

    raport = {
        "dane": str(katalog),
        "seed": seed,
        "test_size": test_size,
        "c": c,
        "klasy": klasy,
        "liczba_zdjec": int(len(X)),
        "liczba_test": int(len(X_test)),
        "wyniki": wyniki,
        "spadek_maksymalny": round(
            czyste - min(wynik["accuracy"] for wynik in wyniki.values()), 4
        ),
        "najgorszy_atak": najgorszy,
        "zasady_etyki": list(ZASADY_ETYKI),
        "uwaga": (
            "To symulacja na syntetycznych twarzach. Ataki nie sa testem "
            "prawdziwego systemu biometrycznego i nie dowodza, ze jest on "
            "bezpieczny albo niebezpieczny. Wynik zalezy od danych, modelu "
            "i progu decyzyjnego."
        ),
    }
    if not bez_wykresu:
        raport["wykres"] = (
            str(plik_png) if _zapisz_wykres(wyniki, plik_png) else None
        )
    plik_json.write_text(
        json.dumps(raport, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    plik_md.write_text(_raport_markdown(raport), encoding="utf-8")

    if zapisz_do_dziennika:
        try:
            artefakty = [plik_json, plik_md]
            if raport.get("wykres"):
                artefakty.append(plik_png)
            cel = zapisz_run(
                "lab05_red_team",
                konfiguracja={"seed": seed, "test_size": test_size, "c": c},
                metryki={
                    "czyste_accuracy": czyste,
                    "spadek_maksymalny": raport["spadek_maksymalny"],
                    "najgorszy_atak": najgorszy,
                },
                artefakty=artefakty,
            )
            if not cicho:
                print(f"[lab 05] Run zapisany: {cel}")
        except Exception as blad:  # noqa: BLE001 - dziennik nie moze psuc labu
            print(f"[uwaga] Nie udalo sie zapisac runu: {blad}")

    if not cicho:
        print(f"[lab 05] Czyste dane: accuracy={czyste:.3f}")
        for atak in LISTA_ATAKOW:
            if atak in wyniki:
                metryki = wyniki[atak]
                print(
                    f"[lab 05] {atak}: accuracy={metryki['accuracy']:.3f} "
                    f"(zmiana {metryki['accuracy'] - czyste:+.3f}), "
                    f"niepewne={metryki['odsetek_niepewnych']:.0%}"
                )
        print(f"[lab 05] Raport: {plik_md}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--dane", default="data/sandbox", help="Katalog danych sandbox."
    )
    parser.add_argument("--seed", type=int, default=42, help="Ziarno losowania.")
    parser.add_argument("--test-size", type=float, default=0.3)
    parser.add_argument("--c", type=float, default=1.0, help="Regularyzacja C.")
    parser.add_argument("--bez-wykresu", action="store_true")
    parser.add_argument(
        "--zapisz-run",
        action="store_true",
        help="Zapisz eksperyment w dzienniku wyniki/runs/.",
    )
    argumenty = parser.parse_args(argv)
    return uruchom_lab(
        Path(argumenty.dane),
        seed=argumenty.seed,
        test_size=argumenty.test_size,
        c=argumenty.c,
        bez_wykresu=argumenty.bez_wykresu,
        zapisz_do_dziennika=argumenty.zapisz_run,
    )


if __name__ == "__main__":
    sys.exit(main())
