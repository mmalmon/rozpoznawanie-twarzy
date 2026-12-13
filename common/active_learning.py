"""Aktywne uczenie — które przykłady warto oznaczyć najpierw?

DLA UCZNIÓW: ręczne etykietowanie zdjęć kosztuje czas. Zamiast oznaczać
wszystko po kolei, model może wskazać przykłady, których jest **najmniej
pewny**. Takie przykłady często wnoszą najwięcej informacji. Ten moduł
porównuje dwie strategie:

- **losowe** — wybieramy kolejne zdjęcia przypadkiem,
- **aktywne** — wybieramy zdjęcia, dla których model ma najniższą pewność.

DLA NAUCZYCIELA: moduł nie pobiera danych z internetu i nie dotyka kamer.
Pracuje na macierzach cech przygotowanych przez laboratorium. Wynik zależy
od danych i modelu — przy małej liczbie zdjęć różnica może być przypadkiem,
więc zawsze pokazuj ją razem z ograniczeniami.
"""

from __future__ import annotations

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

__all__ = [
    "STRATEGIE",
    "trenowac_model",
    "pewnosc_prob",
    "wybierz_najmniej_pewne",
    "wybierz_losowo",
    "poczatkowe_etykiety",
    "przebieg_strategii",
    "etykiety_do_celu",
]

STRATEGIE = ("losowe", "aktywne")


def trenowac_model(
    X: np.ndarray,
    y: np.ndarray,
    seed: int = 42,
    c: float = 1.0,
) -> LogisticRegression:
    """Trenuje prosty klasyfikator i sprawdza, czy są co najmniej dwie klasy."""

    y = np.asarray(y)
    if len(np.unique(y)) < 2:
        raise ValueError("Potrzebne są co najmniej dwie klasy w zbiorze etykiet.")

    model = LogisticRegression(max_iter=2000, C=c, random_state=seed)
    model.fit(X, y)
    return model


def pewnosc_prob(model: LogisticRegression, X: np.ndarray) -> np.ndarray:
    """Zwraca najwyższe prawdopodobieństwo dla każdego przykładu."""

    return np.asarray(model.predict_proba(X)).max(axis=1)


def wybierz_najmniej_pewne(
    model: LogisticRegression,
    X_pula: np.ndarray,
    batch: int,
    rng: np.random.Generator | None = None,
) -> list[int]:
    """Zwraca indeksy ``batch`` przykładów o najniższej pewności modelu.

    Remisy rozstrzygamy losowo, ale powtarzalnie — dzięki ``rng`` z seeda
    ten sam eksperyment daje ten sam wynik.
    """

    if batch < 1:
        return []
    if len(X_pula) == 0:
        return []
    pewnosci = pewnosc_prob(model, X_pula)
    if len(pewnosci) == 0:
        return []

    if rng is None:
        kolejnosc = np.argsort(pewnosci, kind="stable")
    else:
        # lexsort: najpierw pewność, a przy remisie losowy, powtarzalny klucz.
        kolejnosc = np.lexsort((rng.random(len(pewnosci)), pewnosci))
    return [int(indeks) for indeks in kolejnosc[: min(batch, len(pewnosci))]]


def wybierz_losowo(
    liczba: int,
    batch: int,
    rng: np.random.Generator,
) -> list[int]:
    """Zwraca ``batch`` losowych indeksów z zakresu ``0..liczba-1``."""

    if batch < 1 or liczba < 1:
        return []
    wybrane = rng.choice(liczba, size=min(batch, liczba), replace=False)
    return [int(indeks) for indeks in wybrane]


def poczatkowe_etykiety(
    y: np.ndarray,
    na_klase: int,
    rng: np.random.Generator,
) -> list[int]:
    """Wybieramy po ``na_klase`` przykładów z każdej klasy na start.

    Start musi zawierać obie klasy — inaczej model nie ma czego porównywać.
    """

    etykiety = np.asarray(y)
    wybrane: list[int] = []
    for klasa in np.unique(etykiety):
        kandydaci = np.flatnonzero(etykiety == klasa)
        ile = min(max(0, na_klase), len(kandydaci))
        if ile:
            wybrane.extend(
                int(i) for i in rng.choice(kandydaci, size=ile, replace=False)
            )
    return sorted(wybrane)


def przebieg_strategii(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_test: np.ndarray,
    y_test: np.ndarray,
    indeksy_startowe: list[int],
    strategia: str = "aktywne",
    batch: int = 4,
    max_etykiet: int | None = None,
    seed: int = 42,
    c: float = 1.0,
) -> dict:
    """Symuluje dokładanie etykiet i zapisuje accuracy po każdej rundzie.

    Obie strategie dostają ten sam zbiór startowy i ten sam limit etykiet,
    więc ich krzywe można porównywać punkt po punkcie.
    """

    if strategia not in STRATEGIE:
        raise ValueError(
            f"Nieznana strategia: {strategia!r} (dozwolone: {STRATEGIE})."
        )
    if batch < 1:
        raise ValueError("Batch musi być większy od zera.")

    X_train = np.asarray(X_train)
    y_train = np.asarray(y_train)
    X_test = np.asarray(X_test)
    y_test = np.asarray(y_test)

    start = sorted({int(indeks) for indeks in indeksy_startowe})
    if len(np.unique(y_train[start])) < 2:
        raise ValueError("Zbiór startowy musi zawierać co najmniej dwie klasy.")

    rng = np.random.default_rng(seed)
    dostepne = np.array(
        sorted(set(range(len(X_train))) - set(start)), dtype=int
    )
    zaznaczone = list(start)
    limit = len(X_train) if max_etykiet is None else int(max_etykiet)
    limit = min(max(limit, len(start)), len(X_train))

    krzywa: list[dict[str, float]] = []
    zapytania: list[list[int]] = []

    while True:
        model = trenowac_model(
            X_train[zaznaczone], y_train[zaznaczone], seed=seed, c=c
        )
        przewidziane = model.predict(X_test)
        accuracy = float(accuracy_score(y_test, przewidziane))
        krzywa.append(
            {"etykiety": len(zaznaczone), "accuracy": round(accuracy, 4)}
        )

        pozostalo = min(batch, limit - len(zaznaczone), len(dostepne))
        if pozostalo <= 0:
            break

        if strategia == "aktywne":
            lokalne = wybierz_najmniej_pewne(
                model, X_train[dostepne], pozostalo, rng
            )
        else:
            lokalne = wybierz_losowo(len(dostepne), pozostalo, rng)

        wybrane = dostepne[lokalne]
        zapytania.append([int(indeks) for indeks in wybrane])
        zaznaczone.extend(int(indeks) for indeks in wybrane)
        dostepne = np.delete(dostepne, lokalne)

    return {
        "strategia": strategia,
        "krzywa": krzywa,
        "zapytania": zapytania,
        "liczba_etykiet": len(zaznaczone),
        "koncowa_accuracy": krzywa[-1]["accuracy"] if krzywa else 0.0,
    }


def etykiety_do_celu(krzywa: list[dict[str, float]], cel: float) -> int | None:
    """Zwraca najmniejszą liczbę etykiet, przy której osiągnięto ``cel``."""

    for punkt in krzywa:
        if float(punkt["accuracy"]) >= float(cel):
            return int(punkt["etykiety"])
    return None
