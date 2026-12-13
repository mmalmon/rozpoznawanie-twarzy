# Sprint 12 — macierz kompetencji (B1)

Cel: domknąć lukę B1 z roadmapy. Nauczyciel potrzebuje jednego miejsca,
w którym widzi **etap projektu ↔ efekt uczenia ↔ sposób oceny**. Dotąd
informacje były rozproszone po `mapa_etapow.md`, scenariuszach, kartach pracy,
quizach i rubryce.

## Status

| ID | Zadanie | Owner | Status | Pliki / efekt |
| --- | --- | --- | --- | --- |
| S12-1 | Macierz etapów i efektów | `materialy` | zrobione | `materialy_dla_nauczyciela/macierz_kompetencji.md` |
| S12-2 | Link w pakiecie nauczyciela | `materialy` | zrobione | `materialy_dla_nauczyciela/README.md` |

## Co zawiera macierz

- **16 etapów** od detekcji po kartę modelu,
- dla każdego etapu: efekt „uczeń potrafi…” i dowód oceny,
- oznaczenia **F** (formująca), **S** (sumująca), **P** (projekt),
- trzy poziomy: podstawowy (0–5), rozszerzony (6–13), projektowy (14–16),
- przykładowe wagi oceny (szkoła może je zmienić),
- linki do scenariuszy, kart, quizów, testów, rubryki i pilotażu.

## Zasady

- Macierz nie zastępuje rubryki ani testów — wskazuje, gdzie ich szukać.
- Każdy dowód prowadzi do istniejącego pliku (sprawdza to
  `tests/test_dokumentacja.py`).
- Wagi są propozycją, a nie narzuconym systemem oceniania.
- Nie oceniamy wyglądu ani „wiarygodności” osób — tylko wiedzę i umiejętności
  opisane w efektach.

## Test

```powershell
python -m pytest -q tests/test_dokumentacja.py
```

## Ograniczenia

- Macierz opisuje projekt edukacyjny, a nie certyfikację zawodową.
- Nie ma osobnych kryteriów dla uczniów ze specjalnymi potrzebami —
  dostępność opisuje `docs/DOSTEPNOSC.md`, a nauczyciel dostosowuje wymagania.
- Wagi trzeba dostosować do lokalnego systemu oceniania.

## Następne kroki

1. Ewentualne dopisanie przykładów „ocena formative feedback” do scenariuszy.
2. Przegląd spójności między macierzą a testem końcowym.
3. Aktualizacja macierzy po dodaniu nowych laboratoriów.
