# Macierz kompetencji

Ten dokument łączy **etap projektu**, **efekt uczenia** i **sposób oceny**.
Pomaga nauczycielowi odpowiedzieć na pytanie: „skąd mam wiedzieć, że uczeń
naprawdę to umie?”. Nie zastępuje rubryki oceny ani testów — pokazuje, gdzie
ich szukać.

Legenda oceny:

- **F** — ocena formująca (quiz, karta pracy, obserwacja),
- **S** — ocena sumująca (test końcowy),
- **P** — ocena projektu (rubryka, prezentacja).

## Etapy 0–16

| Etap | Uczeń potrafi… | Dowód / ocena |
| --- | --- | --- |
| 0. Detekcja | odróżnić detekcję od rozpoznawania; wyjaśnić, co robi próg pewności | quiz 01 (F), karta 01 (F), test wstępny |
| 1. Zbieranie danych | wyjaśnić rolę zgody, wizerunku i różnorodności danych | karta 02 (F), quiz 03 (F), checklista przed lekcją |
| 2. Podział danych | podzielić dane na train/val/test i rozpoznać wyciek danych | karta 02 (F), lab 01–02 (F), test końcowy (S) |
| 3. Trening i wzorce | wyjaśnić embedding, prototyp i kalibrację progu | karta 02 (F), lab 02–03 (F), quiz 01 (F) |
| 4. Rozpoznawanie | czytać podobieństwo i próg; rozpoznać przypadek „nieznana osoba” | karta 01/03 (F), quiz 01 (F) |
| 5. Ewaluacja | policzyć i zinterpretować accuracy, FAR/FRR, EER, AUC i CI | karta 03 (F), quiz 02 (F), lab 04 (F), test końcowy (S) |
| 6. Eksperymenty | zaplanować porównanie wariantów i odczytać wykres | karta 03 (F), lab 06 (F), dziennik eksperymentów (F) |
| 7. Test trudny | wyjaśnić generalizację i overfitting na nowych warunkach | karta 03 (F), lab 05 (F), test końcowy (S) |
| 8. Rejestr obecności | zastosować minimalizację, cel i retencję danych | karta 05 (F), quiz 03/04 (F), checklista (F) |
| 9. XAI | odróżnić korelację od przyczyny; czytać mapę okluzji i prototypy | karta 04 (F), quiz 02 (F), test końcowy (S) |
| 10. Antyspoofing | wyjaśnić atak prezentacyjny i ograniczenia heurystyk | karta 05 (F), quiz 03 (F) |
| 11. Aktywny test życia | opisać challenge-response, EAR i maszynę stanów | karta 05 (F), obserwacja ćwiczenia (F) |
| 12. Uczony antyspoofing | wytrenować model, podzielić dane grupowo i odczytać metryki | karta 03/05 (F), quiz 02 (F), lab 05 (F) |
| 13. Fuzja metod | wyjaśnić kompromis FAR/FRR i kalibrację na walidacji | karta 05 (F), test końcowy (S) |
| 14. Kontrola dostępu | zaprojektować politykę decyzyjną i audyt bez nadmiaru danych | karta 05/06 (F), quiz 04 (F), projekt (P) |
| 15. Test odporności | przeprowadzić stres-test i opisać granice systemu | karta 03/05 (F), quiz 02 (F), projekt (P) |
| 16. Karta modelu | wypełnić kartę modelu, wskazać ryzyka i procedurę odwoławczą | karta 06 (F), quiz 04 (F), test końcowy (S), projekt (P) |

## Trzy poziomy

### Poziom podstawowy (etapy 0–5)

**Cel:** uczeń rozumie, czym jest model, dane i metryka.

**Dowody:** quiz 01–02, karty 0–3, test wstępny i końcowy.

### Poziom rozszerzony (etapy 6–13)

**Cel:** uczeń porównuje warianty, czyta XAI, rozumie liveness i odporność.

**Dowody:** laby 02–06, quiz 02–03, karty 3–5, obserwacja pracy w grupie.

### Poziom projektowy (etapy 14–16 + projekt)

**Cel:** uczeń samodzielnie planuje mini-badanie i uczciwie opisuje
ograniczenia.

**Dowody:** projekt zaliczeniowy, rubryka oceny, prezentacja, karta modelu.

## Przykładowe wagi oceny

Wagi są propozycją — szkoła może je zmienić.

| Element | Waga |
| --- | ---: |
| Quizy i karty pracy (F) | 25% |
| Laboratoria i dziennik (F) | 20% |
| Test końcowy (S) | 25% |
| Projekt i prezentacja (P) | 30% |

## Powiązane dokumenty

- [`mapa_etapow.md`](mapa_etapow.md) — co pokazać na której lekcji,
- [`ocenianie/rubryka_oceny.md`](ocenianie/rubryka_oceny.md) — kryteria pracy,
- [`ocenianie/test_wstepny.md`](ocenianie/test_wstepny.md) i
  [`ocenianie/test_koncowy.md`](ocenianie/test_koncowy.md) — pomiar pre/post,
- [`projekty/RUBRYKA.md`](projekty/RUBRYKA.md) — ocena projektu,
- [`../docs/PILOTAZ.md`](../docs/PILOTAZ.md) — pomiar efektów i SUS.
