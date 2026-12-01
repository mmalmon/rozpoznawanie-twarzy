# Scenariusz 3 — Czy modelowi można wierzyć? (90 min)

**Poziom:** średni
**Czas:** 90 minut
**Metody:** analiza danych, eksperyment, praca w parach, dyskusja
**Materiały:** panel GUI, gotowy model, karta pracy 3 i 4, quiz 2

## Cele lekcji

Uczeń potrafi:

- odczytać **macierz pomyłek** i podstawowe metryki (accuracy, FAR, FRR),
- wyjaśnić, czym jest **próg decyzyjny** i jak zmienia kompromis FAR/FRR,
- zinterpretować **przedział ufności**,
- wskazać ograniczenia **XAI** (mapa okluzji to nie dowód),
- porównać wynik na łatwym i trudnym zbiorze.

## Przebieg

| Czas | Nauczyciel | Uczeń |
| --- | --- | --- |
| 0–10 | Wraca do pytania: „Skoro model ma 95% accuracy, to czy można mu zaufać?” Zapisuje odpowiedzi. | Formułuje hipotezy, zapisuje je w karcie 3. |
| 10–30 | Uruchamia **Ewaluację** (lub pokazuje gotowy raport). Omawia accuracy, FAR/FRR, EER, AUC, macierz pomyłek i CI. | Odczytuje metryki, uzupełnia tabelę w karcie 3. |
| 30–45 | Pokazuje suwak **Korekta progu** w Rozpoznawaniu. Zmienia próg w obie strony. | Przewiduje, co się stanie z FAR i FRR, a potem sprawdza. |
| 45–60 | Uruchamia XAI dla wybranej twarzy: najbliższe wzorce i mapa okluzji. Pyta: „na co patrzy model?”. | Wypełnia kartę 4: obserwacje, wnioski, wątpliwości. |
| 60–75 | Uruchamia **Test trudny** (jeśli są zdjęcia w `data/raw_test`) albo testuje na świeżych zdjęciach. | Porównuje wynik łatwy i trudny, szuka przyczyn spadku. |
| 75–85 | Dyskusja: kiedy accuracy kłamie? Dlaczego przedział ufności jest ważny? Co znaczy „model jest sprawiedliwy”? | Formułuje wnioski, zadaje pytania. |
| 85–90 | Podsumowanie: metryki + kontekst + człowiek. | Zapisuje jedną rzecz, którą sprawdzi przed wdrożeniem systemu. |

## Ćwiczenie z progiem

W panelu **Rozpoznawanie** zmień **Korektę progu** o `-0.05`, a potem o
`+0.05`. Zaobserwuj:

- czy pojawia się więcej osób rozpoznanych,
- czy pojawia się więcej „Nieznana osoba”,
- czy wzrasta ryzyko wpuszczenia obcej osoby.

Zapisz wniosek: **obniżenie progu** zwykle zwiększa liczbę dopasowań
(także fałszywych), a **podniesienie** zwiększa liczbę odrzuceń.

## Jak czytać metryki — minimum

- **Accuracy** — odsetek wszystkich poprawnych decyzji. Przy niezbalansowanych
  klasach bywa mylące.
- **FAR** — odsetek obcych/ataków przepuszczonych jako „swoi”.
- **FRR** — odsetek swoich odrzuconych.
- **EER** — próg, przy którym FAR = FRR.
- **AUC** — jakość rankingu podobieństw; 1,0 = idealnie, 0,5 = losowo.
- **CI** — przedział ufności; pokazuje, jak niepewny jest wynik.

## Pytania kluczowe

1. Czy 95% accuracy oznacza, że co dwudziesta decyzja jest błędna?
2. Który błąd jest gorszy w szkolnym wejściu: FAR czy FRR? Dlaczego?
3. Co się stanie, jeśli zbiór testowy pochodzi z tego samego dnia co treningowy?
4. Czy mapa okluzji dowodzi, że model „patrzy na oczy”?
5. Dlaczego dwa modele z tym samym accuracy mogą zachowywać się różnie?

## Zadanie domowe

Znajdź w raporcie jeden przykład pomyłki. Opisz:

- co model przewidział,
- jaka była prawda,
- jaka cecha zdjęcia mogła zmylić model,
- jak można by temu zapobiec (dane, próg, lepszy detektor).

## Kryteria sukcesu

- uczeń poprawnie oblicza accuracy i interpretuje FAR/FRR,
- wyjaśnia, że próg to decyzja, a nie „prawda”,
- odróżnia korelację od przyczyny w XAI,
- porównuje wynik łatwy i trudny, zamiast patrzeć na jedną liczbę.

## Uwagi organizacyjne

- Jeśli nie ma `data/raw_test`, zrób krótki test na zdjęciach z telefonu
  (za zgodą) albo pokaż gotowy raport z wcześniejszych zajęć.
- XAI uruchamiaj na żądanie, nie przy każdej klatce — to celowo wolniejsze.
- Przy omawianiu pomyłek nie etykietuj uczniów. Mów o „próbce” i „warunkach”,
  nie o cechach wyglądu.

## Powiązania

- Karty pracy: [`../karty_pracy/karta_03_metryki.md`](../karty_pracy/karta_03_metryki.md),
  [`../karty_pracy/karta_04_xai.md`](../karty_pracy/karta_04_xai.md)
- Quiz: [`../quizy/quiz_02_metryki_i_xai.md`](../quizy/quiz_02_metryki_i_xai.md)
- Główny README: sekcje „Krok 5”, „Krok 7”, „Krok 9”.
