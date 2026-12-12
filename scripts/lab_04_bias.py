"""Laboratorium 04 - czy model myli sie tak samo czesto w kazdych warunkach?

DLA UCZNIOW: w labie 02 sprawdzilismy jedna liczbe - skutecznosc. Tutaj
dzielimy zdjecia na grupy (okulary, czapka, usmiech, jasnosc) i sprawdzamy,
czy model radzi sobie w kazdej z nich tak samo. Roznica miedzy grupami to
wlasnie **bias** - tendencyjne bledy, ktore srednia potrafi ukryc.

DLA NAUCZYCIELA: uzywamy prostego klasyfikatora (regresja logistyczna) na
syntetycznych twarzach. To zamkniety zbior osob, wiec wynik mowi o
mechanizmie, a nie o skutecznosci na prawdziwych ludziach. Przedzialy
ufnosci Wilsona pokazuja, jak niepewne sa wyniki przy malej liczbie probek.

Uruchomienie::

    python -m common.sandbox --katalog data/sandbox --osoby 5 --zdjec 12
    python scripts/lab_04_bias.py --dane data/sandbox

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

from common.bias import metryki_wg_atrybutow
from common.eksperymenty import zapisz_run
from common.sandbox import wczytaj_metryki

ROZMIAR_WEJSCIA = 32
ATRYBUTY = ("okulary", "czapka", "usmiech", "jasnosc")


def _wczytaj_dane(katalog: Path) -> tuple[np.ndarray, np.ndarray, list[dict], list[str]]:
    """Zwraca X [N,1024], y [N], wiersze metadanych i nazwy klas."""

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
    obrazy: list[np.ndarray] = []
    etykiety: list[int] = []
    for wiersz in metryki:
        sciezka = Path(wiersz["sciezka"])
        if not sciezka.is_file():
            raise SystemExit(f"[blad] Brak pliku obrazu: {sciezka}")
        with Image.open(sciezka) as obraz:
            obraz = obraz.convert("L").resize((ROZMIAR_WEJSCIA, ROZMIAR_WEJSCIA))
            tablica = np.asarray(obraz, dtype=np.float32) / 255.0
            # Standaryzacja per obraz usuwa roznice tla i jasnosci, zostawia
            # geometrie twarzy - tak samo jak w labie 02.
            tablica = (tablica - tablica.mean()) / (tablica.std() + 1e-6)
        obrazy.append(tablica.reshape(-1))
        etykiety.append(indeks[str(wiersz["osoba"])])

    X = np.stack(obrazy).astype(np.float32)
    y = np.asarray(etykiety, dtype=np.int64)
    return X, y, metryki, klasy


def _najgorsza_grupa(
    atrybuty: dict[str, dict[str, dict]],
    minimalna_liczba: int = 3,
) -> dict | None:
    """Wskazuje grupe z najnizsza skutecznoscia (z sensowna liczba probek)."""

    kandydaci: list[tuple[float, str, str, int]] = []
    for atrybut, grupy in atrybuty.items():
        for nazwa, metryki in grupy.items():
            if int(metryki["n"]) >= minimalna_liczba:
                kandydaci.append(
                    (float(metryki["accuracy"]), atrybut, nazwa, int(metryki["n"]))
                )
    if not kandydaci:
        for atrybut, grupy in atrybuty.items():
            for nazwa, metryki in grupy.items():
                kandydaci.append(
                    (float(metryki["accuracy"]), atrybut, nazwa, int(metryki["n"]))
                )
    if not kandydaci:
        return None
    accuracy, atrybut, nazwa, n = min(kandydaci, key=lambda pozycja: pozycja[0])
    return {"atrybut": atrybut, "grupa": nazwa, "accuracy": round(accuracy, 4), "n": n}


def _luka_miedzy_grupami(
    atrybuty: dict[str, dict[str, dict]],
    minimalna_liczba: int = 3,
) -> float | None:
    """Roznica accuracy miedzy najlepsza i najgorsza grupa."""

    wartosci = [
        float(metryki["accuracy"])
        for grupy in atrybuty.values()
        for metryki in grupy.values()
        if int(metryki["n"]) >= minimalna_liczba
    ]
    if len(wartosci) < 2:
        return None
    return round(max(wartosci) - min(wartosci), 4)


def _zapisz_wykres(atrybuty: dict[str, dict[str, dict]], sciezka: Path) -> bool:
    """Rysuje poziome slupki accuracy z przedzialami ufnosci."""

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return False

    etykiety: list[str] = []
    wartosci: list[float] = []
    dol: list[float] = []
    gora: list[float] = []
    for atrybut, grupy in atrybuty.items():
        for nazwa, metryki in grupy.items():
            etykiety.append(f"{atrybut}: {nazwa} (n={metryki['n']})")
            wartosci.append(float(metryki["accuracy"]))
            dol.append(float(metryki["accuracy"]) - float(metryki["dol"]))
            gora.append(float(metryki["gora"]) - float(metryki["accuracy"]))

    if not etykiety:
        return False

    wysokosc = max(3.0, 0.45 * len(etykiety) + 1.0)
    fig, os = plt.subplots(figsize=(9, wysokosc))
    pozycje = np.arange(len(etykiety))
    os.barh(pozycje, wartosci, xerr=[dol, gora], color="#4c72b0", alpha=0.85)
    os.set_yticks(pozycje)
    os.set_yticklabels(etykiety, fontsize=8)
    os.set_xlim(0, 1.05)
    os.set_xlabel("Accuracy (przedzial ufnosci 95%)")
    os.set_title("Lab 04 - skutecznosc modelu w podgrupach")
    os.invert_yaxis()
    os.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sciezka, dpi=120)
    plt.close(fig)
    return True


def _raport_markdown(raport: dict) -> str:
    """Buduje czytelny raport dla ucznia i nauczyciela."""

    linie = [
        "# Lab 04 - bias i metryki w podgrupach",
        "",
        f"- Dane: `{raport['dane']}`",
        f"- Liczba zdjec: {raport['liczba_zdjec']} "
        f"(test: {raport['liczba_test']})",
        f"- Klasy (syntetyczne osoby): {', '.join(raport['klasy'])}",
        f"- Accuracy na tescie: **{raport['test_accuracy']:.3f}**",
        "",
        "## Skutecznosc w podgrupach",
        "",
        "| Atrybut | Grupa | n | Accuracy | 95% CI | Blad |",
        "| --- | --- | ---: | ---: | --- | ---: |",
    ]
    for atrybut, grupy in raport["atrybuty"].items():
        for nazwa, metryki in grupy.items():
            linie.append(
                f"| {atrybut} | {nazwa} | {metryki['n']} | "
                f"{metryki['accuracy']:.3f} | "
                f"{metryki['dol']:.3f}-{metryki['gora']:.3f} | "
                f"{metryki['blad']:.3f} |"
            )

    linie.append("")
    if raport.get("najgorsza_grupa"):
        najgorsza = raport["najgorsza_grupa"]
        linie.append(
            f"**Najgorsza grupa:** {najgorsza['atrybut']} = "
            f"{najgorsza['grupa']} (accuracy {najgorsza['accuracy']:.3f}, "
            f"n={najgorsza['n']})."
        )
    if raport.get("luka_miedzy_grupami") is not None:
        linie.append(
            f"**Luka miedzy grupami:** {raport['luka_miedzy_grupami']:.3f} "
            "(roznica miedzy najlepsza i najgorsza grupa)."
        )

    linie.extend(
        [
            "",
            "## Pytania do dyskusji",
            "",
            "1. Czy roznica miedzy grupami jest wieksza niz przedzialy ufnosci?",
            "2. Czy mala liczba probek w grupie pozwala wyciagnac wniosek?",
            "3. Co by sie stalo, gdybysmy patrzyli tylko na srednia accuracy?",
            "4. Jakie inne grupy warto sprawdzic w prawdziwym systemie?",
            "5. Dlaczego wynik na syntetycznych twarzach nie dowodzi fairness",
            "   na prawdziwych ludziach?",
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
    """Trenuje klasyfikator i liczy metryki podgrup; zwraca 0/1."""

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

    X_train, X_test, y_train, y_test, indeksy_train, indeksy_test = (
        train_test_split(
            X,
            y,
            np.arange(len(y)),
            test_size=test_size,
            random_state=seed,
            stratify=y,
        )
    )

    model = LogisticRegression(max_iter=2000, C=c)
    model.fit(X_train, y_train)
    przewidziane = model.predict(X_test).astype(int)
    accuracy = float(accuracy_score(y_test, przewidziane))
    wiersze_test = [wiersze[int(indeks)] for indeks in indeksy_test]
    atrybuty = metryki_wg_atrybutow(
        przewidziane.tolist(), y_test.tolist(), wiersze_test, ATRYBUTY
    )

    katalog_wynikow = Path(katalog) / "wyniki"
    katalog_wynikow.mkdir(parents=True, exist_ok=True)
    plik_json = katalog_wynikow / "lab_04.json"
    plik_png = katalog_wynikow / "lab_04_bias.png"
    plik_md = katalog_wynikow / "lab_04_raport.md"

    raport = {
        "dane": str(katalog),
        "seed": seed,
        "test_size": test_size,
        "c": c,
        "klasy": klasy,
        "liczba_zdjec": int(len(X)),
        "liczba_test": int(len(X_test)),
        "test_accuracy": round(accuracy, 4),
        "atrybuty": atrybuty,
        "najgorsza_grupa": _najgorsza_grupa(atrybuty),
        "luka_miedzy_grupami": _luka_miedzy_grupami(atrybuty),
        "uwaga": (
            "To zamkniety zbior syntetycznych twarzy. Metryki podgrup pokazuja "
            "mechanizm powstawania nierownosci, a nie dzialanie systemu na "
            "prawdziwych ludziach. Przy malej liczbie probek roznice moga byc "
            "przypadkowe - patrz przedzialy ufnosci."
        ),
    }
    if not bez_wykresu:
        raport["wykres"] = (
            str(plik_png) if _zapisz_wykres(atrybuty, plik_png) else None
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
                "lab04_bias",
                konfiguracja={"seed": seed, "test_size": test_size, "c": c},
                metryki={
                    "test_accuracy": raport["test_accuracy"],
                    "liczba_zdjec": raport["liczba_zdjec"],
                    "liczba_test": raport["liczba_test"],
                    "luka_miedzy_grupami": raport["luka_miedzy_grupami"],
                },
                artefakty=artefakty,
            )
            if not cicho:
                print(f"[lab 04] Run zapisany: {cel}")
        except Exception as blad:  # noqa: BLE001 - dziennik nie moze psuc labu
            print(f"[uwaga] Nie udalo sie zapisac runu: {blad}")

    if not cicho:
        print(f"[lab 04] Test accuracy: {accuracy:.3f}")
        for atrybut, grupy in atrybuty.items():
            for nazwa, metryki in grupy.items():
                print(
                    f"[lab 04] {atrybut}={nazwa}: "
                    f"accuracy={metryki['accuracy']:.3f}, n={metryki['n']}"
                )
        if raport["najgorsza_grupa"]:
            najgorsza = raport["najgorsza_grupa"]
            print(
                f"[lab 04] Najgorsza grupa: {najgorsza['atrybut']}="
                f"{najgorsza['grupa']} ({najgorsza['accuracy']:.3f})"
            )
        print(f"[lab 04] Raport: {plik_md}")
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
