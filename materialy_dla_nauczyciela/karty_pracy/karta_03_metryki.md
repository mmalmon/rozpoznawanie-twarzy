# Karta pracy 3 — Metryki i próg decyzyjny

**Imię i nazwisko:** ______________________________  **Klasa:** ________  **Data:** ____________

**Cel:** obliczyć i zinterpretować metryki systemu rozpoznawania.

## Część A — macierz pomyłek

System ocenił 80 próbek: 40 prawdziwych twarzy („swoi”) i 40 ataków
(„obcy”). Wyniki:

|  | System: swoi | System: obcy |
| --- | --- | --- |
| **Prawda: swoi (40)** | 36 | 4 |
| **Prawda: obcy (40)** | 2 | 38 |

Oblicz:

- **Accuracy** = (poprawne decyzje) / (wszystkie próbki) = ________
- **FAR** = (obcy przepuszczeni) / (wszyscy obcy) = ________
- **FRR** = (swoi odrzuceni) / (wszyscy swoi) = ________

Zamień wyniki na procenty: accuracy ______%, FAR ______%, FRR ______%.

## Część B — interpretacja

1. Który błąd jest bardziej ryzykowny w systemie wejścia do szkoły? Dlaczego?

_______________________________________________________________________________

2. Czy accuracy 92,5% oznacza, że system jest „prawie idealny”? Co pomija
   ta metryka?

_______________________________________________________________________________

3. Co się stanie z FAR i FRR, jeśli **podniesiemy** próg decyzyjny?

| Próg | FAR | FRR | Kto najbardziej ucierpi? |
| --- | --- | --- | --- |
| niski | | | |
| wysoki | | | |

## Część C — odczyt raportu

Otwórz **Ewaluację** lub raport `models/ewaluacja/raport.json` i uzupełnij:

| Metryka | Wartość | Przedział ufności |
| --- | --- | --- |
| Accuracy | | |
| EER | | |
| AUC | | |

**Co oznacza szeroki przedział ufności?**

_______________________________________________________________________________

## Część D — porównanie

Uruchom **Test trudny** (jeśli są zdjęcia) lub porównaj dwa raporty.

| Zbiór | Accuracy | FAR | FRR |
| --- | --- | --- | --- |
| łatwy test | | | |
| trudny test | | | |

**Dlaczego wynik mógł spaść? Podaj dwie przyczyny.**

1. ___________________________________________________________________________
2. ___________________________________________________________________________

## Część E — wniosek

**Czy zaufałbyś/zaufałabyś temu systemowi przy wejściu do szkoły?**
Napisz 3–4 zdania, używając co najmniej dwóch metryk.

_______________________________________________________________________________

_______________________________________________________________________________

_______________________________________________________________________________
