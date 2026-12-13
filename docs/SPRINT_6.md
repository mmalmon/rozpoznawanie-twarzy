# Sprint 6 — dziennik eksperymentów w panelu

Cel: domknąć lukę B5 z roadmapy od strony GUI. Dziennik (`wyniki/runs/`) był
dostępny tylko z CLI (`python -m projekt runs ...`). Teraz nauczyciel i uczeń
widzą te same dane w panelu: listę runów, szczegóły z artefaktami i
porównanie metryk.

## Status

| ID | Zadanie | Owner | Status | Pliki / efekt |
| --- | --- | --- | --- | --- |
| S6-1 | Endpointy `/api/dziennik/*` | `rozwoj` | zrobione | `gui/server.py`, `tests/test_api.py` |
| S6-2 | Widok „Dziennik eksperymentów” | `frontend` | zrobione | `gui/templates/index.html`, `gui/static/js/app.js` |
| S6-3 | i18n PL/EN kluczowych ścieżek | `frontend` | zrobione | `gui/static/i18n/pl.json`, `gui/static/i18n/en.json` |
| S6-4 | Dokumentacja | `materialy` | zrobione | `README.md`, `gui/README.md`, `docs/EKSPERYMENTY.md` |

## Co potrafi widok

- **Lista runów** — ID, czas, nazwa, skrót metryk i commit Git. Licznik runów
  i informacja, czy katalog `wyniki/runs/` już istnieje.
- **Szczegóły** — po kliknięciu **Pokaż**: pełna konfiguracja, metryki i
  notatki (tekst z `formatuj_run`) oraz podgląd artefaktów PNG/JPEG/WebP;
  pliki JSON są linkami do pobrania.
- **Porównanie** — zaznaczenie 2–6 runów i **Porównaj zaznaczone** tworzy
  tabelę: wiersze = metryki, kolumny = runy. Puste wartości pokazują `—`.
- Wszystko działa lokalnie, bez kamery i bez danych osobowych.

## Endpointy

```text
GET /api/dziennik/lista
GET /api/dziennik/run/<id>
GET /api/dziennik/porownaj?ids=<id1>,<id2>
GET /api/dziennik/artefakt/<id>/<plik>
```

Zasady bezpieczeństwa:

- identyfikator runu musi być nazwą katalogu (bez `..`, bez ścieżki
  absolutnej, bez nazw zaczynających się od kropki),
- artefakt musi być na liście `artefakty` w `run.json` i mieć rozszerzenie
  PNG/JPEG/WebP/JSON,
- brak runa → 404, mniej niż 2 lub więcej niż 6 runów w porównaniu → 400.

## Testy

```powershell
python -m pytest -q tests/test_api.py tests/test_i18n.py
```

Nowe testy:

- pusta lista bez katalogu (`dostepny: false`),
- lista i sortowanie od najnowszego,
- szczegóły istniejącego runa i 404 dla brakującego,
- blokada `..` i nazw ukrytych,
- artefakt PNG i 404, gdy plik nie jest artefaktem,
- porównanie dwóch runów, 400 dla jednego, 404 dla brakującego,
- 400 dla więcej niż 6 runów,
- automatyczny test i18n wymaga `nav.dziennik`, `widok.dziennik.tytul`
  i `widok.dziennik.podtytul` w PL i EN.

## Ograniczenia

- Widok nie usuwa runów; czyści je `python -m projekt cleanup` (cały
  `wyniki/`) albo ręczne usunięcie katalogu.
- Brak edycji notatek z panelu — `run.json` jest zapisem historycznym.
- Przy bardzo wielu runach lista jest renderowana w całości; dla setek
  wpisów warto dodać stronicowanie (przyszłość).
- Artefakty inne niż obrazy/JSON nie są podglądane; nadal można je otworzyć
  z dysku.

## Następne kroki

1. Laboratorium aktywnego uczenia (C4).
2. Uzupełnienie notebooków (B2) i infrastruktury `pyproject`/`ruff` (A6).
3. Ewentualne stronicowanie i filtr nazwy w dzienniku.
