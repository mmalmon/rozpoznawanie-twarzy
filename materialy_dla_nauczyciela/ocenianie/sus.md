# SUS — kwestionariusz użyteczności

System Usability Scale (SUS) to krótka, 10-punktowa ankieta użyteczności.
W pilocie mierzy, czy panel i materiały są **łatwe w użyciu**, a nie czy
uczniowie lubią lekcję.

> **Ważne:** SUS powstał w języku angielskim (Brooke, 1996). Poniższe
> tłumaczenie jest **roboczą adaptacją dydaktyczną**, nie oficjalną polską
> wersją walidowaną. W raporcie napisz, której wersji użyto, i nie porównuj
> wyników z zagranicznymi badaniami bez tej uwagi.

## 1. Instrukcja dla ucznia

„Przeczytaj 10 stwierdzeń i zaznacz, w jakim stopniu się z nimi zgadzasz.
Nie ma odpowiedzi dobrych ani złych. Chodzi o **panel i materiały**, nie
o ocenę nauczyciela.”

Skala: 1 = zdecydowanie się nie zgadzam, 5 = zdecydowanie się zgadzam.

## 2. Stwierdzenia

1. Chciałbym(-abym) korzystać z tego panelu częściej.
2. Panel wydał mi się niepotrzebnie skomplikowany.
3. Panel wydał mi się łatwy w użyciu.
4. Uważam, że potrzebowałbym(-abym) pomocy technicznej, żeby korzystać z panelu.
5. Funkcje panelu są dobrze zintegrowane.
6. W panelu jest zbyt wiele niespójności.
7. Wyobrażam sobie, że większość ludzi nauczy się obsługi panelu bardzo szybko.
8. Panel wydał mi się uciążliwy w użyciu.
9. Czuję się pewnie, korzystając z panelu.
10. Musiałem(-am) dużo się nauczyć, zanim zacząłem(-ęłam) korzystać z panelu.

## 3. Punktacja

Dla pozycji **nieparzystych** (1, 3, 5, 7, 9): `punkty = odpowiedź − 1`.
Dla pozycji **parzystych** (2, 4, 6, 8, 10): `punkty = 5 − odpowiedź`.

Suma mieści się w zakresie 0–40. Wynik SUS: `suma × 2,5` (0–100).

Przykład: odpowiedzi `4, 2, 5, 1, 4, 2, 5, 1, 4, 2` dają sumę
`3 + 3 + 4 + 4 + 3 + 3 + 4 + 4 + 3 + 3 = 34`, czyli SUS = **85**.

Puste odpowiedzi: nie licz ankieti, jeśli brakuje więcej niż jednej pozycji.
Przy jednym braku możesz przyjąć 3 (środek skali) i zaznaczyć to w raporcie.

## 4. Jak czytać wynik

| SUS | Interpretacja robocza |
| --- | --- |
| 0–50 | poważne problemy z użytecznością |
| 51–69 | przeciętnie; warto poprawić nawigację i etykiety |
| 70–84 | dobrze; drobne poprawki |
| 85–100 | bardzo dobrze; nie przeprojektowuj bez potrzeby |

Próg sukcesu pilotażu: **średnia ≥ 70**. Przy małej grupie podaj także
liczbę ankiet i rozrzut (min–max), bo sama średnia może mylić.

## 5. Arkusz zbiorczy

Wpisz wynik SUS każdego ucznia do `arkusz_zbiorczy.csv` w kolumnie `sus`.
Narzędzie `python -m projekt pilotaz --csv ...` policzy średnią i liczbę
ankiet.

## 6. Czego SUS nie mierzy

- nie mierzy wiedzy ani efektów nauczania,
- nie zastępuje testu pre/post,
- nie wskazuje, **który** element jest problemem — do tego służą wywiady
  i obserwacja,
- nie jest oceną nauczyciela ani szkoły.

## 7. Wersja skrócona (opcjonalnie)

Jeśli brakuje czasu, poproś o odpowiedzi tylko na pozycje 1, 3, 5, 7, 9
i 2, 4, 6, 8, 10 — to nadal pełny SUS. Nie skracaj do 5 pytań, bo wynik
przestaje być porównywalny.
