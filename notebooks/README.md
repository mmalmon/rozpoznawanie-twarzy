# Notebooki laboratoryjne

Dziewięć notebooków dla uczniów, którzy pracują w Jupyter Lab, Jupyter Notebook
albo w VS Code. Każdy notebook ma **cele**, **zadania**, **asercje** i pytania
do dyskusji. Wszystkie dane są syntetyczne — nie potrzeba kamery, zgód ani
internetu.

| Notebook | Temat | Odpowiada labowi |
| --- | --- | --- |
| `01_dane_i_etykiety.ipynb` | dane, etykiety, podział trening/test | 01 |
| `02_mala_siec.ipynb` | epoki, strata, overfitting | 02 |
| `03_embeddingi.ipynb` | PCA i 1-NN w przestrzeni cech | 03 |
| `04_bias.ipynb` | accuracy w podgrupach i przedziały Wilsona | 04 |
| `05_red_team.ipynb` | symulowane ataki i zasady etyki | 05 |
| `06_aktywne_uczenie.ipynb` | aktywne uczenie kontra losowe etykiety | 06 |
| `07_xai_wyjasnienia.ipynb` | wyjaśnianie decyzji (XAI): prototypy i mapa okluzji | — |
| `08_liveness.ipynb` | ataki prezentacyjne, cechy żywości, próg FAR/FRR | 12–15 |
| `09_karta_modelu.ipynb` | karta modelu, podgrupy, RODO/AI Act, checklista | 16 |

## Jak uruchomić

Notebooki nie są zależnością runtime projektu. Potrzebujesz jednego z
narzędzi:

- **VS Code** z rozszerzeniem Python/Jupyter — wystarczy otworzyć plik
  `.ipynb` i wybrać interpreter projektu,
- **Jupyter Lab** — doinstaluj w środowisku projektu:

  ```powershell
  pip install jupyterlab
  jupyter lab notebooks
  ```

Pierwsza komórka każdego notebooka sprawdza, czy istnieje
`data/sandbox/metryki.csv`. Jeśli nie, generuje mały zestaw syntetycznych
twarzy. Możesz wskazać inny katalog zmienną środowiskową `PROJEKT_DANE`:

```powershell
$env:PROJEKT_DANE = "C:\temp\sandbox"
jupyter lab notebooks
```

## Test w CI

Każdy notebook jest sprawdzany automatycznie:

```powershell
python -m pytest -q tests/test_notebooks.py
```

Test:

1. sprawdza strukturę (cele, zadania, asercje, brak magii Jupytera),
2. uruchamia wszystkie komórki kodu na małym sandboxie w katalogu
   tymczasowym.

Dzięki temu zmiana w `common/` nie psuje notebooka po cichu.

## Zasady

- Nie wklejaj prawdziwych zdjęć osób.
- Nie publikuj wyników z danymi osobowymi.
- Pamiętaj, że rysunki z sandboxa to nie prawdziwe twarze — wynik nie
  dowodzi skuteczności systemu na ludziach.
