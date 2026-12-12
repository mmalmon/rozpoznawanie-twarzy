# Sprint 0 — „Bezpieczny start”

Cel: uczeń i nauczyciel uruchamiają projekt bez kamer, bez danych osobowych
i bez długiej konfiguracji, a pierwsze laboratorium uczy podstaw AI.

## Status

| ID | Zadanie | Owner | Status | Pliki / efekt |
| --- | --- | --- | --- | --- |
| S0-1 | Generator syntetycznych twarzy | `ml` | zrobione | `common/sandbox.py`, `docs/SANDBOX.md` |
| S0-2 | Pierwsze laboratorium „czy model widzi okulary?” | `ml` | zrobione | `scripts/lab_01_okulary.py`, `tests/test_lab_01.py` |
| S0-3 | `python -m projekt doctor` | `rozwoj` | zrobione | `projekt/doctor.py`, `tests/test_projekt_cli.py` |
| S0-4 | `python -m projekt demo` | `rozwoj` | zrobione | `projekt/demo.py`, testy |
| S0-5 | `--preset` w skrypcie 14 | `rozwoj` | zrobione | `14_uczony_antyspoofing.py`, `tests/test_preset_skrypt14.py` |
| S0-6 | Lekcja 0 + karta pracy | `materialy` | zrobione | `materialy_dla_nauczyciela/scenariusze/00_...`, `karty_pracy/karta_00_...` |
| S0-7 | Audyt prywatności i etyki | `bezpieczenstwo` | zrobione | raport w podsumowaniu; blokery B1–B3 |
| S0-8 | Commit infrastruktury | `mozg` | zrobione | commit `681f8b0` |
| S0-9 | Tryb sandbox w GUI | `frontend` | zrobione | `gui/server.py`, `gui/templates/index.html`, `gui/static/js/app.js`, testy API |

### Uwagi z audytu bezpieczeństwa

- Lekcja 0 jest bezpieczna tylko wtedy, gdy **kamera jest fizycznie wyłączona**,
  a dane pozostają wyłącznie w `data/sandbox/`.
- Nie obiecywać „pełnej anonimowości”. Dla sandboxu mówić: „brak prawdziwych
  osób”; dla prawdziwych danych — lista artefaktów do usunięcia.
- Generator powinien tworzyć pary „ta sama tożsamość ± okulary”, aby bias
  nie był artefaktem tła/jasności.
- Przed pilotażem: smoke test na czystym komputerze, `git status`, test
  „generator nie dotyka `data/raw`, `data/processed`, `models/`”.
- Blokery pilotażu: sandbox + lab (B1), scenariusz 0 (B2 — zrobione),
  akceptacja szkoły/IOD dla informacji do rodziców (B3), pełny cleanup
  przed prawdziwymi twarzami (B4).

## Kryteria wyjścia

- [x] `python -m projekt doctor`
- [x] `python -m projekt demo` generuje dane syntetyczne i uruchamia lab
- [x] Lab 01 działa na CPU, bez kamery i bez internetu
- [x] Lekcja 0 ma cele, przebieg, kartę pracy, plan B i kryteria sukcesu
- [x] `python 14_uczony_antyspoofing.py --preset szybki` działa
- [x] Testy nowych ścieżek przechodzą
- [x] Brak danych osobowych w repo i w logach

### Wyniki testów (lokalny venv testowy)

- `tests/test_sandbox.py`, `test_lab_01.py`, `test_projekt_cli.py`,
  `test_watchdog.py`: **41 passed**.
- `tests/test_preset_skrypt14.py`: **9 passed**.
- Nowe testy API sandboxa: **5 passed**.
- Pełny zestaw testów projektu w lokalnym venvie testowym:
  **324 passed in 63.69s** (torch CPU, opencv, scikit-learn, matplotlib,
  flask, pytest).
- `python -m projekt demo --osoby 2 --zdjec-na-osobe 4` przeszedł end-to-end;
  lab 01 osiągnął accuracy 1.0 na 8 syntetycznych obrazach (to oczekiwane dla
  prostych rysunków, nie dowód skuteczności).

### Ograniczenia i następny krok

- To nadal **rysunki**, nie prawdziwe twarze. Wynik labu nie dowodzi
  skuteczności systemu na ludziach.
- Tryb sandbox w GUI jest zaimplementowany jako osobny widok „Sandbox”:
  generowanie danych i uruchomienie labu 01 bez kamery.
- Następny krok: pilot lekcji 0 w 1–2 klasach i zebranie opinii nauczyciela.
- Sprint 1 (mała sieć, próg, embeddingi, dziennik, quizy):
  `docs/SPRINT_1.md`.

## Następne kroki po Sprincie 0

1. Tryb sandbox w GUI (`frontend`) — panel bez kamery, z badge „dane syntetyczne”.
2. Pilot w 1–2 klasach: pre/post, SUS, czas przygotowania.
3. Sprint 1: laboratorium małej sieci, eksplorator progu, wizualizacja embeddingów.
