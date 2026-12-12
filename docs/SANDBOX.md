# Sandbox: syntetyczne twarze bez danych osobowych

Sandbox to zestaw **wymyślonych rysunków twarzy**, które pozwalają uczyć
podstaw AI bez kamery, bez zgód i bez wizerunku uczniów. To nie są zdjęcia
prawdziwych osób.

## Po co

- pierwsza lekcja może odbyć się bez kamer i bez RODO,
- uczeń widzi dane, etykiety, podział train/test i błąd modelu,
- nauczyciel może bezpiecznie ćwiczyć bias i ograniczenia modelu,
- cały cykl jest odtwarzalny z seeda.

## Szybki start

```powershell
# 1. wygeneruj dane
python -m common.sandbox --katalog data/sandbox --osoby 3 --zdjec 24 --seed 42

# 2. uruchom laboratorium „czy model widzi okulary?”
python scripts/lab_01_okulary.py --dane data/sandbox
```

Albo jednym poleceniem:

```powershell
python -m projekt demo
```

`python -m projekt doctor` sprawdzi wcześniej środowisko (Python, biblioteki,
modele, dysk, Git).

## Co powstaje

```text
data/sandbox/
  raw/
    osoba_01/
      osoba_01_0000.jpg
      osoba_01_0001.jpg
      ...
    osoba_02/
      ...
  metryki.csv
  wyniki/
    lab_01.json
    lab_01_macierz.png
```

`metryki.csv` zawiera kolumny:

| Kolumna | Znaczenie |
| --- | --- |
| `osoba` | etykieta syntetycznej osoby (np. `osoba_01`) |
| `plik` | ścieżka względna obrazu |
| `okulary` | 0/1 — etykieta ćwiczona w labie 01 |
| `czapka` | 0/1 — dodatkowy atrybut |
| `usmiech` | 0/1 — dodatkowy atrybut |
| `jasnosc` | mnożnik jasności użyty przy generowaniu |
| `id_syntetyczne` | identyfikator osoby do podziału grupowego |
| `seed` | ziarno generatora |

## Pary „ta sama twarz ± okulary”

Generator tworzy pary: ta sama twarz, tło, jasność i uśmiech, tylko z
okularami i bez. Dzięki temu laboratorium może sprawdzić, czy model uczy się
okularów, a nie przypadkowego tła.

`lab_01_okulary.py` dzieli dane **po `id_syntetyczne`**, jeśli to możliwe.
Dzięki temu ta sama syntetyczna osoba nie trafia jednocześnie do treningu i
testu.

## Lab 02 — mała sieć: epoki, strata i overfitting

Po labie 01 warto pokazać prawdziwe uczenie sieci:

```powershell
python scripts/lab_02_mala_siec.py --dane data/sandbox --epoki 30
```

Co robi:

- wczytuje te same syntetyczne twarze, standaryzuje każdy obraz (usuwa tło
  i jasność, zostawia geometrię),
- uczy mały perceptron (MLP) rozpoznawania **syntetycznej tożsamości**,
- pokazuje co epokę stratę i accuracy na treningu oraz walidacji,
- zapisuje `wyniki/lab_02.json` i wykres `wyniki/lab_02_krzywe.png`,
- na końcu mierzy accuracy na teście.

To laboratorium uczy trzech rzeczy:

1. **Epoka** to jedno przejście przez dane treningowe.
2. **Strata** powinna spadać; jeśli nie, coś jest nie tak z danymi lub modelem.
3. **Overfitting**: accuracy na treningu może dojść do 1.0, a na walidacji
   zatrzymać się niżej. To normalne — model zaczyna pamiętać przykłady.

Ważne: to **zamknięty zbiór 5 syntetycznych osób**. Model nie rozpozna nowej
osoby; wynik nie dowodzi skuteczności na prawdziwych twarzach.

## Lab 03 — przestrzeń cech (PCA/t-SNE)

```powershell
python scripts/lab_03_embeddingi.py --dane data/sandbox --metoda pca
```

Co robi:

- liczy cechy/embeddingi dla syntetycznych twarzy,
- domyślnie używa MobileNetV3-Small, jeśli wagi są już w cache,
- w razie braku cache przechodzi na cechy pikseli 32×32 (offline),
- redukuje cechy do 2D metodą PCA albo t-SNE,
- kolor = osoba, kształt = okulary/bez, czarny krzyżyk = pomyłka 1-NN,
- zapisuje `wyniki/lab_03.json` i `wyniki/lab_03_embeddingi.png`.

To laboratorium pokazuje, że „podobieństwo” to odległość w przestrzeni cech.
Punkty tej samej osoby powinny leżeć blisko siebie; pomyłki 1-NN pokazują,
gdzie model myli osoby. Wynik nie jest dowodem tożsamości.

## Ograniczenia

- To są **rysunki**, nie zdjęcia ludzi. Wynik labu nie dowodzi skuteczności
  systemu na prawdziwych twarzach.
- Wysoka accuracy na rysunkach nie oznacza, że model „rozumie” osoby.
- Generator nie koduje płci, pochodzenia ani innych cech wrażliwych.
- Sandbox nie zastępuje testów na prawdziwych, zróżnicowanych danych — te
  wymagają zgód, celu i procedury usunięcia.

## Bezpieczeństwo

- `data/sandbox/` jest ignorowane przez Git (poza `.gitkeep`).
- Generator zapisuje wyłącznie do podanego katalogu; nie dotyka
  `data/raw`, `data/processed` ani `models/`.
- Po lekcji można usunąć cały `data/sandbox/` — dane odtworzysz z seeda.
- Nie wrzucaj wyników z prawdziwymi twarzami do repozytorium ani do chmury.
