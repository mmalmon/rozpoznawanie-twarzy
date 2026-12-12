# Sprint 2 - "Sprawiedliwość, odporność i projekty"

Cel: uczeń rozumie, że model może mylić się nierówno w różnych grupach,
potrafi sprawdzić odporność na trudne warunki i przygotowuje własny projekt
zaliczeniowy z etyką i ograniczeniami w tle.

## Status

| ID | Zadanie | Owner | Status | Pliki / efekt |
| --- | --- | --- | --- | --- |
| S2-1 | Laboratorium biasu (C2) | `ml` + `bezpieczenstwo` | zrobione | `common/bias.py`, `scripts/lab_04_bias.py`, `tests/test_bias.py`, `tests/test_lab_04.py` |
| S2-2 | Laboratorium red team (C3) | `bezpieczenstwo` + `ml` | zrobione | `common/red_team.py`, `scripts/lab_05_red_team.py`, `tests/test_red_team.py`, `tests/test_lab_05.py` |
| S2-3 | Panel nauczyciela v1 (B8) | `rozwoj` + `frontend` | zrobione | `projekt/nauczyciel.py`, `projekt/cli.py`, `common/quizy.py`, `gui/server.py`, `gui/static/js/app.js`, `tests/test_nauczyciel.py` |
| S2-4 | Katalog projektów (C6) | `materialy` | zrobione | `materialy_dla_nauczyciela/projekty/README.md`, `SZABLON.md`, `RUBRYKA.md` |

## Lab 04 - co daje

```powershell
python -m common.sandbox --katalog data/sandbox --osoby 5 --zdjec 12
python scripts/lab_04_bias.py --dane data/sandbox --zapisz-run
```

Uczeń widzi:

- accuracy dla całego testu oraz osobno dla okularów, czapki, uśmiechu
  i jasności,
- 95% przedział ufności przy każdej grupie,
- najgorszą grupę i lukę między grupami,
- pytania do dyskusji i ograniczenia wyniku.

Przykład na 5 osobach × 12 zdjęć (seed 42, test 30%):

| Grupa | n | Accuracy |
| --- | ---: | ---: |
| bez okularów | 12 | 1.000 |
| z okularami | 6 | 0.833 |
| bez czapki | 13 | 0.923 |
| w czapce | 5 | 1.000 |
| bez uśmiechu | 7 | 0.857 |
| uśmiech | 11 | 1.000 |
| ciemne | 3 | 0.667 |
| jasne | 15 | 1.000 |

Cały test: 0.944. To materiał do rozmowy, nie dowód „fairness”.

## Lab 05 - co daje

```powershell
python scripts/lab_05_red_team.py --dane data/sandbox --zapisz-run
```

Na tych samych danych model miał 0.944 na czystych zdjęciach. Po
zasłonięciu części twarzy accuracy spadło do 0.167, a model **nie był
niepewny** (0% odpowiedzi poniżej progu pewności). To najlepszy przykład
„pewnie się myli”. Pozostałe ataki dały wynik zbliżony do czystego — co
również jest lekcją: nie każda zmiana niszczy model.

Raport zawiera:

- tabelę ataków: accuracy, zmiana, odsetek niepewnych,
- zasady etyki (tylko własne dane, tylko sandbox, zgłoszenie błędu),
- pytania do dyskusji i ograniczenia.

## Panel nauczyciela v1 - co daje

```powershell
python -m projekt nauczyciel
python -m projekt nauczyciel --md raport.md --csv oceny.csv --json raport.json
```

Raport:

- liczba wyników i uczestników,
- średni, minimalny i maksymalny procent per quiz,
- średni wynik per identyfikator,
- typowe błędne pytania (na podstawie nowego pola `bledy`),
- ostatnie eksperymenty z dziennika `wyniki/runs/`,
- sekcja prywatności.

Quiz w panelu zapisuje teraz identyfikatory błędnych pytań, więc nauczyciel
widzi, które zagadnienia wymagają powtórki. Starsze wyniki bez pola `bledy`
nadal się wczytują.

## Katalog projektów - co daje

`materialy_dla_nauczyciela/projekty/` zawiera:

- 10 tematów projektów (detekcja, MLP vs embeddingi, FAR/FRR, bias, red
  team, XAI, antyspoofing, karta modelu, kontrola dostępu, prywatność),
- szablon karty projektu (pytanie, hipoteza, dane, metoda, wyniki, etyka),
- rubrykę oceny 0–3 w pięciu kategoriach z progami ocen.

## Testy

```powershell
python -m pytest -q
```

Wynik lokalny: **383 passed** (w tym nowe testy biasu, red teamu,
laboratoriów 04–05, panelu nauczyciela i pola `bledy`).

Commit: `8bc9618` (Sprint 2), push na `origin/main`.

## Ograniczenia i ryzyka

- Lab 04 i 05 działają na **syntetycznych** twarzach; wynik nie dowodzi
  działania na prawdziwych ludziach.
- Małe grupy w labie 04 dają szerokie przedziały ufności — to celowe.
- Ataki w labie 05 to symulacje warunków, nie pełny test bezpieczeństwa.
- Panel nauczyciela czyta lokalne dane; raport z identyfikatorami nie może
  trafić do repozytorium ani do chmury bez zgody.
- Katalog projektów wymaga od nauczyciela wyboru tematu i pilnowania zgód.

## Następne kroki

1. Pilot lekcji z labem 04 i 05 w 1–2 klasach; zebrać czas i pytania.
2. Dodać widok dziennika eksperymentów w GUI (obecnie CLI).
3. Rozważyć eksport wyników quizów do LMS (D4) i audyt dostępności (D2).
4. Po zielonych testach: commit, push, aktualizacja tego pliku, kompakcja
   kontekstu.
