# Sprint 8 — infrastruktura jakości (A6)

Cel: domknąć lukę A6 z roadmapy. Projekt miał testy, ale nie egzekwował
stylu ani progu pokrycia. Teraz CI sprawdza `ruff` i `pytest --cov`, a próg
pokrycia jest zapisany w jednym miejscu (`pyproject.toml`), więc lokalnie i
na GitHubie obowiązują te same zasady.

## Status

| ID | Zadanie | Owner | Status | Pliki / efekt |
| --- | --- | --- | --- | --- |
| S8-1 | `pyproject.toml` z ruff i coverage | `rozwoj` | zrobione | `pyproject.toml` |
| S8-2 | Porządki lint w istniejącym kodzie | `rozwoj` | zrobione | importy, nieużywane zmienne, brakujące newline |
| S8-3 | CI: lint + pokrycie | `rozwoj` | zrobione | `.github/workflows/testy.yml`, `requirements-dev.txt` |
| S8-4 | Dokumentacja dla uczniów/nauczycieli | `materialy` | zrobione | `README.md`, `README.en.md` |

## Co się zmieniło

- `pyproject.toml` zawiera:
  - `[tool.ruff]` — Python 3.12, linia 100, wykluczone `data/`, `models/`,
    `common/modele/`, `.venv/`,
  - `[tool.ruff.lint]` — zestaw `E`, `F`, `W`, `I`; `E402` i `E501` są
    świadomie wyłączone (skrypty modyfikują `sys.path`, starsze linie bywają
    długie),
  - `[tool.coverage.run]` — źródła: `common`, `projekt`, `gui`, `detection`,
  - `[tool.coverage.report]` — próg **55%**, brakujące linie i pomijanie
    w pełni pokrytych plików.
- `requirements-dev.txt` dodaje `ruff>=0.9`.
- CI instaluje zależności z `requirements-dev.txt`, uruchamia
  `python -m ruff check .`, a potem
  `python -m pytest -q --cov --cov-report=term-missing`.
- Poprawki lint nie zmieniają zachowania: posortowane importy, usunięte
  nieużywane importy i dwie nieużywane zmienne lokalne, dodany brakujący
  newline.

## Komendy

```powershell
pip install -r requirements-dev.txt

python -m ruff check .
python -m ruff check . --fix

python -m pytest -q
python -m pytest -q --cov --cov-report=term-missing
```

## Wynik

- `ruff check .` — bez uwag.
- `pytest -q` — 455 testów, wszystkie zielone.
- Pokrycie — **60,4%** przy progu **55%**.

## Ograniczenia

- Próg 55% jest konserwatywny, bo duża część GUI i kamer nie ma testów
  jednostkowych. Podnosimy go wraz z kolejnymi testami; nie obniżamy.
- Ruff nie jest formaterem — nie zmienia automatycznie całego stylu.
  Formatowanie można dodać później jako osobny krok.
- Na udziału sieciowym (UNC) SQLite coverage może odmówić zapisu pliku
  `.coverage`. Wtedy ustaw lokalny plik danych:

  ```powershell
  $env:COVERAGE_FILE = "$env:TEMP\.coverage_projekt"
  python -m pytest -q --cov --cov-report=term-missing
  ```

  CI na Ubuntu nie ma tego problemu.

## Następne kroki

1. Sześć notebooków laboratoryjnych (B2) z celami, zadaniami i asercjami.
2. Test struktury notebooków w CI.
3. Ewentualne podniesienie progu pokrycia po dodaniu testów GUI.
