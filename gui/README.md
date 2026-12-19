# GUI — panel desktopowy w stylu AdminLTE

Interfejs projektu to **natywne okno systemowe** z wnętrzem zrobionym w
HTML/CSS/JS (Bootstrap 5, wygląd inspirowany AdminLTE). Nie jest to aplikacja
przeglądarkowa: okno otwiera `pywebview`, a cały serwer działa lokalnie i
wyłącznie na `127.0.0.1`.

## Wymagania

Zależności instalujesz z głównego pliku projektu:

```bash
pip install -r requirements.txt
```

Panel używa `pywebview`, który na Windows korzysta z **WebView2** (jest
dołączony do Windows 10/11). Jeśli okno się nie otwiera, doinstaluj
[WebView2 Runtime](https://developer.microsoft.com/microsoft-edge/webview2/)
albo użyj awaryjnego GUI w Tkinterze (patrz niżej). `tkinter` jest częścią
standardowej biblioteki Pythona — nie instaluj go przez pip.

## Użycie

Najprościej: **dwuklik na `Uruchom panel.bat`** w głównym folderze projektu.
Plik sam wybiera Pythona z `.venv` (albo `py`/`python` z PATH), uruchamia
`gui/main.py` i przy błędzie zatrzymuje okno z komunikatem.

To samo z terminala:

```bash
python gui/main.py
```

Awaryjnie (starszy panel Tkinter, tylko detekcja):

```bash
python gui/tkinter_app.py
```

## Funkcje

Panel prowadzi cały proces — nie trzeba już przełączać się do konsoli:

| Zakładka | Co robi |
| --- | --- |
| **Zacznij tutaj** | Domyślny ekran startowy, który nie uruchamia kamery. Cztery karty prowadzą do Sandboxu, Quizu, Laboratoriów 1–6 i Panelu nauczyciela (raport obecności). Starsze zakładki są dostępne po rozwinięciu **Pełny panel (tryb ekspercki)**. |
| **Laboratoria 1–6** | Sześć krótkich ćwiczeń bez kamery i bez danych osobowych. Każda karta opisuje laboratorium i otwiera widok, w którym można je wykonać (Sandbox, próg decyzyjny, embeddingi, quiz, porównanie modeli, odporność). |
| **Detekcja na żywo** | Ramki wokół twarzy, procent pewności, FPS, liczba twarzy. Wybór kamery, progu i minimalnej proporcji twarzy. |
| **Rozpoznawanie** | Wczytuje `models/wzorce_osob.json` w tle i pokazuje imię + podobieństwo. Karta **Wynik rozpoznawania** pokazuje TOP-3 kandydatów: paski podobieństwa i znacznik progu. Karta **Wyjaśnienie decyzji (XAI)** pokazuje najbliższe wzorce treningowe i mapę okluzji dla wybranej twarzy. Suwak **Korekta progu** (jak `--korekta-progu` w `04`). Przełącznik **Wykrywanie emocji** (domyślnie OFF). |
| **Dodaj twarz** | Zapisuje wycięte twarze 224×224 do `data/raw/<osoba>/` co ok. 0,3 s, z licznikiem i celem. Działa jak automatyczny tryb `01_zbieranie_danych.py`. Przełącznik **Zapisz jako test trudny** kieruje zdjęcia do `data/raw_test/<osoba>/` (osobny zbiór do kroku 7). |
| **Sandbox** | Generuje **syntetyczne twarze** (bez osób rzeczywistych) do `data/sandbox/` i uruchamia lab 01 „czy model widzi okulary?”. Bez kamery i bez danych osobowych; pokazuje accuracy, precision/recall/F1 i macierz pomyłek. |
| **Quiz** | Cztery interaktywne zestawy pytań z natychmiastowym wyjaśnieniem, wynikiem, opcjonalnym identyfikatorem i eksportem CSV. Bez danych osobowych. |
| **Trening** | Uruchamia `02_podzial_danych.py` (train/val/test), a potem `03_trenowanie_modelu.py --postep` w osobnym procesie. Pasek postępu, etap, log i przycisk **Przerwij**. |
| **Ewaluacja** | Uruchamia `07_ewaluacja.py --postep` w osobnym procesie. Pokazuje accuracy, FAR/FRR, EER, AUC, **95% przedziały ufności**, metryki na osobę, porównanie metod, wykresy PNG i galerię pomyłek. |
| **Eksperymenty** | Uruchamia `08_eksperymenty.py --postep` w osobnym procesie. Pokazuje wpływ liczby zdjęć, jasności, `k` w k-NN i progu decyzyjnego: tabelę wyników (z kolumną CI accuracy), cztery wykresy i automatyczne wnioski. |
| **Dziennik eksperymentów** | Czyta lokalny katalog `wyniki/runs/`: lista zapisanych runów (ID, czas, nazwa, metryki, commit), szczegóły konfiguracji i metryk, podgląd artefaktów (PNG/JSON) oraz porównanie metryk 2-6 runów w jednej tabeli. Bez kamery i bez danych osobowych. |
| **Porównanie modeli** | Trenuje na tych samych syntetycznych twarzach trzy metody: regresję logistyczną, 1-NN i małą sieć MLP. Pokazuje accuracy, F1 macro, FAR/FRR przy wybranym progu oraz trzy macierze pomyłek obok siebie. Próg zmienia się suwakiem; bez kamery i bez danych osobowych. |
| **Test trudny** | Uruchamia `09_test_trudny.py --postep --folder data/raw_test`. Pokazuje wynik na zdjęciach z innych warunków, porównanie z łatwym testem z `07`, metryki na osobę, CI i wykresy. |
| **Test odporności** | Uruchamia `17_odpornosc.py --postep`. Nakłada na zdjęcia testowe ciemność, jasność, rozmycie, JPEG, szum, niską rozdzielczość, obrót i przycięty kadr. Pokazuje accuracy/FAR/FRR/EER/AUC, spadek względem oryginału, opcjonalny test życia, wnioski i wykresy. |
| **Karta modelu** | Uruchamia `18_karta_modelu.py --postep`. Zbiera raporty 07–17 w jeden dokument: przeznaczenie, dane, metryki, ryzyka, checklistę odpowiedzialnego AI, wnioski i rekomendacje. Pokazuje gotowość dokumentacyjną, tabelę źródeł (w tym oznaczenia demo i braki), wykres gotowości oraz podgląd/pobranie Markdown. |
| **Żywa twarz** | Tryb **Antyspoofing**: ocenia na żywo, czy twarz wygląda na prawdziwą (`wynik`, ramka zielona/czerwona), pozwala wybrać **heurystykę**, **model uczony** albo **fuzję**, zapisywać próbki do `data/liveness/zywe` i `data/liveness/atak`, zmieniać próg, trenować model (na próbkach lub demo), kalibrować fuzję i oceniać cały zbiór (FAR/FRR/EER/AUC, wykresy, tabela progów). |
| **Test życia** | Tryb **Test życia**: aktywny test z MediaPipe Face Landmarker — kalibracja, mrugnięcie i obrót głowy. Panel pokazuje polecenie, postęp, EAR, obrót, ocenę pasywną i decyzję łączną oraz pozwala zacząć od nowa. |
| **Kontrola dostępu** | Tryb **Kontrola**: rozpoznaje osoby i ocenia życie, a potem podejmuje **jedną decyzję** (dostęp / odmowa) dla każdej twarzy. Karta **Decyzja na żywo** pokazuje status, osobę, podobieństwo i wynik życia. Panel pozwala wybrać metodę oceny życia, włączyć/wyłączyć wymaganie żywej twarzy, ustawić progi, zapisać politykę oraz przeglądać i czyścić audyt decyzji. |
| **Baza twarzy** | Miniatury, liczba zdjęć, usuwanie osoby (opcjonalnie z ponownym treningiem). |
| **Frekwencja** | Rejestr rozpoznań w SQLite (`data/rejestr/rejestr.db`): obecni i nieobecni wybranego dnia, pierwsze/ostatnie pojawienie się, liczba rozpoznań, ostatnie wpisy, ręczne dopisywanie obecności, eksport CSV, przełącznik zapisu oraz czyszczenie dnia/całego rejestru. |
| **O projekcie** | Krótka instrukcja i uwagi o prywatności / AI Act. |

Dodatkowo:

- lista wykrytych kamer i przycisk odświeżenia (skanowanie w tle),
- start/stop podglądu z poprawnym zwalnianiem kamery,
- statusy i komunikaty błędów w postaci toastów,
- po udanym treningu silnik **przeładowuje wzorce bez restartu** panelu,
- TOP-3 kandydatów w rozpoznawaniu (bez zmiany logiki decyzyjnej `04`),
- XAI na żądanie: najbliższe wzorce, mapa okluzji i zapis wizualizacji,
- antyspoofing na żywo (tryb **Antyspoofing**), zbieranie próbek, wybór metody
  (heurystyka / model uczony / fuzja), trening modelu, kalibracja fuzji i
  ocena zbioru z metrykami
  FAR/FRR/EER/AUC,
- aktywny test życia (tryb **Test życia**): mrugnięcie + obrót głowy
  z MediaPipe, połączone z oceną pasywną w jedną decyzję,
- kontrola dostępu (tryb **Kontrola**): rozpoznanie + życie = jedna decyzja
  i osobny audyt SQLite, z polityką decyzyjną i cooldownem zapisu,
- test odporności: syntetyczne zniekształcenia zdjęć testowych i tabela
  spadku accuracy/FAR/FRR.

## Ekran startowy i tryb ekspercki

Panel otwiera się na widoku **Zacznij tutaj** (`data-view="start"`), który
nie dotyka kamery:

- lista kamer jest pobierana dopiero po wejściu w widok wymagający kamery
  (`/api/kamery` uruchamia skanowanie urządzeń),
- górna belka pokazuje tytuł i podtytuł wybranego widoku,
- aktywne jest tylko „Zacznij tutaj”, dopóki uczeń nie wybierze czegoś innego.

Cztery karty startowe prowadzą do:

| Karta | Widok docelowy |
| --- | --- |
| Bezpieczny start (sandbox) | Sandbox |
| Quiz | Quiz |
| Laboratoria 1–6 | Laboratoria |
| Panel nauczyciela | Frekwencja (raport obecności i CSV) |

Nawigacja główna ma dwie warstwy:

- **zawsze widoczne:** „Zacznij tutaj” oraz skróty z grupy „Nauka”
  (Sandbox, Próg decyzyjny, Quiz, Laboratoria 1–6),
- **tryb ekspercki:** przycisk **Pełny panel (tryb ekspercki)** rozwija
  grupę `#navEkspercka` z kamerą, bezpieczeństwem (żywa twarz, test życia,
  kontrola dostępu), modelem (trening, ewaluacja, eksperymenty, dziennik,
  porównanie, test trudny, odporność, karta modelu, baza), frekwencją oraz
  pomocą (o projekcie, wykryte kamery).

Przycisk przełącznika ustawia `aria-expanded` i `aria-controls`, a chevron
obraca się o 180°. Stan ekspercki nie jest zapisywany między uruchomieniami.

## Sandbox (dane syntetyczne)

Zakładka **Sandbox** jest przeznaczona dla pierwszej lekcji bez kamery i bez
zgód. Pozwala:

- wygenerować syntetyczne twarze (`common/sandbox.py`) z parametrami:
  liczba osób, zdjęć na osobę, seed i rozmiar,
- uruchomić `scripts/lab_01_okulary.py` bezpośrednio z panelu,
- uruchomić `scripts/lab_03_embeddingi.py` (PCA/t-SNE) i zobaczyć
  przestrzeń cech z podświetlonymi pomyłkami 1-NN,
- zobaczyć accuracy, precision/recall/F1, macierz pomyłek i PNG.

Dane trafiają wyłącznie do `data/sandbox/` (ignorowane przez Git). Panel nie
dotyka `data/raw`, `data/processed` ani `models/`. Wynik dotyczy rysunków,
a nie prawdziwych osób — to laboratorium pojęć, nie dowód skuteczności.

Endpointy:

```text
GET  /api/sandbox/status          stan danych i ostatnie raporty
POST /api/sandbox/generuj         wygeneruj dane (JSON: osoby, zdjec_na_osobe, seed, rozmiar)
POST /api/sandbox/lab             uruchom lab 01
GET  /api/sandbox/macierz.png     macierz pomyłek lab 01
POST /api/sandbox/lab3            uruchom lab 03 (PCA/t-SNE)
GET  /api/sandbox/embeddingi.png  wizualizacja cech lab 03
```

## Próg decyzyjny (FAR/FRR)

Zakładka **Próg decyzyjny** to symulacja edukacyjna dwóch populacji
podobieństw: „swoi” i „obcy”. Suwak progu i suwak separacji pokazują na
żywo FAR, FRR, accuracy, EER, histogram i tabelę TP/FP/TN/FN.

Endpoint:

```text
GET /api/prog/symulacja?prog=0.6&separacja=1.0&seed=42
```

To celowo symulacja, a nie wynik prawdziwego modelu — pozwala ćwiczyć
kompromis FAR/FRR bez danych osobowych i bez treningu.

## Quiz

Zakładka **Quiz** zawiera cztery zestawy pytań:

- Podstawy,
- Metryki i XAI,
- Bezpieczeństwo i etyka,
- Karta modelu i odpowiedzialne AI.

Po każdej odpowiedzi panel pokazuje, czy jest poprawna, jaka jest poprawna
odpowiedź i krótkie wyjaśnienie. Na końcu uczeń widzi wynik i może zapisać go
lokalnie (identyfikator opcjonalny). Nauczyciel może pobrać CSV.

Quiz zapisuje także identyfikatory błędnych pytań. Dzięki temu raport
nauczyciela pokazuje typowe trudności:

```powershell
python -m projekt nauczyciel --md raport.md --csv oceny.csv
```

Bank pytań: `materialy_dla_nauczyciela/quizy/quizy.json`.
Wyniki: `data/quiz/wyniki.jsonl` (lokalnie, ignorowane przez Git).

Endpointy:

```text
GET  /api/quiz/lista
GET  /api/quiz/<id>
POST /api/quiz/odpowiedz
POST /api/quiz/zapisz
GET  /api/quiz/eksport.csv
```

Oceny do LMS (CLI, nie endpoint):

```powershell
python -m projekt nauczyciel --lms-csv oceny_lms.csv
python -m projekt nauczyciel --lms-scorm raport_scorm.zip
```

## Język interfejsu

Panel jest po polsku. Kluczowe ścieżki — nawigacja, tytuły widoków, status
i etykiety statystyk — mają angielskie tłumaczenie:

- `http://127.0.0.1:5000/?lang=en` (adres ma pierwszeństwo),
- przycisk **EN/PL** w nagłówku (wybór zapisuje się w `localStorage`).

Słowniki: `gui/static/i18n/pl.json` i `gui/static/i18n/en.json`. Logika:
`gui/static/js/i18n.js`. Długie opisy, komunikaty błędów i materiały lekcji
zostają po polsku — to część kursu, nie brak tłumaczenia. Test spójności:
`tests/test_i18n.py`.

## Dostępność

Panel ma link „Przejdź do treści”, widoczny fokus klawiatury, etykiety pól,
region `aria-live` dla komunikatów oraz obsługę `prefers-reduced-motion`
i `prefers-contrast`. Automatyczny audyt:

```powershell
python scripts/audyt_dostepnosci.py
```

Pełna checklista WCAG i test z czytnikiem ekranu: `docs/DOSTEPNOSC.md`.

## Jak to działa

```
gui/main.py            uruchamia serwer Flask (wątek) i okno pywebview
gui/server.py          endpointy API + strumień MJPEG (tylko 127.0.0.1)
gui/camera_stream.py   wątek kamery: detekcja / rozpoznawanie / zbieranie zdjęć
gui/rozpoznawanie.py   silnik: modele, wzorce, emocje, korekta progu
gui/trening.py         subprocess 02 + 03, parser [postep], log i przerwanie
gui/ewaluacja.py       subprocess 07, parser [postep], log i przerwanie (klasa bazowa)
gui/eksperymenty.py    subprocess 08, parser [postep], log i przerwanie
gui/test_trudny.py     subprocess 09, walidacja data/raw_test, log i przerwanie
gui/odpornosc.py       subprocess 17, walidacja wzorców i data/processed/test
gui/karta_modelu.py    subprocess 18, audyt raportów, zapis karty i podgląd Markdown
gui/templates/         index.html (jeden widok, przełączane zakładki)
gui/static/            Bootstrap 5 (lokalnie) + app.css + app.js
common/rozpoznawanie.py wspólna logika dopasowania używana też przez 04
common/rejestr.py      rejestr obecności w SQLite (zapis, frekwencja, CSV, retencja)
common/xai.py          najbliższe prototypy, mapa okluzji i wizualizacja PNG
common/liveness.py     antyspoofing: cechy obrazu, ocena, próbki, raport i wykresy
common/uczony_antyspoofing.py  krok 12: cechy, podział grup, regresja logistyczna i model
common/fuzja_zycia.py  krok 13: łączenie heurystyki i modelu, dobór wagi i raport
common/kontrola_dostepu.py  krok 14: polityka i łączenie rozpoznania z życiem w decyzję
common/audyt_dostepu.py  krok 14: osobny audyt decyzji w SQLite (bez zdjęć)
common/odpornosc.py    krok 15: zniekształcenia obrazu i metryki spadku jakości
common/karta_modelu.py krok 16: audyt raportów, ryzyka, checklista i gotowość
common/active_liveness.py  aktywny test życia: EAR, obrót głowy i maszyna stanów
gui/uczony_antyspoofing.py  subprocess 14, parser [postep], log i przerwanie
gui/fuzja_zycia.py     subprocess 15, parser [postep], log i przerwanie
```

- Klatki nie przechodzą przez mostek JS↔Python — serwer wystawia je jako
  standardowy strumień `multipart/x-mixed-replace`, a `<img>` w HTML
  po prostu go wyświetla.
- W trybie rozpoznawania analiza działa w **osobnym wątku** (`ThreadPoolExecutor`
  z jednym robotnikiem): podgląd pozostaje płynny, a etykiety mogą być
  opóźnione o ułamek sekundy.
- Zbieranie zdjęć wycina twarz z **czystej klatki** — ramki rysowane dla oka
  nie trafiają do zbioru treningowego.
- Parametry detekcji są przekazywane przy starcie; zmiana progu w trakcie
  działania wymaga zatrzymania i ponownego uruchomienia podglądu.
- Serwer nasłuchuje tylko na `127.0.0.1` i nie wymaga logowania, bo steruje
  lokalną kamerą. Endpointy API zwracają `Cache-Control: no-store`.

## Endpointy API

```
GET  /                          widok panelu
GET  /video                     strumień MJPEG
GET  /api/kamery                lista kamer (skanowanie w tle)
POST /api/kamery/odswiez        ponowne skanowanie
GET  /api/status                stan kamery i trybu
POST /api/start                 start podglądu (tryb, emocje, osoba, cel)
POST /api/stop                  stop podglądu

GET  /api/model                 stan silnika rozpoznawania
POST /api/model/przygotuj       wczytanie modeli w tle
POST /api/model/emocje          włącz/wyłącz emocje
POST /api/model/korekta         korekta progu podobieństwa

POST /api/zbieranie/start       start zbierania do data/raw (lub data/raw_test)
POST /api/zbieranie/stop        stop zbierania

GET  /api/trening/status        stan treningu (etap, %, log)
POST /api/trening/start         uruchom 02 + 03
POST /api/trening/stop          przerwij trening

GET  /api/ewaluacja/status      stan ewaluacji (etap, %, log)
POST /api/ewaluacja/start       uruchom 07_ewaluacja.py
POST /api/ewaluacja/stop        przerwij ewaluację
GET  /api/ewaluacja/raport      ostatni raport JSON
GET  /api/ewaluacja/wykres/<n>  wykres PNG z models/ewaluacja/wykresy
GET  /api/ewaluacja/pomylka/<n> zdjęcie z galerii pomyłek

GET  /api/eksperymenty/status      stan eksperymentów (etap, %, log)
POST /api/eksperymenty/start       uruchom 08_eksperymenty.py
POST /api/eksperymenty/stop        przerwij eksperymenty
GET  /api/eksperymenty/raport      ostatni raport JSON
GET  /api/eksperymenty/wykres/<n>  wykres PNG z models/eksperymenty/wykresy

GET  /api/dziennik/lista            lista runów z wyniki/runs
GET  /api/dziennik/run/<id>         szczegóły jednego runu
GET  /api/dziennik/porownaj         tabela metryk (?ids=id1,id2)
GET  /api/dziennik/artefakt/<id>/<plik>  artefakt PNG/JSON z runu

GET  /api/porownanie-modeli          trzy metody, macierze i FAR/FRR (?prog=0.6)

GET  /api/test-trudny/status       stan testu trudnego (etap, %, log)
POST /api/test-trudny/start        uruchom 09_test_trudny.py
POST /api/test-trudny/stop         przerwij test trudny
GET  /api/test-trudny/raport       ostatni raport JSON
GET  /api/test-trudny/wykres/<n>   wykres PNG z models/test_trudny/wykresy

GET  /api/odpornosc/status         stan testu odporności (etap, %, log)
POST /api/odpornosc/start          uruchom 17_odpornosc.py
POST /api/odpornosc/stop           przerwij test odporności
GET  /api/odpornosc/raport         ostatni raport JSON
GET  /api/odpornosc/wykres/<n>     wykres PNG z models/odpornosc/wykresy

GET  /api/karta-modelu/status      stan audytu karty modelu (etap, %, log)
POST /api/karta-modelu/start       uruchom 18_karta_modelu.py
POST /api/karta-modelu/stop        przerwij audyt karty modelu
GET  /api/karta-modelu/raport      ostatni raport JSON
GET  /api/karta-modelu/markdown    treść karty w Markdown
GET  /api/karta-modelu/pobierz     pobierz kartę jako plik .md
GET  /api/karta-modelu/wykres/<n>  wykres PNG z models/karta_modelu/wykresy

GET  /api/baza                  osoby, liczba zdjęć, informacje o modelu
GET  /api/baza/<osoba>/zdjecie  przykładowe zdjęcie osoby
POST /api/baza/usun             usuń osobę (wymaga potwierdzenia nazwą)

GET  /api/rejestr/status        stan rejestru (plik, liczba wpisów, retencja)
GET  /api/rejestr/dzien         frekwencja dnia (?data=RRRR-MM-DD)
GET  /api/rejestr/ostatnie      ostatnie rozpoznania (?limit=30)
POST /api/rejestr/wlacz         włącz/wyłącz zapis rozpoznań
POST /api/rejestr/dopisz        ręcznie dopisz obecność (osoba, data)
POST /api/rejestr/usun-dzien    usuń wpisy dnia (wymaga potwierdzenia datą)
POST /api/rejestr/wyczysc       usuń cały rejestr (wymaga wpisania WYCZYSC)
GET  /api/rejestr/eksport       CSV z frekwencją dnia (?data=...)

POST /api/xai/wyjasnij          wyjaśnij decyzję (JSON: indeks, top, siatka)
GET  /api/xai/obraz/<nazwa>     wizualizacja mapy okluzji (PNG)
GET  /api/xai/wzorzec?plik=...  zdjęcie treningowe użyte jako wzorzec

GET  /api/antyspoofing/zbior       liczba próbek, grup i aktualny próg życia
POST /api/antyspoofing/zapisz      zapisz próbkę (klasa: zywe / atak)
POST /api/antyspoofing/prog        zmień próg życia (0–1)
POST /api/zycie/metoda             przełącz metodę oceny (heurystyka / uczony / fuzja)
GET  /api/antyspoofing/model       status modelu uczonego i metryki testu
GET  /api/antyspoofing/fuzja       status reguły fuzji i metryki testu
GET  /api/antyspoofing/fuzja/status    stan kalibracji 15 (etap, %, log)
POST /api/antyspoofing/fuzja/start     uruchom 15 (opcjonalnie {"demo": true})
POST /api/antyspoofing/fuzja/stop      przerwij kalibrację 15
GET  /api/antyspoofing/trening/status   stan treningu 14 (etap, %, log)
POST /api/antyspoofing/trening/start    uruchom 14 (opcjonalnie {"demo": true})
POST /api/antyspoofing/trening/stop     przerwij trening 14
POST /api/antyspoofing/ocen        oceń zbiór i zapisz raport
GET  /api/antyspoofing/raport      ostatni raport JSON
GET  /api/antyspoofing/wykres/<n>  wykres PNG z models/antyspoofing

POST /api/test-zycia/reset         zacznij aktywny test życia od nowa

GET  /api/kontrola/polityka        aktualna polityka decyzji
POST /api/kontrola/polityka        zapisz politykę (metoda, próg, min. podobieństwo)
GET  /api/kontrola/audyt           status audytu i ostatnie decyzje (?limit=30)
POST /api/kontrola/audyt/wyczysc   usuń audyt (wymaga {"potwierdzenie": "WYCZYSC"})
```

## Trening i pasek postępu

`gui/trening.py` uruchamia dokładnie te same skrypty co konsola, ale czyta
ich wyjście na bieżąco. `03_trenowanie_modelu.py --postep` wypisuje linie:

```
[postep-start] embeddingi 1234
[postep] embeddingi 32
[postep] embeddingi 64
...
```

Panel mapuje etap `02` na 0–10%, `03` na 10–95%, a zapis wyniku na 95–100%.
Linie maszynowe nie trafiają do logu widocznego dla ucznia. Przerwanie
przyciskiem **Przerwij** zabija proces potomny i nie nadpisuje modelu.

## Ewaluacja

`gui/ewaluacja.py` uruchamia `07_ewaluacja.py --postep` w osobnym procesie
i czyta te same maszynowe linie postępu:

```
[postep-start] embeddingi 2467
[postep] embeddingi 32
...
[postep-start] metryki 4
```

Faza `embeddingi` odpowiada za 0–82% paska, a `metryki` (prototypy, k-NN,
regresja logistyczna, wykresy i zapis raportu) za 82–97%. Po sukcesie pasek
pokazuje 100%, a panel odświeża raport.

Zakładka **Ewaluacja** pokazuje:

- badge stanu i etap, procent, czas oraz log (bez linii maszynowych),
- podsumowanie: accuracy, FAR, FRR, EER, AUC — każda wartość z 95% CI,
- tabelę precision / recall / F1 na osobę,
- tabelę porównania metod (prototypy, k-NN, regresja logistyczna)
  z kolumną CI accuracy,
- wykresy PNG (w tym `przedzialy_ufnosci.png`) i galerię pomyłek
  z podpisami „prawdziwa → przewidziana”,
- ostrzeżenia metodologiczne z raportu (metryki na zbiorze `test`,
  a progi kalibrowane na `val` — dlatego wynik jest uczciwy, choć obarczony
  niepewnością małej próby).

Raport i obrazy są serwowane wyłącznie z `models/ewaluacja/`; endpointy
sprawdzają rozszerzenie pliku i odrzucają próby wyjścia poza folder
(`../`). Przyciski **Uruchom ewaluację** / **Przerwij** działają tak samo jak
w treningu — przerwanie zabija proces potomny i nie zostawia połowy raportu
(zapis odbywa się atomowo przez plik tymczasowy).

## Eksperymenty

`gui/eksperymenty.py` uruchamia `08_eksperymenty.py --postep` w osobnym
procesie i czyta te same maszynowe linie postępu:

```
[postep-start] embeddingi 2467
[postep] embeddingi 32
...
[postep-start] eksperymenty 21
```

Faza `embeddingi` (zdjęcia treningowe w trzech wariantach jasności,
walidacja, test i obcy) odpowiada za 0–75% paska, a `eksperymenty` (cztery
eksperymenty, wykresy, CSV i zapis raportu) za 75–97%. Po sukcesie pasek
pokazuje 100%, a panel odświeża raport.

Zakładka **Eksperymenty** pokazuje:

- badge stanu, etap, procent, czas i log (bez linii maszynowych),
- kartę „Co sprawdzamy?” z krótkim opisem czterech eksperymentów,
- sześć kart z wynikami wariantu „wszystkie” (accuracy zamknięta
  i otwarta, FAR, FRR, EER z progiem, AUC) z 95% CI,
- tabelę wszystkich wariantów: liczba zdjęć, accuracy, FAR, FRR, EER, AUC
  oraz CI accuracy,
- cztery wykresy PNG (liczba zdjęć, jasność, `k` w k-NN, próg decyzyjny),
- automatyczne wnioski wygenerowane przez `08` oraz ostrzeżenia
  metodologiczne (metryki na zbiorze testowym, próg EER wybierany na
  walidacji — wynik jest uczciwy, ale przy małej próbie różnice 1–2 pkt
  proc. mogą być szumem).

Raport, CSV i wykresy są serwowane wyłącznie z `models/eksperymenty/`;
endpoint `/api/eksperymenty/wykres/<n>` sprawdza rozszerzenie pliku
i odrzuca próby wyjścia poza folder. Przerwanie działa jak w ewaluacji —
zabija proces potomny i nie zostawia połowy raportu.

## Test trudny

`gui/test_trudny.py` to podklasa managera ewaluacji — ta sama maszyneria
procesu, logu i postępu, ale uruchamia `09_test_trudny.py` na osobnym
zbiorze `data/raw_test`:

```
[postep-start] embeddingi 80
[postep] embeddingi 32
...
[postep-start] metryki 4
```

Faza `embeddingi` odpowiada za 0–80% paska, a `metryki` (prototypy, CI,
porównanie z `07`, wykresy i zapis raportu) za 80–97%. Po sukcesie pasek
pokazuje 100%, a panel odświeża raport.

Zakładka **Test trudny** pokazuje:

- badge stanu, etap, procent, czas i log (bez linii maszynowych),
- kartę „Po co osobny test?” z wyjaśnieniem różnicy między łatwym testem
  z kroku 5 a zdjęciami z innych warunków,
- podsumowanie: accuracy, FAR, FRR, EER, AUC — każda wartość z 95% CI,
- tabelę **Łatwy test (07) vs trudny test (09)**: obie wartości i różnicę
  w punktach procentowych (dla AUC w jednostkach),
- tabelę recall na osobę,
- cztery wykresy: podsumowanie z CI, porównanie łatwy/trudny, rozkład
  podobieństw i macierz pomyłek,
- ostrzeżenia z raportu (brak obcych, brak zdjęć niektórych osób, mała
  próba).

Walidacja przed startem jest wczesna i czytelna. Panel odmówi uruchomienia,
gdy brakuje `models/wzorce_osob.json`, gdy nie ma folderu `data/raw_test`
albo gdy w jego podfolderach nie ma żadnego zdjęcia. Komunikat podpowiada,
żeby zebrać zdjęcia przez **Dodaj twarz → Zapisz jako test trudny** albo
`01_zbieranie_danych.py --folder data/raw_test`.

Raport i wykresy są serwowane wyłącznie z `models/test_trudny/`; endpoint
`/api/test-trudny/wykres/<n>` sprawdza rozszerzenie pliku i odrzuca próby
wyjścia poza folder. Przerwanie zabija proces potomny i nie zostawia połowy
raportu.

Zdjęcia do testu trudnego zbierzesz w zakładce **Dodaj twarz**: przełącznik
**Zapisz jako test trudny** zmienia folder docelowy na `data/raw_test`.
Nie mieszaj ich z `data/raw` — po zmieszaniu trafiłyby do treningu i test
przestałby być uczciwy.

## Wyjaśnianie decyzji (XAI)

Karta **Wyjaśnienie decyzji (XAI)** w zakładce **Rozpoznawanie** odpowiada na
pytanie „dlaczego model wybrał tę osobę?”. Nie uruchamia się przy każdej
klatce — dopiero po kliknięciu **Wyjaśnij decyzję** dla wybranej twarzy.

Dwa mechanizmy (szczegóły w `common/xai.py`):

1. **Najbliższe wzorce** — ranking prototypów najbardziej podobnych do
   embeddingu twarzy. Panel pokazuje miniatury zdjęć treningowych, osobę,
   podobieństwo i wariant jasności.
2. **Mapa okluzji** — twarz dzielona jest na siatkę (domyślnie 6×6). Każda
   komórka jest kolejno zasłaniana szarym kwadratem, a spadek podobieństwa do
   wybranej osoby trafia do mapy. Panel pokazuje oryginał i mapę cieplną
   (czerwony = fragment najważniejszy dla decyzji).

Wyjaśnienie trwa zwykle poniżej sekundy na GPU (na CPU kilka sekund), bo
wszystkie zasłonięte warianty przechodzą przez sieć w jednej paczce. Wyniki
trafiają do `models/xai/`: `raport_xai.json` i `wyjasnienie_*.png`.

**Ważne:** miniatury wzorców pojawią się dopiero po ponownym treningu nową
wersją `03_trenowanie_modelu.py`, która zapisuje pole `zrodla` w
`models/wzorce_osob.json`. Starszy plik wzorców nadal działa — mapa okluzji i
ranking są liczone, tylko galeria jest pusta. Endpoint `/api/xai/wzorzec`
przyjmuje wyłącznie ścieżki wewnątrz `data/processed/train` i odrzuca próby
wyjścia poza ten folder.

Mapa okluzji to eksperyment, a nie dowód przyczynowości: sieć nie jest
liniowa, a szary kwadrat wprowadza sztuczne zakłócenia. Traktuj ją jako
wskazówkę, na co model zwraca uwagę.

Ten sam mechanizm uruchomisz z konsoli:
`python 11_wyjasnij.py --zdjecie plik.jpg --top 5 --siatka 6`.

## Antyspoofing (Żywa twarz)

Zakładka **Bezpieczeństwo → Żywa twarz** odpowiada na pytanie „czy przed
kamerą jest prawdziwy człowiek?”. W trybie **Antyspoofing** panel liczy dla
największej twarzy wynik 0–1 (`1,0` = na pewno żywa) i rysuje ramkę:
zieloną, gdy wynik przekracza próg, czerwoną w przeciwnym razie. Wynik jest
wygładzany w czasie (EMA), żeby etykieta nie migała między klatkami.

To **heurystyka**, a nie trenowany model. `common/liveness.py` liczy:

- **ostrość** (wariancja laplacjanu) — wydruk i rozmycie tracą detal,
- **piki widma FFT** po odjęciu tła — siatka pikseli monitora daje prążki,
- **udział wysokich częstotliwości**, **nasycenie** i **kontrast** jako
  cechy pomocnicze.

Wynik to `1 - max(podejrzenie_rozmycia, podejrzenie_siatki)`, więc decyduje
najbardziej podejrzana cecha. Domyślny próg to **0,60**; suwak w panelu
zmienia go natychmiast (bez restartu podglądu).

Panel pozwala:

- zapisywać próbki 224×224 do `data/liveness/zywe/` i `data/liveness/atak/`
  — przyciskami na karcie. Pole **Grupa / sesja** dodaje nazwę źródła do pliku
  (`osoba_01__zywa_0000.jpg`); wszystkie warianty jednej osoby zapisuj pod tą
  samą grupą, żeby podział trening/test nie przeciekał. Bez nazwy grupy
  powstają stare nazwy `zywa_0000.jpg`, a panel ostrzega o ryzyku,
- ocenić cały zbiór jednym kliknięciem (**Oceń zbiór**): raport zawiera
  accuracy, FAR, FRR, EER, AUC z przedziałami ufności, tabelę progów,
  listę pomyłek i ostrzeżenia o zbyt małej liczbie próbek,
- obejrzeć wykresy `rozklad_wynikow.png` i `podejrzenia.png`.

Wyniki trafiają do `models/antyspoofing/raport_antyspoofing.json`. Próbki
i raporty są w `.gitignore`. Ten sam mechanizm uruchomisz z konsoli:
`python 12_antyspoofing.py --folder data/liveness --prog 0.6`.

**Ograniczenie:** heurystykę można oszukać lepszym ekranem, maską albo
oświetleniem. To materiał edukacyjny pokazujący ideę, a nie system
bezpieczeństwa. Prawdziwe rozwiązania łączą teksturę, odbicia, ruch, głębię
i modele uczone na wielu atakach.

### Uczony antyspoofing (Krok 12)

Ta sama zakładka pozwala przełączyć metodę oceny na **model uczony**. Panel
uruchamia wtedy `14_uczony_antyspoofing.py` w osobnym procesie i pokazuje:

- wybór **Heurystyka / Model uczony** (przełączenie działa bez restartu kamery,
  endpoint `POST /api/zycie/metoda`),
- status modelu: źródło danych (`demo` / rzeczywiste), accuracy, FAR, AUC,
  próg i datę treningu,
- trening **na próbkach** z `data/liveness` albo **demo** (syntetyczne wydruki
  i ekrany z `data/processed`), z paskiem postępu, logiem i przyciskiem
  **Przerwij**,
- przy metodzie uczonej zamiast cech heurystyki panel pokazuje **wkład cech**
  w decyzję (dodatni = „żywa”, ujemny = „atak”).

Model zapisujemy jako czytelny JSON w
`models/antyspoofing_uczony/model.json`, a raport i wykresy obok. Panel
uruchamia dokładnie ten sam skrypt co konsola, więc wyniki są identyczne:

```bash
python 14_uczony_antyspoofing.py --sprawdz
python 14_uczony_antyspoofing.py --trening
python 14_uczony_antyspoofing.py --demo
```

**Przed treningiem** uruchom `--sprawdz` (albo patrz na ostrzeżenia pod
licznikiem próbek). Audyt pokazuje liczbę grup, duplikaty i to, czy każda
próbka ma nazwę grupy. Bez grup ten sam atak może trafić jednocześnie do
treningu i testu, a wynik będzie zawyżony.

**Uwaga o demo:** ataki w trybie demo są syntetyczne (rozmycie, JPEG, moiré).
Model uczy się śladów, które sami wygenerowaliśmy, więc wynik bywa zawyżony.
Raport zawsze dodaje ostrzeżenie, a prawdziwe wnioski wymagają próbek
zebranych kamerą w panelu.

### Fuzja metod (Krok 13)

Trzecia metoda, **Fuzja**, łączy heurystykę z kroku 10 i model uczony z kroku
12. Panel uruchamia `15_fuzja_zycia.py` w osobnym procesie i pokazuje:

- wybór **Heurystyka / Model uczony / Fuzja** (bez restartu kamery),
- status reguły fuzji: wagę heurystyki i modelu, próg, accuracy, FAR, AUC,
- kalibrację **na próbkach** albo **demo**, z paskiem postępu, logiem i
  przyciskiem **Przerwij**,
- przy metodzie fuzji oba składniki wyniku i ich wagi — widać, jaka część
  decyzji pochodzi z heurystyki, a jaka z modelu.

Reguła zapisuje się w `models/fuzja_zycia/regula.json`, a raport i cztery
wykresy obok. Kalibracja używa **tego samego podziału grup** co model 14:
model zapisuje nazwy grup w `podzial_grup`, więc fuzja nie ocenia modelu na
zdjęciach, które widział podczas treningu.

```bash
python 15_fuzja_zycia.py --kalibruj
python 15_fuzja_zycia.py --demo
python 15_fuzja_zycia.py --ocen --folder data/liveness
python 15_fuzja_zycia.py --status
```

**Ważne:** fuzja nie zawsze poprawia wynik. Panel i raport pokazują korelację
obu sygnałów oraz tabelę reguł (`min`, `max`, `średnia`, `iloczyn`). Jeśli
korelacja jest wysoka, metody mylą się na tych samych zdjęciach i łączenie
niewiele da.

## Aktywny test życia

Zakładka **Bezpieczeństwo → Test życia** rozwiązuje ograniczenie
antyspoofingu: zamiast oceniać jedną klatkę, prosi użytkownika o wykonanie
dwóch zadań w czasie. Do analizy używa modelu **MediaPipe Face Landmarker**
(468 punktów twarzy), który trzeba pobrać osobno do
`common/modele/face_landmarker.task` (adres w głównym `README.md`).

Po kliknięciu **Start** panel prowadzi przez etapy:

1. **Kalibracja** — zbiera kilkanaście klatek i wyznacza indywidualny EAR
   oraz obrót bazowy,
2. **Mrugnij** — wymaga sekwencji „oko zamknięte → otwarte”,
3. **Obróć głowę** — wymaga kilku klatek z odchyleniem nosa powyżej progu,
4. **Gotowe / nieudany** — wynik z czytelnym powodem odrzucenia.

Panel pokazuje aktualne polecenie, pasek postępu, pozostały czas, EAR,
obrót, progi oraz wynik heurystyki pasywnej. Przycisk **Zacznij od nowa**
woła `POST /api/test-zycia/reset` i zeruje test bez restartu kamery.

Decyzja jest **łączna**: dopiero zaliczony test aktywny *i* niepodejrzany
obraz pasywny dają etykietę „żywa”. Gdy brakuje modelu, panel pokazuje
ostrzeżenie, a przycisk Start jest nieaktywny — aplikacja nie próbuje
udawać, że test działa.

Ten sam mechanizm uruchomisz z konsoli:

```powershell
python 13_aktywny_test_zycia.py --kamera 0
python 13_aktywny_test_zycia.py --wideo mrugniecie.mp4
python 13_aktywny_test_zycia.py --folder klatki/
```

**Ograniczenie:** nagranie przygotowane pod konkretne zadania może oszukać
test. Prawdziwe systemy losują wyzwania, analizują głębię i używają kamer
IR. Pamiętaj też o dostępności — nie każdy może wykonać takie zadanie.

## Kontrola dostępu

Zakładka **Bezpieczeństwo → Kontrola dostępu** łączy rozpoznawanie i ocenę
życia w **jedną decyzję** dla każdej twarzy w kadrze. Kamera działa w trybie
`kontrola`: najpierw silnik rozpoznawania zwraca osobę i podobieństwo, potem
wybrana metoda ocenia życie, a na końcu `common/kontrola_dostepu.py` podejmuje
decyzję (`przyznany`, `odrzucony_nieznana`, `odrzucony_atak`,
`odrzucony_niepewny`).

Karta **Decyzja na żywo** pokazuje status, osobę, podobieństwo i wynik życia.
Karta **Polityka decyzji** pozwala wybrać metodę życia (heurystyka / model /
fuzja), włączyć lub wyłączyć **Wymagaj żywej twarzy**, ustawić próg życia
i minimalne podobieństwo oraz zapisać politykę. Wyłączenie wymagania życia
pokazuje na lekcji, dlaczego samo rozpoznawanie wpuszcza zdjęcie.

Karta **Audyt decyzji** czyta osobną bazę `data/rejestr/audyt_dostepu.db`.
Zapisujemy tylko tekst i liczby (bez zdjęć i embeddingów), wpisy starsze niż
90 dni są usuwane automatycznie, a ta sama para (osoba, status) jest zapisywana
najwyżej raz na 15 s. Audyt można wyczyścić po wpisaniu `WYCZYSC`.

Ten sam mechanizm uruchomisz z konsoli:

```powershell
python 16_kontrola_dostepu.py --status
python 16_kontrola_dostepu.py --demo
python 16_kontrola_dostepu.py --zdjecie twarz.jpg --metoda-zycia fuzja
python 16_kontrola_dostepu.py --audyt --limit 20
```

**Ograniczenie:** demo i testy sprawdzają logikę decyzji, a nie skuteczność
na prawdziwych ludziach. Wiarygodne wnioski wymagają modelu z kroku 12,
skalibrowanej fuzji z kroku 13 i prawdziwych próbek życia.

## Frekwencja i prywatność

Zakładka **Frekwencja** czyta i zapisuje lokalną bazę SQLite
`data/rejestr/rejestr.db`. Kamera dopisuje rozpoznania **tylko w trybie
rozpoznawania** i tylko dla osób znanych modelowi — „Nieznana osoba” nigdy
nie trafia do rejestru. Ta sama osoba jest zapisywana najwyżej raz na
5 minut (`ODSTEP_ZAPISU_S` w `common/rejestr.py`), więc baza nie rośnie od
kilku klatek na sekundę.

Co zawiera wpis: osoba, czas, data, podobieństwo, numer kamery i źródło
(`kamera` / `recznie`). **Nie ma tam zdjęć, embeddingów ani emocji.**

Panel pozwala:

- wybrać dzień i zobaczyć obecnych (pierwsze/ostatnie pojawienie się, liczba
  rozpoznań) oraz nieobecnych (osoby z `models/wzorce_osob.json`),
- dopisać obecność ręcznie, gdy model kogoś nie rozpoznał,
- wyłączyć zapis przełącznikiem (ustawienie jest trwałe),
- wyeksportować CSV (średnik + BOM — gotowe dla Excela),
- usunąć wpisy dnia albo cały rejestr; operacje wymagają potwierdzenia
  (data lub słowo `WYCZYSC`).

Wpisy starsze niż **90 dni** są usuwane automatycznie przy starcie i przy
zapisie. Baza jest w `.gitignore` i nie opuszcza komputera. Eksport CSV też
zawiera dane osobowe — traktuj go jak każdy inny dokument z listą uczniów.

Ten sam rejestr obsługuje konsola: `python 10_rejestr_obecnosci.py --help`.

## Testy panelu

Endpointy panelu mają testy w `tests/test_api.py`. Nie otwierają kamery ani
nie wczytują modelu: podstawiają `FakeStrumien` i `FakeSilnik`, a rejestr
działa na tymczasowej bazie SQLite. Sprawdzane są m.in. walidacja parametrów
(`/api/start`, `/api/model/korekta`, `/api/antyspoofing/prog`,
`/api/test-zycia/reset`), potwierdzenia przy usuwaniu danych oraz eksport CSV.

```powershell
pip install -r requirements-dev.txt
python -m pytest tests/test_api.py -v
```

Cały zestaw (ponad 130 testów) uruchamia się przez `python -m pytest`.
Szczegóły i opis CI znajdziesz w głównym
[`README.md`](../README.md#testy-automatyczne-i-ci).

## Pliki Bootstrapa

`gui/static/vendor/` zawiera `bootstrap.min.css` i `bootstrap.bundle.min.js`
(5.3.3, licencja MIT). Trzymamy je lokalnie, żeby panel działał bez
internetu (np. w szkolnej pracowni). Szczegóły: `static/vendor/README.md`.

## Materiały dla nauczyciela

Gotowe scenariusze lekcji, karty pracy, quizy i rubrykę oceny znajdziesz w
[`../materialy_dla_nauczyciela/`](../materialy_dla_nauczyciela/README.md).
Pakiet korzysta z opisanych wyżej zakładek, ale nie wymaga zmian w kodzie.

## Tryb lekcji

Widok **Nauka → Tryb lekcji** prowadzi przez cztery kroki: dane w Sandboxie,
laboratorium, quiz i wyniki w panelu nauczyciela. Postęp zapisuje się wyłącznie
lokalnie w przeglądarce (`localStorage`) i nie trafia na serwer; przycisk
„Zacznij od nowa” go czyści.
