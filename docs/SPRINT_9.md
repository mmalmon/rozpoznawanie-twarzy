# Sprint 9 — notebooki laboratoryjne (B2)

Cel: domknąć lukę B2 z roadmapy. Uczniowie pracujący w Jupyter Lab albo
VS Code dostają sześć notebooków odpowiadających labom 01–06. Każdy ma
cele, zadania, asercje i pytania do dyskusji, a CI uruchamia wszystkie
komórki kodu na małym, syntetycznym sandboxie.

## Status

| ID | Zadanie | Owner | Status | Pliki / efekt |
| --- | --- | --- | --- | --- |
| S9-1 | Sześć notebooków | `ml` + `materialy` | zrobione | `notebooks/*.ipynb` |
| S9-2 | Opis i instrukcja | `materialy` | zrobione | `notebooks/README.md`, `README.md`, `README.en.md`, `docs/SANDBOX.md` |
| S9-3 | Test struktury i wykonania | `testy` | zrobione | `tests/test_notebooks.py` |

## Notebooki

| Plik | Temat | Odpowiada |
| --- | --- | --- |
| `01_dane_i_etykiety.ipynb` | dane, etykiety, podział trening/test | lab 01 |
| `02_mala_siec.ipynb` | epoki, strata, overfitting | lab 02 |
| `03_embeddingi.ipynb` | PCA i 1-NN w przestrzeni cech | lab 03 |
| `04_bias.ipynb` | accuracy w podgrupach, przedziały Wilsona | lab 04 |
| `05_red_team.ipynb` | symulowane ataki, zasady etyki | lab 05 |
| `06_aktywne_uczenie.ipynb` | aktywne uczenie kontra losowe etykiety | lab 06 |

Wspólne zasady:

- dane są syntetyczne i generowane lokalnie,
- notebook nie wymaga kamery, GPU ani internetu,
- pierwsza komórka tworzy mały sandbox, jeśli `metryki.csv` nie istnieje,
- można wskazać inny katalog przez `PROJEKT_DANE`,
- każdy notebook kończy się pytaniami do dyskusji i ograniczeniami.

## Test w CI

```powershell
python -m pytest -q tests/test_notebooks.py
```

Test sprawdza:

1. `nbformat == 4` i obecność słów „cel”, „zadania”, „asercje”,
2. co najmniej cztery komórki kodu i trzy asercje,
3. brak komend shell (`!`) i magii Jupytera (`%`), których nie umiemy
   uruchomić poza Jupyterem,
4. wykonanie wszystkich komórek kodu we wspólnym, tymczasowym sandboxie
   (3 osoby × 8 zdjęć), z backendem `Agg`.

Wykonanie zajmuje kilka sekund i nie zapisuje nic w `data/` ani `models/`.

## Jak uruchomić ręcznie

```powershell
pip install jupyterlab
jupyter lab notebooks
```

Albo otwórz plik `.ipynb` w VS Code z rozszerzeniem Python/Jupyter.

## Ograniczenia

- Test uruchamia kod przez `exec`, a nie przez prawdziwy kernel Jupytera.
  To wystarcza do wykrycia błędów w kodzie, ale nie sprawdza wyglądu
  notebooka w przeglądarce.
- Notebooki nie zastępują labów CLI; to alternatywna forma pracy.
- Nie ma notebooka z t-SNE (bywa wolny i niestabilny na małych danych);
  lab 03 nadal oferuje tę metodę.
- Jupyter nie jest zależnością runtime projektu — instaluje się go tylko
  wtedy, gdy nauczyciel chce używać notebooków.

## Następne kroki

1. Ewentualny notebook dla XAI i karty modelu.
2. Podniesienie progu pokrycia po dodaniu testów GUI.
3. Przegląd materiałów nauczyciela pod kątem nowych notebooków.
