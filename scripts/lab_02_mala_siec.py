"""Laboratorium 02 — mała sieć neuronowa uczy się na syntetycznych twarzach.

DLA UCZNIÓW: w labie 01 uczyliśmy prosty klasyfikator (regresję logistyczną).
Tutaj po raz pierwszy widzimy **epoki**, **funkcję straty** i **overfitting**:
sieć poprawia się na treningu, ale na walidacji może przestać się poprawiać.

DLA NAUCZYCIELA: to zamknięty zbiór syntetycznych osób. Model uczy się
rozpoznawać osoby z tego zbioru; **nie** nauczy się nowej osoby. To pokazuje
mechanizm uczenia, a nie działanie systemu biometrycznego.

Uruchomienie::

    python -m common.sandbox --katalog data/sandbox --osoby 5 --zdjec 12
    python scripts/lab_02_mala_siec.py --dane data/sandbox --epoki 30

Wynik: JSON i wykresy w ``<dane>/wyniki/``. Bez kamery, GPU i internetu.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader, TensorDataset

KORZEN_PROJEKTU = Path(__file__).resolve().parents[1]
if str(KORZEN_PROJEKTU) not in sys.path:
    sys.path.insert(0, str(KORZEN_PROJEKTU))

from common.eksperymenty import zapisz_run
from common.sandbox import wczytaj_metryki

ROZMIAR_WEJSCIA = 32


class MalyMLP(nn.Module):
    """Prosty perceptron wielowarstwowy: 32×32 → ukryta → klasy."""

    def __init__(self, liczba_klas: int, ukryte: int = 128) -> None:
        super().__init__()
        self.siec = nn.Sequential(
            nn.Flatten(),
            nn.Linear(ROZMIAR_WEJSCIA * ROZMIAR_WEJSCIA, ukryte),
            nn.ReLU(),
            nn.Linear(ukryte, liczba_klas),
        )

    def forward(self, obrazy: torch.Tensor) -> torch.Tensor:  # noqa: D102
        return self.siec(obrazy)


def _wczytaj_dane(katalog: Path) -> tuple[torch.Tensor, torch.Tensor, list[str]]:
    """Zwraca X [N,1,32,32], y [N] i nazwy klas (syntetycznych osób)."""

    try:
        metryki = wczytaj_metryki(katalog)
    except FileNotFoundError as blad:
        raise SystemExit(f"[błąd] {blad}") from blad
    if not metryki:
        raise SystemExit(
            f"[błąd] Brak danych w {katalog}. Uruchom: python -m common.sandbox"
        )

    klasy = sorted({str(wiersz["osoba"]) for wiersz in metryki})
    indeks = {nazwa: numer for numer, nazwa in enumerate(klasy)}
    obrazy: list[np.ndarray] = []
    etykiety: list[int] = []
    for wiersz in metryki:
        sciezka = Path(wiersz["sciezka"])
        if not sciezka.is_file():
            raise SystemExit(f"[błąd] Brak pliku obrazu: {sciezka}")
        with Image.open(sciezka) as obraz:
            obraz = obraz.convert("L").resize((ROZMIAR_WEJSCIA, ROZMIAR_WEJSCIA))
            tablica = np.asarray(obraz, dtype=np.float32) / 255.0
            # Standaryzacja per obraz: usuwa różnice tła i jasności, zostawia
            # geometrię twarzy. Bez tego sieć widzi głównie jednolite tło.
            tablica = (tablica - tablica.mean()) / (tablica.std() + 1e-6)
        obrazy.append(tablica)
        etykiety.append(indeks[str(wiersz["osoba"])])

    X = torch.tensor(np.stack(obrazy), dtype=torch.float32).unsqueeze(1)
    y = torch.tensor(etykiety, dtype=torch.long)
    return X, y, klasy


def _podziel(
    X: torch.Tensor,
    y: torch.Tensor,
    seed: int,
    test_size: float,
    val_size: float,
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
    """Dzieli dane na train/val/test, zachowując proporcje klas."""

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=seed, stratify=y
    )
    # val_size jest liczony względem całości; po wydzieleniu testu przeliczamy.
    val_wzgledny = val_size / (1.0 - test_size)
    X_train, X_val, y_train, y_val = train_test_split(
        X_train,
        y_train,
        test_size=val_wzgledny,
        random_state=seed,
        stratify=y_train,
    )
    return X_train, X_val, X_test, y_train, y_val, y_test


def _epoka(
    model: nn.Module,
    loader: DataLoader,
    kryterium: nn.Module,
    optymalizator: torch.optim.Optimizer | None = None,
) -> tuple[float, float]:
    """Jedna epoka treningu (optymalizator != None) albo walidacji."""

    trening = optymalizator is not None
    model.train(trening)
    suma_strat = 0.0
    poprawne = 0
    liczba = 0
    with torch.set_grad_enabled(trening):
        for obrazy, etykiety in loader:
            if trening:
                optymalizator.zero_grad(set_to_none=True)
            wyjscie = model(obrazy)
            strata = kryterium(wyjscie, etykiety)
            if trening:
                strata.backward()
                optymalizator.step()
            suma_strat += float(strata.item()) * len(etykiety)
            poprawne += int((wyjscie.argmax(dim=1) == etykiety).sum().item())
            liczba += len(etykiety)
    return suma_strat / max(1, liczba), poprawne / max(1, liczba)


def _zapisz_wykres(historia: dict[str, list[float]], sciezka: Path) -> bool:
    """Rysuje krzywe straty i accuracy; False, jeśli matplotlib niedostępny."""

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return False

    epoki = range(1, len(historia["train_loss"]) + 1)
    fig, osie = plt.subplots(1, 2, figsize=(10, 4))
    osie[0].plot(epoki, historia["train_loss"], label="trening")
    osie[0].plot(epoki, historia["val_loss"], label="walidacja")
    osie[0].set_title("Strata (CrossEntropy)")
    osie[0].set_xlabel("Epoka")
    osie[0].set_ylabel("Strata")
    osie[0].legend()
    osie[1].plot(epoki, historia["train_acc"], label="trening")
    osie[1].plot(epoki, historia["val_acc"], label="walidacja")
    osie[1].set_title("Accuracy")
    osie[1].set_xlabel("Epoka")
    osie[1].set_ylabel("Accuracy")
    osie[1].set_ylim(0, 1.05)
    osie[1].legend()
    fig.tight_layout()
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sciezka, dpi=120)
    plt.close(fig)
    return True


def uruchom_lab(
    katalog: Path,
    epoki: int = 30,
    seed: int = 42,
    lr: float = 0.001,
    batch: int = 16,
    ukryte: int = 128,
    test_size: float = 0.2,
    val_size: float = 0.2,
    bez_wykresu: bool = False,
    cicho: bool = False,
    zapisz_do_dziennika: bool = False,
) -> int:
    """Trenuje małą sieć i zapisuje raport; zwraca 0/1."""

    if epoki < 1:
        print("[błąd] --epoki musi być >= 1.")
        return 2
    if not 0.05 <= test_size <= 0.4 or not 0.05 <= val_size <= 0.4:
        print("[błąd] --test-size i --val-size muszą być w zakresie 0.05-0.4.")
        return 2
    if test_size + val_size >= 0.8:
        print("[błąd] test + val muszą zostawić co najmniej 20% na trening.")
        return 2

    torch.manual_seed(seed)
    np.random.seed(seed)
    torch.set_num_threads(max(1, min(4, os.cpu_count() or 1)))

    X, y, klasy = _wczytaj_dane(katalog)
    if len(klasy) < 2:
        print("[błąd] Potrzebne są co najmniej 2 syntetyczne osoby.")
        return 1
    if len(X) < len(klasy) * 3:
        print(
            "[błąd] Za mało zdjęć: potrzebne co najmniej 3 na osobę. "
            "Wygeneruj więcej: python -m common.sandbox --zdjec 12"
        )
        return 1

    X_train, X_val, X_test, y_train, y_val, y_test = _podziel(
        X, y, seed, test_size, val_size
    )
    loader_train = DataLoader(
        TensorDataset(X_train, y_train), batch_size=batch, shuffle=True
    )
    loader_val = DataLoader(
        TensorDataset(X_val, y_val), batch_size=batch, shuffle=False
    )
    loader_test = DataLoader(
        TensorDataset(X_test, y_test), batch_size=batch, shuffle=False
    )

    model = MalyMLP(liczba_klas=len(klasy), ukryte=ukryte)
    kryterium = nn.CrossEntropyLoss()
    optymalizator = torch.optim.Adam(model.parameters(), lr=lr)
    historia: dict[str, list[float]] = {
        "train_loss": [],
        "val_loss": [],
        "train_acc": [],
        "val_acc": [],
    }

    for numer in range(1, epoki + 1):
        strata_train, acc_train = _epoka(
            model, loader_train, kryterium, optymalizator
        )
        strata_val, acc_val = _epoka(model, loader_val, kryterium)
        historia["train_loss"].append(round(strata_train, 4))
        historia["val_loss"].append(round(strata_val, 4))
        historia["train_acc"].append(round(acc_train, 4))
        historia["val_acc"].append(round(acc_val, 4))
        if not cicho:
            print(
                f"[lab 02] epoka {numer:02d}/{epoki}: "
                f"train loss={strata_train:.3f}, acc={acc_train:.3f} | "
                f"val loss={strata_val:.3f}, acc={acc_val:.3f}"
            )

    model.eval()
    przewidziane: list[int] = []
    prawdziwe: list[int] = []
    with torch.no_grad():
        for obrazy, etykiety in loader_test:
            przewidziane.extend(model(obrazy).argmax(dim=1).tolist())
            prawdziwe.extend(etykiety.tolist())
    accuracy = float(accuracy_score(prawdziwe, przewidziane))
    macierz = confusion_matrix(prawdziwe, przewidziane, labels=list(range(len(klasy))))

    katalog_wynikow = katalog / "wyniki"
    katalog_wynikow.mkdir(parents=True, exist_ok=True)
    plik_json = katalog_wynikow / "lab_02.json"
    plik_png = katalog_wynikow / "lab_02_krzywe.png"

    raport = {
        "dane": str(katalog),
        "seed": seed,
        "epoki": epoki,
        "lr": lr,
        "batch": batch,
        "ukryte": ukryte,
        "test_size": test_size,
        "val_size": val_size,
        "klasy": klasy,
        "liczba_zdjec": int(len(X)),
        "liczba_train": int(len(X_train)),
        "liczba_val": int(len(X_val)),
        "liczba_test": int(len(X_test)),
        "historia": historia,
        "test_accuracy": round(accuracy, 4),
        "test_macierz_pomylek": macierz.tolist(),
        "uwaga": (
            "To zamknięty zbiór syntetycznych osób. Model uczy się rozpoznawać "
            "osoby z tego zbioru; nie rozpozna nowej osoby. Wynik nie dowodzi "
            "skuteczności na prawdziwych twarzach."
        ),
    }
    if not bez_wykresu:
        raport["wykres"] = (
            str(plik_png) if _zapisz_wykres(historia, plik_png) else None
        )
    plik_json.write_text(
        json.dumps(raport, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    if zapisz_do_dziennika:
        try:
            cel = zapisz_run(
                "lab02_mala_siec",
                konfiguracja={
                    "seed": seed,
                    "epoki": epoki,
                    "lr": lr,
                    "batch": batch,
                    "ukryte": ukryte,
                    "test_size": test_size,
                    "val_size": val_size,
                },
                metryki={
                    klucz: raport[klucz]
                    for klucz in (
                        "epoki",
                        "test_accuracy",
                        "liczba_zdjec",
                        "liczba_osob",
                        "liczba_train",
                        "liczba_val",
                        "liczba_test",
                    )
                },
                artefakty=(
                    [plik_json, plik_png]
                    if raport.get("wykres")
                    else [plik_json]
                ),
            )
            if not cicho:
                print(f"[lab 02] Run zapisany: {cel}")
        except Exception as blad:  # noqa: BLE001 - dziennik nie może psuć labu
            print(f"[uwaga] Nie udało się zapisać runu: {blad}")

    if not cicho:
        print()
        print(f"[lab 02] Klasy: {', '.join(klasy)}")
        print(f"[lab 02] Test accuracy: {accuracy:.3f}")
        print(f"[lab 02] Macierz pomyłek: {macierz.tolist()}")
        print(f"[lab 02] Zapisano: {plik_json}")
        if raport.get("wykres"):
            print(f"[lab 02] Wykres: {plik_png}")
        print(f"[lab 02] Uwaga: {raport['uwaga']}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--dane", default="data/sandbox", help="Katalog danych sandbox."
    )
    parser.add_argument("--epoki", type=int, default=30, help="Liczba epok.")
    parser.add_argument("--seed", type=int, default=42, help="Ziarno losowania.")
    parser.add_argument("--lr", type=float, default=0.001, help="Learning rate.")
    parser.add_argument("--batch", type=int, default=16, help="Batch size.")
    parser.add_argument("--ukryte", type=int, default=128, help="Szerokość warstwy ukrytej.")
    parser.add_argument("--test-size", type=float, default=0.2)
    parser.add_argument("--val-size", type=float, default=0.2)
    parser.add_argument("--bez-wykresu", action="store_true")
    parser.add_argument(
        "--zapisz-run",
        action="store_true",
        help="Zapisz eksperyment w dzienniku wyniki/runs/.",
    )
    argumenty = parser.parse_args(argv)
    return uruchom_lab(
        Path(argumenty.dane),
        epoki=argumenty.epoki,
        seed=argumenty.seed,
        lr=argumenty.lr,
        batch=argumenty.batch,
        ukryte=argumenty.ukryte,
        test_size=argumenty.test_size,
        val_size=argumenty.val_size,
        bez_wykresu=argumenty.bez_wykresu,
        zapisz_do_dziennika=argumenty.zapisz_run,
    )


if __name__ == "__main__":
    sys.exit(main())
