# Sprint 3 — „Dostępność, słaby sprzęt i oceny w LMS”

Cel: projekt działa w każdej szkole — także na słabym laptopie, z czytnikiem
ekranu i z dziennikiem elektronicznym. To sprint „skali”, nie nowych modeli.

## Status

| ID | Zadanie | Owner | Status | Pliki / efekt |
| --- | --- | --- | --- | --- |
| S3-1 | Audyt dostępności (D2) | `frontend` + `bezpieczenstwo` | zrobione | `scripts/audyt_dostepnosci.py`, `docs/DOSTEPNOSC.md`, `gui/templates/index.html`, `gui/static/css/app.css`, `tests/test_dostepnosc.py` |
| S3-2 | Tryb niskosprzętowy (D3) | `rozwoj` | zrobione | `common/profil_sprzetu.py`, `projekt/sprzet.py`, preset `niski`, `tests/test_sprzet.py` |
| S3-3 | Eksport LMS (D4) | `rozwoj` + `materialy` | zrobione | `projekt/lms.py`, `--lms-csv`, `--lms-scorm`, `tests/test_lms.py` |
| S3-4 | Szkolenie nauczycieli (D5) | `materialy` | zrobione (przewodnik) | `materialy_dla_nauczyciela/szkolenie/README.md` |

## D2 — dostępność

### Co powstało

- link „Przejdź do treści” i `<main id="trescGlowna" tabindex="-1">`,
- region `role="status" aria-live="polite"` na komunikaty,
- `:focus-visible` z wyraźną obwódką na całym panelu,
- obsługa `prefers-reduced-motion` (brak animacji) i `prefers-contrast: more`,
- `docs/DOSTEPNOSC.md`: checklist WCAG 2.1 AA, test klawiaturą i czytnikiem,
- `scripts/audyt_dostepnosci.py`: statyczny audyt (język, alt, etykiety,
  skip-link, tabindex, aria-live, fokus, preferencje systemowe).

### Jak sprawdzić

```powershell
python scripts/audyt_dostepnosci.py
```

Wynik lokalny: `WYNIK: OK (0 ostrzeżeń)`. Audyt nie zastępuje testu
z Narratorem/NVDA — procedura jest w `docs/DOSTEPNOSC.md`.

## D3 — tryb niskosprzętowy

### Nowa komenda

```powershell
python -m projekt sprzet
python -m projekt sprzet --bez-gpu --json sprzet.json
```

Raport pokazuje system, rdzenie, RAM, GPU, wolne miejsce i kamerę
(informacyjnie) oraz zalecany preset.

### Nowy preset

```powershell
python 03_trenowanie_modelu.py --preset niski
```

| Ustawienie | `cpu` | `niski` |
| --- | ---: | ---: |
| urządzenie | cpu | cpu |
| batch_size | 16 | 8 |
| warianty jasności | 3 | 3 (0.8, 1.0, 1.2) |
| maks. wzorców | 128 | 64 |
| workery | 2 | 0 |

Zasada: **brak GPU** daje preset `cpu`; **mało RAM/rdzeni/miejsca** daje
`niski`. Mocny laptop bez karty graficznej nie dostaje niepotrzebnie
najmniejszych paczek.

## D4 — eksport ocen do LMS

```powershell
python -m projekt nauczyciel --lms-csv oceny_lms.csv
python -m projekt nauczyciel --lms-scorm raport_scorm.zip
```

- `--lms-csv`: szeroka tabela `identyfikator, quiz_1, quiz_2, ...` ze średnim
  procentem; puste komórki, gdy uczeń nie rozwiązywał quizu.
- `--lms-scorm`: pakiet SCORM 1.2 (ZIP) z `imsmanifest.xml`, `index.html`
  i `README.txt`. To pakiet **informacyjny** — nie raportuje oceny przez API.

### Dlaczego nie LTI?

Pełne LTI 1.3 wymaga serwera, kluczy, rejestracji w LMS i tożsamości uczniów.
Udawanie integracji byłoby gorsze niż jej brak. CSV i pakiet SCORM pokrywają
najczęstszy scenariusz: nauczyciel wgrywa oceny ręcznie. LTI może powstać
później jako osobny moduł z konfiguracją po stronie szkoły.

## D5 — szkolenie nauczycieli

`materialy_dla_nauczyciela/szkolenie/README.md` zawiera:

- plan spotkania 90 minut,
- scenariusze trzech filmów (setup, lekcja 1, ocenianie),
- listę typowych problemów i szybkich napraw,
- checklist przed pierwszym prowadzeniem.

Filmy nagrywa szkoła lokalnie; repozytorium nie przechowuje dużych plików
wideo ani wizerunku uczniów.

## Testy

```powershell
python -m pytest -q
```

Wynik lokalny: **412 passed** (nowe: `test_sprzet.py`, `test_lms.py`,
`test_dostepnosc.py`, preset `niski`, regresja kolejności opcji CLI).

Commit: `278ab06` (Sprint 3), push na `origin/main`.

## Ograniczenia i ryzyka

- Audyt dostępności jest statyczny: nie sprawdza kontrastu ani kolejności
  fokusu. To wymaga testu ręcznego z `docs/DOSTEPNOSC.md`.
- `sprzet` nie otwiera kamery (świadomie), więc pole „Kamera” pokazuje
  „nie sprawdzano”. Test kamery to osobne `python listuj_kamery.py`.
- Eksport SCORM nie wysyła ocen automatycznie. To pakiet do wglądu.
- `--lms-csv` używa średniej z wielu prób; jeśli uczeń rozwiązał quiz kilka
  razy, w dzienniku jest średnia, nie ostatni wynik.
- Szkolenie to przewodnik i scenariusze, nie gotowe nagrania.

## Następne kroki

1. Test ręczny z Narratorem/NVDA i poprawki kontrastu (D2, część ręczna).
2. Pilot w 1–2 klasach: czas lekcji, pytania uczniów, SUS (D6).
3. Rozważyć i18n kluczowych ścieżek (D1).
4. Po zielonych testach: commit, push, aktualizacja tego pliku, kompakcja
   kontekstu.
