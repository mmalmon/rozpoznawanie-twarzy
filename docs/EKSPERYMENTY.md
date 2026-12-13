# Dziennik eksperymentów

Dziennik zapisuje konfigurację, metryki, wersję kodu (commit Git) i artefakty
(JSON, PNG) każdego uruchomienia laboratorium. Dzięki temu można porównać
warianty i sprawdzić, czy różnica nie jest przypadkiem.

## Zapis

```powershell
python scripts/lab_01_okulary.py --dane data/sandbox --zapisz-run
python scripts/lab_02_mala_siec.py --dane data/sandbox --epoki 30 --zapisz-run
python scripts/lab_03_embeddingi.py --dane data/sandbox --zapisz-run

# demo zapisuje lab 01 automatycznie
python -m projekt demo
```

## Struktura

```text
wyniki/
  runs/
    20261213_101500_lab01_okulary/
      run.json
      lab_01.json
      lab_01_macierz.png
```

`run.json` zawiera:

- `id`, `nazwa`, `czas`,
- `git_commit` — z jakiej wersji kodu powstał wynik,
- `konfiguracja` — seed, parametry, źródło danych,
- `metryki` — accuracy, F1, liczba pomyłek itd.,
- `artefakty` — pliki skopiowane do runu,
- `notatki`.

Katalog `wyniki/` jest ignorowany przez Git. Nie zawiera danych osobowych ani
modeli — tylko lokalne wyniki laboratoriów.

## CLI

```powershell
python -m projekt runs list
python -m projekt runs show 20261213_101500_lab01_okulary
python -m projekt runs compare 20261213_101500_lab01_okulary 20261213_102000_lab01_okulary
```

- `list` — ID, czas, nazwa i najważniejsze metryki,
- `show` — pełna konfiguracja, metryki i lista artefaktów,
- `compare` — tabela metryk: wiersze = metryki, kolumny = runy.

## Panel GUI

Zakładka **Dziennik eksperymentów** w panelu czyta ten sam katalog
`wyniki/runs/`:

- lista runów z ID, czasem, nazwą, skrótem metryk i commitem,
- **Pokaż** — pełna konfiguracja, metryki i podgląd artefaktów (PNG/JSON),
- zaznaczenie 2–6 runów i **Porównaj zaznaczone** — tabela metryk obok siebie.

Endpointy (tylko lokalnie, `127.0.0.1`):

```text
GET /api/dziennik/lista
GET /api/dziennik/run/<id>
GET /api/dziennik/porownaj?ids=<id1>,<id2>
GET /api/dziennik/artefakt/<id>/<plik>
```

Endpointy walidują identyfikator runu i nazwę artefaktu, więc nie da się
wyjść poza `wyniki/runs/` (np. przez `../`).

## Po co to jest

- **Powtarzalność:** seed i konfiguracja są zapisane, więc wynik można odtworzyć.
- **Uczciwe porównanie:** dwa runy mają tę samą strukturę metryk.
- **Nauka inżynierii:** commit Git w `run.json` pokazuje, że wynik zależy też
  od wersji kodu, nie tylko od danych.

## Ograniczenia

- Dziennik nie jest bazą danych; przy bardzo dużej liczbie runów warto
  przenieść go do SQLite.
- Nie zapisuje modeli ani embeddingów — tylko metryki i artefakty wskazane
  przez laboratorium.
- Nie zastępuje pełnej ewaluacji `07_ewaluacja.py`; to dziennik laboratoriów
  sandboxowych.
