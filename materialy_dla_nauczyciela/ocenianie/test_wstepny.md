# Test wstępny — 20 pytań

**Dla nauczyciela:** test mierzy wiedzę **przed** cyklem lekcji. Nie jest
oceną szkolną i nie wymaga komputera. Czas: 15 minut. Uczniowie odpowiadają
na kartach lub w arkuszu; nie pokazuj klucza przed testem końcowym.

**Zasady:** jedna poprawna odpowiedź. Jeśli nie wiesz, zaznacz najlepsze
przybliżenie — „nie wiem” nie jest opcją, bo utrudnia porównanie.

## Pytania

1. Detekcja twarzy odpowiada przede wszystkim na pytanie:
   A. Kto to jest?
   B. Gdzie na obrazie znajduje się twarz?
   C. Kiedy zrobiono zdjęcie?
   D. Czy osoba jest zadowolona?

2. Rozpoznawanie twarzy odpowiada przede wszystkim na pytanie:
   A. Gdzie jest twarz?
   B. Ile jest pikseli?
   C. Kto to jest?
   D. Jaki jest kolor tła?

3. Embedding twarzy to:
   A. wektor liczb opisujący cechy twarzy
   B. plik JPG ze zdjęciem
   C. nazwa kamery
   D. liczba klatek na sekundę

4. Próg decyzyjny służy do:
   A. kompresji zdjęć
   B. rysowania ramek
   C. zapisu logów
   D. porównania podobieństwa z wartością graniczną

5. FAR (False Acceptance Rate) to odsetek:
   A. odrzuconych osób uprawnionych
   B. błędnie zaakceptowanych osób nieuprawnionych
   C. wszystkich zdjęć w zbiorze
   D. błędów kamery

6. FRR (False Rejection Rate) to odsetek:
   A. poprawnych rozpoznań
   B. zaakceptowanych osób nieuprawnionych
   C. błędnie odrzuconych osób uprawnionych
   D. klatek bez twarzy

7. Zbiór treningowy i testowy powinien:
   A. nie zawierać tych samych zdjęć
   B. być dokładnie taki sam
   C. zawierać tylko jedną osobę
   D. mieć tylko jasne zdjęcia

8. Przeuczenie (overfitting) to sytuacja, gdy model:
   A. w ogóle się nie uczy
   B. ma za mało parametrów
   C. nie potrzebuje danych
   D. świetnie działa na treningu, a słabo na nowych danych

9. W klasyfikatorze k-NN klasę wyznacza:
   A. najdalszy sąsiad
   B. losowe zdjęcie
   C. większość najbliższych sąsiadów
   D. największy plik

10. Accuracy 95% na zbiorze, gdzie 95% zdjęć należy do jednej klasy, oznacza:
    A. model jest bezbłędny
    B. wynik może być mylący — trzeba sprawdzić FAR/FRR i macierz pomyłek
    C. nie trzeba już nic sprawdzać
    D. należy zwiększyć próg

11. Macierz pomyłek pokazuje:
    A. które klasy model myli ze sobą
    B. liczbę warstw sieci
    C. rozmiar obrazu
    D. czas treningu

12. XAI (wyjaśnianie decyzji) służy do:
    A. przyspieszania treningu
    B. szyfrowania danych
    C. pokazania, które fragmenty wpłynęły na decyzję
    D. usuwania tła

13. Antyspoofing wykrywa:
    A. czy twarz jest ostra
    B. czy osoba się uśmiecha
    C. czy jest dobre światło
    D. czy przed kamerą jest żywa osoba, a nie zdjęcie lub ekran

14. Aktywny test życia może polegać na:
    A. wpisaniu hasła
    B. mrugnięciu i obrocie głowy
    C. zmianie rozdzielczości
    D. wyłączeniu kamery

15. Bias (obciążenie) modelu to:
    A. losowy szum
    B. zbyt duży plik modelu
    C. gorsze wyniki dla pewnych grup lub warunków
    D. brak karty graficznej

16. Red team w projekcie polega na:
    A. malowaniu twarzy
    B. trenowaniu większej sieci
    C. wyłączaniu kamery
    D. symulowaniu ataków, żeby znaleźć słabości

17. Karta modelu opisuje:
    A. przepis na obiad
    B. przeznaczenie, dane, metryki i ryzyka modelu
    C. listę uczniów
    D. hasła dostępowe

18. Dane osobowe uczniów w projekcie:
    A. wymagają zgody i powinny być usuwane po ćwiczeniu
    B. można publikować na GitHubie
    C. są zawsze anonimowe
    D. można sprzedać

19. Przedział ufności mówi o:
    A. kolorze wykresu
    B. liczbie warstw sieci
    C. pewności, że wynik z próby jest blisko wartości dla całej populacji
    D. szybkości kamery

20. Dwa embeddingi porównujemy najczęściej przez:
    A. dodawanie
    B. dzielenie przez zero
    C. konwersję do PDF
    D. odległość (np. euklidesową) lub podobieństwo kosinusowe

## Klucz odpowiedzi

| Nr | Odpowiedź | Pojęcie |
| --- | --- | --- |
| 1 | B | detekcja a rozpoznawanie |
| 2 | C | detekcja a rozpoznawanie |
| 3 | A | embedding |
| 4 | D | próg decyzyjny |
| 5 | B | FAR |
| 6 | C | FRR |
| 7 | A | podział danych |
| 8 | D | przeuczenie |
| 9 | C | k-NN |
| 10 | B | accuracy i niezbalansowane klasy |
| 11 | A | macierz pomyłek |
| 12 | C | XAI |
| 13 | D | antyspoofing |
| 14 | B | test życia |
| 15 | C | bias |
| 16 | D | red team |
| 17 | B | karta modelu |
| 18 | A | prywatność i zgody |
| 19 | C | przedział ufności |
| 20 | D | metryki podobieństwa |

## Mapa pojęć

| Obszar | Pytania | Efekt kształcenia |
| --- | --- | --- |
| Podstawy | 1–2 | odróżnia detekcję od rozpoznawania |
| Reprezentacja | 3, 20 | rozumie embedding i metryki podobieństwa |
| Decyzja | 4–6 | rozumie próg, FAR i FRR |
| Dane i trening | 7–9 | wie, po co podział danych i czym jest k-NN |
| Ocena | 10–11, 19 | czyta accuracy, macierz pomyłek i niepewność |
| Wyjaśnialność | 12 | wie, po co XAI |
| Bezpieczeństwo | 13–16 | rozumie liveness, antyspoofing, bias, red team |
| Odpowiedzialność | 17–18 | zna kartę modelu i zasady prywatności |

## Punktacja

- 1 punkt za poprawną odpowiedź, maksymalnie 20 punktów.
- Wynik procentowy: `punkty / 20 * 100`.
- Nie odejmuj punktów za błędne odpowiedzi — to test diagnostyczny, nie
  egzamin.
- Wpisz wynik do `arkusz_zbiorczy.csv` w kolumnie `pre_procent`.

## Odpowiedzi dla nauczyciela

Klucz jest w tabeli powyżej. Przy omówieniu zwróć uwagę na pytania 5–6
(FAR/FRR) i 10 (accuracy przy niezbalansowanych klasach) — najczęściej
sprawiają trudność i wracają w laboratoriach.
