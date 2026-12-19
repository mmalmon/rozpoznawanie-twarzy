# Sprint 5 — „Po lekcji nie zostaje nic”

Cel: domknąć lukę A3 z roadmapy — bezpieczne czyszczenie danych osobowych,
modeli, logów i wyników po zajęciach. To warunek etycznego użycia projektu
z prawdziwą kamerą.

## Status

| ID | Zadanie | Owner | Status | Pliki / efekt |
| --- | --- | --- | --- | --- |
| S5-1 | `python -m projekt cleanup` (A3) | `rozwoj` + `bezpieczenstwo` | zrobione | `projekt/cleanup.py`, `tests/test_cleanup.py`, `projekt/cli.py` |
| S5-2 | Dokumentacja i checklista nauczyciela | `materialy` | zrobione | `README.md`, `README.en.md`, `AGENTS.md`, `materialy_dla_nauczyciela/materialy/checklista_przed_lekcja.md` |

## Co robi `cleanup`

```powershell
python -m projekt cleanup            # podgląd, nic nie usuwa
python -m projekt cleanup --yes      # usuwa dane, modele, logi i wyniki
python -m projekt cleanup --tak      # alias polski
python -m projekt cleanup --yes --zachowaj-modele
python -m projekt cleanup --yes --modele-wstepne
```

Domyślnie czyści zawartość:

| Ścieżka | Co znika |
| --- | --- |
| `data/raw/` | zdjęcia osób |
| `data/raw_test/` | zdjęcia testowe |
| `data/processed/` | przetworzone twarze |
| `data/liveness/` | próbki żywej twarzy |
| `data/sandbox/` | dane syntetyczne |
| `data/lab/` | wyniki sprawdzeń laboratoriów |
| `data/rejestr/rejestr.db` | rejestr obecności |
| `data/rejestr/audyt_dostepu.db` | audyt kontroli dostępu |
| `data/quiz/wyniki.jsonl` | wyniki quizów |
| `models/` | wytrenowane modele, wzorce, XAI, ewaluacja, raporty |
| `logs/` | logi działania |
| `wyniki/` | dziennik eksperymentów i artefakty |

Zostają:

- kod, testy i dokumentacja,
- pliki `.gitkeep` (struktura katalogów w Git),
- `common/modele/` — pobrane modele wstępne (ONNX/task); usuwane tylko
  z `--modele-wstepne`, bo po usunięciu trzeba je pobrać ponownie.

## Zabezpieczenia

- **Dry-run jest domyślny.** Bez `--yes`/`--tak` komenda tylko liczy pliki
  i bajty.
- **Brak przypadkowego `rmtree` korzenia.** `_bezpieczna_sciezka` sprawdza,
  że cel jest pod katalogiem projektu i nie jest samym projektem.
- **Tylko znane ścieżki.** Lista celów jest stała; komenda nie przyjmuje
  dowolnej ścieżki od użytkownika.
- **Raport po usunięciu.** Po `--yes` skanuje `data/`, `models/`, `logs/`
  i `wyniki/`; jeśli coś zostało poza `.gitkeep`, wypisuje pliki i zwraca
  kod błędu.
- **`--zachowaj-modele`.** Pozwala zostawić wytrenowany model na następną
  lekcję, nadal czyszcząc dane osobowe.

## Testy

```powershell
python -m pytest -q tests/test_cleanup.py
```

Zakres testów:

- zbieranie celów i pomijanie `common/modele/`,
- liczenie plików i bajtów,
- dry-run nie usuwa niczego,
- `--yes` usuwa dane i zostawia `.gitkeep`,
- `--zachowaj-modele` nie rusza `models/`,
- `--modele-wstepne` usuwa `common/modele/`,
- wykrywanie pozostałości,
- odmowa czyszczenia poza projektem,
- integracja z `python -m projekt cleanup`.

## Ograniczenia

- `cleanup` nie usuwa kopii zapasowych ani plików poza projektem.
- Nie usuwa danych z historii Git — jeśli zdjęcie zostało zacommitowane,
  trzeba osobno wyczyścić historię (i zgłosić incydent).
- `common/modele/` nie zawiera danych osobowych, więc domyślnie zostaje.
- Po `--yes` nie ma kosza — pliki są usuwane trwale.

## Następne kroki

1. Dodać widok GUI dziennika eksperymentów (`wyniki/runs/`).
2. Dodać laboratorium aktywnego uczenia (C4).
3. Rozważyć `projekt cleanup --json` dla raportu w CI.
