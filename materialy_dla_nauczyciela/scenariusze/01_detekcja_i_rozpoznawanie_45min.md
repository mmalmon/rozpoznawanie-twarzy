# Scenariusz 1 — Twarz w oczach maszyny (45 min)

**Poziom:** wprowadzający
**Czas:** 45 minut
**Metody:** pokaz, rozmowa kierowana, praca w parach, exit ticket
**Materiały:** komputer z kamerą i panelem GUI, karta pracy 1, quiz 1 (opcjonalnie)

## Cele lekcji

Uczeń potrafi:

- odróżnić **detekcję twarzy** („gdzie jest twarz?”) od **rozpoznawania**
  („kto to jest?”),
- wyjaśnić, czym jest **embedding** i **próg decyzyjny**,
- podać co najmniej dwa czynniki, które pogarszają działanie systemu,
- wskazać, że wynik modelu jest prawdopodobieństwem, a nie pewnością.

## Przebieg

| Czas | Nauczyciel | Uczeń |
| --- | --- | --- |
| 0–5 | Pyta: „Ile razy dzisiaj telefon rozpoznał Waszą twarz? A ile razy się pomylił?” Zapisuje odpowiedzi na tablicy. | Podaje przykłady z życia, zauważa pomyłki. |
| 5–12 | Uruchamia panel → **Detekcja na żywo**. Pokazuje ramki, FPS i liczbę twarzy. Prosi o zmianę odległości, kąta, zasłonięcie części twarzy. | Obserwuje, zgłasza, co się dzieje z ramką. Wypełnia pierwszą część karty 1. |
| 12–20 | Krótki wykład z pytaniami: detekcja vs rozpoznawanie; sieć nie „widzi” twarzy jak człowiek, tylko liczy cechy; embedding jako wektor. | Notuje definicje, odpowiada na pytania. |
| 20–30 | Uruchamia **Rozpoznawanie** (jeśli model jest gotowy). Pokazuje imię, podobieństwo i „Nieznana osoba”. Prosi o porównanie dwóch osób i osoby spoza zbioru. | W parach wypełnia tabelę obserwacji w karcie 1. |
| 30–38 | Zbiera wnioski: dlaczego wynik spada przy boku głowy, okularach, słabym świetle? Co to znaczy „próg 0,5”? | Formułuje wnioski, zapisuje je w karcie. |
| 38–43 | Pokazuje, co się stanie po zmianie progu (suwak **Korekta progu**): więcej dopasowań czy więcej „Nieznana osoba”? | Przewiduje skutek, sprawdza z nauczycielem. |
| 43–45 | Exit ticket: „Jedno zdanie — czym różni się detekcja od rozpoznawania?” | Zapisuje odpowiedź na kartce lub w quizie 1. |

## Pytania kluczowe

1. Czy komputer „widzi” twarz tak samo jak człowiek?
2. Co musi się stać, żeby system powiedział „to Ala”, a nie „nieznana osoba”?
3. Dlaczego ten sam uczeń bywa rozpoznawany jako inna osoba?
4. Co się dzieje, gdy w kadrze są dwie twarze?
5. Czy wysoki procent podobieństwa oznacza, że system ma rację?

## Demonstracje do wykonania

- twarz prosto, bok, lekko w górę/dół,
- dłoń przed twarzą, okulary, czapka,
- słabe światło i mocne światło z okna,
- dwie osoby w kadrze,
- osoba spoza zbioru treningowego.

## Zadanie domowe

Obserwuj przez jeden dzień, kiedy telefon lub komputer prosi o ponowne
rozpoznanie twarzy. Zapisz trzy sytuacje i zastanów się, jaka cecha
(światło, kąt, ruch, okulary) mogła przeszkodzić.

## Kryteria sukcesu

- uczeń poprawnie używa słów „detekcja” i „rozpoznawanie”,
- potrafi wyjaśnić, po co jest próg decyzyjny,
- wskazuje co najmniej dwa ograniczenia systemu,
- rozumie, że wynik to prawdopodobieństwo.

## Uwagi organizacyjne

- Jeśli model nie jest jeszcze wytrenowany, pokaż samą detekcję i wyjaśnij,
  że rozpoznawanie pojawi się na kolejnej lekcji.
- Nie zmuszaj nikogo do pokazywania twarzy. Uczniowie mogą obserwować
  i analizować wyniki kolegów za ich zgodą.
- Przy klasie większej niż 20 osób podziel demonstrację na krótkie wejścia
  po 2–3 osoby, a reszta wypełnia kartę pracy.

## Powiązania

- Karta pracy: [`../karty_pracy/karta_01_detekcja.md`](../karty_pracy/karta_01_detekcja.md)
- Quiz: [`../quizy/quiz_01_podstawy.md`](../quizy/quiz_01_podstawy.md)
- Słownik: [`../materialy/slownik_pojec.md`](../materialy/slownik_pojec.md)
