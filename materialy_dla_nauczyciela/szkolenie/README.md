# Szkolenie nauczycieli — przewodnik „train the trainer”

Ten folder pomaga przeszkolić innego nauczyciela **bez obecności autora**.
Nie zawiera plików wideo (nagrania powstają lokalnie, żeby nie trzymać
w repozytorium dużych plików). Zamiast tego są gotowe scenariusze nagrań,
plan spotkania i lista typowych problemów.

## 1. Co trzeba umieć po szkoleniu

Nauczyciel po szkoleniu potrafi samodzielnie:

1. uruchomić `python -m projekt doctor` i naprawić typowe braki,
2. wygenerować dane syntetyczne i przeprowadzić lekcję 0 (bez kamery),
3. uruchomić laboratoria 01–06 i wytłumaczyć ich wyniki,
4. wyeksportować oceny do LMS i odczytać raport nauczyciela,
5. wyjaśnić uczniom granice: dane syntetyczne ≠ prawdziwi ludzie.

## 2. Plan spotkania (90 minut)

| Czas | Część | Efekt |
| --- | --- | --- |
| 0–10 | Cel projektu i etyka | nauczyciel zna granice i zasady zgód |
| 10–25 | `doctor`, `demo`, panel | samodzielny start bez pomocy |
| 25–45 | Lekcja 0 i laboratorium 01 | wie, jak poprowadzić pierwszą lekcję |
| 45–60 | Lab 02–06 i raport nauczyciela | umie czytać metryki i błędy |
| 60–75 | Eksport LMS i ocenianie | umie oddać oceny do dziennika |
| 75–90 | Ćwiczenie: poprowadź 5 minut | feedback i lista pytań |

Materiały do rozdania:

- `materialy_dla_nauczyciela/scenariusze/00_ai_wokol_nas_45min.md`,
- `materialy_dla_nauczyciela/karty_pracy/`,
- `docs/SANDBOX.md`,
- `docs/DOSTEPNOSC.md`,
- `materialy_dla_nauczyciela/projekty/README.md`.

## 3. Scenariusze trzech filmów

Filmy są krótkie (3–5 minut), nagrywane z ekranu, bez twarzy uczniów.
Każdy ma napisy i wersję tekstową poniżej.

### Film 1 — „Setup w 5 minut”

**Cel:** uczestnik uruchamia projekt na swoim komputerze.

| Scena | Co pokazać | Co powiedzieć |
| --- | --- | --- |
| 1 | Terminal w katalogu projektu | „Nie potrzebujesz kamery ani konta w chmurze.” |
| 2 | `pip install -r requirements.txt` | „Instalujemy raz; potem działa offline.” |
| 3 | `python -m projekt doctor` | „Czytamy wynik: blokady na czerwono, ostrzeżenia można pominąć.” |
| 4 | `python -m projekt sprzet` | „Słaby komputer? Wybierz preset niski.” |
| 5 | `python -m projekt demo` | „To generuje syntetyczne twarze i pierwszy wykres.” |
| 6 | Otwarcie `data/sandbox/wyniki/lab_01.json` | „Tu są liczby, na których pracujemy.” |

**Plan B:** jeśli `doctor` zgłasza brak modelu YuNet, pokaż lekcję 0
(sandbox) — ona nie wymaga detektora.

### Film 2 — „Pierwsza lekcja bez kamery”

**Cel:** uczestnik prowadzi lekcję 0 i laboratorium 01.

| Scena | Co pokazać | Co powiedzieć |
| --- | --- | --- |
| 1 | Slajd z pytaniem „Czy komputer widzi?” | „Zaczynamy od pytania, nie od kodu.” |
| 2 | `python -m common.sandbox --osoby 3 --zdjec 12` | „To rysunki, nie zdjęcia osób.” |
| 3 | Podgląd kilku plików | „Zwróć uwagę na etykiety i różnice jasności.” |
| 4 | `python scripts/lab_01_okulary.py` | „Model myli się — i to jest temat lekcji.” |
| 5 | Wykres i macierz pomyłek | „Czytamy liczby, nie oceniamy osób.” |
| 6 | Karta pracy | „Uczniowie zapisują obserwacje, nie opinie o wyglądzie.” |

**Plan B:** brak `matplotlib` → pokaż tabelę w JSON i policz accuracy
na tablicy.

### Film 3 — „Ocenianie bez zgadywania”

**Cel:** uczestnik zbiera wyniki i wystawia oceny zgodnie z rubryką.

| Scena | Co pokazać | Co powiedzieć |
| --- | --- | --- |
| 1 | Quiz w panelu | „Identyfikator jest opcjonalny; nie zbieramy imion.” |
| 2 | `python -m projekt nauczyciel` | „Raport pokazuje typowe błędy, nie osoby.” |
| 3 | `--md`, `--csv` | „Markdown do omówienia, CSV do dziennika.” |
| 4 | `--lms-csv oceny_lms.csv` | „Szeroka tabela: uczeń w wierszu, quizy w kolumnach.” |
| 5 | `--lms-scorm raport.zip` | „Pakiet informacyjny; nie wysyła oceny automatycznie.” |
| 6 | Rubryka projektu | „Oceniamy pytanie, dane, wnioski, etykę i prezentację.” |

**Plan B:** brak wyników quizów → użyj rubryki projektu i obserwacji
z lekcji; nie wymyślaj danych.

## 4. Typowe problemy i szybkie naprawy

| Objaw | Przyczyna | Naprawa |
| --- | --- | --- |
| `ModuleNotFoundError` | brak zależności | `pip install -r requirements.txt` |
| `doctor`: brak YuNet | model nie pobrany | pobierz do `common/modele/` wg README |
| Panel nie startuje | brak `pywebview` albo błąd przy starcie serwera | `pip install -r requirements.txt`; panel sam wybiera wolny port, więc zajęty port 5000 nie jest przyczyną |
| Kamera nie działa | zajęta przez inną aplikację | zamknij Teams/Zoom, sprawdź `python listuj_kamery.py` |
| Trening „zamraża” komputer | za duża paczka | `--preset niski`, zamknij przeglądarkę |
| Brak miejsca na dysku | stare runy | usuń `wyniki/runs/` albo przenieś projekt |
| Quiz nie zapisuje | błąd zapisu pliku wyniku | sprawdź uprawnienia do `data/quiz`; katalog tworzy się automatycznie przy pierwszym zapisie |
| CSV w Excelu ma złe znaki | kodowanie | otwórz przez „Dane → Z tekstu”, UTF-8 |
| Link w README nie działa | plik przeniesiony | uruchom `pytest tests/test_dokumentacja.py` |

## 5. Checklist przed pierwszym prowadzeniem

- [ ] `python -m projekt doctor` kończy się „GOTOWE”.
- [ ] `python -m projekt demo` generuje dane i raport.
- [ ] Panel otwiera się i quiz zapisuje wynik.
- [ ] Znasz plan B dla braku kamery i braku internetu.
- [ ] Masz wydrukowane karty pracy i rubrykę.
- [ ] Wiesz, gdzie są dane uczniów i jak je usunąć
      (`python 06_usun_dane_osoby.py ... --tak`).
- [ ] Przeczytałeś `docs/DOSTEPNOSC.md` i wiesz, jak powiększyć tekst.

## 6. Po szkoleniu

- Poproś o krótką informację zwrotną (3 pytania, 2 minuty).
- Zapisz pytania, które się powtarzają — trafią do tego pliku.
- Nie publikuj nagrań z widocznymi twarzami ani identyfikatorami uczniów.
- Jeśli szkoła wdraża projekt samodzielnie, zgłoś to jako pilotaż (D6).
