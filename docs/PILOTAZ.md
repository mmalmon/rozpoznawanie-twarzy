# Pilotaż — protokół badania i raport

Ten dokument opisuje **badanie pilotażowe** projektu w 1–3 klasach. Celem
nie jest ocena uczniów, tylko sprawdzenie, czy materiał uczy i czy da się go
poprowadzić bez autora. Pilotaż jest częścią zadania D6 z
`docs/PLAN_ROZWOJU_EDUKACYJNEGO.md`.

## 1. Pytania badawcze

1. Czy po cyklu lekcji wzrasta wiedza uczniów o rozpoznawaniu twarzy?
2. Czy nauczyciel spoza zespołu autorskiego potrafi samodzielnie
   przeprowadzić lekcję 0 i laboratoria 01–05?
3. Które elementy panelu i materiałów są niezrozumiałe lub zbędne?
4. Czy dostępność (klawiatura, czytnik ekranu, kontrast) wystarcza w praktyce?

## 2. Miary i próg sukcesu

| Miara | Narzędzie | Próg sukcesu |
| --- | --- | --- |
| Wzrost wiedzy | test wstępny i końcowy (20 pytań, ten sam zakres) | średni przyrost ≥ 30 p.p. |
| Użyteczność | SUS (10 stwierdzeń) | średnia ≥ 70 punktów |
| Wdrożenie | obserwacja + wywiad z nauczycielem | lekcja odbyła się bez pomocy autora |
| Dostępność | checklista WCAG + test z czytnikiem | brak blokerów |

Próg 30 p.p. jest **ambitny, ale mierzalny**. Jeśli grupa startuje z wysokim
wynikiem (efekt sufitowy), raportuj to uczciwie zamiast podnosić próg po
fakcie.

## 3. Przebieg (5 tygodni)

| Tydzień | Działanie | Kto | Czas |
| --- | --- | --- | --- |
| −1 | zgody, informacja dla rodziców, kody uczniów | nauczyciel | 30 min |
| 1 | test wstępny + lekcja 0 | nauczyciel | 45 + 45 min |
| 2 | laboratoria 01–02 | nauczyciel | 90 min |
| 3 | laboratoria 03–04 | nauczyciel | 90 min |
| 4 | laboratorium 05 + projekt | nauczyciel | 90 min |
| 5 | test końcowy, SUS, wywiady | nauczyciel + badacz | 45 + 30 min |

Test wstępny i końcowy mają **ten sam zakres pojęć**, ale inne pytania.
Nie pokazuj klucza przed testem końcowym.

## 4. Uczestnicy i zgody

- Klasy 1–4 technikum, dowolny profil; wymagana jest tylko umiejętność
  obsługi plików.
- Uczniowie niepełnoletni: zgoda rodzica/opiekuna na **udział w badaniu**
  (nie na przetwarzanie wizerunku — twarze nie są nagrywane).
- Uczniowie mogą odmówić udziału w badaniu i nadal brać udział w lekcjach.
- Kody uczniów: `K01`, `K02`, … lub pseudonim wybrany przez ucznia. Nie
  zbieraj imion, numerów z dziennika ani adresów e-mail.
- Zgody i listy kodów przechowuje szkoła, **nie repozytorium**.

> Uwaga: panel i laboratoria mogą pracować wyłącznie na danych syntetycznych.
> Jeśli szkoła chce użyć prawdziwych twarzy, obowiązuje osobna zgoda i
> procedura z `README.md` (usuwanie danych po lekcji).

## 5. Instrumenty

| Plik | Do czego |
| --- | --- |
| [`test_wstepny.md`](../materialy_dla_nauczyciela/ocenianie/test_wstepny.md) | 20 pytań przed cyklem, klucz i mapa pojęć |
| [`test_koncowy.md`](../materialy_dla_nauczyciela/ocenianie/test_koncowy.md) | 20 równoległych pytań po cyklu |
| [`sus.md`](../materialy_dla_nauczyciela/ocenianie/sus.md) | kwestionariusz SUS i punktacja |
| [`arkusz_zbiorczy.csv`](../materialy_dla_nauczyciela/ocenianie/arkusz_zbiorczy.csv) | szablon wyników do analizy |

Wyniki wpisuj do CSV:

```text
kod_ucznia,pre_procent,post_procent,sus,klasa,uwagi
K01,40,80,75,2A,
K02,55,70,65,2A,brak jednej lekcji
```

Puste pole `sus` jest dozwolone (uczeń mógł nie wypełnić ankiety). Puste
`pre` lub `post` oznacza brak pary — taka osoba nie wchodzi do średniej
przyrostu, ale jest liczona w raporcie jako brak danych.

## 6. Analiza

```powershell
python -m projekt pilotaz --csv arkusz.csv
python -m projekt pilotaz --csv arkusz.csv --md raport_pilotazu.md --json raport.json
```

Narzędzie liczy:

- liczbę uczniów z pełną parą pre/post,
- średni wynik przed i po oraz średni przyrost w punktach procentowych,
- medianę przyrostu (odporna na pojedyncze skrajności),
- odsetek uczniów z przyrostem co najmniej `--prog` (domyślnie 30 p.p.),
- średnią SUS i liczbę wypełnionych ankiet,
- listę braków danych.

To prosta statystyka opisowa, nie test istotności. Przy 20–60 uczniach
raportuj przedziały niepewności lub co najmniej liczebność grupy.

## 7. Wywiady z nauczycielami (30 minut)

Półstrukturalny, 6 pytań. Nagrywaj tylko dźwięk i tylko za zgodą; w raporcie
używaj kodów `N1`, `N2`.

1. Co było najtrudniejsze w przygotowaniu pierwszych zajęć?
2. W którym momencie musiałeś zajrzeć do dokumentacji?
3. Co uczniowie pytali najczęściej?
4. Które laboratorium dało najlepszy efekt dydaktyczny? Dlaczego?
5. Co usunąłbyś z materiałów jako zbędne?
6. Czy poleciłbyś projekt innemu nauczycielowi? Co byś zmienił?

## 8. Ochrona danych

- Nie publikuj arkuszy z kodami, nagrań wywiadów ani zrzutów z twarzami.
- Surowy arkusz i nagrania trzymaj w szkole; do raportu trafiają tylko
  agregaty (średnie, odsetki, liczebności).
- Retencja: usuń surowe dane po 12 miesiącach od raportu albo wcześniej,
  zgodnie z polityką szkoły.
- Repozytorium zawiera wyłącznie szablon CSV i ten protokół — nigdy wyniki
  konkretnej klasy.

## 9. Szablon raportu

```markdown
# Raport z pilotażu — <szkoła>, <semestr>

## 1. Kontekst
- klasy, liczba uczniów, profil, sprzęt, czas trwania

## 2. Wdrożenie
- czy nauczyciel prowadził sam? co wymagało pomocy?
- które lekcje i laboratoria odbyły się, które nie i dlaczego

## 3. Wyniki
- średni pre/post i przyrost (p.p.), mediana, odsetek ≥ 30 p.p.
- SUS: średnia, liczba ankiet, rozrzut
- typowe błędy i pytania uczniów

## 4. Dostępność
- wyniki checklisty WCAG, test z czytnikiem, problemy zgłoszone przez uczniów

## 5. Wnioski
- co działa, co zmienić w kodzie, co zmienić w materiałach

## 6. Ograniczenia
- liczebność, efekt sufitu, brak grupy kontrolnej, kontekst szkoły

## 7. Decyzje
- lista poprawek z właścicielem i terminem
```

## 10. Plan B

- **Brak zgód na badanie:** prowadź lekcje, zbierz tylko obserwacje i SUS
  anonimowo; nie raportuj przyrostu wiedzy.
- **Mała grupa (< 10 osób):** raportuj wyniki pojedynczo jako studium
  przypadku, bez średnich sugerujących reprezentatywność.
- **Brak czasu:** skróć SUS do 10 pozycji wypełnianych na telefonie; nie
  skracaj testu pre/post, bo porównanie straci sens.
- **Awaria sprzętu:** użyj danych sandbox i raportu z `python -m projekt
  nauczyciel`; nie przenoś lekcji na dane osobowe „na szybko”.
