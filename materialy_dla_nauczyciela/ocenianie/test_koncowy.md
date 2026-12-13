# Test końcowy — 20 pytań

**Dla nauczyciela:** test mierzy wiedzę **po** cyklu lekcji. Zakres pojęć jest
taki sam jak w teście wstępnym, ale pytania są inne i bardziej sytuacyjne.
Czas: 15 minut. Nie pokazuj klucza przed zakończeniem testu.

**Zasady:** jedna poprawna odpowiedź. Test nie jest oceną osoby — służy do
sprawdzenia, czy materiał zadziałał.

## Pytania

1. Kamera narysowała prostokąt wokół twarzy. To wynik etapu:
   A. rozpoznawania
   B. treningu
   C. detekcji
   D. kompresji

2. System wyświetla „to Jan”. Na jakiej podstawie podjął decyzję?
   A. porównał embedding twarzy z wzorcami w bazie
   B. rozpoznał kolor koszulki
   C. sprawdził rozmiar pliku
   D. odczytał datę zdjęcia

3. Embedding twarzy to:
   A. obraz 224 × 224 piksele
   B. lista pikseli w kolejności
   C. wektor liczb opisujący cechy twarzy
   D. nazwa pliku z modelem

4. Obniżenie progu decyzyjnego zwykle:
   A. zmniejsza FAR i zwiększa FRR
   B. zwiększa FAR i zmniejsza FRR
   C. nie zmienia niczego
   D. wyłącza model

5. Model odrzucił uprawnioną osobę. To błąd typu:
   A. FAR
   B. accuracy
   C. AUC
   D. FRR

6. Model wpuścił osobę nieuprawnioną. To błąd typu:
   A. FAR
   B. FRR
   C. precision
   D. recall

7. Zdjęcia tej samej osoby trafiły do treningu i testu. To problem, bo:
   A. model jest za mały
   B. kamera się psuje
   C. wynik jest zawyżony przez przeciek danych
   D. brakuje karty graficznej

8. Model ma 100% na treningu i 60% na teście. To objaw:
   A. niedouczenia
   B. braku kamery
   C. złego koloru tła
   D. przeuczenia

9. W k-NN z `k = 1` decyzję podejmuje:
   A. najbliższy sąsiad
   B. najdalszy sąsiad
   C. średnia wszystkich zdjęć
   D. losowanie

10. Przy niezbalansowanych klasach warto raportować:
    A. tylko accuracy
    B. FAR/FRR, precision/recall i macierz pomyłek
    C. czas treningu
    D. rozmiar pliku modelu

11. Mapa cieplna XAI pokazuje:
    A. gdzie model „patrzy” przy podejmowaniu decyzji
    B. temperaturę procesora
    C. liczbę zdjęć w zbiorze
    D. wartość progu

12. Zdjęcie twarzy pokazane na ekranie telefonu powinno zostać:
    A. zaakceptowane
    B. rozmazane
    C. odrzucone przez antyspoofing
    D. zapisane jako nowa osoba

13. Aktywny test życia wymaga od użytkownika:
    A. wpisania hasła
    B. wykonania gestów lub ruchów głowy
    C. zmiany kamery
    D. restartu komputera

14. Gorsza skuteczność modelu dla osób w okularach to przykład:
    A. przeuczenia
    B. błędu kamery
    C. braku prądu
    D. biasu (obciążenia)

15. Celem red teamu jest:
    A. znalezienie słabości modelu przed atakującym
    B. pochwalenie modelu
    C. zwiększenie pamięci RAM
    D. usunięcie wszystkich danych

16. Karta modelu powinna zawierać:
    A. tylko wynik accuracy
    B. przeznaczenie, ograniczenia, dane, metryki i ryzyka
    C. hasła administratora
    D. listę uczniów
17. Zgoda na przetwarzanie wizerunku:
    A. jest zawsze domyślna
    B. nie dotyczy szkoły
    C. musi być świadoma i dobrowolna
    D. wystarczy zgoda kolegi z klasy

18. Po ćwiczeniu z prawdziwymi twarzami należy:
    A. zostawić dane „na przyszłość”
    B. usunąć dane i sprawdzić także katalogi XAI oraz ewaluacji
    C. opublikować je na GitHubie
    D. wysłać je e-mailem

19. Przedział ufności przy 10 osobach będzie:
    A. szeroki
    B. wąski
    C. zerowy
    D. ujemny

20. Próg decyzyjny wybieramy:
    A. losowo
    B. zawsze 0,5
    C. według koloru interfejsu
    D. na podstawie kosztu błędów FAR i FRR

## Klucz odpowiedzi

| Nr | Odpowiedź | Pojęcie |
| --- | --- | --- |
| 1 | C | detekcja a rozpoznawanie |
| 2 | A | rozpoznawanie i embedding |
| 3 | C | embedding |
| 4 | B | próg decyzyjny |
| 5 | D | FRR |
| 6 | A | FAR |
| 7 | C | przeciek danych |
| 8 | D | przeuczenie |
| 9 | A | k-NN |
| 10 | B | metryki przy niezbalansowaniu |
| 11 | A | XAI |
| 12 | C | antyspoofing |
| 13 | B | test życia |
| 14 | D | bias |
| 15 | A | red team |
| 16 | B | karta modelu |
| 17 | C | zgody |
| 18 | B | retencja danych |
| 19 | A | przedział ufności |
| 20 | D | wybór progu |

## Mapa pojęć

| Obszar | Pytania | Efekt kształcenia |
| --- | --- | --- |
| Podstawy | 1–2 | rozpoznaje etap detekcji i rozpoznawania |
| Reprezentacja | 3 | rozumie embedding |
| Decyzja | 4–6 | przewiduje skutki progu i rozróżnia FAR/FRR |
| Dane i trening | 7–9 | rozpoznaje przeciek danych, przeuczenie i k-NN |
| Ocena | 10, 19 | dobiera metryki i rozumie niepewność |
| Wyjaśnialność | 11 | interpretuje mapę cieplną |
| Bezpieczeństwo | 12–15 | rozumie liveness, antyspoofing, bias i red team |
| Odpowiedzialność | 16–18, 20 | zna kartę modelu, zgody, retencję i wybór progu |

## Punktacja i porównanie

- 1 punkt za poprawną odpowiedź, maksymalnie 20 punktów.
- Wynik procentowy: `punkty / 20 * 100`.
- Wpisz wynik do `arkusz_zbiorczy.csv` w kolumnie `post_procent`.
- Porównuj **ten sam zakres pojęć**, nie identyczne pytania. Jeśli uczeń
  poprawił pytanie 5–6 lub 10 względem testu wstępnego, to konkretny sygnał,
  że laboratoria zadziałały.
- Przy omówieniu nie podawaj nazwisk ani wyników pojedynczych osób na forum
  klasy.

## Co zrobić z wynikami

1. Wpisz wyniki do CSV i uruchom:

   ```powershell
   python -m projekt pilotaz --csv arkusz_zbiorczy.csv
   ```

2. Odczytaj średni przyrost, medianę i odsetek uczniów z przyrostem
   co najmniej 30 p.p.
3. Wnioski i poprawki opisz według szablonu w `docs/PILOTAZ.md`.
