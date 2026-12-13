# Sprint 10 — sprawdzanie laboratoriów (B7)

Cel: domknąć lukę B7 z roadmapy. Uczeń i nauczyciel mogą uruchomić
laboratorium sandbox i od razu sprawdzić, czy jego raport JSON ma sens.
Kontrola nie ocenia „dobroci” wyniku — wykrywa brakujące pola, wartości poza
zakresem 0–1, zepsute macierze i niespójne krzywe.

## Status

| ID | Zadanie | Owner | Status | Pliki / efekt |
| --- | --- | --- | --- | --- |
| S10-1 | `projekt lab N --sprawdz` | `rozwoj` | zrobione | `projekt/labs.py`, `projekt/cli.py` |
| S10-2 | Walidacje raportów 01–06 | `testy` | zrobione | `tests/test_labs.py` |
| S10-3 | Dokumentacja | `materialy` | zrobione | `README.md`, `README.en.md`, `docs/SANDBOX.md`, `AGENTS.md` |

## Komendy

```powershell
python -m projekt lab 1              # tylko uruchom laboratorium
python -m projekt lab 1 --sprawdz    # uruchom i sprawdź raport JSON
python -m projekt lab 6 --sprawdz --json
python -m projekt lab 1 --tylko-sprawdz
```

Opcje:

| Opcja | Znaczenie |
| --- | --- |
| `--dane` | katalog sandbox (domyślnie `data/sandbox`) |
| `--seed` | ziarno przekazane do laboratorium |
| `--sprawdz` | po uruchomieniu sprawdź raport |
| `--tylko-sprawdz` | sprawdź istniejący raport bez uruchamiania |
| `--json` | wynik sprawdzenia jako JSON (przydatne w CI) |

## Co jest sprawdzane

| Lab | Kontrola |
| --- | --- |
| 01 | `accuracy` 0–1, liczba zdjęć > 0, macierz pomyłek 2×2 |
| 02 | `test_accuracy` 0–1, cztery serie historii tej samej długości, straty skończone |
| 03 | `accuracy_1nn_loo` 0–1, punkty mają współrzędne, liczba punktów się zgadza |
| 04 | grupy mają `n`, `accuracy`, `dol`, `gora`; accuracy w przedziale ufności |
| 05 | `czyste` istnieje, każdy atak ma accuracy i odsetek niepewnych 0–1 |
| 06 | krzywa niepusta, etykiety rosną bez powtórzeń, wskazanie wygranej poprawne |

## Testy

```powershell
python -m pytest -q tests/test_labs.py
```

Testy obejmują:

- poprawne raporty dla wszystkich sześciu laboratoriów,
- wykrywanie błędów w każdym walidatorze,
- odporne komunikaty przy złych typach (bez wyjątku),
- integrację: uruchomienie labu 01, sprawdzenie JSON i wyjście `--json`,
- `--tylko-sprawdz` bez raportu,
- przekazanie argumentów przez `python -m projekt`.

## Ograniczenia

- Walidacja sprawdza strukturę, a nie poprawność naukową. Wysoka accuracy
  nadal może być przypadkiem.
- Lab 02 uruchamia trening sieci; na słabym komputerze chwilę to trwa.
- `--sprawdz --json` przechwytuje wyjście laboratorium, żeby JSON był
  ostatnią linią. Bez `--json` cały log jest widoczny.
- Nie sprawdzamy wykresów PNG — tylko dane w JSON.

## Następne kroki

1. Ewentualny dashboard porównania modeli (C5).
2. Podniesienie progu pokrycia po testach GUI.
3. Przegląd materiałów nauczyciela pod kątem nowych komend.
