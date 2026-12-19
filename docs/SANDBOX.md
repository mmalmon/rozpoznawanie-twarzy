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

## Lab 04 - bias: czy model myli się tak samo często wszędzie?

```powershell
python scripts/lab_04_bias.py --dane data/sandbox
```

Co robi:

- uczy prosty klasyfikator (regresja logistyczna) na syntetycznych twarzach,
- dzieli zdjęcia testowe na grupy: okulary, czapka, uśmiech, jasność,
- liczy accuracy i 95% przedział ufności (Wilsona) dla każdej grupy,
- wskazuje najgorszą grupę i lukę między grupami,
- zapisuje `wyniki/lab_04.json`, wykres i `wyniki/lab_04_raport.md`.

To laboratorium uczy, że średnia accuracy może ukryć nierówności. Przy
małych grupach różnica może być przypadkiem — dlatego pokazujemy przedziały
ufności i pytania do dyskusji.

## Lab 05 - red team: co się stanie, gdy warunki się zmienią?

```powershell
python scripts/lab_05_red_team.py --dane data/sandbox
```

Co robi:

- uczy model na czystych danych, a potem testuje go pod symulowanymi
  warunkami: jasno, ciemno, rozmycie, szum, JPEG, zasłonięta twarz,
  mała rozdzielczość,
- porównuje accuracy, średnią pewność i odsetek niepewnych odpowiedzi,
- zapisuje `wyniki/lab_05.json`, wykres i `wyniki/lab_05_raport.md`
  z zasadami etyki.

To ćwiczenie uczy odporności i etyki. Ataki wykonujemy **wyłącznie** na
syntetycznych danych z sandboxa. Wynik nie dowodzi, że prawdziwy system
jest bezpieczny lub niebezpieczny.

## Lab 06 — aktywne uczenie: czy warto oznaczać „trudne” zdjęcia?

```powershell
python scripts/lab_06_aktywne_uczenie.py --dane data/sandbox
```

Co robi:

- dzieli syntetyczne twarze na zbiór treningowy i testowy,
- zaczyna od kilku etykiet na klasę, a resztę zdjęć traktuje jako
  nieoznaczoną pulę,
- porównuje dwie strategie dokładania etykiet:
  - **losową** — przypadkowe zdjęcia z puli,
  - **aktywną** — zdjęcia, dla których model ma najniższą pewność,
- po każdej rundzie mierzy accuracy na tym samym zbiorze testowym,
- zapisuje `wyniki/lab_06.json`, wykres `wyniki/lab_06_aktywne_uczenie.png`
  i `wyniki/lab_06_raport.md`,
- wskazuje, ile etykiet potrzebowała każda strategia, żeby osiągnąć
  zadany próg accuracy (`--cel`, domyślnie 0.9).

To laboratorium uczy, że **etykieta też jest kosztem**. Aktywne uczenie
stara się wybierać przykłady najbardziej informacyjne, ale przy małej
liczbie zdjęć różnica może być przypadkiem. Krzywe mogą się przecinać —
jeden przebieg nie dowodzi, że jedna strategia jest zawsze lepsza.

Parametry przydatne na lekcji:

```powershell
python scripts/lab_06_aktywne_uczenie.py --dane data/sandbox ^
  --start-na-klase 2 --batch 4 --cel 0.85
```

- `--start-na-klase` — ile etykiet każdej osoby mamy na start,
- `--batch` — ile zdjęć dokładamy w jednej rundzie,
- `--cel` — próg accuracy, przy którym porównujemy liczbę etykiet,
- `--max-etykiet` — limit łącznej liczby etykiet (domyślnie cały trening),
- `--zapisz-run` — zapis wyniku w dzienniku `wyniki/runs/`.

## Notebooki laboratoryjne

Te same tematy (lab 01–06) są też w sześciu notebookach w katalogu
`notebooks/`. Każdy ma cele, zadania, asercje i pytania do dyskusji, a
pierwsza komórka sama generuje mały sandbox, jeśli dane nie istnieją.

```powershell
pip install jupyterlab
jupyter lab notebooks
```

Notebooki nie są wymagane do uruchomienia projektu; to alternatywna forma
lekcji dla klas pracujących w Jupyter Lab albo VS Code. Test w CI uruchamia
wszystkie komórki na katalogu tymczasowym:

```powershell
python -m pytest -q tests/test_notebooks.py
```

## Sprawdzanie laboratoriów

Zamiast ręcznie otwierać JSON, uruchom laboratorium i jego kontrolę:

```powershell
python -m projekt lab 1 --sprawdz
python -m projekt lab 1 --sprawdz --json
python -m projekt lab 1 --tylko-sprawdz
```

Każde sprawdzenie zapisuje się lokalnie w `data/lab/wyniki.jsonl` (jedna
linia JSON = jedno sprawdzenie: laboratorium, seed, wynik OK/BŁĄD, czas,
błędy, ścieżka raportu i opcjonalny pseudonim). Pseudonim podasz przez
`--uczen ID` (bez imienia i nazwiska), a `--bez-zapisu` wyłącza zapis, np.
w CI.

Kontrola sprawdza strukturę raportu: wymagane pola, zakresy metryk 0–1,
macierz pomyłek, przedziały ufności i monotoniczność krzywej. Nie ocenia,
czy wynik jest „dobry” — od tego są pytania do dyskusji i nauczyciel.

## Raport nauczyciela z quizów i laboratoriów

Po lekcji lub dziale:

```powershell
python -m projekt nauczyciel
python -m projekt nauczyciel --md raport.md --csv oceny.csv --json raport.json
python -m projekt nauczyciel --laby inne_wyniki.jsonl
python -m projekt nauczyciel --bez-labow
```

Raport czyta lokalne `data/quiz/wyniki.jsonl`, `data/lab/wyniki.jsonl` i
`wyniki/runs/`, pokazuje średnie per quiz i per identyfikator oraz typowe
błędne pytania. `--laby` wskazuje inny plik z wynikami laboratoriów, a
`--bez-labow` pomija je całkowicie. W raporcie Markdown jest sekcja
„Laboratoria” (tabela uczeń × laboratorium z kolumną „Zaliczona”), a szeroki
CSV LMS ma kolumnę `lab_zaliczone`. Identyfikator jest opcjonalny; raportu
z imionami nie publikuj bez zgody.

`data/lab/` jest lokalny i ignorowany przez Git; `python -m projekt cleanup`
usuwa go razem z pozostałymi wynikami.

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
