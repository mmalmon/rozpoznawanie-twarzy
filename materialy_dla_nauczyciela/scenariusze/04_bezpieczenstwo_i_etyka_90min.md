# Scenariusz 4 — Bezpieczeństwo, prywatność i etyka (90 min)

**Poziom:** średni / zaawansowany
**Czas:** 90 minut
**Metody:** studium przypadku, laboratorium, debata, praca w grupach
**Materiały:** panel GUI, wydrukowane zdjęcie twarzy, telefon z ekranem, karta pracy 5, quiz 3

## Cele lekcji

Uczeń potrafi:

- wyjaśnić, czym jest **atak prezentacyjny** i **liveness detection**,
- pokazać, jak heurystyka antyspoofingowa ocenia zdjęcie i ekran,
- wskazać ograniczenia FAR/FRR w systemie bezpieczeństwa,
- wymienić zasady przetwarzania danych biometrycznych (cel, zgoda,
  minimalizacja, retencja),
- opisać ryzyka i potrzebę nadzoru człowieka przy wdrożeniu.

## Przygotowanie

- Wydrukuj zdjęcie twarzy (najlepiej osoby, która wyraziła zgodę) — posłuży
  jako „atak” przy demonstracji.
- Przygotuj telefon z wyświetlonym zdjęciem twarzy.
- Sprawdź zakładkę **Żywa twarz** i zapis próbek.
- Przeczytaj w głównym README sekcję „Krok 10” oraz uwagi o RODO/AI Act.

## Przebieg

| Czas | Nauczyciel | Uczeń |
| --- | --- | --- |
| 0–10 | Studium przypadku: „Ktoś pokazuje zdjęcie ucznia przed kamerą systemu wejścia. Czy system powinien go wpuścić?” | Dyskutuje w parach, zapisuje argumenty. |
| 10–25 | Pokazuje **Żywa twarz** w trybie Antyspoofing. Testuje żywą twarz, wydruk i ekran telefonu. | Obserwuje wynik, ramkę i powody decyzji. Uzupełnia kartę 5. |
| 25–40 | Wyjaśnia heurystykę: ostrość, piki FFT, moiré. Pokazuje tabelę progów i FAR/FRR. | Zapisuje, które cechy zadziałały, a które można oszukać. |
| 40–55 | Wspólnie zbiera po 10–20 próbek „żywe” i „atak”, uruchamia **Oceń zbiór**. Omawia metryki. | Zapisuje FAR/FRR, formułuje wniosek o ograniczeniach małej próbki. |
| 55–70 | Wprowadza RODO i AI Act: cel, zgoda/podstawa, minimalizacja, retencja, prawa osób. | W grupach analizuje scenariusze z karty 5. |
| 70–82 | Debata: „Czy szkoła powinna używać rozpoznawania twarzy do frekwencji?” | Argumenty „za” i „przeciw”, szukanie kompromisów i zabezpieczeń. |
| 82–90 | Podsumowanie: technologia + prawo + etyka + człowiek. | Zapisuje własną rekomendację dla szkoły. |

## Demonstracja antyspoofingu

1. Otwórz panel → **Bezpieczeństwo → Żywa twarz**.
2. Włącz podgląd w trybie **Antyspoofing**.
3. Pokaż żywą twarz — wynik powinien być wysoki (zielona ramka).
4. Pokaż wydruk lub zdjęcie na ekranie telefonu — obserwuj wynik i powody.
5. Zmień próg suwakiem i sprawdź, kiedy atak przechodzi.
6. Zapisz kilka próbek i uruchom **Oceń zbiór**.

> Pamiętaj: to heurystyka edukacyjna. Dobry ekran, maska albo oświetlenie
> mogą ją oszukać. Nie przedstawiaj jej jako zabezpieczenia drzwi.

## RODO i AI Act — co powiedzieć uczniom

- **Cel:** dane zbieramy tylko po to, żeby nauczyć się rozpoznawania twarzy.
- **Podstawa:** zgoda lub inna podstawa przewidziana prawem; w szkole
  sprawdź regulamin i skonsultuj z administratorem danych.
- **Minimalizacja:** tylko potrzebne zdjęcia, tylko potrzebni uczniowie.
- **Retencja:** ustal termin usunięcia (np. koniec semestru).
- **Prawa osób:** dostęp, poprawianie, usunięcie, wycofanie zgody.
- **Bezpieczeństwo:** brak publikacji zbioru, brak chmury, kontrola dostępu.
- **AI Act:** rozpoznawanie twarzy bywa systemem wysokiego ryzyka; niektóre
  zastosowania są zakazane lub mocno ograniczone. Sprawdź aktualne przepisy
  i nie traktuj tego materiału jako porady prawnej.
- **Nadzór człowieka:** system nie może podejmować ważnych decyzji o uczniu
  bez udziału osoby, która może zakwestionować wynik.

## Pytania do debaty

1. Czy frekwencja biometryczna jest proporcjonalna do celu?
2. Co się stanie, gdy system nie rozpozna osoby z niepełnosprawnością
   wzroku, w okularach albo w chuście?
3. Kto odpowiada za fałszywe odrzucenie?
4. Czy uczniowie mogą odmówić? Jaka jest alternatywa?
5. Jak długo przechowywać wpisy i kto ma do nich dostęp?
6. Czy „skuteczność 99%” wystarcza, jeśli w szkole jest 1000 osób?

## Zadanie domowe

Napisz krótką **politykę użycia** (maks. 1 strona) dla wymyślonego systemu
wejścia do szkoły. Uwzględnij: cel, dane, czas przechowywania, dostęp,
procedurę odwołania i nadzór człowieka.

## Kryteria sukcesu

- uczeń wyjaśnia różnicę między zdjęciem a żywą twarzą,
- wskazuje co najmniej dwie cechy, które może oszukać heurystyka,
- poprawnie interpretuje FAR/FRR w kontekście bezpieczeństwa,
- wymienia zasady prywatności i potrzebę nadzoru człowieka.

## Uwagi organizacyjne

- Nie używaj do demonstracji zdjęć osób bez zgody.
- Jeśli klasa nie chce eksperymentować z własnymi twarzami, użyj zdjęć
  zastępczych lub samej analizy raportu.
- Debata może być emocjonalna. Ustal zasady: mówimy o systemach i danych,
  nie oceniamy osób.
- Na koniec usuń próbki, jeśli nie będą potrzebne na kolejnych zajęciach.

## Powiązania

- Karta pracy: [`../karty_pracy/karta_05_antyspoofing_etyka.md`](../karty_pracy/karta_05_antyspoofing_etyka.md)
- Quiz: [`../quizy/quiz_03_bezpieczenstwo_i_etyka.md`](../quizy/quiz_03_bezpieczenstwo_i_etyka.md)
- Główny README: sekcje „Krok 8” i „Krok 10”.
