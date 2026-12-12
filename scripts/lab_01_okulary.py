"""Laboratorium 01 — „czy model widzi okulary?” na danych syntetycznych.

DLA UCZNIÓW: bierzemy rysunki twarzy wygenerowane przez ``common.sandbox``.
Każdy rysunek ma etykietę: ``okulary=1`` albo ``okulary=0``. Uczymy prosty
klasyfikator (regresja logistyczna) rozpoznawać tę cechę i sprawdzamy, jak
wypada na rysunkach, których nie widział podczas treningu.

DLA NAUCZYCIELA: podział train/test jest **grupowy** po ``id_syntetyczne`` —
jeśli to możliwe, cała syntetyczna osoba trafia do jednego zbioru. Dzięki
temu model nie „zapamiętuje” konkretnego rysunku, tylko uczy się cechy.

Uruchomienie::

    python -m common.sandbox --katalog data/sandbox
    python scripts/lab_01_okulary.py --dane data/sandbox

Wynik: JSON i (opcjonalnie) PNG w ``<dane>/wyniki/``. Bez GPU, kamery i sieci.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

KORZEN_PROJEKTU = Path(__file__).resolve().parents[1]
if str(KORZEN_PROJEKTU) not in sys.path:
    sys.path.insert(0, str(KORZEN_PROJEKTU))

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import GroupShuffleSplit, train_test_split

from common.eksperymenty import zapisz_run
from common.sandbox import wczytaj_metryki

ROZMIAR_WEJSCIA = 32


def _wczytaj_obrazy(katalog: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[Path]]:
    """Zwraca X (N, 32*32), y (okulary), grupy (id_syntetyczne) i ścieżki."""

    try:
        metryki = wczytaj_metryki(katalog)
    except FileNotFoundError as blad:
        raise SystemExit(f"[błąd] {blad}") from blad

    if not metryki:
        raise SystemExit(
            f"[błąd] Brak wierszy w {katalog / 'metryki.csv'}. "
            "Uruchom: python -m common.sandbox"
        )

    cechy: list[np.ndarray] = []
    etykiety: list[int] = []
    grupy: list[str] = []
    sciezki: list[Path] = []

    for wiersz in metryki:
        sciezka = Path(wiersz["sciezka"])
        if not sciezka.is_file():
            raise SystemExit(f"[błąd] Brak pliku obrazu: {sciezka}")
        with Image.open(sciezka) as obraz:
            obraz = obraz.convert("L").resize((ROZMIAR_WEJSCIA, ROZMIAR_WEJSCIA))
            tablica = np.asarray(obraz, dtype=np.float32).ravel() / 255.0
        cechy.append(tablica)
        etykiety.append(int(wiersz["okulary"]))
        grupy.append(str(wiersz["id_syntetyczne"]))
        sciezki.append(sciezka)

    return (
        np.stack(cechy),
        np.asarray(etykiety, dtype=np.int64),
        np.asarray(grupy, dtype=object),
        sciezki,
    )


def _podziel(
    X: np.ndarray,
    y: np.ndarray,
    grupy: np.ndarray,
    seed: int,
    test_size: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, str]:
    """Dzieli dane grup po identyfikatorze syntetycznym, z bezpiecznym fallbackiem."""

    unikalne = np.unique(grupy)
    if len(unikalne) >= 2:
        podzial = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=seed)
        indeksy_train, indeksy_test = next(podzial.split(X, y, groups=grupy))
        if 0 < len(np.unique(y[indeksy_train])) and 0 < len(np.unique(y[indeksy_test])):
            return (
                X[indeksy_train],
                X[indeksy_test],
                y[indeksy_train],
                y[indeksy_test],
                "grupowy (po id_syntetyczne)",
            )

    # Fallback: za mało grup albo jedna klasa wypadła z podziału.
    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=seed,
        stratify=y if len(np.unique(y)) > 1 else None,
    )
    return X_train, X_test, y_train, y_test, "obrazowy (fallback)"


def _zapisz_wykres(macierz: np.ndarray, sciezka: Path) -> bool:
    """Rysuje macierz pomyłek; zwraca False, jeśli matplotlib jest niedostępny."""

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return False

    fig, ax = plt.subplots(figsize=(4.2, 4.2))
    ax.imshow(macierz, cmap="Blues")
    for (wiersz, kolumna), wartosc in np.ndenumerate(macierz):
        ax.text(
            kolumna,
            wiersz,
            str(int(wartosc)),
            ha="center",
            va="center",
            color="black" if wartosc < macierz.max() / 2 else "white",
        )
    ax.set_xticks([0, 1], labels=["bez okularów", "okulary"])
    ax.set_yticks([0, 1], labels=["bez okularów", "okulary"])
    ax.set_xlabel("Przewidziane")
    ax.set_ylabel("Prawdziwe")
    ax.set_title("Lab 01 — macierz pomyłek")
    fig.tight_layout()
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sciezka, dpi=120)
    plt.close(fig)
    return True


def uruchom_lab(
    katalog: Path,
    seed: int = 42,
    test_size: float = 0.25,
    bez_wykresu: bool = False,
    zapisz_do_dziennika: bool = False,
) -> int:
    """Uruchamia laboratorium; zwraca 0 przy sukcesie, 1 przy błędzie."""

    X, y, grupy, sciezki = _wczytaj_obrazy(katalog)
    if len(np.unique(y)) < 2:
        print(
            "[błąd] Dane zawierają tylko jedną klasę (okulary=0 albo 1). "
            "Wygeneruj ponownie: python -m common.sandbox"
        )
        return 1

    X_train, X_test, y_train, y_test, opis_podzialu = _podziel(
        X, y, grupy, seed, test_size
    )

    model = LogisticRegression(max_iter=1000, random_state=seed)
    model.fit(X_train, y_train)
    przewidziane = model.predict(X_test)

    accuracy = float(accuracy_score(y_test, przewidziane))
    precision = float(precision_score(y_test, przewidziane, zero_division=0))
    recall = float(recall_score(y_test, przewidziane, zero_division=0))
    f1 = float(f1_score(y_test, przewidziane, zero_division=0))
    macierz = confusion_matrix(y_test, przewidziane, labels=[0, 1])

    katalog_wynikow = katalog / "wyniki"
    katalog_wynikow.mkdir(parents=True, exist_ok=True)
    plik_json = katalog_wynikow / "lab_01.json"
    plik_png = katalog_wynikow / "lab_01_macierz.png"

    raport = {
        "dane": str(katalog),
        "seed": seed,
        "test_size": test_size,
        "podzial": opis_podzialu,
        "liczba_zdjec": int(len(X)),
        "liczba_osob": int(len(np.unique(grupy))),
        "liczba_train": int(len(X_train)),
        "liczba_test": int(len(X_test)),
        "accuracy": round(accuracy, 4),
        "precision_okulary": round(precision, 4),
        "recall_okulary": round(recall, 4),
        "f1_okulary": round(f1, 4),
        "macierz_pomylek": macierz.tolist(),
        "uwaga": (
            "Wynik dotyczy syntetycznych rysunków, a nie prawdziwych osób. "
            "Nie wnioskuj z niego o skuteczności systemu na ludziach."
        ),
    }

    if not bez_wykresu:
        raport["wykres"] = str(plik_png) if _zapisz_wykres(macierz, plik_png) else None

    plik_json.write_text(
        json.dumps(raport, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"[lab 01] Dane: {katalog} — {raport['liczba_zdjec']} zdjęć, "
          f"{raport['liczba_osob']} syntetycznych osób")
    print(f"[lab 01] Podział: {opis_podzialu}; train={raport['liczba_train']}, "
          f"test={raport['liczba_test']}")
    print(f"[lab 01] Accuracy: {accuracy:.3f}")
    print(f"[lab 01] Okulary: precision={precision:.3f}, recall={recall:.3f}, "
          f"F1={f1:.3f}")
    print(f"[lab 01] Macierz pomyłek [[TN, FP], [FN, TP]]: {macierz.tolist()}")
    print(f"[lab 01] Zapisano: {plik_json}")
    if raport.get("wykres"):
        print(f"[lab 01] Wykres: {plik_png}")
    print(
        "[lab 01] Pamiętaj: to wynik na rysunkach, nie dowód skuteczności "
        "na prawdziwych twarzach."
    )

    if zapisz_do_dziennika:
        try:
            cel = zapisz_run(
                "lab01_okulary",
                konfiguracja={
                    "seed": seed,
                    "test_size": test_size,
                    "dane": str(katalog),
                },
                metryki={
                    klucz: raport[klucz]
                    for klucz in (
                        "accuracy",
                        "precision_okulary",
                        "recall_okulary",
                        "f1_okulary",
                        "liczba_zdjec",
                        "liczba_osob",
                    )
                },
                artefakty=(
                    [plik_json, plik_png]
                    if raport.get("wykres")
                    else [plik_json]
                ),
            )
            print(f"[lab 01] Run zapisany: {cel}")
        except Exception as blad:  # noqa: BLE001 - dziennik nie może psuć labu
            print(f"[uwaga] Nie udało się zapisać runu: {blad}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--dane",
        default="data/sandbox",
        help="Katalog z danymi sandbox (domyślnie data/sandbox).",
    )
    parser.add_argument("--seed", type=int, default=42, help="Ziarno podziału.")
    parser.add_argument(
        "--test-size",
        type=float,
        default=0.25,
        help="Część danych testowych (0-1, domyślnie 0.25).",
    )
    parser.add_argument(
        "--bez-wykresu",
        action="store_true",
        help="Nie zapisuj PNG z macierzą pomyłek.",
    )
    parser.add_argument(
        "--zapisz-run",
        action="store_true",
        help="Zapisz eksperyment w dzienniku wyniki/runs/.",
    )
    argumenty = parser.parse_args(argv)
    if not 0.05 <= argumenty.test_size <= 0.65:
        print("[błąd] --test-size musi być w zakresie 0.05-0.65.")
        return 2
    return uruchom_lab(
        Path(argumenty.dane),
        seed=argumenty.seed,
        test_size=argumenty.test_size,
        bez_wykresu=argumenty.bez_wykresu,
        zapisz_do_dziennika=argumenty.zapisz_run,
    )


if __name__ == "__main__":
    sys.exit(main())
