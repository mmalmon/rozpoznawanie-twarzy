# Pakiet dla nauczyciela — rozpoznawanie twarzy

Ten pakiet zamienia projekt „rozpoznawanie twarzy” w gotowe zajęcia.
Nie jest osobną aplikacją — korzysta z panelu GUI i skryptów z głównego
katalogu projektu. Wszystkie materiały są w języku polskim i można je
drukować albo otwierać na ekranie.

## Co jest w pakiecie?

| Plik / folder | Do czego służy |
| --- | --- |
| [`mapa_etapow.md`](mapa_etapow.md) | Który etap projektu pokazać na której lekcji i jakie pojęcia wprowadza. |
| [`macierz_kompetencji.md`](macierz_kompetencji.md) | Etap ↔ efekt uczenia ↔ sposób oceny (F/S/P) oraz przykładowe wagi. |
| [`scenariusze/`](scenariusze/) | Sześć gotowych scenariuszy: trzy lekcje 45-minutowe (w tym scenariusz 0 — bezpieczny start bez kamery) oraz trzy lekcje 90-minutowe. |
| [`karty_pracy/`](karty_pracy/) | Siedem kart do wydruku dla uczniów (karta 0: AI i dane bez kamery; dalej: obserwacje, dane, metryki, XAI, etyka, karta modelu). |
| [`quizy/`](quizy/) | Cztery krótkie quizy i klucz odpowiedzi z wyjaśnieniami. |
| [`ocenianie/rubryka_oceny.md`](ocenianie/rubryka_oceny.md) | Kryteria oceny pracy, prezentacji i projektu. |
| [`ocenianie/test_wstepny.md`](ocenianie/test_wstepny.md) | 20 pytań przed cyklem, klucz i mapa pojęć. |
| [`ocenianie/test_koncowy.md`](ocenianie/test_koncowy.md) | 20 równoległych pytań po cyklu i klucz. |
| [`ocenianie/sus.md`](ocenianie/sus.md) | Kwestionariusz SUS: 10 stwierdzeń, punktacja i interpretacja. |
| [`ocenianie/arkusz_zbiorczy.csv`](ocenianie/arkusz_zbiorczy.csv) | Szablon wyników pre/post/SUS do analizy. |
| [`projekty/`](projekty/) | Katalog 10 projektów zaliczeniowych, szablon karty projektu i rubryka oceny. |
| [`szkolenie/`](szkolenie/README.md) | Przewodnik „train the trainer”, scenariusze 3 filmów i lista typowych problemów. |
| [`materialy/slownik_pojec.md`](materialy/slownik_pojec.md) | Pojęcia z projektu wyjaśnione prostym językiem. |
| [`materialy/checklista_przed_lekcja.md`](materialy/checklista_przed_lekcja.md) | Co sprawdzić przed zajęciami i po nich. |
| [`materialy/scenariusze_awaryjne.md`](materialy/scenariusze_awaryjne.md) | Co zrobić, gdy nie ma kamery, GPU, internetu albo czasu. |

## Szybki start

### Bezpieczny start — bez kamery i bez danych osobowych (scenariusz 0)

Zacznij od [`scenariusze/00_ai_wokol_nas_45min.md`](scenariusze/00_ai_wokol_nas_45min.md)
i karty [`karty_pracy/karta_00_ai_i_dane.md`](karty_pracy/karta_00_ai_i_dane.md).
Lekcja (45 min) nie potrzebuje kamery, GPU ani internetu: pojęcia AI vs
programowanie, detekcja vs rozpoznawanie, dane i etykiety oraz bias są
ćwiczone na danych syntetycznych (rysunki / liczby nauczyciela oraz —
opcjonalnie, jeśli plik istnieje w repozytorium i został sprawdzony —
lab `scripts/lab_01_okulary.py`; w przeciwnym razie wersja papierowa
z karty 0). Dopiero potem przejdź do scenariusza 1 z kamerą.

W panelu GUI jest też zakładka **Sandbox**: generuje syntetyczne twarze i
uruchamia lab 01 bez konsoli, kamery i danych osobowych. To wygodny wariant
dla nauczyciela, który chce pokazać wynik całej klasie na projektorze.

1. Uruchom panel: dwuklik **`Uruchom panel.bat`** albo
   `python gui/main.py`.
2. Sprawdź, czy działa kamera i czy są wczytane modele (patrz
   [checklista](materialy/checklista_przed_lekcja.md)).
3. Wybierz scenariusz do swojej liczby godzin:
   - bezpieczny start bez kamery → [`scenariusze/00_ai_wokol_nas_45min.md`](scenariusze/00_ai_wokol_nas_45min.md),
   - 1 lekcja pokazowa → [`scenariusze/01_detekcja_i_rozpoznawanie_45min.md`](scenariusze/01_detekcja_i_rozpoznawanie_45min.md),
   - 1 lekcja o odpowiedzialnym AI → [`scenariusze/05_karta_modelu_i_ai_45min.md`](scenariusze/05_karta_modelu_i_ai_45min.md),
   - 2 lekcje → scenariusz 1 + 2,
   - 4–5 lekcji → wszystkie scenariusze,
   - projekt semestralny → wszystkie scenariusze + rubryka oceny.
4. Wydrukuj kartę pracy i quiz do wybranego scenariusza.

## Cztery warianty prowadzenia

### Wariant A — jedna lekcja pokazowa (45 min)

Cel: pokazać różnicę między **detekcją** a **rozpoznawaniem** i wzbudzić
ciekawość. Uczniowie nie trenują modelu, tylko obserwują i zadają pytania.

- scenariusz 1,
- karta pracy 1,
- quiz 1 jako exit ticket (opcjonalnie).

### Wariant B — cykl czterech–pięciu lekcji (4–5 × 45–90 min)

Cel: przejść całą ścieżkę AI — dane, trening, ocena, bezpieczeństwo.

- scenariusze 0–5 (scenariusz 0 opcjonalnie jako bezpieczne wprowadzenie bez kamery),
- karty pracy 0–6,
- quizy 1–4,
- rubryka oceny do pracy grupowej.

### Wariant C — projekt semestralny

Cel: uczniowie prowadzą własny mini-projekt badawczy.

- zbierają dane dla 2–3 osób,
- trenują model i porównują konfiguracje,
- przygotowują raport z metrykami i ograniczeniami,
- prezentują wynik i politykę prywatności,
- ocena według rubryki (wiedza, analiza, etyka, komunikacja).

### Wariant D — lekcja o karcie modelu (45 min)

Cel: pokazać, że wdrożenie AI to nie tylko accuracy, ale też dokumentacja,
ryzyka, prywatność i nadzór człowieka.

- scenariusz 5,
- karta pracy 6,
- quiz 4 jako exit ticket,
- gotowa karta `models/karta_modelu/karta_modelu.md` jako materiał do analizy.

## Zanim zaczniesz — minimum organizacyjne

- **Zgody i wizerunek.** Zdjęcia twarzy to dane osobowe. Poinformuj uczniów,
  po co są zbierane, gdzie są przechowywane i kiedy zostaną usunięte.
  Wzór zgody znajdziesz w pliku `zgoda_pokaz_na_lekcji.md` w głównym
  katalogu projektu (jeśli go używasz, dostosuj do szkoły).
- **Minimalizacja.** Zbieraj tylko tyle zdjęć, ile potrzeba. Nie publikuj
  zbioru, nie wysyłaj go do chmury i nie zostawiaj na szkolnych komputerach
  po zakończeniu projektu.
- **Bez oceniania wyglądu.** Projekt służy do nauki technologii, nie do
  klasyfikowania atrakcyjności, emocji czy „wiarygodności” osób.
- **Emocje domyślnie wyłączone.** Moduł emocji jest opcjonalny; włączaj go
  tylko świadomie i z omówieniem ograniczeń (AI Act).
- **Model nie jest nieomylny.** Każdy wynik pokazuj jako prawdopodobieństwo
  i omawiaj pomyłki, zamiast przedstawiać go jako „prawdę”.

## Prywatność w pięciu zdaniach

1. Zbieramy tylko zdjęcia potrzebne do ćwiczenia.
2. Mówimy, kto ma dostęp do folderów `data/` i `models/`.
3. Ustalamy termin usunięcia danych (np. koniec semestru).
4. Nie wysyłamy zdjęć do usług chmurowych ani nie wrzucamy ich do Git.
5. Uczymy, że systemy biometryczne wymagają zgody, celu i nadzoru człowieka.

> To nie jest porada prawna. Przy wdrożeniu w szkole sprawdź aktualne
> przepisy, regulamin szkoły i skonsultuj się z administratorem danych.

## Jak korzystać z materiałów

- **Scenariusze** mają czasy orientacyjne. Możesz skrócić demonstrację,
  jeśli klasa jest liczna, albo wydłużyć dyskusję.
- **Karty pracy** są projektowane na jedną stronę A4 (plus miejsce na
  notatki). Wydrukuj je jednostronnie, żeby uczniowie mogli pisać.
- **Quizy** są krótkie (10 pytań). Nadają się na start lub koniec lekcji.
- **Rubryka** pozwala ocenić zarówno wiedzę, jak i sposób pracy i etykę.
- **Słownik** można rozdać na początku cyklu; uczniowie uzupełniają go
  własnymi przykładami.

## Pilotaż i pomiar efektów

Jeśli chcesz sprawdzić, czy cykl lekcji naprawdę uczy, użyj gotowego
protokołu: [`../docs/PILOTAZ.md`](../docs/PILOTAZ.md). Znajdziesz tam test
wstępny i końcowy po 20 pytań, kwestionariusz SUS, scenariusz wywiadu,
progi sukcesu i zasady ochrony danych.

Wyniki wpisz do arkusza i podsumuj jedną komendą:

```powershell
python -m projekt pilotaz --csv arkusz_zbiorczy.csv --md raport_pilotazu.md
```

Narzędzie liczy średni przyrost wiedzy, medianę, odsetek uczniów z przyrostem
co najmniej 30 p.p. oraz średnią SUS. Nie publikuj arkusza z kodami uczniów.

## Najczęstsze pytania nauczyciela

**Czy potrzebny jest GPU?**
Nie. Projekt działa też na CPU, tylko trening i embeddingi trwają dłużej.
Na lekcję pokazową wystarczy sama detekcja.

**Czy trzeba zbierać zdjęcia całej klasy?**
Nie. Wystarczy 2–3 osoby (za zgodą) albo zdjęcia przygotowane przez
nauczyciela. Reszta klasy obserwuje i analizuje wyniki.

**Co, jeśli uczniowie nie chcą pokazywać twarzy?**
Mogą pracować na zdjęciach zastępczych, analizować raporty albo pełnić rolę
obserwatorów. Nie zmuszaj nikogo do prezentowania wizerunku.

**Czy można używać zdjęć z internetu?**
Tak, jeśli mają odpowiednią licencję i nie zawierają danych osobowych bez
podstawy. Bezpieczniej jest korzystać z własnego, kontrolowanego zbioru.

**Ile trwa trening?**
Dla małego zbioru (2–3 osoby, po 30–50 zdjęć) zwykle kilka minut na GPU
i dłużej na CPU. Przetestuj przed lekcją.

**Czy można pokazać tylko panel, bez konsoli?**
Tak. Panel GUI prowadzi zbieranie, trening, ewaluację, XAI i antyspoofing.
Skrypty w konsoli są dla uczniów, którzy chcą zobaczyć „co pod spodem”.

## Powiązane dokumenty

- [`../README.md`](../README.md) — pełny opis projektu i tutorial krok po kroku.
- [`../gui/README.md`](../gui/README.md) — obsługa panelu i endpointy API.
- [`../docs/PILOTAZ.md`](../docs/PILOTAZ.md) — protokół pilotażu i szablon raportu.
- [`mapa_etapow.md`](mapa_etapow.md) — powiązanie etapów z lekcjami.
