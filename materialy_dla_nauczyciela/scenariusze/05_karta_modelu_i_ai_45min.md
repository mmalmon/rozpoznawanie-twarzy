# Scenariusz 5 — Karta modelu i odpowiedzialne AI (45 min)

**Poziom:** średni
**Czas:** 45 minut
**Metody:** analiza dokumentu, praca w parach, dyskusja, exit ticket
**Materiały:** panel GUI, karta pracy 6, quiz 4, opcjonalnie wydruk
`models/karta_modelu/karta_modelu.md`

## Cele lekcji

Uczeń potrafi:

- wyjaśnić, po co powstaje **karta modelu** i czym różni się od certyfikatu,
- odczytać z karty przeznaczenie, dane, metryki i ograniczenia,
- odróżnić wynik **demo** od wyniku na prawdziwych danych,
- zinterpretować **gotowość dokumentacyjną** jako procent checklisty, a nie
  jakość modelu,
- wskazać ryzyka i zaproponować warunki odpowiedzialnego użycia.

## Przygotowanie

- Uruchom panel → **Karta modelu** → **Zbuduj kartę modelu** (albo
  `python 18_karta_modelu.py`).
- Sprawdź, czy w `models/karta_modelu/` są `karta_modelu.json`,
  `karta_modelu.md` i wykres gotowości.
- Wydrukuj kartę pracy 6 i quiz 4.
- Otwórz `models/karta_modelu/karta_modelu.md` na rzutniku — to ten sam
  dokument, który uczniowie widzą w panelu.
- Przeczytaj w głównym README sekcję „Krok 16”.

> Wartości w raporcie zależą od danych i poprzednich kroków. Przykładowo
> gotowość może wynosić 73,5%, a wśród braków może być test trudny (09).
> Nie ucz liczb na pamięć — ucz czytania tabel i wniosków.

## Przebieg

| Czas | Nauczyciel | Uczeń |
| --- | --- | --- |
| 0–5 | Pytanie startowe: „Czy accuracy 99% wystarczy, żeby wpuścić ucznia do szkoły?” Zapisuje odpowiedzi na tablicy. | Dyskutuje w parach, podaje argumenty „za” i „przeciw”. |
| 5–15 | Otwiera panel → **Karta modelu**. Pokazuje sekcje: identyfikacja, dane, metryki, checklista, ryzyka, wnioski. Omawia oznaczenia **demo** i **brak**. | Obserwuje, uzupełnia część A i B karty pracy. |
| 15–25 | Pokazuje tabelę metryk i gotowość dokumentacyjną. Wyjaśnia, że procent dotyczy dokumentacji, nie skuteczności. | W parach uzupełnia część C i D. Zapisuje trzy braki i trzy uwagi. |
| 25–33 | Omawia ryzyka: FAR, atak prezentacyjny, mała próba, dryf, prywatność. Pokazuje, jak karta wiąże ryzyko z ograniczeniem. | Uzupełnia część E. Wybiera najwyższe ryzyko i proponuje pierwszy krok. |
| 33–40 | Prosi grupy o trzy warunki wdrożenia systemu w szkole. Zbiera odpowiedzi, porządkuje je na tablicy. | W grupach uzupełnia część F i prezentuje warunki. |
| 40–45 | Podsumowanie: „karta pokazuje też to, czego nie wiemy”. Uruchamia quiz 4 lub exit ticket. | Rozwiązuje quiz albo kończy zdanie z exit ticketu. |

## Demonstracja w panelu

1. Otwórz **Karta modelu** i kliknij **Zbuduj kartę modelu**.
2. Wskaż pasek postępu i log — audyt czyta raporty, nie trenuje modelu.
3. Po zakończeniu pokaż:
   - **Gotowość dokumentacyjną** i jej poziom,
   - tabelę **Metryki z raportów** (zwróć uwagę na badge „demo”),
   - **Checklistę** z kolorami statusów,
   - **Ryzyka** posortowane od najwyższego,
   - **Wnioski i rekomendacje**,
   - **Ślad audytowy** — które raporty są, a których brakuje.
4. Otwórz podgląd **Markdown** i pokaż, że to ten sam dokument, który można
   wydrukować lub dołączyć do raportu projektu.

## Co powiedzieć o gotowości dokumentacyjnej

- To **ważony procent pozycji checklisty**: spełnione = 1, uwaga = 0,5,
  brak = 0.
- Wysoki procent oznacza **dobrze udokumentowany projekt**, a nie wysoki
  FAR/FRR ani gotowość produkcyjną.
- Brak raportu **nie jest pomijany** — karta pokazuje go jako „brak”, bo to
  też informacja audytowa.
- Ryzyka są sortowane od najgroźniejszych, żeby nie zginęły w długiej liście.

## Pytania do dyskusji

1. Które braki z checklisty można domknąć kodem, a które wymagają decyzji
   człowieka lub zgody?
2. Dlaczego raport demo nie może być argumentem w rozmowie o bezpieczeństwie?
3. Co powinno się stać, gdy system odmówi dostępu osobie, która ma ważną
   legitymację?
4. Kto powinien ustalać wagi pozycji checklisty i dlaczego?
5. Jak często trzeba powtarzać audyt, żeby wykryć dryf?

## Zadanie domowe

Napisz **jednostronicową kartę modelu** dla wymyślonego systemu (np. wejście
do biblioteki albo wypożyczanie sprzętu). Uwzględnij: przeznaczenie, czego
system nie robi, dane i retencję, najważniejszą metrykę, największe ryzyko,
nadzór człowieka i sposób zgłoszenia pomyłki.

## Kryteria sukcesu

- uczeń wyjaśnia różnicę między kartą modelu a certyfikatem,
- poprawnie interpretuje gotowość dokumentacyjną,
- wskazuje co najmniej dwa raporty demo lub braki i wyjaśnia ich znaczenie,
- wymienia trzy ryzyka i sposoby ich ograniczania,
- proponuje co najmniej trzy warunki odpowiedzialnego wdrożenia.

## Uwagi organizacyjne

- Jeśli nie ma czasu na pełny audyt, użyj wydruku `karta_modelu.md` i tabletu
  z panelem — materiał jest ten sam.
- Nie oceniaj osób ani wyglądu; rozmawiamy o systemach, danych i decyzjach.
- Podkreśl, że karta jest dokumentem **edukacyjnym**, a nie zgodą na wdrożenie.
- Na koniec przypomnij o zgodach, minimalizacji i terminie usunięcia danych.

## Powiązania

- Karta pracy: [`../karty_pracy/karta_06_karta_modelu.md`](../karty_pracy/karta_06_karta_modelu.md)
- Quiz: [`../quizy/quiz_04_karta_modelu_i_ai.md`](../quizy/quiz_04_karta_modelu_i_ai.md)
- Główny README: sekcja „Krok 16 — karta modelu i audyt odpowiedzialnego AI”.
- Panel: zakładka **Karta modelu**.
