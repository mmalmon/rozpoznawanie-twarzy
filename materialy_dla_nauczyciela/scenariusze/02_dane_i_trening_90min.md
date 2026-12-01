# Scenariusz 2 — Od zdjęć do modelu (90 min)

**Poziom:** podstawowy
**Czas:** 90 minut
**Metody:** praca w grupach, laboratorium, dyskusja
**Materiały:** komputer z kamerą, panel GUI, karta pracy 2, wcześniej przygotowane zdjęcia lub zgoda na zbieranie

## Cele lekcji

Uczeń potrafi:

- zaplanować niewielki zbiór danych treningowych,
- wyjaśnić rolę zbiorów **train / val / test**,
- uruchomić trening i odczytać jego log,
- wskazać, jak liczba i różnorodność zdjęć wpływają na wynik,
- rozpoznać pierwsze oznaki **overfittingu**.

## Przygotowanie przed lekcją

- Zebrać zdjęcia dla 2–3 osób (za zgodą) albo przygotować własny mały zbiór.
- Sprawdzić, czy działa kamera i czy modele są w `common/modele/`.
- Przetestować trening na małym zbiorze, żeby znać czas.
- Wydrukować kartę pracy 2.
- Przygotować plan B: jeśli trening trwa zbyt długo, pokazać gotowy raport
  i omówić go na wykresach.

## Przebieg

| Czas | Nauczyciel | Uczeń |
| --- | --- | --- |
| 0–10 | Wprowadza pytanie: „Skąd model wie, jak wygląda Ala?” Pokazuje strukturę `data/raw` i `data/processed`. | Przypomina pojęcia z lekcji 1, zapisuje cel lekcji. |
| 10–30 | Dzieli klasę na grupy. Każda grupa zbiera po 20–30 zdjęć jednej osoby w różnych warunkach (prosto, bok, światło, okulary). | Zbiera zdjęcia przez panel → **Dodaj twarz** lub `01_zbieranie_danych.py`. Uzupełnia kartę 2. |
| 30–40 | Omawia podział 70/15/15 i pyta, dlaczego nie testujemy na danych treningowych. | Uruchamia **Trening** (lub obserwuje log). Zapisuje, ile zdjęć trafiło do każdego zbioru. |
| 40–55 | Pokazuje log treningu: embeddingi, kalibrację progu, zapis wzorców. Wyjaśnia, co to znaczy „model się uczy”. | Odczytuje log, notuje czas i liczbę embeddingów. |
| 55–70 | Uruchamia **Eksperymenty** lub pokazuje gotowy raport: wpływ liczby zdjęć i jasności. | Analizuje wykresy, formułuje hipotezę: „więcej różnorodnych zdjęć = lepszy wynik?”. |
| 70–82 | Testuje model na nowych zdjęciach (inny dzień, inne światło). Porównuje z wynikiem na zdjęciach treningowych. | Zapisuje pomyłki i próbuje wyjaśnić, dlaczego wystąpiły. |
| 82–90 | Podsumowuje: dane > architektura; overfitting; znaczenie zbioru testowego. | Dokańcza kartę 2 i zapisuje jedno pytanie na następną lekcję. |

## Ćwiczenie „więcej czy lepiej?”

Jeśli masz czas, podziel grupę na dwa warianty:

- **A:** 10 zdjęć jednej osoby,
- **B:** 30 zdjęć tej samej osoby, ale w różnych warunkach.

Porównajcie wynik na tych samych zdjęciach testowych. Który wariant wypadł
lepiej? Czy sama liczba zdjęć wystarczy, jeśli wszystkie są takie same?

## Pytania kluczowe

1. Dlaczego dzielimy dane na trzy zbiory?
2. Co się stanie, jeśli zdjęcia testowe będą podobne do treningowych?
3. Czym różni się „model dobrze zna trening” od „model dobrze generalizuje”?
4. Dlaczego zdjęcia z jednego dnia mogą zawyżyć wynik?
5. Jakie cechy zdjęć mogą przypadkowo zdradzać osobę (tło, ubranie, pora dnia)?

## Zadanie domowe

Zrób 10 zdjęć jednego przedmiotu (np. kubka) w różnych warunkach: z bliska,
z daleka, pod światło, w cieniu. Zastanów się, które zdjęcia byłyby dobrym
zbiorem treningowym, a które „za łatwe”.

## Kryteria sukcesu

- uczeń wyjaśnia rolę trzech zbiorów,
- potrafi wskazać, gdzie zapisano wzorce i progi,
- rozumie, że zbiór testowy musi być odłożony na bok,
- podaje przykład overfittingu.

## Uwagi organizacyjne

- Nie zbierajcie zdjęć całej klasy „na zapas”. Minimalizacja danych to część
  lekcji o prywatności.
- Po zakończeniu projektu usuńcie zdjęcia i wzorce osób, które nie wyraziły
  zgody na dalsze wykorzystanie.
- Jeśli trening na CPU trwa długo, podziel klasę: połowa analizuje raport,
  połowa przygotowuje pytania do modelu.

## Powiązania

- Karta pracy: [`../karty_pracy/karta_02_dane.md`](../karty_pracy/karta_02_dane.md)
- Główny tutorial: [`../../README.md`](../../README.md)
- Ocena: [`../ocenianie/rubryka_oceny.md`](../ocenianie/rubryka_oceny.md)
