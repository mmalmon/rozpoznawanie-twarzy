"""Laboratorium 06 — aktywne uczenie: czy warto oznaczać „trudne” zdjęcia?

DLA UCZNIÓW: etykietowanie zdjęć zajmuje dużo czasu. Zamiast oznaczać wszystko
po kolei, model może wskazać zdjęcia, których jest **najmniej pewny**. Ten
laboratorium porównuje dwie strategie:

- **losowe** — kolejne zdjęcia wybieramy przypadkiem,
- **aktywne** — wybieramy zdjęcia, dla których model ma najniższą pewność.

Rysujemy, jak accuracy na teście rośnie wraz z liczbą oznaczonych zdjęć.
Dobra strategia potrzebuje mniej etykiet, żeby osiągnąć ten sam wynik.

DLA NAUCZYCIELA: to symulacja na syntetycznych twarzach z sandboxa. Przy
małej liczbie zdjęć różnica między strategiami może być przypadkiem. Nie
traktuj wyniku jako dowodu, że aktywne uczenie zawsze wygrywa — pokazuje
mechanizm i zachęca do dyskusji o koszcie etykiet.

Uruchomienie::

    python -m common.sandbox --katalog data/sandbox --osoby 5 --zdjec 12
    python scripts/lab_06_aktywne_uczenie.py --dane data/sandbox

Wynik: JSON, PNG i raport Markdown w ``<dane>/wyniki/``. Bez GPU, kamery
i internetu.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from sklearn.model_selection import train_test_split

KORZEN_PROJEKTU = Path(__file__).resolve().parents[1]
if str(KORZEN_PROJEKTU) not in sys.path:
    sys.path.insert(0, str(KORZEN_PROJEKTU))

from common.active_learning import (
    etykiety_do_celu,
    poczatkowe_etykiety,
    przebieg_strategii,
)
from common.eksperymenty import zapisz_run
from common.sandbox import wczytaj_metryki

ROZMIAR_WEJSCIA = 32


def _wczytaj_dane(
    katalog: Path,
) -> tuple[np.ndarray, np.ndarray, list[dict], list[str]]:
    """Zwraca cechy [N, 1024], etykiety [N], wiersze metadanych i klasy."""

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
            # Standaryzacja per obraz usuwa różnice tła i jasności, zostawia
            # geometrię twarzy — tak samo jak w labach 02 i 04.
            tablica = (tablica - tablica.mean()) / (tablica.std() + 1e-6)
        obrazy.append(tablica.reshape(-1))
        etykiety.append(indeks[str(wiersz["osoba"])])

    X = np.stack(obrazy).astype(np.float32)
    y = np.asarray(etykiety, dtype=np.int64)
    return X, y, metryki, klasy


def _zbuduj_krzywa(losowe: dict, aktywne: dict) -> list[dict[str, float]]:
    """Łączy obie krzywe w tabelę punkt po punkcie."""

    punkty: list[dict[str, float]] = []
    for punkt_losowy, punkt_aktywny in zip(
        losowe["krzywa"], aktywne["krzywa"]
    ):
        etykiety = int(punkt_losowy["etykiety"])
        assert etykiety == int(punkt_aktywny["etykiety"])
        punkty.append(
            {
                "etykiety": etykiety,
                "losowo_accuracy": float(punkt_losowy["accuracy"]),
                "aktywne_accuracy": float(punkt_aktywny["accuracy"]),
                "roznica": round(
                    float(punkt_aktywny["accuracy"])
                    - float(punkt_losowy["accuracy"]),
                    4,
                ),
            }
        )
    return punkty


def _podsumowanie(
    krzywa: list[dict[str, float]],
    cel: float,
) -> dict[str, object]:
    """Porównuje strategie: etykiety do celu i końcową accuracy."""

    do_celu_losowo = etykiety_do_celu(
        [{"etykiety": punkt["etykiety"], "accuracy": punkt["losowo_accuracy"]}
         for punkt in krzywa],
        cel,
    )
    do_celu_aktywne = etykiety_do_celu(
        [{"etykiety": punkt["etykiety"], "accuracy": punkt["aktywne_accuracy"]}
         for punkt in krzywa],
        cel,
    )

    if do_celu_losowo is not None and do_celu_aktywne is not None:
        oszczednosc: int | None = do_celu_losowo - do_celu_aktywne
        if oszczednosc > 0:
            wygrana = "aktywne"
        elif oszczednosc < 0:
            wygrana = "losowe"
        else:
            wygrana = "remis"
    else:
        oszczednosc = None
        koniec_losowo = krzywa[-1]["losowo_accuracy"] if krzywa else 0.0
        koniec_aktywne = krzywa[-1]["aktywne_accuracy"] if krzywa else 0.0
        if koniec_aktywne > koniec_losowo:
            wygrana = "aktywne"
        elif koniec_aktywne < koniec_losowo:
            wygrana = "losowe"
        else:
            wygrana = "remis"

    return {
        "cel_accuracy": cel,
        "etykiety_do_celu_losowo": do_celu_losowo,
        "etykiety_do_celu_aktywne": do_celu_aktywne,
        "oszczednosc_etykiet": oszczednosc,
        "wygrana": wygrana,
    }


def _zapisz_wykres(
    krzywa: list[dict[str, float]],
    cel: float,
    sciezka: Path,
) -> bool:
    """Rysuje accuracy w zależności od liczby oznaczonych zdjęć."""

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return False

    etykiety = [punkt["etykiety"] for punkt in krzywa]
    losowo = [punkt["losowo_accuracy"] for punkt in krzywa]
    aktywne = [punkt["aktywne_accuracy"] for punkt in krzywa]

    fig, os = plt.subplots(figsize=(8, 4.5))
    os.plot(
        etykiety,
        losowo,
        marker="o",
        color="#4c72b0",
        label="losowe wybieranie",
    )
    os.plot(
        etykiety,
        aktywne,
        marker="s",
        color="#55a868",
        label="aktywne uczenie",
    )
    os.axhline(
        cel,
        color="#c44e52",
        linestyle="--",
        linewidth=1,
        label=f"cel accuracy = {cel:.2f}",
    )
    os.set_xlabel("Liczba oznaczonych zdjęć")
    os.set_ylabel("Accuracy na teście")
    os.set_ylim(0, 1.05)
    os.set_title("Lab 06 — aktywne uczenie kontra losowe próbkowanie")
    os.grid(alpha=0.3)
    os.legend(loc="lower right")
    fig.tight_layout()
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sciezka, dpi=120)
    plt.close(fig)
    return True


def _raport_markdown(raport: dict) -> str:
    """Buduje raport z tabelą krzywej, wnioskami i pytaniami."""

    linie = [
        "# Lab 06 — aktywne uczenie na syntetycznych twarzach",
        "",
        f"- Dane: `{raport['dane']}`",
        f"- Zdjęcia: {raport['liczba_zdjec']} "
        f"(trening: {raport['liczba_train']}, test: {raport['liczba_test']})",
        f"- Start: {raport['start_etykiet']} etykiet "
        f"({raport['start_na_klase']} na klasę), batch: {raport['batch']}",
        f"- Cel accuracy: {raport['cel_accuracy']:.2f}",
        "",
        "## Przebieg",
        "",
        "| Oznaczone zdjęcia | Losowo | Aktywnie | Różnica |",
        "| ---: | ---: | ---: | ---: |",
    ]
    for punkt in raport["krzywa"]:
        linie.append(
            f"| {punkt['etykiety']} | {punkt['losowo_accuracy']:.3f} | "
            f"{punkt['aktywne_accuracy']:.3f} | {punkt['roznica']:+.3f} |"
        )

    linie.extend(["", "## Wnioski", ""])
    if raport["etykiety_do_celu_losowo"] is not None and raport[
        "etykiety_do_celu_aktywne"
    ] is not None:
        linie.append(
            f"- Cel {raport['cel_accuracy']:.2f} osiągnięto: losowo po "
            f"**{raport['etykiety_do_celu_losowo']}** etykietach, aktywnie po "
            f"**{raport['etykiety_do_celu_aktywne']}**."
        )
        if raport["oszczednosc_etykiet"] is not None:
            linie.append(
                f"- Oszczędność aktywna - losowa: "
                f"**{raport['oszczednosc_etykiet']}** etykiet."
            )
    else:
        linie.append(
            f"- Nie każda strategia osiągnęła cel {raport['cel_accuracy']:.2f} "
            "w dostępnym budżecie etykiet."
        )
    linie.append(f"- Wskazanie: **{raport['wygrana']}**.")

    linie.extend(
        [
            "",
            "## Jak to czytać",
            "",
            "- Oś X to liczba zdjęć, które trzeba było ręcznie oznaczyć.",
            "- Oś Y to accuracy na zdjęciach testowych, których model nie widzi",
            "  podczas treningu.",
            "- Aktywne uczenie pyta o zdjęcia, dla których model jest najmniej",
            "  pewny — zwykle przy granicy decyzji.",
            "- Krzywe mogą się przecinać. Jeden przebieg to za mało, żeby uznać",
            "  strategię za lepszą.",
            "",
            "## Pytania do dyskusji",
            "",
            "1. Dlaczego zdjęcia, których model jest niepewny, mogą być",
            "   cenniejsze niż losowe?",
            "2. Kiedy aktywne uczenie może wybrać zły przykład?",
            "3. Co się stanie, jeśli model jest pewny siebie, ale się myli?",
            "4. Jak zmierzyć, czy oszczędność etykiet jest warta zachodu?",
            "5. Dlaczego wynik na syntetycznych twarzach nie dowodzi",
            "   skuteczności na prawdziwych ludziach?",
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
    start_na_klase: int = 2,
    batch: int = 4,
    cel: float = 0.9,
    c: float = 1.0,
    max_etykiet: int | None = None,
    bez_wykresu: bool = False,
    cicho: bool = False,
    zapisz_do_dziennika: bool = False,
) -> int:
    """Porównuje losowe próbkowanie z aktywnym uczeniem; zwraca kod wyjścia."""

    if not 0.05 <= test_size <= 0.5:
        print("[błąd] --test-size musi być w zakresie 0.05-0.5.")
        return 2
    if start_na_klase < 1:
        print("[błąd] --start-na-klase musi być co najmniej 1.")
        return 2
    if batch < 1:
        print("[błąd] --batch musi być co najmniej 1.")
        return 2
    if not 0.0 < cel <= 1.0:
        print("[błąd] --cel musi być w zakresie (0, 1].")
        return 2
    if max_etykiet is not None and max_etykiet < 1:
        print("[błąd] --max-etykiet musi być co najmniej 1.")
        return 2

    X, y, _wiersze, klasy = _wczytaj_dane(Path(katalog))
    if len(klasy) < 2:
        print("[błąd] Potrzebne są co najmniej 2 syntetyczne osoby.")
        return 1

    najmniejsza = min(int((y == numer).sum()) for numer in range(len(klasy)))
    if najmniejsza < 3:
        print(
            "[błąd] Za mało zdjęć na osobę do podziału train/test "
            "(potrzebne co najmniej 3). Uruchom: "
            "python -m common.sandbox --zdjec 12"
        )
        return 1

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=seed,
        stratify=y,
    )

    rng = np.random.default_rng(seed)
    indeksy_startowe = poczatkowe_etykiety(y_train, start_na_klase, rng)
    if len(np.unique(y_train[indeksy_startowe])) < 2:
        print(
            "[błąd] Zbiór startowy nie zawiera dwóch klas. "
            "Zwiększ --start-na-klase albo liczbę zdjęć."
        )
        return 1

    wspolne = {
        "indeksy_startowe": indeksy_startowe,
        "batch": batch,
        "max_etykiet": max_etykiet,
        "seed": seed,
        "c": c,
    }
    losowe = przebieg_strategii(
        X_train, y_train, X_test, y_test, strategia="losowe", **wspolne
    )
    aktywne = przebieg_strategii(
        X_train, y_train, X_test, y_test, strategia="aktywne", **wspolne
    )

    krzywa = _zbuduj_krzywa(losowe, aktywne)
    podsumowanie = _podsumowanie(krzywa, cel)

    katalog_wynikow = Path(katalog) / "wyniki"
    katalog_wynikow.mkdir(parents=True, exist_ok=True)
    plik_json = katalog_wynikow / "lab_06.json"
    plik_png = katalog_wynikow / "lab_06_aktywne_uczenie.png"
    plik_md = katalog_wynikow / "lab_06_raport.md"

    raport = {
        "dane": str(katalog),
        "seed": seed,
        "test_size": test_size,
        "start_na_klase": start_na_klase,
        "start_etykiet": len(indeksy_startowe),
        "batch": batch,
        "c": c,
        "klasy": klasy,
        "liczba_zdjec": int(len(X)),
        "liczba_train": int(len(X_train)),
        "liczba_test": int(len(X_test)),
        "liczba_cech": int(X.shape[1]),
        "krzywa": krzywa,
        "koncowa_accuracy_losowo": losowe["koncowa_accuracy"],
        "koncowa_accuracy_aktywne": aktywne["koncowa_accuracy"],
        **podsumowanie,
        "uwaga": (
            "To symulacja na syntetycznych twarzach. Przy małej liczbie zdjęć "
            "różnica między strategiami może być przypadkiem. Wynik nie "
            "dowodzi, że aktywne uczenie zawsze wygrywa ani że model "
            "rozpozna prawdziwe osoby."
        ),
    }

    if not bez_wykresu:
        raport["wykres"] = (
            str(plik_png) if _zapisz_wykres(krzywa, cel, plik_png) else None
        )

    plik_json.write_text(
        json.dumps(raport, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    plik_md.write_text(_raport_markdown(raport), encoding="utf-8")

    if not cicho:
        print(
            f"[lab 06] Dane: {katalog} — {raport['liczba_zdjec']} zdjęć, "
            f"{len(klasy)} syntetycznych osób"
        )
        print(
            f"[lab 06] Start: {raport['start_etykiet']} etykiet, "
            f"batch={batch}, cel={cel:.2f}"
        )
        for punkt in krzywa:
            print(
                f"[lab 06] {punkt['etykiety']:>3} etykiet: "
                f"losowo={punkt['losowo_accuracy']:.3f}, "
                f"aktywnie={punkt['aktywne_accuracy']:.3f} "
                f"({punkt['roznica']:+.3f})"
            )
        print(
            f"[lab 06] Cel {cel:.2f}: losowo="
            f"{podsumowanie['etykiety_do_celu_losowo']}, aktywnie="
            f"{podsumowanie['etykiety_do_celu_aktywne']}, "
            f"wskazanie={podsumowanie['wygrana']}"
        )
        print(f"[lab 06] Raport: {plik_md}")

    if zapisz_do_dziennika:
        try:
            artefakty = [plik_json, plik_md]
            if raport.get("wykres"):
                artefakty.append(plik_png)
            cel_runu = zapisz_run(
                "lab06_aktywne_uczenie",
                konfiguracja={
                    "seed": seed,
                    "test_size": test_size,
                    "start_na_klase": start_na_klase,
                    "batch": batch,
                    "cel": cel,
                    "c": c,
                },
                metryki={
                    "koncowa_accuracy_losowo": losowe["koncowa_accuracy"],
                    "koncowa_accuracy_aktywne": aktywne["koncowa_accuracy"],
                    "etykiety_do_celu_losowo": podsumowanie[
                        "etykiety_do_celu_losowo"
                    ],
                    "etykiety_do_celu_aktywne": podsumowanie[
                        "etykiety_do_celu_aktywne"
                    ],
                    "oszczednosc_etykiet": podsumowanie["oszczednosc_etykiet"],
                    "liczba_zdjec": raport["liczba_zdjec"],
                },
                artefakty=artefakty,
            )
            if not cicho:
                print(f"[lab 06] Run zapisany: {cel_runu}")
        except Exception as blad:  # noqa: BLE001 - dziennik nie może psuć labu
            print(f"[uwaga] Nie udało się zapisać runu: {blad}")

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--dane", default="data/sandbox", help="Katalog danych sandbox."
    )
    parser.add_argument("--seed", type=int, default=42, help="Ziarno losowania.")
    parser.add_argument("--test-size", type=float, default=0.3)
    parser.add_argument(
        "--start-na-klase",
        type=int,
        default=2,
        help="Ile etykiet każdej klasy na start (domyślnie 2).",
    )
    parser.add_argument(
        "--batch",
        type=int,
        default=4,
        help="Ile zdjęć dokładamy w każdej rundzie (domyślnie 4).",
    )
    parser.add_argument(
        "--cel",
        type=float,
        default=0.9,
        help="Docelowa accuracy, przy której porównujemy liczbę etykiet.",
    )
    parser.add_argument("--c", type=float, default=1.0, help="Regularyzacja C.")
    parser.add_argument(
        "--max-etykiet",
        type=int,
        default=None,
        help="Limit łącznych etykiet (domyślnie cały zbiór treningowy).",
    )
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
        start_na_klase=argumenty.start_na_klase,
        batch=argumenty.batch,
        cel=argumenty.cel,
        c=argumenty.c,
        max_etykiet=argumenty.max_etykiet,
        bez_wykresu=argumenty.bez_wykresu,
        zapisz_do_dziennika=argumenty.zapisz_run,
    )


if __name__ == "__main__":
    sys.exit(main())
