"""Laboratorium 03 — przestrzeń cech: PCA/t-SNE i pomyłki 1-NN.

DLA UCZNIÓW: komputer zamienia każdy obraz na listę liczb (cechy/embedding).
Trudno wyobrazić sobie 1024 wymiary, więc redukujemy je do dwóch (PCA albo
t-SNE) i rysujemy punkty. Punkty tej samej osoby powinny leżeć blisko siebie.
Czarny krzyżyk oznacza pomyłkę najbliższego sąsiada (1-NN).

DLA NAUCZYCIELA: domyślnie używamy prawdziwych embeddingów MobileNetV3-Small,
jeśli wagi są już w cache PyTorcha. Jeśli nie — lab przechodzi na cechy pikseli
32×32, żeby działał offline. To nadal uczy tej samej idei: podobieństwo to
odległość w przestrzeni cech.

Uruchomienie::

    python -m common.sandbox --katalog data/sandbox --osoby 5 --zdjec 12
    python scripts/lab_03_embeddingi.py --dane data/sandbox --metoda pca

Wynik: JSON i PNG w ``<dane>/wyniki/``. Bez kamery i bez internetu.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
from sklearn.neighbors import NearestNeighbors

KORZEN_PROJEKTU = Path(__file__).resolve().parents[1]
if str(KORZEN_PROJEKTU) not in sys.path:
    sys.path.insert(0, str(KORZEN_PROJEKTU))

from common.eksperymenty import zapisz_run
from common.sandbox import wczytaj_metryki

ROZMIAR_WEJSCIA = 32


def _cechy_piksele(metryki: list[dict]) -> np.ndarray:
    """Cechy z obrazów 32×32, standaryzowane per obraz."""

    wektory: list[np.ndarray] = []
    for wiersz in metryki:
        sciezka = Path(wiersz["sciezka"])
        if not sciezka.is_file():
            raise SystemExit(f"[błąd] Brak pliku obrazu: {sciezka}")
        with Image.open(sciezka) as obraz:
            obraz = obraz.convert("L").resize((ROZMIAR_WEJSCIA, ROZMIAR_WEJSCIA))
            tablica = np.asarray(obraz, dtype=np.float32) / 255.0
        tablica = (tablica - tablica.mean()) / (tablica.std() + 1e-6)
        wektory.append(tablica.ravel())
    return np.stack(wektory)


def _mobilenet_w_cache() -> bool:
    """Sprawdza, czy wagi MobileNetV3-Small są już w cache PyTorcha."""

    try:
        import torch

        checkpointy = Path(torch.hub.get_dir()) / "checkpoints"
        return any(checkpointy.glob("mobilenet_v3_small*.pth"))
    except Exception:
        return False


def _cechy_mobilenet(katalog: Path) -> tuple[np.ndarray, list[dict]]:
    """Liczy embeddingi MobileNetV3-Small dla folderu ``raw`` sandboxa."""

    import torch

    from common.embeddingi import policz_embeddingi_folderu, transformacja
    from common.model import zbuduj_ekstraktor_cech

    urzadzenie = torch.device("cpu")
    ekstraktor = zbuduj_ekstraktor_cech().to(urzadzenie)
    embeddingi, _, klasy, sciezki = policz_embeddingi_folderu(
        ekstraktor,
        katalog / "raw",
        urzadzenie,
        16,
        transformacja(1.0),
    )
    mapa = {
        Path(wiersz["sciezka"]).name: wiersz for wiersz in wczytaj_metryki(katalog)
    }
    wiersze: list[dict] = []
    wektory: list[np.ndarray] = []
    for sciezka, embedding in zip(sciezki, embeddingi):
        wiersz = mapa.get(Path(sciezka).name)
        if wiersz is None:
            continue
        wiersze.append(wiersz)
        wektory.append(embedding.cpu().numpy())
    if not wektory:
        raise RuntimeError("Nie udało się dopasować embeddingów do metadanych.")
    return np.stack(wektory), wiersze


def _pomylki_1nn(X: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Leave-one-out 1-NN: czy najbliższy inny punkt ma inną etykietę."""

    if len(X) < 2:
        return np.zeros(len(X), dtype=bool)
    sasiedzi = NearestNeighbors(n_neighbors=2).fit(X)
    _, indeksy = sasiedzi.kneighbors(X)
    najblizszy = indeksy[:, 1]
    return y != y[najblizszy]


def _redukuj(X: np.ndarray, metoda: str, seed: int) -> np.ndarray:
    """Redukuje cechy do 2D metodą PCA albo t-SNE."""

    if metoda == "tsne" and len(X) >= 5:
        perplexity = max(2, min(30, len(X) - 1, len(X) // 4))
        return TSNE(
            n_components=2,
            random_state=seed,
            perplexity=perplexity,
            init="pca",
            learning_rate="auto",
        ).fit_transform(X)
    return PCA(n_components=2, random_state=seed).fit_transform(X)


def _zapisz_wykres(
    punkty: list[dict], osoby: list[str], metoda: str, zrodlo: str, sciezka: Path
) -> bool:
    """Rysuje scatter 2D: kolor = osoba, kształt = okulary, X = pomyłka."""

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return False

    fig, ax = plt.subplots(figsize=(9, 6))
    kolory = plt.cm.tab10(np.linspace(0, 1, max(1, len(osoby))))
    for indeks, osoba in enumerate(osoby):
        for okulary, marker in ((0, "o"), (1, "^")):
            wybrane = [
                punkt
                for punkt in punkty
                if punkt["osoba"] == osoba and punkt["okulary"] == okulary
            ]
            if not wybrane:
                continue
            ax.scatter(
                [p["x"] for p in wybrane],
                [p["y"] for p in wybrane],
                c=[kolory[indeks]],
                marker=marker,
                s=42,
                alpha=0.82,
                edgecolors="white",
                linewidths=0.4,
            )
        ax.scatter([], [], c=[kolory[indeks]], label=osoba, s=42)

    pomylki = [p for p in punkty if p["pomylka"]]
    if pomylki:
        ax.scatter(
            [p["x"] for p in pomylki],
            [p["y"] for p in pomylki],
            marker="x",
            c="black",
            s=70,
            linewidths=1.6,
            label="pomyłka 1-NN",
        )

    ax.set_title(f"Przestrzeń cech — {metoda.upper()} ({zrodlo})")
    ax.set_xlabel("wymiar 1")
    ax.set_ylabel("wymiar 2")
    ax.grid(alpha=0.2)
    ax.legend(loc="best", fontsize=8)
    ax.text(
        0.01,
        0.01,
        "kolor = osoba · ○ bez okularów · △ okulary · × pomyłka 1-NN",
        transform=ax.transAxes,
        fontsize=7,
        color="#6c757d",
    )
    fig.tight_layout()
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sciezka, dpi=130)
    plt.close(fig)
    return True


def uruchom_lab(
    katalog: Path,
    metoda: str = "pca",
    zrodlo: str = "auto",
    seed: int = 42,
    bez_wykresu: bool = False,
    cicho: bool = False,
    zapisz_do_dziennika: bool = False,
) -> int:
    """Uruchamia wizualizację; zwraca 0/1/2."""

    if metoda not in ("pca", "tsne"):
        print("[błąd] --metoda musi być pca albo tsne.")
        return 2
    if zrodlo not in ("auto", "piksele", "mobilenet"):
        print("[błąd] --zrodlo musi być auto, piksele albo mobilenet.")
        return 2

    try:
        metryki = wczytaj_metryki(katalog)
    except FileNotFoundError as blad:
        raise SystemExit(f"[błąd] {blad}") from blad
    if len(metryki) < 4:
        print("[błąd] Potrzebne są co najmniej 4 zdjęcia.")
        return 1

    if zrodlo == "piksele" or (zrodlo == "auto" and not _mobilenet_w_cache()):
        X = _cechy_piksele(metryki)
        wiersze = metryki
        opis_zrodla = "piksele 32×32"
        if zrodlo == "auto":
            opis_zrodla += " (brak cache MobileNet — tryb offline)"
    else:
        try:
            X, wiersze = _cechy_mobilenet(katalog)
            opis_zrodla = "MobileNetV3-Small (embeddingi)"
        except Exception as blad:  # noqa: BLE001 - fallback edukacyjny
            if zrodlo == "mobilenet":
                print(f"[błąd] Nie udało się policzyć embeddingów MobileNet: {blad}")
                return 1
            X = _cechy_piksele(metryki)
            wiersze = metryki
            opis_zrodla = f"piksele 32×32 (fallback: {blad})"

    osoby = sorted({str(wiersz["osoba"]) for wiersz in wiersze})
    indeks = {osoba: numer for numer, osoba in enumerate(osoby)}
    y = np.asarray([indeks[str(wiersz["osoba"])] for wiersz in wiersze])
    pomylki = _pomylki_1nn(X, y)
    punkty_2d = _redukuj(X, metoda, seed)

    punkty = []
    for numer, wiersz in enumerate(wiersze):
        punkty.append(
            {
                "x": round(float(punkty_2d[numer, 0]), 4),
                "y": round(float(punkty_2d[numer, 1]), 4),
                "osoba": str(wiersz["osoba"]),
                "okulary": int(wiersz["okulary"]),
                "pomylka": bool(pomylki[numer]),
                "plik": Path(wiersz["sciezka"]).name,
            }
        )

    katalog_wynikow = katalog / "wyniki"
    katalog_wynikow.mkdir(parents=True, exist_ok=True)
    plik_json = katalog_wynikow / "lab_03.json"
    plik_png = katalog_wynikow / "lab_03_embeddingi.png"
    liczba_pomylek = int(np.sum(pomylki))
    accuracy = 1.0 - liczba_pomylek / len(punkty)

    raport = {
        "dane": str(katalog),
        "zrodlo": opis_zrodla,
        "metoda": metoda,
        "seed": seed,
        "liczba_zdjec": len(punkty),
        "liczba_osob": len(osoby),
        "osoby": osoby,
        "accuracy_1nn_loo": round(float(accuracy), 4),
        "liczba_pomylek": liczba_pomylek,
        "punkty": punkty,
        "uwaga": (
            "To wizualizacja cech na syntetycznych rysunkach. Punkty blisko "
            "siebie są podobne według modelu; to nie jest dowód tożsamości. "
            "1-NN leave-one-out to prosta miara pomyłek, nie pełna ewaluacja."
        ),
    }
    if not bez_wykresu:
        raport["wykres"] = (
            str(plik_png)
            if _zapisz_wykres(punkty, osoby, metoda, opis_zrodla, plik_png)
            else None
        )
    plik_json.write_text(
        json.dumps(raport, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    if zapisz_do_dziennika:
        try:
            cel = zapisz_run(
                "lab03_embeddingi",
                konfiguracja={
                    "metoda": metoda,
                    "zrodlo": opis_zrodla,
                    "seed": seed,
                    "dane": str(katalog),
                },
                metryki={
                    klucz: raport[klucz]
                    for klucz in (
                        "accuracy_1nn_loo",
                        "liczba_pomylek",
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
            if not cicho:
                print(f"[lab 03] Run zapisany: {cel}")
        except Exception as blad:  # noqa: BLE001 - dziennik nie może psuć labu
            print(f"[uwaga] Nie udało się zapisać runu: {blad}")

    if not cicho:
        print(f"[lab 03] Źródło cech: {opis_zrodla}")
        print(f"[lab 03] Metoda: {metoda.upper()}, osób: {len(osoby)}, zdjęć: {len(punkty)}")
        print(f"[lab 03] 1-NN leave-one-out accuracy: {accuracy:.3f}")
        print(f"[lab 03] Pomyłki: {liczba_pomylek}")
        print(f"[lab 03] Zapisano: {plik_json}")
        if raport.get("wykres"):
            print(f"[lab 03] Wykres: {plik_png}")
        print("[lab 03] Pamiętaj: podobieństwo w przestrzeni cech to nie tożsamość.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dane", default="data/sandbox", help="Katalog sandbox.")
    parser.add_argument(
        "--metoda", choices=("pca", "tsne"), default="pca", help="PCA albo t-SNE."
    )
    parser.add_argument(
        "--zrodlo",
        choices=("auto", "piksele", "mobilenet"),
        default="auto",
        help="Cechy: auto (MobileNet jeśli w cache), piksele 32×32 albo mobilenet.",
    )
    parser.add_argument("--seed", type=int, default=42, help="Ziarno redukcji.")
    parser.add_argument("--bez-wykresu", action="store_true")
    parser.add_argument(
        "--zapisz-run",
        action="store_true",
        help="Zapisz eksperyment w dzienniku wyniki/runs/.",
    )
    argumenty = parser.parse_args(argv)
    return uruchom_lab(
        Path(argumenty.dane),
        metoda=argumenty.metoda,
        zrodlo=argumenty.zrodlo,
        seed=argumenty.seed,
        bez_wykresu=argumenty.bez_wykresu,
        zapisz_do_dziennika=argumenty.zapisz_run,
    )


if __name__ == "__main__":
    sys.exit(main())
