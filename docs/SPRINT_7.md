# Sprint 7 — aktywne uczenie (C4)

Cel: domknąć lukę C4 z roadmapy. Uczeń ma zobaczyć, że **etykieta też jest
kosztem**, a model może wskazywać przykłady, których warto oznaczyć najpierw.
Laboratorium porównuje aktywne uczenie z losowym próbkowaniem na tych samych
syntetycznych twarzach i tym samym budżecie etykiet.

## Status

| ID | Zadanie | Owner | Status | Pliki / efekt |
| --- | --- | --- | --- | --- |
| S7-1 | Moduł aktywnego uczenia | `ml` | zrobione | `common/active_learning.py`, `tests/test_active_learning.py` |
| S7-2 | Laboratorium 06 | `ml` | zrobione | `scripts/lab_06_aktywne_uczenie.py`, `tests/test_lab_06.py` |
| S7-3 | Dokumentacja | `materialy` | zrobione | `README.md`, `README.en.md`, `docs/SANDBOX.md` |

## Co robi laboratorium

```powershell
python -m common.sandbox --katalog data/sandbox --osoby 5 --zdjec 12
python scripts/lab_06_aktywne_uczenie.py --dane data/sandbox
```

1. Wczytuje syntetyczne twarze i standaryzuje każdy obraz (jak lab 02 i 04),
   żeby model uczył się geometrii, a nie tła i jasności.
2. Dzieli dane na trening i test (stratyfikowany podział z seeda).
3. Wybiera startowy zestaw etykiet: `--start-na-klase` na klasę.
4. Symuluje dokładanie etykiet dwiema strategiami:
   - **losową** — przypadkowe przykłady z nieoznaczonej puli,
   - **aktywną** — przykłady o najniższej pewności modelu
     (`max(predict_proba)` najbliżej 0.5).
5. Po każdej rundzie trenuje nowy model i mierzy accuracy na tym samym
   zbiorze testowym.
6. Zapisuje `wyniki/lab_06.json`, wykres
   `wyniki/lab_06_aktywne_uczenie.png` i `wyniki/lab_06_raport.md`.
7. Opcjonalnie zapisuje run w dzienniku (`--zapisz-run`).

## Parametry

| Parametr | Domyślnie | Znaczenie |
| --- | --- | --- |
| `--dane` | `data/sandbox` | katalog danych syntetycznych |
| `--seed` | `42` | ziarno podziału, startu i losowej strategii |
| `--test-size` | `0.3` | część danych testowych (0.05–0.5) |
| `--start-na-klase` | `2` | ile etykiet każdej klasy na start |
| `--batch` | `4` | ile zdjęć dokładamy w jednej rundzie |
| `--cel` | `0.9` | próg accuracy do porównania liczby etykiet |
| `--c` | `1.0` | regularyzacja regresji logistycznej |
| `--max-etykiet` | cały trening | limit łącznej liczby etykiet |
| `--bez-wykresu` | — | nie zapisuj PNG |
| `--zapisz-run` | — | zapisz eksperyment w `wyniki/runs/` |

## Co pokazuje raport

- tabelę: liczba oznaczonych zdjęć ↔ accuracy losowo ↔ accuracy aktywnie,
- najmniejszą liczbę etykiet, po której każda strategia osiągnęła `--cel`,
- oszczędność etykiet i wskazanie wygranej strategii,
- pytania do dyskusji o koszcie etykiet, niepewności i pomyłkach,
- ograniczenia: syntetyczne dane, mała próba, wynik zależny od modelu.

## Testy

```powershell
python -m pytest -q tests/test_active_learning.py tests/test_lab_06.py
```

Zakres:

- wybór przykładów o najniższej pewności (z deterministycznym remisem),
- start z obu klas i powtarzalność losowania,
- brak powtórzeń w losowym wyborze,
- powtarzalność całego przebiegu i monotoniczny wzrost liczby etykiet,
- respektowanie `--max-etykiet`,
- odrzucenie startu bez dwóch klas,
- progi `etykiety_do_celu`,
- integracja: raport JSON/Markdown, walidacja argumentów, za mało zdjęć.

## Ograniczenia

- To symulacja na rysunkach, nie na prawdziwych twarzach.
- Przy małej liczbie zdjęć różnica między strategiami może być przypadkiem;
  raport mówi to wprost.
- Aktywne uczenie może wybierać przykłady błędnie oznaczone lub
  nietypowe; laboratorium nie modeluje hałasu w etykietach.
- Nie ma porównania wielu seedów ani przedziałów ufności — to możliwe
  rozszerzenie na kolejny sprint.

## Następne kroki

1. Uzupełnić brakujące notebooki (B2).
2. Dodać infrastrukturę `pyproject`/`ruff`/coverage (A6).
3. Rozważyć powtórzenie labu 06 na kilku seedach i raport różnic.
