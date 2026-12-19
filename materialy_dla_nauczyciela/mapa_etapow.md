# Mapa etapów projektu

Tabela pomaga dobrać materiał do lekcji. „Etap” odpowiada kolejnym krokom
w głównym `README.md`; „Skrypt / panel” pokazuje, co uruchomić.

| Etap | Skrypt / panel | Co uczeń widzi | Najważniejsze pojęcia | Scenariusz | Karta |
| --- | --- | --- | --- | --- | --- |
| Wprowadzenie — bezpieczny start (bez kamery) | lab syntetyczny `scripts/lab_01_okulary.py` (po wygenerowaniu danych: `python -m common.sandbox --katalog data/sandbox`) albo wersja papierowa z karty 0 | Rysunki / punkty syntetyczne, tabela „z okularami / bez okularów”, granica decyzyjna na tablicy | AI vs programowanie, detekcja vs rozpoznawanie, dane i etykieta, bias danych, niepewność wyniku | 0 | 00 |
| 0. Detekcja | `00_test_detekcji.py`, panel → Detekcja | Ramki wokół twarzy, FPS, liczba twarzy | detekcja, cechy Haara, sieć YuNet, próg pewności | 1 | 1 |
| 1. Zbieranie danych | `01_zbieranie_danych.py`, panel → Dodaj twarz | Zapis wyciętych twarzy 224×224 | dane treningowe, wizerunek, różnorodność, zgoda | 2 | 2 |
| 2. Podział danych | `02_podzial_danych.py`, panel → Trening | Foldery `train`, `val`, `test` | zbiór treningowy, walidacyjny, testowy, losowość | 2 | 2 |
| 3. Trening / wzorce | `03_trenowanie_modelu.py`, panel → Trening | Embeddingi, kalibracja progu, log | embedding, prototyp, próg podobieństwa, kalibracja | 2 | 2 |
| 4. Rozpoznawanie | `04_rozpoznawanie_na_zywo.py`, panel → Rozpoznawanie | Imię, podobieństwo, „Nieznana osoba” | klasyfikacja, próg decyzyjny, fałszywe dopasowanie | 1, 3 | 1, 3 |
| 5. Ewaluacja | `07_ewaluacja.py`, panel → Ewaluacja | Accuracy, FAR/FRR, EER, AUC, macierz pomyłek, CI | metryki, macierz pomyłek, przedział ufności, bootstrap | 3 | 3 |
| 6. Eksperymenty | `08_eksperymenty.py`, panel → Eksperymenty | Wpływ liczby zdjęć, jasności, `k` w k-NN i progu | zmienna, warunek, porównanie, wykres | 3 | 3 |
| 7. Test trudny | `09_test_trudny.py`, panel → Test trudny | Wynik na zdjęciach z innych warunków | zbiór testowy, generalizacja, overfitting | 3 | 3 |
| 8. Rejestr | `10_rejestr_obecnosci.py`, panel → Frekwencja | Obecni/nieobecni, czas, eksport CSV | dane osobowe, retencja, minimalizacja, cel | 4 | 5 |
| 9. XAI | `11_wyjasnij.py`, panel → Rozpoznawanie → XAI | Najbliższe wzorce, mapa okluzji | wyjaśnialność, prototyp, okluzja, korelacja vs przyczynowość | 3 | 4 |
| 10. Antyspoofing | `12_antyspoofing.py`, panel → Żywa twarz | Wynik „życia”, ostreść, piki FFT, FAR/FRR | atak prezentacyjny, liveness, moiré, heurystyka | 4 | 5 |
| 11. Aktywny test życia | `13_aktywny_test_zycia.py`, panel → Test życia | Etapy: kalibracja → mrugnij → obróć, EAR i obrót, decyzja łączna | landmarki, EAR, maszyna stanów, wyzwanie aktywne, obrona wielosygnałowa | 4 | 5 |
| 12. Uczony antyspoofing | `14_uczony_antyspoofing.py`, panel → Żywa twarz → Model uczony | Trening, metryki na teście, wagi cech, porównanie z heurystyką | uczenie nadzorowane, podział grup, walidacja/test, augmentacja, overfitting, regresja logistyczna | 3 | 3 |
| 13. Fuzja metod | `15_fuzja_zycia.py`, panel → Żywa twarz → Fuzja | Waga heurystyki i modelu, próg, korelacja, porównanie reguł | fuzja sygnałów, kalibracja na walidacji, korelacja, kompromis FAR/FRR | 3 | 3 |
| 14. Kontrola dostępu | `16_kontrola_dostepu.py`, panel → Kontrola dostępu | Decyzja dostęp/odmowa, polityka, audyt decyzji | obrona wielosygnałowa, polityka decyzyjna, audyt, minimalizacja danych | 4 | 5 |
| 15. Test odporności | `17_odpornosc.py`, panel → Test odporności | Spadek accuracy/FAR/FRR przy ciemności, rozmyciu, JPEG, szumie | zniekształcenie, stres-test, wrażliwość, uogólnianie, syntetyczne dane | 3 | 3 |
| 16. Karta modelu i audyt AI | `18_karta_modelu.py`, panel → Karta modelu | Gotowość dokumentacyjna, metryki z raportów, ryzyka, checklista, wnioski i rekomendacje | karta modelu, odpowiedzialne AI, ryzyko, prywatność, ograniczenia, procedura odwoławcza | 5 | 6 |

## Ścieżki pracy

### Ścieżka bezpiecznego startu (1 lekcja, bez kamery i bez danych osobowych)

Scenariusz 0 (45 min) → scenariusz 1.

Cel: wprowadzić pojęcia (AI vs programowanie, detekcja vs rozpoznawanie, dane i etykieta, bias) na danych syntetycznych, zanim pojawi się kamera. Ćwiczenie z labem `scripts/lab_01_okulary.py` dotyczy wyłącznie danych syntetycznych wygenerowanych przez `python -m common.sandbox`; karta 0 zawiera też równoważną wersję papierową (tabela „z okularami / bez okularów”). Karta: [`karty_pracy/karta_00_ai_i_dane.md`](karty_pracy/karta_00_ai_i_dane.md).

### Ścieżka minimalna (1–2 lekcje)

`0 → 1 → 2 → 3 → 4` oraz pokaz `10` i `11` jako ciekawostkę.

Cel: zrozumieć, że system „widzi” twarz, ale nie „rozumie” człowieka.
Nie wchodzimy w metryki ani trening na dużą skalę.

### Ścieżka pełna (4 lekcje)

`0 → 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8 → 9 → 10 → 11 → 12 → 13 → 14 → 15 → 16`.

Cel: przejść cały cykl uczenia maszynowego i zakończyć dyskusją o
bezpieczeństwie, prywatności i etyce.

### Ścieżka projektowa (semestr)

Uczniowie w grupach:

1. wybierają pytanie badawcze (np. „czy okulary pogarszają rozpoznawanie?”),
2. zbierają dane i dzielą je,
3. trenują model,
4. porównują co najmniej dwa warianty,
5. liczą metryki i przedziały ufności,
6. opisują ograniczenia i ryzyka,
7. prezentują wynik klasie.

Ocena: [`ocenianie/rubryka_oceny.md`](ocenianie/rubryka_oceny.md).

## Co warto podkreślić na każdym etapie

- **Dane ≠ rzeczywistość.** Zbiór zdjęć to tylko próbka świata.
- **Model optymalizuje to, czego go nauczono.** Złe dane = złe wyniki.
- **Metryka to nie cała prawda.** Accuracy przy niezbalansowanych klasach
  bywa mylące.
- **Próg to decyzja człowieka.** Zmiana progu zmienia kompromis FAR/FRR.
- **Wyjaśnienie nie jest dowodem.** XAI pokazuje korelacje, nie przyczyny.
- **Bezpieczeństwo to proces.** Antyspoofing to jeden z wielu elementów.

## Testy jako element projektu

Etapy 0–15 pokazują działanie systemu. Warto pokazać uczniom także zaplecze
inżynierskie: testy automatyczne w `tests/` i CI w
`.github/workflows/testy.yml`. To dobry moment, by porozmawiać o tym, że
„działa u mnie” to za mało — kod powinien działać również po zmianie i na
innym komputerze. Uruchomienie:

```powershell
pip install -r requirements-dev.txt
python -m pytest
```

Opis testów i CI znajduje się w głównym
[`README.md`](../README.md#testy-automatyczne-i-ci).
