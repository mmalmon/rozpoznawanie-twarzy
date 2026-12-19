# Scenariusz 0 — AI wokół nas: bezpieczny start bez kamery (45 min)

**Poziom:** technikum, początek cyklu (przed scenariuszem 1)
**Czas:** 45 minut
**Metody:** rozmowa kierowana, krótka demonstracja na danych syntetycznych, praca w parach, dyskusja, exit ticket
**Materiały:** karta pracy 0 (jeden wydruk A4 na osobę lub parę), tablica/flipchart, opcjonalnie projektor i komputer z Pythonem; opcjonalnie kartki z syntetycznymi „twarzami” przygotowane przez nauczyciela (narysowane kształty: owal, oczy, okulary — bez zdjęć prawdziwych osób)

> **Zasada lekcji:** bez kamery, bez zdjęć uczniów i bez danych osobowych. Nie oceniamy wyglądu, emocji ani „wiarygodności” żadnych osób. Wyniki przykładów z danymi syntetycznymi pokazują mechanizm, a nie skuteczność systemu na prawdziwych ludziach.

## Cele lekcji

Uczeń potrafi:

- własnymi słowami odróżnić **programowanie** („człowiek pisze reguły krok po kroku”) od **uczenia maszynowego** („komputer znajduje reguły w przykładach z etykietami”),
- wyjaśnić różnicę między **detekcją** („gdzie jest twarz?”) a **rozpoznawaniem** („do którego wzorca z treningu jest podobna?”),
- powiedzieć, czym są **dane** i **etykieta** (np. podpis pod przykładem: „z okularami” / „bez okularów”) i dlaczego same dane bez etykiet nie uczą klasyfikacji,
- wskazać, że jeśli przykłady nie są różnorodne, model może działać gorzej dla części przypadków (**bias danych** — uprzedzenie wynikające ze zbioru, a nie „złośliwość” komputera),
- nazwać wynik modelu **niepewnym**: to oszacowanie / podobieństwo, a nie pewna prawda o osobie.

## Materiały i przygotowanie (5 minut przed lekcją)

1. Wydrukuj [kartę pracy 0](../karty_pracy/karta_00_ai_i_dane.md) — jedna strona A4 na ucznia (lub na parę).
2. Przygotuj na tablicy dwie kolumny: **„Człowiek pisze reguły”** i **„Komputer uczy się z przykładów”**.
3. Opcjonalnie: komputer z projektem i uruchomionym Pythonem, bez potrzeby kamery ani internetu. Ćwiczenie z labem `scripts/lab_01_okulary.py` (patrz krok 3) wymaga danych syntetycznych: najpierw `python -m common.sandbox --katalog data/sandbox`, potem `python scripts/lab_01_okulary.py --dane data/sandbox`. Gdy nie ma komputera, użyj wersji papierowej opisanej w planie B.
4. Nie włączaj kamery i nie zbieraj żadnych zdjęć na tej lekcji.

## Przebieg

| Czas | Nauczyciel | Uczeń |
| --- | --- | --- |
| 0–10 min — wprowadzenie | Pyta: „Gdzie dziś spotkaliście AI?” (podpowiedzi na telefonie, poprawianie zdjęć, polecenia). Dopowiada rozróżnienie: programowanie = człowiek pisze reguły, np. „jeśli piksel jest jasny, zapisz 1”; uczenie maszynowe = człowiek daje przykłady z etykietami, a regułę dopasowuje algorytm. Wprowadza słowa: **detekcja** (znajdź twarz na obrazie) vs **rozpoznawanie** (porównaj z nauczonymi wzorcami i zdecyduj). | Podaje przykłady AI z życia. Zapisuje w karcie 0 różnicę programowanie / uczenie oraz detekcja / rozpoznawanie. |
| 10–25 min — demo na danych syntetycznych | Pokazuje **wymyślone** przykłady, bez prawdziwych twarzy. Wariant z projektorem: prosta tabela punktów — każdy „przykład” to dwie liczby (np. szerokość przerwy między oczami, odległość oczu od ust) i etykieta klasy A/B. Między punktami rysuje granicę decyzyjną „na oko”. Potem usuwa część przykładów (np. wszystkie z „okularami”) i pokazuje, jak granica się przesuwa, a część nowych punktów klasyfikuje błędnie. Wariant papierowy: rozdaje kartki z narysowanymi owalami (z okularami / bez, prosto / bokiem) jako „przykładami treningowymi”. Podkreśla: to tylko rysunek / liczby wymyślone do nauki, nie dowód skuteczności. | W parach: dla 2–3 nowych punktów / rysunków zgaduje etykietę „na oko” i zapisuje w karcie, które przykłady były potrzebne, żeby zgadywanie miało sens. Notuje obserwację: gdy zabraknie jednego rodzaju przykładów, pojawiają się błędy. |
| 25–35 min — ćwiczenie z labem | **Wariant z komputerem:** uruchamia `python -m common.sandbox --katalog data/sandbox`, a następnie `python scripts/lab_01_okulary.py --dane data/sandbox`. Uczniowie czytają krótkie podsumowanie w konsoli: jak zmienia się wynik dla przykładów „z okularami” i „bez okularów” w danych syntetycznych. Zadaje pytania z karty 0 cz. B. **Wariant papierowy (bez komputera):** pary dostają tabelę z karty 0 i samodzielnie „przepuszczają” punkty przez regułę z demo. W obu wariantach: żadnych zdjęć, żadnej kamery, tylko dane syntetyczne. | Uruchamia (we wskazanym wariancie) albo wypełnia tabelę na papierze. W karcie 0 zapisuje wynik dla przykładów z okularami i bez okularów oraz jedną obserwację o błędzie. |
| 35–40 min — dyskusja | Prowadzi krótką dyskusję pytaniami kluczowymi (poniżej), ze szczególnym naciskiem na bias i niepewność: „Co, jeśli w treningu były tylko zdjęcia bez okularów?”. Dopowiada zdanie o RODO i AI Act prostym językiem: twarz i głos to dane osobowe, więc potrzebna jest podstawa / zgoda, cel i termin usunięcia; systemy biometryczne podlegają szczególnym zasadom i człowiek musi mieć możliwość odwołania. | Odpowiada ustnie, w karcie 0 dopisuje wniosek jednym zdaniem. |
| 40–45 min — exit ticket | Rozdaje / wskazuje exit ticket na dole karty 0. Zbiera karty lub zdjęcia kart tylko wtedy, gdy szkoła tak ustala — karta 0 nie zawiera danych osobowych poza imieniem ucznia, więc nie wymaga zgody biometrycznej. | Dokończa zdanie: „Detekcja pyta …, a rozpoznawanie pyta …” oraz „Gdyby trening zawierał tylko przykłady bez okularów, to …”. |

## Pytania kluczowe

1. Czym różni się programowanie reguł od uczenia się z przykładów?
2. Co odpowiada detekcja, a co rozpoznawanie? Czy da się rozpoznać kogoś, kogo najpierw nie wykryto?
3. Po co przykładowi potrzebna jest etykieta? Co się stanie, gdy etykietę pomylimy?
4. Dlaczego model wyuczony tylko na jednym rodzaju przykładów (np. bez okularów, tylko prosto) myli się częściej w innych warunkach? (inaczej: bias / brak różnorodności danych)
5. Czy wynik „podobieństwo 0,8” znaczy „na pewno ta osoba”? Co jeszcze może decydować o błędzie?
6. Dlaczego na tej lekcji używamy rysunków / liczb, a nie zdjęć uczniów? (RODO, zgoda, minimalizacja danych)

## Przykładowe rozwiązanie (dla nauczyciela)

- **Programowanie vs uczenie:** w programowaniu człowiek sam pisze reguły; w uczeniu maszynowym człowiek dostarcza przykłady z etykietami, a algorytm dobiera regułę (np. granicę między punktami klasy A i B).
- **Detekcja vs rozpoznawanie:** detekcja znajduje obszar twarzy; rozpoznawanie porównuje wyciętą twarz z wzorcami z treningu i wybiera najlepszego kandydata albo odpowiada „nieznana osoba”.
- **Bias:** jeśli w treningu nie ma przykładów z okularami, punkty z okularami leżą dalej od wyuczonej granicy i częściej dostają złą etykietę. To efekt danych, nie „intencji” modelu.
- **Exit ticket — oczekiwana treść:** „Detekcja pyta, **gdzie jest twarz**; rozpoznawanie pyta, **do którego znanego wzorca jest podobna**. Gdyby trening zawierał tylko przykłady bez okularów, przykłady z okularami byłyby częściej błędnie klasyfikowane, bo model nie nauczył się tej odmiany.”

## Kryteria sukcesu

- uczeń własnymi słowami rozróżnia programowanie od uczenia maszynowego,
- poprawnie używa par: detekcja / rozpoznawanie oraz dane / etykieta,
- wskazuje co najmniej jeden skutek braku różnorodności danych (np. okulary) i nazywa go uproszczeniem „bias”,
- rozumie, że wynik modelu jest niepewny i że dane syntetyczne nie dowodzą skuteczności na prawdziwych ludziach,
- exit ticket dokończony sensownie (niekoniecznie tymi samymi słowami co przykład).

## Plan B

### Brak komputera

Cała lekcja działa na papierze: demo z kroków 2–3 zastępujesz rysunkami nauczyciela (owale z okularami / bez) i tabelą punktów z karty 0. Pary „klasyfikują” nowe punkty regułą wyrysowaną na tablicy. Nie potrzebujesz żadnego pliku z repozytorium.

### Brak GPU

Nieistotne na tej lekcji — nic nie trenujemy i nie liczymy embeddingów. Demo jest rysunkowe / liczbowe na CPU lub na papierze. Jeśli później wracasz do treningu modelu, patrz scenariusze awaryjne w pakiecie.

### Brak internetu

Nieistotne — wszystkie materiały tej lekcji są lokalne (karta pracy, tablica). Nie pobieraj modeli ani bibliotek na tej lekcji.

### Brak projektora

Demo prowadzisz na tablicy: rysujesz punkty A/B i przesuwasz granicę decyzyjną, usuwając z tablicy przykłady jednego rodzaju. Uczniowie pracują na karcie 0.

### Klasa sceptyczna / „po co nam to bez prawdziwych zdjęć”

Powiedz wprost: prawdziwe zdjęcia to dane osobowe i wymagają zgody, celu oraz terminu usunięcia (RODO). Na pierwszej lekcji ćwiczymy pojęcia na bezpiecznych danych syntetycznych; prawdziwe — i tylko za zgodą — pojawią się dopiero w kolejnych scenariuszach.

## Ograniczenia i niepewność (do wypowiedzenia wprost)

- Przykład z punktami i rysunkami **nie jest prawdziwym systemem rozpoznawania twarzy**. Pokazuje tylko jedną ideę: granicę decyzyjną i wpływ brakujących przykładów.
- Liczby z labu `scripts/lab_01_okulary.py` dotyczą wyłącznie danych syntetycznych wygenerowanych przez ten lab. Nie wolno z nich wnioskować o skuteczności na zdjęciach prawdziwych osób.
- Słowo „bias” w tej lekcji znaczy tylko „skutek nieróżnorodnych danych”. Pełna analiza nierównego działania systemów (np. między grupami ludzi) wymaga osobnych danych, metryk w podgrupach i dyskusji — to temat kolejnych lekcji, nie tej.

## Powiązania

- Karta pracy: [`../karty_pracy/karta_00_ai_i_dane.md`](../karty_pracy/karta_00_ai_i_dane.md)
- Quiz do wykorzystania jako powtórzenie po lekcji: [`../quizy/quiz_01_podstawy.md`](../quizy/quiz_01_podstawy.md), klucz: [`../quizy/klucz_odpowiedzi.md`](../quizy/klucz_odpowiedzi.md)
- Następny krok: [`01_detekcja_i_rozpoznawanie_45min.md`](01_detekcja_i_rozpoznawanie_45min.md)
- Słownik: [`../materialy/slownik_pojec.md`](../materialy/slownik_pojec.md)
