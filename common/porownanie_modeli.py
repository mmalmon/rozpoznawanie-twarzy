"""Porównanie trzech metod rozpoznawania na syntetycznych twarzach (C5).

DLA UCZNIÓW: ten sam problem można rozwiązać na kilka sposobów. Moduł
porównuje trzy metody na identycznym podziale danych:

1. **regresję logistyczną** na cechach pikseli,
2. **1-NN** (najbliższy sąsiad) na tych samych cechach,
3. **małą sieć MLP** na tych samych cechach.

Dla każdej metody liczymy accuracy, F1 macro, FAR/FRR przy wybranym progu
pewności i macierz pomyłek. To nie jest ranking „najlepszego modelu” — na
małej próbce różnice mogą być przypadkiem.

DLA NAUCZYCIELA: FAR/FRR to tu **proxy edukacyjne**. Fałszywa akceptacja to
odpowiedź błędna, ale wypowiedziana z pewnością powyżej progu. Fałszywe
odrzucenie to odpowiedź poprawna, ale z pewnością poniżej progu. Nie jest to
pełna metryka weryfikacji biometrycznej.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier

from common.sandbox import wczytaj_metryki

__all__ = ["ROZMIAR_WEJSCIA", "porownaj_modele", "wczytaj_dane"]

ROZMIAR_WEJSCIA = 32


def _cechy_obrazu(sciezka: Path) -> np.ndarray:
    """Zamienia obraz na wektor 32×32 ze standaryzacją per obraz."""

    with Image.open(sciezka) as obraz:
        obraz = obraz.convert("L").resize(
            (ROZMIAR_WEJSCIA, ROZMIAR_WEJSCIA)
        )
        tablica = np.asarray(obraz, dtype=np.float32) / 255.0
        tablica = (tablica - tablica.mean()) / (tablica.std() + 1e-6)
    return tablica.reshape(-1)


def wczytaj_dane(
    katalog: Path,
) -> tuple[np.ndarray, np.ndarray, list[str]]:
    """Wczytuje syntetyczne twarze i zwraca cechy, etykiety i nazwy klas."""

    try:
        metryki = wczytaj_metryki(katalog)
    except FileNotFoundError as blad:
        raise ValueError(str(blad)) from blad

    if len(metryki) < 12:
        raise ValueError(
            "Za mało zdjęć do porównania (potrzebne co najmniej 12). "
            "Uruchom: python -m common.sandbox --osoby 3 --zdjec 8"
        )

    klasy = sorted({str(wiersz["osoba"]) for wiersz in metryki})
    if len(klasy) < 2:
        raise ValueError("Potrzebne są co najmniej 2 syntetyczne osoby.")

    indeks = {nazwa: numer for numer, nazwa in enumerate(klasy)}
    cechy: list[np.ndarray] = []
    etykiety: list[int] = []
    for wiersz in metryki:
        sciezka = Path(wiersz["sciezka"])
        if not sciezka.is_file():
            raise ValueError(f"Brak pliku obrazu: {sciezka}")
        cechy.append(_cechy_obrazu(sciezka))
        etykiety.append(indeks[str(wiersz["osoba"])])

    X = np.stack(cechy).astype(np.float32)
    y = np.asarray(etykiety, dtype=np.int64)
    najmniejsza = min(int((y == numer).sum()) for numer in range(len(klasy)))
    if najmniejsza < 3:
        raise ValueError(
            "Każda syntetyczna osoba musi mieć co najmniej 3 zdjęcia. "
            "Uruchom: python -m common.sandbox --zdjec 8"
        )
    return X, y, klasy


def _far_frr(
    prawdziwe: np.ndarray,
    przewidziane: np.ndarray,
    pewnosc: np.ndarray,
    prog: float,
) -> tuple[float, float]:
    """Liczy FAR i FRR jako proxy pewności (opis w nagłówku modułu)."""

    poprawne = przewidziane == prawdziwe
    akceptowane = np.clip(pewnosc, 0.0, 1.0) >= prog

    liczba_impostorow = int((~poprawne).sum())
    liczba_genuine = int(poprawne.sum())

    falszywe_akceptacje = int(((~poprawne) & akceptowane).sum())
    falszywe_odrzucenia = int((poprawne & (~akceptowane)).sum())

    far = (
        falszywe_akceptacje / liczba_impostorow
        if liczba_impostorow
        else 0.0
    )
    frr = (
        falszywe_odrzucenia / liczba_genuine if liczba_genuine else 0.0
    )
    return float(far), float(frr)


def _metoda(
    nazwa: str,
    identyfikator: str,
    prawdziwe: np.ndarray,
    przewidziane: np.ndarray,
    pewnosc: np.ndarray,
    liczba_klas: int,
    prog: float,
) -> dict:
    far, frr = _far_frr(prawdziwe, przewidziane, pewnosc, prog)
    macierz = confusion_matrix(
        prawdziwe, przewidziane, labels=list(range(liczba_klas))
    )
    return {
        "id": identyfikator,
        "nazwa": nazwa,
        "accuracy": round(float(accuracy_score(prawdziwe, przewidziane)), 4),
        "f1_macro": round(
            float(
                f1_score(
                    prawdziwe,
                    przewidziane,
                    average="macro",
                    zero_division=0,
                )
            ),
            4,
        ),
        "far": round(far, 4),
        "frr": round(frr, 4),
        "macierz": macierz.tolist(),
    }


def porownaj_modele(
    X: np.ndarray,
    y: np.ndarray,
    seed: int = 42,
    test_size: float = 0.3,
    prog: float = 0.6,
) -> dict:
    """Trenuje trzy metody na tym samym podziale i zwraca ich metryki."""

    X = np.asarray(X)
    y = np.asarray(y)
    if X.ndim != 2 or len(X) != len(y):
        raise ValueError("X i y muszą mieć zgodną liczbę przykładów.")
    if not 0.05 <= float(test_size) <= 0.5:
        raise ValueError("test_size musi być w zakresie 0.05–0.5.")
    if not 0.0 <= float(prog) <= 1.0:
        raise ValueError("prog musi być w zakresie 0–1.")

    klasy = np.unique(y)
    if len(klasy) < 2:
        raise ValueError("Potrzebne są co najmniej dwie klasy.")

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=seed,
        stratify=y,
    )

    metody: list[dict] = []

    logistic = LogisticRegression(max_iter=2000, random_state=seed)
    logistic.fit(X_train, y_train)
    proba = logistic.predict_proba(X_test)
    metody.append(
        _metoda(
            "Regresja logistyczna",
            "logistic",
            y_test,
            proba.argmax(axis=1),
            proba.max(axis=1),
            len(klasy),
            prog,
        )
    )

    knn = KNeighborsClassifier(n_neighbors=1)
    knn.fit(X_train, y_train)
    przewidziane_knn = knn.predict(X_test)
    odleglosci, _ = knn.kneighbors(X_test, n_neighbors=1)
    odleglosci = odleglosci.ravel()
    maksimum = float(odleglosci.max()) if len(odleglosci) else 0.0
    if maksimum > 0:
        pewnosc_knn = 1.0 - odleglosci / (maksimum + 1e-9)
    else:
        pewnosc_knn = np.ones_like(odleglosci)
    metody.append(
        _metoda(
            "1-NN (najbliższy sąsiad)",
            "1nn",
            y_test,
            przewidziane_knn,
            pewnosc_knn,
            len(klasy),
            prog,
        )
    )

    siec = MLPClassifier(
        hidden_layer_sizes=(32,),
        max_iter=500,
        random_state=seed,
    )
    siec.fit(X_train, y_train)
    proba_sieci = siec.predict_proba(X_test)
    metody.append(
        _metoda(
            "Mała sieć MLP",
            "mlp",
            y_test,
            proba_sieci.argmax(axis=1),
            proba_sieci.max(axis=1),
            len(klasy),
            prog,
        )
    )

    return {
        "seed": int(seed),
        "test_size": float(test_size),
        "prog": float(prog),
        "liczba_zdjec": int(len(y)),
        "liczba_test": int(len(y_test)),
        "liczba_klas": int(len(klasy)),
        "metody": metody,
        "uwaga": (
            "To porównanie na syntetycznych rysunkach, a nie ranking "
            "prawdziwych systemów. Przy małej liczbie zdjęć różnice mogą być "
            "przypadkiem. FAR/FRR są tu proxy edukacyjnym opartym na progu "
            "pewności, a nie pełną metryką weryfikacji biometrycznej."
        ),
    }
