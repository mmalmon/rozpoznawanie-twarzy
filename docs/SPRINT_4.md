# Sprint 4 — „Po angielsku i z pomiarem efektów”

Cel: projekt przestaje być zrozumiały tylko po polsku i zaczyna mierzyć, czy
naprawdę uczy. To sprint D1 (i18n) i D6 (pilotaż), bez zmian w modelach.

## Status

| ID | Zadanie | Owner | Status | Pliki / efekt |
| --- | --- | --- | --- | --- |
| S4-1 | i18n kluczowych ścieżek (D1) | `frontend` + `materialy` | zrobione | `gui/static/i18n/pl.json`, `gui/static/i18n/en.json`, `gui/static/js/i18n.js`, `gui/templates/index.html`, `README.en.md` |
| S4-2 | Pilotaż: testy pre/post, SUS, protokół (D6) | `materialy` + `bezpieczenstwo` | zrobione (pakiet) | `docs/PILOTAZ.md`, `materialy_dla_nauczyciela/ocenianie/*`, `projekt/pilotaz.py` |
| S4-3 | Test ręczny z czytnikiem ekranu (D2, dokończenie) | nauczyciel / `frontend` | do wykonania w szkole | tabela w `docs/DOSTEPNOSC.md` |

## D1 — i18n (PL/EN)

### Co jest przetłumaczone

- nawigacja (wszystkie 22 pozycje i 6 nagłówków sekcji),
- tytuły i podtytuły 18 widoków,
- status kamery („Zatrzymano”, „Działa”, „Błąd”, „Uruchamianie…”),
- etykiety statystyk (status, FPS, twarze, kamera/tryb),
- link „Przejdź do treści”, tytuł strony, przycisk menu i stopka.

### Jak używać

```text
http://127.0.0.1:5000/?lang=en
```

albo przycisk **EN/PL** w nagłówku. Wybór zapisuje się w `localStorage`;
parametr `?lang` ma pierwszeństwo nad zapisem.

### Czego świadomie nie tłumaczymy

- długich opisów, podpowiedzi i komunikatów błędów — są częścią materiału,
- treści lekcji i quizów,
- nazw przycisków akcji w widokach (Start/Stop są zrozumiałe, reszta wymaga
  kontekstu lekcji).

To nie jest „pełna lokalizacja”. To dostęp do kluczowych ścieżek dla
nauczyciela lub gościa, który nie czyta po polsku. Fałszywa obietnica
pełnego tłumaczenia byłaby gorsza niż jej brak.

### Implementacja

- słowniki JSON: `pl.json` (źródło) i `en.json` (te same klucze),
- `i18n.js` wczytuje aktywny słownik przez `fetch`, podmienia ostatni węzeł
  tekstowy (nie usuwa ikon SVG) i wysyła zdarzenie `zmiana-jezyka`,
- `app.js` nasłuchuje zdarzenia i odświeża tytuł widoku oraz status,
- `tests/test_i18n.py` pilnuje, że klucze PL/EN są identyczne, każdy
  `data-view` ma tłumaczenie, a `i18n.js` ładuje się przed `app.js`.

### Angielski skrót

`README.en.md` opisuje: requirements, `doctor`/`sprzet`/`demo`, laboratoria
01–05, raport nauczyciela i LMS, panel dwujęzyczny, prywatność oraz linki do
polskiej dokumentacji.

## D6 — pilotaż

### Instrumenty

| Plik | Zawartość |
| --- | --- |
| `materialy_dla_nauczyciela/ocenianie/test_wstepny.md` | 20 pytań, klucz, mapa pojęć, punktacja |
| `materialy_dla_nauczyciela/ocenianie/test_koncowy.md` | 20 pytań równoległych, klucz, instrukcja porównania |
| `materialy_dla_nauczyciela/ocenianie/sus.md` | 10 stwierdzeń SUS, punktacja, progi, ograniczenia adaptacji |
| `materialy_dla_nauczyciela/ocenianie/arkusz_zbiorczy.csv` | szablon: `kod_ucznia,pre_procent,post_procent,sus,klasa,uwagi` |
| `docs/PILOTAZ.md` | pytania badawcze, harmonogram 5 tygodni, zgody, wywiady, retencja, szablon raportu, plan B |

### Analiza wyników

```powershell
python -m projekt pilotaz --csv arkusz_zbiorczy.csv
python -m projekt pilotaz --csv arkusz_zbiorczy.csv --md raport.md --json raport.json
python -m projekt pilotaz --csv arkusz_zbiorczy.csv --prog 25
```

Narzędzie:

- dopasowuje nagłówki po aliasach (`kod_ucznia`/`uczen`/`identyfikator`,
  `pre_procent`/`pre`, `post_procent`/`post`, `sus`),
- obsługuje BOM i przecinek dziesiętny w cudzysłowie,
- odrzuca wartości poza 0–100 i raportuje braki,
- liczy średnie pre/post, przyrost średni i medianę, odsetek uczniów
  z przyrostem ≥ progu, poprawę/bez zmian/pogorszenie oraz SUS (średnia,
  min–max, liczba ankiet),
- ostrzega o duplikatach kodów.

### Progi sukcesu

- średni przyrost wiedzy ≥ **30 p.p.**,
- średnia SUS ≥ **70**,
- lekcja odbyła się bez pomocy autora,
- brak blokerów dostępności.

## Testy

```powershell
python -m pytest -q
python scripts/audyt_dostepnosci.py
node --check gui/static/js/i18n.js
```

Wynik lokalny: **431 passed** (19 nowych: `test_pilotaz.py` — 11,
`test_i18n.py` — 8). Audyt dostępności: `OK (0 ostrzeżeń)`.
`node --check` przechodzi dla `i18n.js` i `app.js`.

Commit: `d9d2428` (Sprint 4), push na `origin/main`.

## Ograniczenia i ryzyka

- **SUS po polsku** to robocza adaptacja, nie wersja walidowana. W raporcie
  trzeba to zaznaczyć i nie porównywać wyników z zagranicznymi badaniami.
- **Brak grupy kontrolnej** — raport pokazuje zmianę, nie dowód przyczynowy.
- **Efekt sufitu** — wysoki wynik przed testem może zaniżyć przyrost.
- **Częściowe i18n** — komunikaty błędów i opisy pozostają po polsku.
- **Test z czytnikiem ekranu** nadal wymaga człowieka; tabela wyników jest
  w `docs/DOSTEPNOSC.md`.
- **Pilotaż** zależy od szkoły: zgody, terminy i 1–3 klasy. To nie bloker
  kodu, tylko warunek zewnętrzny.

## Następne kroki

1. Przeprowadzić pilotaż w 1–2 klasach i wypełnić raport według
   `docs/PILOTAZ.md`.
2. Wykonać ręczny test dostępności (klawiatura, Narrator/NVDA, kontrast,
   200%, telefon) i wpisać wynik do tabeli.
3. Rozważyć widok GUI dla dziennika eksperymentów (obecnie tylko CLI).
4. Po pilocie: poprawki na podstawie błędów i pytań uczniów, aktualizacja
   `docs/SPRINT_4.md` i materiałów.
5. Po zielonych testach i domkniętym kamieniu milowym: commit, push,
   kompakcja kontekstu.
