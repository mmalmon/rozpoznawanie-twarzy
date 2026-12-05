# Klucz odpowiedzi do quizów

Punktacja: 1 pkt za każdą poprawną odpowiedź zamkniętą, 2 pkt za krótką
odpowiedź. Maksymalnie 12 pkt na quiz. Przykładowa skala: 11–12 bardzo
dobry, 9–10 dobry, 7–8 dostateczny, 5–6 dopuszczający, 0–4 niedostateczny.
Nauczyciel może dostosować skalę do wymagań szkoły.

## Quiz 1 — Podstawy

| Nr | Odpowiedź | Wyjaśnienie |
| --- | --- | --- |
| 1 | B | Detekcja wskazuje położenie twarzy, nie tożsamość. |
| 2 | B | Embedding to liczbowy wektor cech, nie plik ze zdjęciem. |
| 3 | B | Próg porównujemy z podobieństwem; decyduje, kiedy uznać osobę. |
| 4 | B | Zbiór testowy musi być odłożony i niewidziany w treningu. |
| 5 | D | Ocena nie może być losowana — musi wynikać z danych. |
| 6 | B | „Nieznana osoba” to zwykle wynik poniżej progu. |
| 7 | B | Słabe światło i duży obrót głowy to typowe trudne warunki. |
| 8 | A | Dane treningowe służą do uczenia wzorców. |
| 9 | B | Wizerunek i dane biometryczne są danymi osobowymi. |
| 10 | — | Przykład: „Detekcja odpowiada, gdzie jest twarz. Rozpoznawanie próbuje ustalić, do kogo należy, porównując embedding z wzorcami.” |

## Quiz 2 — Metryki i XAI

| Nr | Odpowiedź | Wyjaśnienie |
| --- | --- | --- |
| 1 | A | Accuracy to odsetek wszystkich poprawnych decyzji. |
| 2 | A | FAR = fałszywe akceptacje obcych / wszyscy obcy. |
| 3 | A | FRR = fałszywe odrzucenia swoich / wszyscy swoi. |
| 4 | A | EER to próg równowagi FAR i FRR. |
| 5 | B | AUC 0,5 oznacza brak zdolności rozróżniania (losowo). |
| 6 | B | Wyższy próg = mniej akceptacji, więc mniej FAR, ale więcej FRR. |
| 7 | A | Przedział ufności opisuje niepewność oszacowania. |
| 8 | A | Overfitting: model zapamiętuje trening, słabo generalizuje. |
| 9 | A | XAI pomaga zrozumieć decyzję, nie trenuje modelu. |
| 10 | — | Przykład: „Zasłanianie fragmentu zmienia obraz i wprowadza sztuczne zakłócenia. Mapa pokazuje korelację, a nie dowód przyczynowości; sieć nie jest liniowa.” |

## Quiz 3 — Bezpieczeństwo i etyka

| Nr | Odpowiedź | Wyjaśnienie |
| --- | --- | --- |
| 1 | A | Atak prezentacyjny to przedstawienie zdjęcia, ekranu lub maski. |
| 2 | A | Liveness detection ocenia, czy twarz jest żywa. |
| 3 | A | Siatka pikseli ekranu daje regularne piki widma/moiré. |
| 4 | A | Wysoki FAR = więcej obcych przechodzi. |
| 5 | A | RODO wymaga celu, minimalizacji, ograniczenia przechowywania itd. |
| 6 | A | Minimalizacja = tylko dane niezbędne do celu. |
| 7 | A | AI Act reguluje m.in. systemy wysokiego ryzyka; biometria bywa w tej grupie. |
| 8 | A | Człowiek musi móc zakwestionować decyzję i naprawić błąd. |
| 9 | A | Zdjęcia twarzy i rejestr obecności to dane osobowe. |
| 10 | — | Przykład: „1) Zbieramy tylko potrzebne dane i ustalamy termin usunięcia. 2) Zapewniamy alternatywę dla osób, które nie wyrażają zgody, oraz nadzór człowieka.” |

## Quiz 4 — Karta modelu i odpowiedzialne AI

Quiz ma 9 pytań zamkniętych i 1 otwarte — maksymalnie **11 pkt**.

| Nr | Odpowiedź | Wyjaśnienie |
| --- | --- | --- |
| 1 | B | Karta zbiera przeznaczenie, dane, metryki, ryzyka i ograniczenia w jednym dokumencie. |
| 2 | B | Gotowość to ważony procent checklisty, nie accuracy ani gotowość produkcyjna. |
| 3 | C | Demo pokazuje mechanizm, ale nie jest dowodem na prawdziwych danych. |
| 4 | A | Brak raportu to ważna informacja audytowa; karta musi go jawnie pokazać. |
| 5 | A | FAR = fałszywe akceptacje obcych, czyli wpuszczenie osoby bez uprawnień. |
| 6 | B | Trzy osoby to zbyt mała próba, by wnioskować o całej populacji. |
| 7 | A | Człowiek w pętli może zakwestionować decyzję i naprawić błąd. |
| 8 | C | Dryf to zmiana warunków lub osób, która obniża jakość bez widocznej awarii. |
| 9 | A | Zgoda, minimalizacja, retencja i prawo do usunięcia to podstawowe zasady. |
| 10 | — | Przykład: „1) Zebrać prawdziwe próbki ataków i uruchomić test trudny. 2) Ustalić procedurę odwoławczą i monitoring dryfu po wdrożeniu.” |

## Uwagi dla nauczyciela

- Odpowiedzi otwarte oceniaj za **sens**, nie za dosłowne brzmienie.
- W pytaniach o RODO/AI Act nie wymagaj cytowania przepisów; wystarczy
  poprawne zrozumienie zasad i ostrożność.
- Jeśli klasa nie omawiała jeszcze danego zagadnienia, usuń pytanie z quizu
  albo zamień je na rozmowę.
- Quiz 1 można wykorzystać jako exit ticket po pierwszej lekcji.
