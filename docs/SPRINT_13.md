# Sprint 13: UX wejścia, domknięcie pętli wyników i dług techniczny

Cel: uczeń i nauczyciel mają zacząć od prostego wejścia (bez kamery), a wynik
laboratorium ma trafić w jedno miejsce, z którego powstaje raport i eksport.
Sprint porządkuje też dostępność panelu oraz dług techniczny narosły wokół
CLI, watchdoga i czyszczenia danych.

## Status

| ID | Zadanie | Owner | Status | Pliki / efekt |
| --- | --- | --- | --- | --- |
| S13-1 | README: „Szybki start: 3 komendy”, mapa ścieżek „bez kamery / z kamerą”, instalacja CPU-first | `materialy` | zrobione | `README.md`, `materialy_dla_nauczyciela/README.md` |
| S13-2 | Zapis wyników laboratoriów i raport nauczyciela | `rozwoj` | zrobione | `projekt/labs.py`, `projekt/nauczyciel.py`, `projekt/lms.py`, `projekt/cleanup.py`, `.gitignore`, `tests/test_lab_wyniki.py`, `tests/test_nauczyciel.py`, `tests/test_lms.py`, `tests/test_cleanup.py` |
| S13-3 | Ekran startowy GUI „Zacznij tutaj”, domyślnie bez kamery, tryb ekspercki | `frontend` | zrobione | `gui/templates/index.html`, `gui/static/js/app.js`, `gui/static/css/app.css`, `gui/static/i18n/pl.json`, `gui/static/i18n/en.json`, `gui/README.md` |
| S13-4 | Informacyjne sprawdzenie kamery w `projekt doctor` z `--bez-kamery` | `rozwoj` | zrobione | `projekt/doctor.py`, `projekt/cli.py`, `tests/test_projekt_cli.py` |
| S13-5 | Dostępność UI | `frontend` | zrobione | `gui/templates/index.html`, `gui/static/js/app.js`, `gui/static/css/app.css` |
| S13-6 | Rozszerzenie `projekt lab` | `rozwoj` | zrobione | `projekt/labs.py`, `scripts/lab_01_okulary.py`–`scripts/lab_06_aktywne_uczenie.py`, `tests/test_labs.py` |
| S13-7 | `projekt nauczyciel --scal`, ostrzeżenia o identyfikatorach, najnowszy wpis labu | `rozwoj` | zrobione | `projekt/nauczyciel.py`, `tests/test_nauczyciel.py` |
| S13-8 | Spójność dokumentacji nauczyciela | `materialy` | zrobione | `README.md`, `materialy_dla_nauczyciela/README.md`, `gui/README.md`, `docs/QUIZY.md` |
| S13-9 | Dług techniczny | `rozwoj` | zrobione | `scripts/watchdog.py`, `projekt/cleanup.py`, `projekt/cli.py`, `projekt/pilotaz.py`, `tests/test_watchdog.py`, `tests/test_cleanup.py`, `tests/test_pilotaz.py` |

## Co się zmieniło

### Wejście dla ucznia i nauczyciela (P0)

- `README.md` zaczyna się od sekcji „Szybki start: 3 komendy” oraz mapy
  ścieżek „bez kamery / z kamerą”, więc pierwszą lekcję można poprowadzić na
  samym CPU i na danych z sandboxu.
- Instalacja jest opisana CPU-first: najpierw `requirements.txt`, potem
  opcjonalne przyspieszenie GPU.
- `projekt doctor` sprawdza kamerę informacyjnie i pozwala ją pominąć flagą
  `--bez-kamery`. Brak kamery nie jest już traktowany jak błąd.

### Pętla wyników laboratoriów (P0)

- `python -m projekt lab N --sprawdz` oraz `--tylko-sprawdz` zapisują wynik do
  `data/lab/wyniki.jsonl`.
- `--uczen ID` oznacza wpis pseudonimem, a `--bez-zapisu` wyłącza zapis (np. w
  CI lub przy pracy bez trwałego zapisu).
- `projekt nauczyciel` pokazuje tabelę laboratoriów, a eksport LMS ma kolumnę
  `lab_zaliczone` z liczbą zaliczonych labów.
- `projekt cleanup` obejmuje także `data/lab`, więc dane z lekcji można usunąć
  jednym poleceniem.
- `data/lab/` jest ignorowany przez Git (`.gitignore`).

### GUI (P0, P1)

- Ekran startowy „Zacznij tutaj” prowadzi do Sandboxu, Quizu, Laboratoriów 1–6
  i Panelu nauczyciela; kamera nie włącza się sama.
- Starsze zakładki są ukryte w grupie „Pełny panel (tryb ekspercki)”.
- Paski postępu mają `aria-valuenow`, komunikaty trafiają do regionu
  `#ogloszenia` (`aria-live`), menu używają `aria-expanded`.
- Okno mieści się na ekranie 1366×768, treści z `innerHTML` są escapowane, a
  polling pauzuje, gdy okno jest ukryte.

### Laboratoria i nauczyciel (P1)

- `projekt lab` przekazuje parametry laboratorium po `--`.
- Wykresy są domyślnie rysowane; `--bez-wykresu` je wyłącza (przydatne w CI).
- `--zapisz-run` dopisuje eksperyment do dziennika `wyniki/runs/`.
- `projekt nauczyciel --scal KATALOG` scala pliki JSONL z wielu komputerów i
  usuwa duplikaty.
- Identyfikatory różniące się wielkością liter lub spacjami powodują
  ostrzeżenie, a najnowszy wpis labu wybierany jest po polu `czas`.

### Dokumentacja nauczyciela (P1)

- Ujednolicono liczbę lekcji i opisy laboratoriów (bez „jeśli istnieje”).
- Ustalono kolejność: instalacja → `doctor` → `sprzet` → `demo`.
- Poprawiono port GUI oraz katalog quizu.
- Dodano zasadę: najpierw eksport ocen, potem `cleanup`.

### Dług techniczny (P2)

- `scripts/watchdog.py --json` wypisuje maszynowy wynik, a logi idą poza
  stdout.
- `cleanup` raportuje pozostałości po usuwaniu.
- `ogon()` w CLI jest odporny na błędy.
- Eksport pilotażu nie ujawnia prywatnych uwag.
- Poprawki sandboxu i obsługi `UnicodeDecodeError`.

## Komendy

```powershell
# wejście bez kamery
python -m projekt doctor --bez-kamery
python -m projekt demo

# laboratorium z zapisem wyniku
python -m projekt lab 1 --sprawdz --uczen uczen01
python -m projekt lab 1 --tylko-sprawdz --bez-zapisu
python -m projekt lab 2 -- --seed 5 --bez-wykresu --zapisz-run

# raport i scalanie
python -m projekt nauczyciel
python -m projekt nauczyciel --scal sciezka/do/katalogu

# watchdog i czyszczenie
python scripts/watchdog.py --dry-run --json
python -m projekt cleanup
```

## Weryfikacja

- `python -m compileall` — OK.
- `node --check` dla `gui/static/js/app.js` i walidacja JSON-ów i18n
  (`pl.json`, `en.json`) — OK.
- Niezależna recenzja uruchomiła 20 nowych testów przez harness:
  **18 PASS**, **1 FAIL środowiskowy** (brak `sklearn`) i **1 FAIL prawdziwy**,
  który naprawiono.
- Końcowa recenzja diffu nie zgłosiła blokerów.
- **Pełny `pytest` nie został uruchomiony** w tym środowisku: `.venv` na dysku
  sieciowym nie startuje. Przed scaleniem trzeba go uruchomić lokalnie.

## Ograniczenia

- Wyniki `data/lab/wyniki.jsonl` są lokalne i nie są commitowane; nauczyciel
  musi je zebrać z uczniów (`projekt nauczyciel --scal`).
- Raport nauczyciela zależy od poprawności identyfikatorów uczniów; różnice
  wielkości liter i spacje są tylko ostrzegane, nie naprawiane automatycznie.
- Część testów (np. zależy od `sklearn`) wymaga pełnego środowiska; harness
  recenzji go nie miał.
- Dostępność sprawdzono automatycznie; ręczny test z czytnikiem ekranu
  pozostaje zadaniem człowieka (D2).
- Zapis wyników i eksport ocen zawierają dane uczniów (pseudonim, wyniki) —
  obowiązuje krótka retencja i zasada „eksport ocen, potem `cleanup`”.

## Następne kroki

1. Uruchomić pełny `python -m pytest -q` lokalnie i domknąć ewentualne
   regresje.
2. Przeprowadzić ręczny audyt dostępności (D2) z czytnikiem ekranu.
3. Sprawdzić pętlę wyników na jednej klasie i zebrać uwagi nauczyciela.
4. Ewentualne podniesienie progu pokrycia po testach GUI.
