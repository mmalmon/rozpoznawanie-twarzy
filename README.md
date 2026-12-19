# Rozpoznawanie twarzy — projekt edukacyjny (uczenie maszynowe)

[![Testy](https://github.com/mmalmon/rozpoznawanie-twarzy/actions/workflows/testy.yml/badge.svg)](https://github.com/mmalmon/rozpoznawanie-twarzy/actions/workflows/testy.yml)

> English quick start: [README.en.md](README.en.md). The full tutorial and
> classroom materials are in Polish.

Pokazowy, w pełni działający system rozpoznawania twarzy przygotowany na
zajęcia w technikum. W odróżnieniu od gotowych bibliotek typu
`face_recognition` (które tylko *wywołują* gotowy model), tutaj uczniowie
**sami trenują własną sieć neuronową** na zdjęciach zebranych z kamery —
dzięki temu widać cały proces uczenia maszynowego: zbieranie danych,
przygotowanie zbioru, trening, ewaluację i wdrożenie modelu do działania
w czasie rzeczywistym.

## Spis treści

1. [Jak to działa (teoria dla uczniów)](#jak-to-działa-teoria-dla-uczniów)
2. [Wymagania sprzętowe i sprzęt użyty w projekcie](#wymagania-sprzętowe-i-sprzęt-użyty-w-projekcie)
3. [Struktura projektu](#struktura-projektu)
4. [Instalacja środowiska](#instalacja-środowiska)
5. [Tutorial krok po kroku](#tutorial-krok-po-kroku)
6. [Jak przygotować dobre materiały treningowe](#jak-przygotować-dobre-materiały-treningowe)
7. [Rozwiązywanie problemów (FAQ)](#rozwiązywanie-problemów-faq)
8. [Pomysły na rozszerzenie projektu (zadania dla uczniów)](#pomysły-na-rozszerzenie-projektu-zadania-dla-uczniów)
9. [Ekran z kawałami sterowany gestem (05_ekran_z_kawalami.py)](#ekran-z-kawałami-sterowany-gestem-05_ekran_z_kawalami-py)
10. [Usuwanie danych osób po zakończeniu](#usuwanie-danych-osób-po-zakończeniu)
11. [Krok 5 — ewaluacja modelu](#krok-5--ewaluacja-modelu)
12. [Krok 6 — eksperymenty](#krok-6--eksperymenty)
13. [Krok 7 — test trudny](#krok-7--test-trudny)
14. [Przedziały ufności — jak czytać niepewność wyniku](#przedziały-ufności--jak-czytać-niepewność-wyniku)
15. [Krok 8 — rejestr rozpoznań i frekwencja](#krok-8--rejestr-rozpoznań-i-frekwencja)
16. [Krok 9 — wyjaśnianie decyzji (XAI)](#krok-9--wyjaśnianie-decyzji-xai)
17. [Krok 10 — antyspoofing: czy twarz jest żywa?](#krok-10--antyspoofing-czy-twarz-jest-żywa)
18. [Krok 11 — aktywny test życia (mrugnięcie i obrót głowy)](#krok-11--aktywny-test-życia-mrugnięcie-i-obrót-głowy)
19. [Krok 12 — uczony antyspoofing](#krok-12--uczony-antyspoofing)
20. [Krok 13 — fuzja heurystyki i modelu](#krok-13--fuzja-heurystyki-i-modelu)
21. [Krok 14 — kontrola dostępu](#krok-14--kontrola-dostępu)
22. [Krok 15 — test odporności](#krok-15--test-odporności)
23. [Krok 16 — karta modelu i audyt odpowiedzialnego AI](#krok-16--karta-modelu-i-audyt-odpowiedzialnego-ai)
24. [Materiały dla nauczyciela](#materiały-dla-nauczyciela)
25. [Testy automatyczne i CI](#testy-automatyczne-i-ci)

## Szybki start: 3 komendy

Najpierw przygotuj środowisko według sekcji
[Instalacja środowiska](#instalacja-środowiska) (domyślny wariant CPU jest
pierwszy). Najkrótsza droga od sklonowanego repo do pierwszego wyniku — bez
kamery i bez danych osobowych:

```powershell
python -m projekt doctor   # sprawdź środowisko
python -m projekt sprzet   # wykryj sprzęt i wybierz preset (działa przed instalacją torcha)
python -m projekt demo     # dane syntetyczne + pierwsze laboratorium, bez kamery
```

Panel GUI uruchamiasz osobno: `python gui/main.py` albo dwuklik na `Uruchom panel.bat`
(szczegóły: [Panel GUI](#5-panel-gui-opcjonalnie-ale-wygodnie)).

Na komputerze z kilkoma instalacjami Pythona najpierw aktywuj środowisko projektu
(`.venv\Scripts\Activate.ps1`) albo wołaj `.\.venv\Scripts\python.exe -m projekt ...`
— patrz [Instalacja środowiska](#instalacja-środowiska).

**Mapa ścieżek:**

- **Bez kamery:** scenariusz 0
  ([00_ai_wokol_nas_45min.md](materialy_dla_nauczyciela/scenariusze/00_ai_wokol_nas_45min.md)),
  sandbox ([docs/SANDBOX.md](docs/SANDBOX.md)), laboratoria 1–6 i notebooki
  ([notebooks/README.md](notebooks/README.md)) — zacznij od
  [Krok -1](#krok--1--bezpieczny-start-bez-kamery-sandbox).
- **Z kamerą:** etapy `00_`–`18_` na zdjęciach prawdziwych osób (potrzebna zgoda) —
  [Tutorial krok po kroku](#tutorial-krok-po-kroku), od
  [Krok 0](#krok-0--szybki-test-detekcji-bez-rozpoznawania).

## Jak to działa (teoria dla uczniów)

System składa się z dwóch niezależnych etapów, które warto odróżniać:

1. **Detekcja twarzy** — znalezienie *gdzie* na obrazie jest twarz (bez
   rozpoznawania *kogo*). Główny detektor to mała sieć YuNet
   (`common/modele/face_detection_yunet_2023mar.onnx`, ~0,1 s na klatce 4K
   zamiast kilku sekund); gdy pliku brak, używana jest wolniejsza klasyczna
   kaskada Haara z OpenCV (algorytm Violi-Jonesa — cechy Haara + boosting +
   okno przesuwne po obrazie w wielu skalach). Kaskada jest szybka, nie wymaga
   GPU i świetnie nadaje się do tłumaczenia na lekcjach.
2. **Rozpoznawanie (klasyfikacja) twarzy** — mając już wycięty fragment
   obrazu z twarzą, sieć neuronowa decyduje, **do kogo** ona należy.
   To właśnie ten etap trenujemy sami.

Emocje (neutralna, radość, zdziwienie, smutek, złość, wstręt, strach, pogarda)
rozpoznaje gotowy model FER+ (`common/modele/emotion-ferplus-8.onnx`,
`common/emotions.py`); wynik jest wygładzany w czasie i pokazywany obok nazwy
osoby. **Domyślnie wyłączone** - włącza je dopiero flaga `--emocje`
w `04_rozpoznawanie_na_zywo.py`. Używaj wyłącznie do nauki poza szkołą lub na
własnej twarzy: w szkole AI Act (art. 5 ust. 1 lit. f) zakazuje rozpoznawania
emocji.

Do dopasowania używamy metody **transfer learning**: zamiast trenować sieć
od zera (co wymagałoby milionów zdjęć), bierzemy sieć **MobileNetV3-Small**
wytrenowaną wcześniej na dużym zbiorze ImageNet (1000 klas ogólnych
obiektów: koty, samochody, itd.). Taka sieć "umie już" wyciągać uniwersalne
cechy wizualne (krawędzie, kształty, tekstury).

Zamiast (jak w pierwszej wersji tego projektu) douczać nową warstwę
klasyfikującą "kto z tych N znanych osób jest na zdjęciu", używamy
podejścia **rozpoznawania przez podobieństwo** (verification), które pozwala
dodawać osoby bez dotrenowywania sieci:

- Sieć (bez żadnego dotrenowywania — wagi zostają dokładnie takie, jak po
  treningu na ImageNet) zamienia każde zdjęcie twarzy na **embedding** —
  wektor kilkuset liczb opisujący jej wygląd.
- Dla każdej znanej osoby zachowujemy embeddingi jej zdjęć treningowych;
  system dopasowuje twarz do najbardziej podobnego zdjęcia, zamiast jednego
  uśrednionego wzorca.
- Podczas rozpoznawania na żywo liczymy embedding nowej twarzy i sprawdzamy
  jego **podobieństwo kosinusowe** do wzorca każdej znanej osoby.
- Przed ekstrakcją cech obrazy są kadrowane do środkowych 82% wycinka
  detektora, aby ograniczyć wpływ tła; ten sam krok działa przy budowaniu
  wzorców i rozpoznawaniu na żywo.

Dzięki temu wystarczy 150–300 zdjęć na osobę, a "trening" (w praktyce:
liczenie embeddingów i kalibracja progu) zajmuje sekundy zamiast minut,
nawet na samym CPU.

> **Dlaczego nie zwykła klasyfikacja?** Pierwsza wersja tego projektu
> uczyła sieć rozróżniać "znaną osobę" od zdjęć klasy "nieznajomy" pobranych
> z internetu. W praktyce sieć nauczyła się rozróżniać *styl zdjęcia*
> (ostre zdjęcie z kamery vs. skompresowane zdjęcie stockowe), a nie same
> rysy twarzy — to tzw. **uczenie się skrótów** (*shortcut learning*), bardzo
> częsty błąd w uczeniu maszynowym. Zamrożony ekstraktor i kadrowanie
> ograniczają ten problem, ale go nie eliminują: MobileNet jest modelem
> ogólnego przeznaczenia, a nie specjalistycznym modelem do twarzy. Dlatego
> ważne są przykłady z różnych teł, oświetlenia i kątów.

Bardzo ważny jest też **próg podobieństwa** przy rozpoznawaniu: dla każdej
osoby jest on automatycznie **skalibrowany** w kroku 3 na podstawie danych
walidacyjnych (patrz `models/kalibracja_progu.png`), a nie ustawiony "na
oko". Jeśli podobieństwo nowej twarzy do żadnego wzorca nie przekracza jego
progu, program pokazuje etykietę "Nieznana osoba" zamiast zgadywać.

## Wymagania sprzętowe i sprzęt użyty w projekcie

- **GPU:** NVIDIA RTX PRO 500 (architektura Blackwell), 6 GB VRAM.
  MobileNetV3-Small to bardzo mały model — 6 GB VRAM to wielokrotność tego,
  czego potrzeba do treningu z tego tutorialu (batch size 32, obrazy
  224×224). To dobry sprzęt dydaktyczny: trening całego modelu zajmuje
  zwykle 2–5 minut na kilka osób.
- **Kamera:** RoWave RC16, USB UVC 4K. Rozpoznawanie na żywo domyślnie
  prosi o 3840×2160 i przekazuje klatki w pełnej, odebranej rozdzielczości
  do detekcji oraz rozpoznawania; zmniejszany jest wyłącznie obraz
  wyświetlany na ekranie. Kod wymusza kodek `MJPG`, bo bez tego niektóre
  kamery UVC 4K potrafią działać w trybie zaledwie kilku klatek na sekundę.
  Rzeczywistą rozdzielczość klatek program potwierdza po uruchomieniu.
  Jeśli sterownik nie udostępni 4K, program wypisze rzeczywistą rozdzielczość
  i ostrzeżenie. Przetwarzanie 4K może zmniejszyć płynność analizy, a podgląd
  jest zmniejszany do rozmiaru ekranu. Podgląd działa niezależnie od
  wolniejszej analizy; program pokazuje osobno FPS
  podglądu i rozpoznawania. Podczas dopasowania twarz jest sprawdzana w
  dwóch centralnych kadrach o różnym zbliżeniu, co ogranicza wpływ dłoni i
  innych przeszkód blisko krawędzi twarzy.
- **System:** Windows 10/11.
- **Python:** 3.10–3.13.

> RTX Blackwell wymaga paczki PyTorch z CUDA 13.x, zgodnie z instrukcją
> instalacji poniżej. Samo wykrycie karty przez `torch.cuda.is_available()`
> nie potwierdza, że paczka zawiera kernele dla tej architektury.

## Struktura projektu

```
rozpoznawanie twarzy/
├── 00_test_detekcji.py          # krok 0: szybki test detekcji (bez rozpoznawania)
├── 01_zbieranie_danych.py       # krok 1: zbieranie zdjęć z kamery
├── 02_podzial_danych.py         # krok 2: podział na train/val/test
├── 03_trenowanie_modelu.py      # krok 3: wzorce tozsamosci (embeddingi) + kalibracja progu
├── 04_rozpoznawanie_na_zywo.py  # krok 4: rozpoznawanie na żywo z kamery
├── 05_ekran_z_kawalami.py       # pomocniczy: ekran z kawałami sterowany gestem (MediaPipe)
├── 06_usun_dane_osoby.py        # pomocniczy: usuwa zdjęcia i wzorce wybranych osób
├── 07_ewaluacja.py              # krok 5: metryki, macierz pomyłek, porównanie metod, CI
├── 08_eksperymenty.py           # krok 6: wpływ liczby zdjęć, jasności, k w k-NN i progu
├── 09_test_trudny.py            # krok 7: osobny, trudny zbiór testowy + CI
├── 10_rejestr_obecnosci.py      # krok 8: podgląd, eksport i porządki rejestru obecności
├── 11_wyjasnij.py               # krok 9: wyjaśnianie decyzji (XAI) dla zapisanego zdjęcia
├── 12_antyspoofing.py           # krok 10: analiza zdjęcia i ocena zbioru próbek (żywa twarz?)
├── 13_aktywny_test_zycia.py     # krok 11: mrugnięcie + obrót głowy (MediaPipe Face Landmarker)
├── 14_uczony_antyspoofing.py    # krok 12: audyt zbioru, trening i ocena modelu uczonego
├── 15_fuzja_zycia.py            # krok 13: kalibracja fuzji heurystyki i modelu
├── 16_kontrola_dostepu.py       # krok 14: decyzja dostępu (rozpoznanie + życie) i audyt
├── 17_odpornosc.py              # krok 15: stres-test na ciemność, rozmycie, JPEG, szum itd.
├── 18_karta_modelu.py           # krok 16: karta modelu i audyt odpowiedzialnego AI
├── listuj_kamery.py             # pomocniczy: wypisuje dostępne kamery i ich rozdzielczości
├── pobierz_zdjecia_nieznajomych.py  # pomocniczy: pobiera zdjecia "obcych" osob do kalibracji progu
├── Uruchom panel.bat            # dwuklik: uruchamia panel GUI (szuka Pythona z .venv)
├── common/
│   ├── camera.py                # obsługa kamery (wybór, otwieranie, wymuszenie MJPG/4K)
│   ├── dane_osob.py             # lista osób, numeracja zdjęć, bezpieczny odczyt JSON
│   ├── embeddingi.py            # wspólne liczenie embeddingów (07, 08, 09 i GUI)
│   ├── emotions.py              # rozpoznawanie emocji (FER+)
│   ├── face_detector.py         # detekcja twarzy (YuNet z modele/, zapas: kaskada Haara)
│   ├── gesture.py               # wykrywanie gestu "ręka nad głową" (MediaPipe Pose)
│   ├── imgio.py                 # zapis/odczyt zdjęć odporny na polskie znaki w ścieżce
│   ├── active_liveness.py       # aktywny test życia: EAR, obrót głowy i maszyna stanów (MediaPipe)
│   ├── liveness.py              # antyspoofing: cechy obrazu, ocena życia, próbki, raport i wykresy
│   ├── uczony_antyspoofing.py   # krok 12: cechy, podział grup, regresja logistyczna, model i raport
│   ├── fuzja_zycia.py           # krok 13: łączenie heurystyki i modelu, kalibracja wagi i raport
│   ├── kontrola_dostepu.py      # krok 14: polityka, łączenie rozpoznania z życiem, decyzja
│   ├── audyt_dostepu.py         # krok 14: osobny audyt decyzji w SQLite (bez zdjęć)
│   ├── odpornosc.py             # krok 15: zniekształcenia obrazu i metryki spadku jakości
│   ├── karta_modelu.py          # krok 16: zbieranie raportów, ryzyka, checklista i gotowość
│   ├── metryki.py               # metryki FAR/FRR/EER/AUC, k-NN, prototypy i przedziały ufności
│   ├── modele/                  # modele ONNX/task (YuNet, FER+, MediaPipe Pose i Face; poza Git)
│   ├── model.py                 # definicja modelu (ekstraktor cech / embeddingi)
│   ├── ustawienia_treningu.py   # presety CPU/GPU i walidacja ustawień skryptu 03
│   ├── ustawienia_antyspoofingu.py  # presety i walidacja uczenia skryptu 14
│   ├── rejestr.py               # rejestr obecności w SQLite (bez zdjęć i emocji)
│   ├── rozpoznawanie.py         # wspólna logika: wzorce, dopasowanie, emocje (04 + GUI)
│   ├── xai.py                   # XAI: najbliższe prototypy, mapa okluzji, wizualizacja
│   └── uruchom_w_venv.py        # restart skryptu w środowisku .venv
├── gui/
│   ├── main.py                  # panel desktopowy: pywebview + Flask + Bootstrap (styl AdminLTE)
│   ├── server.py                # lokalne API i strumień MJPEG (tylko 127.0.0.1)
│   ├── camera_stream.py         # wątek kamery: detekcja, rozpoznawanie i zbieranie zdjęć
│   ├── rozpoznawanie.py         # silnik modelu dla panelu (wczytywanie, przeładowanie wzorców)
│   ├── trening.py               # uruchamianie 02 + 03 z paskiem postępu i logiem
│   ├── ewaluacja.py             # uruchamianie 07 z paskiem postępu i logiem
│   ├── eksperymenty.py          # uruchamianie 08 z paskiem postępu i logiem
│   ├── test_trudny.py           # uruchamianie 09 z paskiem postępu i logiem
│   ├── odpornosc.py             # uruchamianie 17 z paskiem postępu i logiem
│   ├── karta_modelu.py          # uruchamianie 18 z paskiem postępu i logiem
│   ├── uczony_antyspoofing.py   # uruchamianie 14 (trening antyspoofingu)
│   ├── fuzja_zycia.py           # uruchamianie 15 (kalibracja fuzji)
│   ├── tkinter_app.py           # awaryjne GUI w Tkinterze
│   ├── templates/index.html     # widok panelu
│   ├── static/                  # Bootstrap 5 (lokalnie), własny CSS i JS
│   ├── config.yaml              # konfiguracja starego GUI Tkinter
│   └── README.md                # opis GUI
├── src/
│   └── detection/detector.py    # nakładka na common/face_detector.py używana przez GUI
├── detection/                   # zgodność wsteczna: re-eksport src/detection/detector.py
├── data/
│   ├── raw/<osoba>/             # surowe zdjęcia z kamery (per osoba)
│   ├── raw_test/<osoba>/        # zdjęcia do testu trudnego (nie wchodzą do treningu)
│   ├── processed/{train,val,test}/  # dane po podziale, gotowe do treningu i oceny
│   ├── liveness/{zywe,atak}/    # próbki antyspoofingu (prawdziwe twarze / ataki, poza Git)
│   └── rejestr/rejestr.db       # lokalny rejestr obecności (SQLite, poza Git)
├── models/
│   ├── wzorce_osob.json         # wzorce zdjec tozsamosci + skalibrowane progi
│   ├── kalibracja_progu.png     # wykres pomagajacy zrozumiec dobor progu
│   ├── ewaluacja/               # raport.json, wykresy/*.png, pomylki/*.jpg (po 07)
│   ├── eksperymenty/            # raport_eksperymentow.json, wyniki.csv, wykresy/*.png (po 08)
│   ├── test_trudny/             # raport_test_trudny.json, wykresy/*.png (po 09)
│   ├── xai/                     # raport_xai.json i wizualizacje mapy okluzji (po 11)
│   ├── antyspoofing/            # raport_antyspoofing.json i wykresy (po 12)
│   ├── antyspoofing_uczony/     # model.json, raport i wykresy (po 14)
│   └── fuzja_zycia/             # regula.json, raport i wykresy fuzji (po 15)
├── materialy_dla_nauczyciela/   # scenariusze lekcji, karty pracy, quizy, projekty, rubryka oceny
├── notebooks/                   # 6 notebooków laboratoryjnych (Jupyter / VS Code)
├── tests/                       # testy automatyczne (pytest), bez kamery i GPU
│   ├── conftest.py              # wspólna konfiguracja i ścieżka projektu
│   ├── test_active_liveness.py  # EAR, obrót głowy i maszyna stanów na sztucznych landmarkach
│   ├── test_api.py              # endpointy panelu na udawanym strumieniu
│   ├── test_camera_stream.py    # status strumienia bez otwierania kamery
│   ├── test_dane_osob.py        # nazwy osób, numeracja i usuwanie danych
│   ├── test_dokumentacja.py     # kontrola linków względnych w plikach .md
│   ├── test_imgio.py            # zapis/odczyt zdjęć z polskimi znakami
│   ├── test_liveness.py         # antyspoofing na sztucznych obrazach
│   ├── test_uczony_antyspoofing.py  # cechy, podział grup, regresja i model
│   ├── test_fuzja_zycia.py      # łączenie sygnałów i kalibracja fuzji
│   ├── test_metryki.py          # FAR/FRR/EER/AUC i przedziały ufności
│   ├── test_obraz_i_detekcja.py # wycinanie twarzy i skala podglądu
│   ├── test_rejestr.py          # rejestr obecności w tymczasowej bazie SQLite
│   ├── test_rozpoznawanie.py    # wzorce, progi i przygotowanie obrazu
│   └── test_xai.py              # podobieństwo prototypów i mapa okluzji
├── .github/workflows/testy.yml  # CI: lint, testy i próg pokrycia
├── pyproject.toml               # konfiguracja ruff, coverage i metadanych
├── pytest.ini                   # konfiguracja pytest
├── requirements-dev.txt         # zależności tylko do testów
├── requirements.txt
└── README.md
```

> **Panel GUI** (`gui/main.py`) prowadzi cały proces bez konsoli: zbieranie
> zdjęć do `data/raw`, trening z paskiem postępu (te same skrypty `02` i
> `03`), rozpoznawanie wyuczonych osób na żywo, opcjonalne emocje,
> przeglądanie i usuwanie bazy twarzy, rejestr frekwencji z eksportem
> CSV oraz wyjaśnianie decyzji modelu (XAI) i ocenę antyspoofingu
> („czy twarz jest żywa?”). Skrypty `01`–`04` nadal działają i
> uczą dokładnie tego samego pipeline'u — panel jest wygodnym skrótem, a nie
> osobną implementacją. Gdy WebView2 nie działa, uruchom awaryjne GUI:
> `python gui/tkinter_app.py`.

Foldery `data/raw`, `data/raw_test`, `data/processed`, `data/liveness`,
`data/rejestr`, `models` oraz `common/modele` są celowo puste w repozytorium
(`.gitignore`) — zawierają dane osobowe (zdjęcia twarzy, próbki antyspoofingu,
wpisy obecności) i duże pliki binarne, których nie powinno się trzymać w Git.

Pliki modeli pobierz osobno i wgraj do `common/modele/`:

- `face_detection_yunet_2023mar.onnx` — [OpenCV Zoo, model
  `face_detection_yunet`](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet),
- `emotion-ferplus-8.onnx` — [ONNX Model Zoo, `emotion_ferplus`](https://github.com/onnx/models/tree/main/validated/vision/body_analysis/emotion_ferplus),
- `pose_landmarker_lite.task` — [MediaPipe Pose Landmarker
  (lite)](https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task),
- `face_landmarker.task` — [MediaPipe Face Landmarker
  (float16)](https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task)
  — potrzebny do aktywnego testu życia (krok 11).

Gdy któregoś pliku brak, program nadal działa: detekcja spada na kaskadę
Haara, a rozpoznawanie emocji (`--emocje`), ekran `05` i aktywny test życia
są pomijane (panel pokazuje wtedy czytelny komunikat o brakującym modelu).

> **Uwaga o ścieżce projektu:** biblioteka OpenCV na Windows ma problem z
> odczytem/zapisem plików, gdy pełna ścieżka do projektu zawiera znaki
> spoza ASCII (np. polskie „ł”, „ó” — jak w folderze
> `OneDrive - Zespół Szkół...`). Kod w tym repo radzi sobie z tym
> automatycznie (patrz [common/imgio.py](common/imgio.py) oraz mechanizm
> awaryjnego kopiowania kaskady Haara w
> [common/face_detector.py](common/face_detector.py)), więc nie trzeba
> przenosić projektu do innego folderu — ale warto o tym pamiętać, pisząc
> własny kod z `cv2.imread`/`cv2.imwrite`.

## Instalacja środowiska

### 1. Utwórz wirtualne środowisko

```powershell
cd "rozpoznawanie twarzy"
python -m venv .venv
.venv\Scripts\Activate.ps1
```

> **Uwaga dla uczniów — nie musisz pamiętać o aktywowaniu środowiska za
> każdym razem.** Na komputerze może być kilka różnych instalacji Pythona
> (np. Miniconda/Anaconda obok tego wirtualnego środowiska) — jeśli
> uruchomisz skrypt zwykłym poleceniem `python 04_rozpoznawanie_na_zywo.py`
> w terminalu, w którym akurat aktywny jest INNY Python (bez
> zainstalowanego `cv2`/`torch`), zobaczysz błąd
> `ModuleNotFoundError: No module named 'cv2'`. Każdy skrypt startowy tego
> projektu (`00_*`...`04_*`, `listuj_kamery.py`,
> `pobierz_zdjecia_nieznajomych.py`) sam to wykrywa i automatycznie
> uruchamia się ponownie właściwym interpreterem z `.venv` — zobaczysz
> wtedy tylko dodatkowy komunikat `[info] Uruchomiono przez... przelaczam
> na wirtualne srodowisko projektu`. Mechanizm ten opisany jest w
> [common/uruchom_w_venv.py](common/uruchom_w_venv.py).

### 2. Zależności dla sali bez GPU (domyślna)

Domyślny wariant to zwykły komputer z CPU:

```powershell
pip install -r requirements.txt
```

Do uruchamiania testów i pracy nad kodem doinstaluj też
`pip install -r requirements-dev.txt`.

> Preset sprzętu (np. `niski` na 8 GB RAM) wybierzesz potem przez
> `python -m projekt sprzet`; to polecenie działa też przed instalacją
> torcha.

### 3. Stanowisko z GPU (NVIDIA)

Sprzęt z GPU Blackwell (RTX PRO 500, `sm_120`) wymaga wersji PyTorch
zawierającej kernele dla CUDA 13.x; starsza paczka CUDA 12.6 może wykrywać
kartę, ale nie potrafi na niej wykonywać obliczeń. Dla Windows, pip i CUDA
13.0 zainstaluj:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade torch torchvision --index-url https://download.pytorch.org/whl/cu130
```

Nie instaluj CUDA 12.6 ani wersji nightly, jeśli powyższa stabilna paczka
CUDA 13.0 jest dostępna. Sprawdź faktyczne obliczenie na karcie:

```powershell
.\.venv\Scripts\python.exe -c "import torch; x=torch.randn(1024,1024,device='cuda'); print(torch.__version__, torch.cuda.get_device_name(0), (x@x).mean().item())"
```

Samo `torch.cuda.is_available()` nie wystarcza: może zwrócić `True`, mimo że
zainstalowanej paczce brakuje kerneli dla `sm_120`.

Potem doinstaluj resztę zależności:

```powershell
pip install -r requirements.txt
```

(Pip zauważy, że `torch`/`torchvision` są już zainstalowane we właściwej
wersji z GPU i ich nie nadpisze, o ile spełniają minimalne wersje z pliku.)

### 4. Podłącz kamerę RoWave RC16

Podłącz kamerę do portu USB (najlepiej USB 3.0, żeby zapewnić przepustowość
dla 4K/MJPG). Sprawdź w Menedżerze urządzeń Windows, że kamera jest
widoczna, i zamknij inne aplikacje, które mogą jej używać (Kamera Windows,
Teams, Zoom, OBS itd.) — tylko jedna aplikacja naraz może korzystać z
kamery.

Przy rozpoznawaniu na żywo program domyślnie zamawia 3840×2160 i wykonuje
detekcję na pełnej rozdzielczości odebranej klatki. Jeśli wybrana kamera
udostępnia inny tryb maksymalny, ustaw go przez `--szerokosc` i
`--wysokosc`; rzeczywisty rozmiar strumienia jest wypisywany po starcie.

Na laptopach z wbudowaną kamerą w systemie widoczne będą **co najmniej
dwie kamery** — wbudowana i RoWave RC16. Wszystkie skrypty w projekcie
(`00`, `01`, `04`) domyślnie same wykrywają dostępne kamery i **pytają w
konsoli, której użyć** (kamera z wykrytą rozdzielczością 3840×2160 jest
oznaczana jako najprawdopodobniej RoWave RC16). Możesz też pominąć to
pytanie, podając indeks wprost, np. `--kamera 1`. Aby sprawdzić indeksy
kamer z wyprzedzeniem, uruchom:

```powershell
python listuj_kamery.py
```

### 5. Panel GUI (opcjonalnie, ale wygodnie)

Panel to natywne okno systemowe z interfejsem webowym w stylu AdminLTE
(Bootstrap 5). Najprostsze uruchomienie: **dwuklik na pliku `Uruchom panel.bat`**
w folderze projektu. Plik sam znajduje Pythona z `.venv` (a gdy go nie ma —
launcher `py`/`python` z PATH) i otwiera okno panelu; przy błędzie pokazuje
czytelny komunikat i nie zamyka konsoli.

To samo z terminala:

```powershell
python gui/main.py
```

Panel prowadzi cały proces:

- **Detekcja na żywo** — ramki wokół twarzy, próg pewności, minimalna
  proporcja, FPS i liczba twarzy.
- **Rozpoznawanie** — po wczytaniu `models/wzorce_osob.json` pokazuje imię
  i podobieństwo; model wczytuje się w tle, a po treningu przeładowuje się
  bez restartu panelu. Suwak „korekta progu” działa jak `--korekta-progu`
  w `04_rozpoznawanie_na_zywo.py`. Karta **Wynik rozpoznawania** pokazuje
  TOP-3 kandydatów: pasek podobieństwa każdej osoby i pionowy znacznik progu
  decyzyjnego, dzięki czemu widać, jak blisko progu byli pozostali.
- **Dodaj twarz** — wpisujesz nazwę osoby i cel (np. 300 zdjęć), a panel
  zapisuje wycięte twarze 224×224 do `data/raw/<osoba>/` co ok. 0,3 s —
  dokładnie tak jak `01_zbieranie_danych.py` w trybie automatycznym.
  Przełącznik **Zapisz jako test trudny** kieruje zdjęcia do
  `data/raw_test/<osoba>/` — osobnego zbioru, którego nie używamy do treningu
  ani kalibracji progu.
- **Trening** — uruchamia `02_podzial_danych.py`, a potem
  `03_trenowanie_modelu.py --postep` w osobnym procesie; czyta maszynowe
  linie postępu (`[postep-start]`, `[postep]`), pokazuje pasek, etap i log.
  Nad panelem postępu jest karta **Ustawienia treningu**: gotowy szablon
  (automatyczny / CPU / GPU / własny), urządzenie, batch size, margines progu,
  warianty jasności, limit prototypów i liczbę workerów. Wybranie szablonu
  wypełnia pola, ale każdą wartość można zmienić ręcznie — panel przełączy
  się wtedy na „własny”. Pola są blokowane na czas treningu. Trening można
  przerwać przyciskiem „Przerwij”.
- **Ewaluacja** — uruchamia `07_ewaluacja.py --postep` w osobnym procesie
  i pokazuje raport: accuracy, FAR/FRR, EER, AUC, metryki na osobę,
  porównanie metod, wykresy PNG i galerię pomyłek. Karty i tabele pokazują
  też **95% przedziały ufności**. Szczegóły w sekcji
  [Krok 5 — ewaluacja modelu](#krok-5--ewaluacja-modelu).
- **Eksperymenty** — uruchamia `08_eksperymenty.py --postep` i pokazuje
  wpływ liczby zdjęć, jasności, `k` w k-NN i progu decyzyjnego: tabelę
  wyników, wykresy i automatyczne wnioski. Tabela wariantów ma kolumnę
  przedziału ufności accuracy. Szczegóły w sekcji
  [Krok 6 — eksperymenty](#krok-6--eksperymenty).
- **Dziennik eksperymentów** — czyta `wyniki/runs/` i pokazuje zapisane runy:
  ID, czas, nazwę, najważniejsze metryki i commit. Po kliknięciu **Pokaż**
  widać pełną konfigurację, metryki i artefakty (np. macierz pomyłek PNG).
  Zaznaczenie 2–6 runów i przycisk **Porównaj zaznaczone** budują tabelę
  metryk obok siebie — bez kamery i bez danych osobowych.
- **Test trudny** — uruchamia `09_test_trudny.py --postep --folder
  data/raw_test` i porównuje wynik z łatwym testem z kroku 5: tabela
  „łatwy vs trudny”, metryki na osobę, wykresy i przedziały ufności.
  Szczegóły w sekcji [Krok 7 — test trudny](#krok-7--test-trudny).
- **Baza twarzy** — miniatury, liczba zdjęć i usuwanie osoby (opcjonalnie z
  ponownym treningiem). Usunięcie ostatniej osoby czyści wzorce.

W oknie wybierasz kamerę, ustawiasz próg pewności i proporcję twarzy, a
podgląd pokazuje ramki i liczbę wykrytych twarzy. Panel korzysta z
`pywebview` i WebView2 (dołączony do Windows 10/11); pliki Bootstrapa leżą
w repo, więc internet nie jest potrzebny. Serwer działa wyłącznie na
`127.0.0.1`. Gdy WebView2 jest niedostępny, uruchom awaryjne GUI:

```powershell
python gui/tkinter_app.py
```

Emocje są w panelu **domyślnie wyłączone** — włączasz je przełącznikiem w
zakładce Rozpoznawanie. W szkole ich nie używaj (AI Act, art. 5 ust. 1
lit. f); patrz uwagi o prywatności wyżej.

## Testy automatyczne i CI

Projekt ma ponad 450 testów `pytest`, które nie potrzebują kamery, GPU ani
prawdziwych zdjęć uczniów. To pierwsza linia obrony przed sytuacją, w której
poprawka jednego kroku po cichu psuje inny — np. zmiana progu w rejestrze
albo formatu pliku wzorców.

### Co jest sprawdzane

- **Metryki** (`tests/test_metryki.py`) — FAR, FRR, EER, AUC, accuracy,
  przedziały ufności Wilsona i bootstrapu oraz decyzje progowe.
- **Rejestr obecności** (`tests/test_rejestr.py`) — zapis, odstęp 5 minut,
  ręczne dopisywanie, retencja, usuwanie dnia, eksport CSV i trwałość
  ustawienia „zapis włączony”. Każdy test dostaje tymczasową bazę SQLite.
- **Antyspoofing** (`tests/test_liveness.py`) — zakresy cech, decyzja
  „żywa/podejrzana”, zapis próbek i raport z oceny zbioru na sztucznych
  obrazach.
- **Aktywny test życia** (`tests/test_active_liveness.py`) — EAR i obrót
  głowy na sztucznych landmarkach, pełna maszyna stanów (sukces, brak
  mrugnięcia, brak obrotu, zniknięcie twarzy) i decyzja łączna z oceną
  pasywną. Testy nie wymagają MediaPipe ani modelu.
- **Uczony antyspoofing** (`tests/test_uczony_antyspoofing.py`) — cechy,
  podział całymi grupami bez przecieku, regresja logistyczna, metryki,
  zapis/odczyt modelu JSON oraz trening na syntetycznym zbiorze demo.
- **Fuzja metod** (`tests/test_fuzja_zycia.py`) — dobór wagi na walidacji,
  łączenie składników, użycie zapisanego podziału grup i kalibracja na
  małym, sztucznym zbiorze.
- **Rozpoznawanie i model** (`tests/test_rozpoznawanie.py`) — wczytywanie
  wzorców, walidacja wersji pliku, wybór najlepszego kandydata, korekta progu
  i przygotowanie obrazu do sieci.
- **XAI** (`tests/test_xai.py`) — podobieństwo do prototypów, sortowanie
  najbliższych wzorców i mapa okluzji na małym sztucznym obrazie.
- **API panelu** (`tests/test_api.py`) — walidacja parametrów i przepływ
  rejestru na udawanym strumieniu kamery (bez otwierania sprzętu).
- **Dokumentacja** (`tests/test_dokumentacja.py`) — każdy link względny w
  plikach `.md` musi prowadzić do istniejącego pliku lub folderu.

### Jak uruchomić testy

```powershell
pip install -r requirements-dev.txt
python -m pytest
```

Przydatne warianty:

```powershell
# tylko jeden plik, z nazwami testów
python -m pytest tests/test_metryki.py -v

# pokrycie kodu (progi i zakresy są w pyproject.toml)
python -m pytest --cov --cov-report=term-missing

# styl i kolejność importów
python -m ruff check .

# automatyczne poprawki bezpiecznych uwag
python -m ruff check . --fix

# zatrzymaj się na pierwszym błędzie
python -m pytest -x
```

Testy nie zapisują nic w `data/` ani `models/`: używają katalogów
tymczasowych (`tmp_path`), a strumień kamery i silnik modelu są podstawiane
przez proste obiekty testowe. Dzięki temu cały zestaw nie wymaga GPU.

### CI na GitHubie

Plik [`.github/workflows/testy.yml`](.github/workflows/testy.yml) uruchamia
`ruff` i `pytest --cov` po każdym pushu do `main` i przy każdym pull
requeście. CI używa Ubuntu, Pythona 3.12, lekkiego PyTorcha CPU oraz
`opencv-python-headless` — czyli środowiska bez karty graficznej i bez
kamery. Zielony znaczek przy commicie oznacza, że lint, testy i próg
pokrycia (obecnie 55%) przeszły.

### Jak dodać własny test

1. Utwórz plik `tests/test_nazwa.py`.
2. Nazwij funkcję `test_...` i użyj zwykłych `assert`.
3. Dane tymczasowe twórz w `tmp_path`, a nie w `data/`.
4. Uruchom `python -m pytest tests/test_nazwa.py -v`.

Dobre pytanie na start: „co może się zepsuć, gdy zmienię tę funkcję?”. Test
powinien odpowiedzieć na to pytanie konkretnym przykładem, a nie kopiować
implementacji.

## Tutorial krok po kroku

> Ten sam proces możesz przejść w panelu **Dodaj twarz → Trening →
> Ewaluacja → Eksperymenty → Test trudny → Rozpoznawanie** (patrz sekcja
> [Panel GUI](#5-panel-gui-opcjonalnie-ale-wygodnie)).
> Poniższe kroki pokazują, co dokładnie dzieje się pod spodem — warto je
> przejść przynajmniej raz z konsoli, żeby zobaczyć surowe komunikaty.

### Krok -1 — bezpieczny start bez kamery (sandbox)

Jeśli chcesz zacząć lekcję bez zgód, kamery i danych osobowych, użyj
syntetycznych twarzy:

```powershell
python -m projekt doctor   # sprawdź środowisko
python -m projekt sprzet   # sprawdź RAM/CPU/GPU i zalecany tryb
python -m projekt demo     # wygeneruj dane i uruchom lab 01
```

Po lekcji usuń dane osobowe i modele:

```powershell
python -m projekt cleanup            # tylko podgląd, nic nie usuwa
python -m projekt cleanup --yes      # czyści data/, models/, logs/, wyniki/
```

`cleanup` domyślnie zostawia `common/modele/` (pobrane modele wstępne) i
pliki `.gitkeep`. Jeśli chcesz usunąć także modele wstępne, dodaj
`--modele-wstępne`; jeśli chcesz zachować wytrenowane modele, dodaj
`--zachowaj-modele`. Po `--yes` komenda sprawdza, czy w `data/`, `models/`,
`logs/` i `wyniki/` nie zostały żadne pliki poza `.gitkeep`.

Na słabym komputerze (8 GB RAM, mało rdzeni albo mało miejsca na dysku)
`sprzet` podpowie preset `niski`:

```powershell
python 03_trenowanie_modelu.py --preset niski
```

Preset `niski` używa CPU, małej paczki, mniej wariantów jasności i zera
workerów. To nie gorsza wersja projektu — to świadomy wybór, żeby lekcja
się odbyła.

Ręcznie:

```powershell
python -m common.sandbox --katalog data/sandbox --osoby 3 --zdjec 24 --seed 42
python scripts/lab_01_okulary.py --dane data/sandbox
```

Powstanie `data/sandbox/` z rysunkami twarzy i `metryki.csv`. To **nie są
zdjęcia prawdziwych osób** — można ich używać bez zgód i bez kamery.
Szczegóły i ograniczenia: `docs/SANDBOX.md`. Scenariusz lekcji:
`materialy_dla_nauczyciela/scenariusze/00_ai_wokol_nas_45min.md`.

Po pierwszym labie możesz pokazać prawdziwe uczenie sieci (epoki, strata,
overfitting):

```powershell
python scripts/lab_02_mala_siec.py --dane data/sandbox --epoki 30
python scripts/lab_03_embeddingi.py --dane data/sandbox --metoda pca
```

Następnie pokaż, że średnia może ukryć nierówności oraz że model można
„zepsuć” warunkami zdjęcia:

```powershell
python scripts/lab_04_bias.py --dane data/sandbox
python scripts/lab_05_red_team.py --dane data/sandbox
```

Lab 04 liczy accuracy w podgrupach (okulary, czapka, uśmiech, jasność)
z przedziałami ufności. Lab 05 testuje model pod symulowanymi atakami
(jasność, rozmycie, szum, JPEG, zasłonięta twarz, mała rozdzielczość)
i przypomina zasady etyki. Oba zapisują raport Markdown w
`data/sandbox/wyniki/`.

Lab 06 pokazuje, że etykieta też jest kosztem — porównuje losowe
wybieranie zdjęć do oznaczenia z aktywnym uczeniem, które pyta o przykłady
najmniej pewne dla modelu:

```powershell
python scripts/lab_06_aktywne_uczenie.py --dane data/sandbox
```

Wynik to krzywa accuracy w zależności od liczby oznaczonych zdjęć,
liczba etykiet potrzebna do osiągnięcia progu oraz raport z pytaniami do
dyskusji. Przy małej liczbie zdjęć różnica może być przypadkiem — to część
lekcji, nie błąd.

Każde laboratorium możesz uruchomić i automatycznie sprawdzić jednym
poleceniem:

```powershell
python -m projekt lab 1 --sprawdz
python -m projekt lab 6 --sprawdz --json
python -m projekt lab 1 --sprawdz --uczen ala
```

Kontrola sprawdza strukturę raportu JSON (pola, zakresy 0–1, macierze,
przedziały ufności), a nie „dobroć” wyniku. `--tylko-sprawdz` sprawdza
istniejący raport bez ponownego uruchamiania laboratorium. Wynik sprawdzenia
trafia do `data/lab/wyniki.jsonl`; `--uczen ala` dopisze pseudonim (bez
imienia i nazwiska), a `--bez-zapisu` wyłączy zapis, np. w CI.

Jeśli chcesz porównywać warianty, dodaj `--zapisz-run` do laboratorium i użyj
dziennika:

```powershell
python scripts/lab_01_okulary.py --dane data/sandbox --zapisz-run
python -m projekt runs list
```

Ten sam dziennik jest też w panelu: zakładka **Dziennik eksperymentów**
pokazuje listę runów, szczegóły z artefaktami i porównanie 2–6 runów.

Zakładka **Porównanie modeli** trenuje na tych samych danych trzy metody
(regresja logistyczna, 1-NN i mała sieć MLP), pokazuje accuracy, F1 macro,
FAR/FRR przy wybranym progu oraz trzy macierze pomyłek obok siebie. Suwak
progu pozwala zobaczyć, jak fałszywe akceptacje i odrzucenia zmieniają się
razem — bez kamery i bez danych osobowych.

#### Notebooki laboratoryjne

Dla uczniów, którzy wolą pracę krok po kroku w Jupyter Lab albo VS Code,
te same tematy są w sześciu notebookach:

| Notebook | Temat |
| --- | --- |
| `notebooks/01_dane_i_etykiety.ipynb` | dane, etykiety i podział trening/test |
| `notebooks/02_mala_siec.ipynb` | epoki, strata i overfitting |
| `notebooks/03_embeddingi.ipynb` | PCA i 1-NN w przestrzeni cech |
| `notebooks/04_bias.ipynb` | accuracy w podgrupach i przedziały ufności |
| `notebooks/05_red_team.ipynb` | symulowane ataki i zasady etyki |
| `notebooks/06_aktywne_uczenie.ipynb` | aktywne uczenie kontra losowe etykiety |

Każdy notebook ma cele, zadania, asercje i pytania do dyskusji. Pierwsza
komórka sama wygeneruje dane syntetyczne, jeśli ich nie ma. Szczegóły i
sposób uruchomienia: [`notebooks/README.md`](notebooks/README.md).

Test struktury i wykonania notebooków:

```powershell
python -m pytest -q tests/test_notebooks.py
```

Po lekcji możesz wygenerować raport dla nauczyciela z quizów, eksperymentów i laboratoriów:

```powershell
python -m projekt nauczyciel --md raport.md --csv oceny.csv
```

Raport czyta też wyniki laboratoriów z `data/lab/wyniki.jsonl`. `--laby`
wskazuje inny plik, a `--bez-labow` pomija laboratoria:

```powershell
python -m projekt nauczyciel --laby inne_wyniki.jsonl
python -m projekt nauczyciel --bez-labow
```

Oceny można też wyeksportować do LMS:

```powershell
python -m projekt nauczyciel --lms-csv oceny_lms.csv
python -m projekt nauczyciel --lms-scorm raport_scorm.zip
```

`--lms-csv` tworzy szeroką tabelę (uczeń w wierszu, quizy w kolumnach,
zaliczone laboratoria w kolumnie `lab_zaliczone`), a `--lms-scorm` pakiet
SCORM 1.2 z raportem informacyjnym. Pełne LTI
wymaga serwera i kluczy, więc go nie udajemy — szczegóły w
`docs/SPRINT_3.md`.

W panelu jest też zakładka **Quiz** — cztery zestawy pytań z wyjaśnieniami,
wynikiem i lokalnym eksportem CSV dla nauczyciela. Quiz zapisuje również
identyfikatory błędnych pytań, więc raport pokazuje typowe trudności.
Projekty zaliczeniowe: `materialy_dla_nauczyciela/projekty/`.

Po całym cyklu możesz zmierzyć efekty nauczania. Protokół (pre/post, SUS,
wywiady, ochrona danych) jest w `docs/PILOTAZ.md`, a arkusz i testy w
`materialy_dla_nauczyciela/ocenianie/`. Analiza jednym poleceniem:

```powershell
python -m projekt pilotaz --csv arkusz_zbiorczy.csv --md raport_pilotazu.md
```

Panel jest po polsku, ale kluczowe ścieżki (nawigacja, tytuły widoków,
status, etykiety statystyk) mają angielskie tłumaczenie. Otwórz
`http://127.0.0.1:5000/?lang=en` albo kliknij **EN/PL** w nagłówku. Skrót
po angielsku: [README.en.md](README.en.md).

Dostępność panelu (klawiatura, czytnik ekranu, kontrast) opisuje
`docs/DOSTEPNOSC.md`. Automatyczny audyt:

```powershell
python scripts/audyt_dostepnosci.py
```

### Krok 0 — szybki test detekcji (bez rozpoznawania)

Zanim zaczniecie zbierać dane i trenować model, warto sprawdzić, że kamera
i sama detekcja twarzy działają:

```powershell
python 00_test_detekcji.py
```

Powinno pojawić się okno podglądu z kamery z **żółtą ramką** wokół każdej
wykrytej twarzy (bez żadnego imienia — na tym etapie system jeszcze nikogo
nie rozpoznaje, tylko wykrywa, że w kadrze *jest jakaś* twarz). Naciśnij
`q`, aby zakończyć.

### Krok 1 — zbieranie danych treningowych

Dla **każdej osoby**, którą system ma rozpoznawać, uruchom:

```powershell
python 01_zbieranie_danych.py --osoba jan_kowalski --cel 250
```

Jeśli chcesz zapisywać materiał z pełnego 4K, dopisz
`--szerokosc 3840 --wysokosc 2160`.

- Pojawi się podgląd z kamery z zieloną ramką wokół wykrytej twarzy.
- Naciśnij `SPACJĘ`, aby zapisać pojedyncze zdjęcie, albo `a`, aby włączyć
  automatyczne zapisywanie co ok. 0.3 sekundy.
- Podczas zbierania **ruszaj lekko głową** (patrz w bok, w górę, w dół),
  zmieniaj wyraz twarzy, jeśli to możliwe — poproś o zmianę oświetlenia.
- Zbieraj zdjęcia także na **różnych tłach**. Kadrowanie ogranicza ich wpływ,
  ale nie zastąpi przykładów twarzy w warunkach, w których system będzie używany.
- Zdjęcia trafiają do `data/raw/jan_kowalski/`.
- Powtórz dla każdej osoby (np. wszystkich uczniów w grupie).

> Wskazówka dydaktyczna: warto też zebrać folder osoby "obcy"/"nieznany" ze
> zdjęciami osób spoza grupy (np. z internetu, za zgodą, albo zdjęcia
> nauczyciela) — pomocniczy skrypt `pobierz_zdjecia_nieznajomych.py` robi to
> automatycznie. Te zdjęcia NIE są używane do trenowania żadnej wagi — służą
> wyłącznie do automatycznej kalibracji progu podobieństwa w kroku 3 (patrz
> niżej), więc ich stylistyczna odmienność od zdjęć z kamery nie stanowi
> już problemu (w odróżnieniu od podejścia klasyfikacyjnego).
>
> **Test trudny zbieraj osobno.** Zdjęcia do kroku 7 (inny dzień, inne
> światło, inne urządzenie) zapisuj do `data/raw_test`, a nie do
> `data/raw` — dopisz `--folder data/raw_test`:
>
> ```powershell
> python 01_zbieranie_danych.py --osoba jan_kowalski --cel 80 --folder data/raw_test
> ```
>
> Dzięki temu zdjęcia testowe nigdy nie trafią do treningu ani do kalibracji
> progu. W panelu robi to przełącznik **Zapisz jako test trudny**.

### Krok 2 — podział na zbiór treningowy, walidacyjny i testowy

```powershell
python 02_podzial_danych.py
```

Domyślnie **70%** zdjęć każdej osoby trafia do treningu, **15%** do
walidacji, a **15%** do testu. Można to zmienić parametrami `--val-split`
i `--test-split` (np. `--val-split 0.1 --test-split 0.2`). Wynik trafia do
`data/processed/train/`, `data/processed/val/` i `data/processed/test/`.

Po co aż trzy zbiory?

- **train** — z niego krok 3 buduje wzorce tożsamości,
- **val** — na nim kalibrujemy próg decyzyjny; model nie uczy się na tych
  zdjęciach, ale „widzi” je pośrednio przy wyborze progu,
- **test** — leży nietknięty do samego końca. Sięgają po niego dopiero
  skrypty `07` i `08`, żeby zmierzyć ostateczną jakość.

Gdyby próg ustawić i raportować na tym samym zbiorze, wynik byłby
**optymistyczny** — próg „dopasowałby się” do tych zdjęć. Test ma to
wyeliminować. To jedna z najważniejszych zasad oceny modeli.

> Przy małych zbiorach podział 15/15% daje kilkadziesiąt zdjęć testowych.
> Jedna pomyłka zmienia wtedy wynik o kilka punktów procentowych — dlatego
> w raportach podajemy też surowe liczby, a nie tylko procenty.

### Krok 3 — budowanie wzorców tożsamości i kalibracja progu

```powershell
python 03_trenowanie_modelu.py
```

Skrypt:

1. Liczy embeddingi (wektory opisujące wygląd twarzy) wszystkich zdjęć
   treningowych, używając zamrożonej sieci MobileNetV3-Small (wagi
   ImageNet, bez żadnego dotrenowywania). Przed ekstrakcją zmniejsza wycinek
   do środkowych 82% szerokości i wysokości, żeby skupić cechy na twarzy.
   Każde zdjęcie liczy także przy trzech poziomach jasności, żeby wzorce
   obejmowały różnice ekspozycji.
2. Zachowuje wiele wzorców zdjęć każdej znanej osoby, aby objąć różne pozy
   i oświetlenie zamiast sprowadzać je do jednego średniego wektora.
3. Na zbiorze walidacyjnym (w tym zdjęciach "nieznajomy", jeśli je zebrano)
   automatycznie **kalibruje próg podobieństwa** oddzielający "to ta osoba"
   od "to ktoś inny"; próg jest ograniczony maksymalnie do **87%**, żeby
   łatwiej rozpoznać twarz przy zmianie pozy lub oświetlenia — patrz wartości w konsoli i wykres
   `models/kalibracja_progu.png`.
4. Zapisuje wzorce i progi do `models/wzorce_osob.json`.

Po zmianie sposobu kadrowania trzeba ponownie uruchomić ten krok — starsze
wzorce są celowo odrzucane, ponieważ nie pasują do nowych embeddingów.

Opcja `--postep` wypisuje maszynowe linie `[postep-start] <faza> <total>` i
`[postep] <faza> <zrobione>` zamiast zwykłego postępu w konsoli. Używa jej
panel GUI, żeby przesuwać pasek treningu; ręcznie zwykle nie jest potrzebna.

Ten krok trwa sekundy do (przy bardzo dużych zbiorach) kilkudziesięciu
sekund — w odróżnieniu od poprzedniego podejścia (klasyfikacja) nie ma tu
żadnej pętli uczenia, ale GPU przyspiesza liczenie embeddingów. Zwróćcie uwagę
na komunikat `[uwaga] Slaba separowalnosc...`, jeśli się pojawi — oznacza
on, że zdjęcia jakiejś osoby są zbyt podobne do zdjęć "obcych" (np. za mało
zróżnicowane oświetlenie/kąty) i warto zebrać więcej danych.

### Ustawienia treningu i presety CPU/GPU

Ten krok nie ma epok — MobileNetV3-Small jest zamrożony, a „trening” to
policzenie embeddingów, zapisanie prototypów i kalibracja progu. Zamiast
epok ustawiamy więc rzeczy, które naprawdę wpływają na wynik i czas:

| Ustawienie | Znaczenie | Domyślnie |
| --- | --- | --- |
| `--urzadzenie` | `auto`, `cpu` albo `gpu` | `auto` |
| `--batch-size` | ile zdjęć naraz liczy sieć | `32` |
| `--margines-bezpieczenstwa` | o ile podnieść próg (ostrożność) | `0.03` |
| `--warianty-jasnosci` | mnożniki jasności (każdy to dodatkowy embedding) | `0.65,1.0,1.4` |
| `--maks-wzorcow-na-jasnosc` | ile prototypów zachować na wariant i osobę | `128` |
| `--workers` | ile procesów wczytuje zdjęcia | `2` |

Najszybciej wybrać gotowy szablon:

```powershell
python 03_trenowanie_modelu.py --preset auto   # GPU, jeśli naprawdę działa
python 03_trenowanie_modelu.py --preset cpu    # mniejsza paczka, bez CUDA
python 03_trenowanie_modelu.py --preset gpu    # większa paczka, wymaga CUDA
```

Preset wypełnia wartości, ale **możesz je nadpisać pojedynczo** — np.
„CPU, ale większa paczka”:

```powershell
python 03_trenowanie_modelu.py --preset cpu --batch-size 32
```

Wybór `--preset gpu` lub `--urzadzenie gpu` jest świadomą deklaracją: jeśli
CUDA nie jest dostępna albo PyTorch nie ma jąder dla tej karty, skrypt kończy
się **czytelnym błędem** zamiast po cichu przechodzić na CPU. Tryb `auto`
zachowuje się ostrożnie: próbuje GPU, a w razie problemu wraca na CPU.

Ustawienia trafiają do `models/wzorce_osob.json` w polu
`ustawienia_treningu`, więc karta modelu (krok 16) potrafi później powiedzieć,
na czym i z jakimi parametrami powstał model. Skrypty 07 i 08 czytają stamtąd
listę wariantów jasności, żeby policzyć trening dokładnie tak samo.

> **Uwaga:** więcej wariantów jasności i większy limit prototypów zwiększają
> dokładność na różnym oświetleniu, ale też czas i rozmiar pliku wzorców.
> Zaczynaj od domyślnych wartości, zmieniaj po jednej i porównuj raporty.

### Krok 4 — rozpoznawanie na żywo

```powershell
python 04_rozpoznawanie_na_zywo.py --korekta-progu 0.05
```

Domyślnie skrypt zamawia 4K (3840×2160), a detektor i rozpoznawanie pracują
na pełnym rozmiarze odebranej klatki. Po starcie konsola i podgląd pokażą
faktyczne wymiary klatek; do innego trybu użyj `--szerokosc` i `--wysokosc`.
Obraz jest skalowany wyłącznie na potrzeby wyświetlania w oknie.

Otworzy się podgląd z kamery z ramkami i etykietami rozpoznanych osób wraz
z procentowym podobieństwem. `--korekta-progu` pozwala szybko zaostrzyć
(wartość dodatnia) lub złagodzić (wartość ujemna) rozpoznawanie bez
ponownego uruchamiania kroku 3. Naciśnij `q`, aby zakończyć.

### Krok 5 — ewaluacja modelu

Skrypt `07_ewaluacja.py` odpowiada na pytanie **„jak dobrze działa model
i gdzie się myli?”** — zamiast tylko „czy działa”. Uruchom po treningu:

```powershell
python 07_ewaluacja.py
```

Skrypt liczy embeddingi zbioru **testowego** (`data/processed/test`),
a progi decyzyjne dobiera na zbiorze **walidacyjnym**. Jako „obcych” używa
zdjęć klasy `nieznajomy` ze zbiorów `train` i `test` — celowo **bez**
`val`, bo walidacja posłużyła do kalibracji progów. Wyznacza:

- **accuracy** — odsetek znanych twarzy rozpoznanych poprawnie,
- **precision / recall / F1** dla każdej osoby (czy model nie myli jej
  z innymi i czy jej nie odrzuca),
- **macierz pomyłek** — tabelę „kogo z kim myli” (wiersze = prawda,
  kolumny = decyzja modelu),
- **FAR** (*False Acceptance Rate*) — odsetek obcych zaakceptowanych jako
  znana osoba. W szkole to najważniejszy błąd: system wpuszcza kogoś, kogo
  nie powinien,
- **FRR** (*False Rejection Rate*) — odsetek znanych osób odrzuconych jako
  „Nieznana osoba”,
- **EER** — punkt, w którym FAR = FRR; jedna liczba do porównywania metod,
- **AUC** — jak dobrze sam ranking podobieństw rozdziela swoich od obcych
  (1,0 = idealnie, 0,5 = losowo),
- **95% przedziały ufności** dla accuracy, FAR i FRR (metoda Wilsona) oraz
  dla EER i AUC (bootstrap) — czyli informację, jak niepewny jest każdy
  wynik przy tej liczbie zdjęć. Wyjaśnienie w sekcji
  [Przedziały ufności](#przedziały-ufności--jak-czytać-niepewność-wyniku).

Na koniec porównuje trzy metody na **tych samych embeddingach**:
prototypy z pliku wzorców (tak jak `04`), **k-NN** oraz **regresję
logistyczną** z `scikit-learn`. To dobra lekcja: te same cechy i różne
sposoby podejmowania decyzji dają różne wyniki — deep learning nie zawsze
jest ostatnim słowem.

Przykładowe wyniki na zbiorze testowym (130 znanych zdjęć + 128 obcych):

| Metoda | Accuracy | 95% CI accuracy | FAR | FRR | EER | AUC |
| --- | --- | --- | --- | --- | --- | --- |
| Prototypy (progi z `03`) | 100,0% | 97,1–100,0% | 0,0% | 0,0% | 0,0% | 1,000 |
| k-NN (k = 5) | 100,0% | 97,1–100,0% | 4,7% | 0,0% | 0,0% | 1,000 |
| Regresja logistyczna | 96,9% | 92,4–98,8% | 0,8% | 3,1% | 2,7% | 0,999 |

Widać ciekawą rzecz: k-NN ma idealne accuracy, ale wpuszcza 4,7% obcych,
a regresja jest ostrożniejsza — rzadziej wpuszcza obcego, za to częściej
odrzuca swoich. **Nie ma jednej „najlepszej” metody** — wybór zależy od
tego, który błąd jest w danym zastosowaniu gorszy.

Przedział ufności mówi, jak precyzyjny jest pomiar. Dla prototypów accuracy
100% ma przedział 97,1–100,0%, a FAR 0% — przedział 0,0–2,9%. To znaczy:
przy innych 130 zdjęciach testowych wynik mógłby wyjść trochę gorszy, nawet
gdyby model się nie zmienił. Przy 128 obcych zdjęciach jeden fałszywy alarm
to skok FAR o 0,8 pkt proc., więc przedział jest szeroki. Przedziały metod
mogą na siebie nachodzić — wtedy **nie wolno** ogłaszać, że jedna metoda
jest lepsza. Potrzeba więcej danych albo trudniejszego testu.

Wyniki trafiają do:

```
models/ewaluacja/raport_ewaluacji.json   # wszystkie liczby, przedziały ufności i ostrzeżenia
models/ewaluacja/wykresy/*.png           # macierz, rozkład, FAR/FRR, PCA, porównanie, CI
models/ewaluacja/pomylki/*.jpg           # galeria najciekawszych błędów
```

Opcje przydatne na lekcji: `--k-sasiadow 7` (inne `k` w k-NN),
`--maks-pomylek 12` (ile zdjęć zapisać do galerii; `0` = nie zapisuj),
`--n-bootstrap 400` (ile losowań bootstrapu dla EER/AUC; mniej = szybciej,
ale szerszy i mniej stabilny przedział) oraz `--postep` (maszynowe linie
postępu dla panelu GUI).

> **Metodologia — dlaczego ten wynik jest uczciwy.** Próg każdej osoby
> pochodzi z kroku 3 i został skalibrowany na zbiorze walidacyjnym. Próg
> EER dla k-NN i regresji logistycznej także wybieramy na walidacji, a
> dopiero potem **bez zmian** stosujemy do testu. Same metryki liczymy
> wyłącznie na zbiorze testowym, którego nie użyto ani do budowy wzorców,
> ani do wyboru progu — dlatego nie jest on „dopasowany” do danych
> kalibracyjnych.
>
> To różnica między eksperymentem a chwaleniem się wynikiem. Zdjęcia obcych
> pochodzą z klas `nieznajomy` w `train` i `test` (bez `val`), więc FAR
> też nie jest policzony na danych kalibracyjnych.
>
> **Test jest mały.** Przy 15% zbioru to zwykle kilkadziesiąt zdjęć na
> osobę. Jedna pomyłka zmienia accuracy o kilka punktów procentowych.
> Dlatego wynik 100% na teście nie oznacza „model jest idealny” — oznacza
> „ten konkretny test nie pokazał błędu”. Ostrzeżenia są zapisane w
> raporcie JSON i pokazane w panelu.
>
> **Przedział ufności to nie ozdoba.** Każda liczba w raporcie ma obok
> siebie przedział 95%. Jeśli dwa warianty mają accuracy 100% i 98%, ale
> ich przedziały mocno na siebie nachodzą, to różnica może być zwykłym
> przypadkiem — zależy, które konkretnie zdjęcia wylosowano do testu.
> Porównuj przedziały, nie tylko wartości środkowe.

### Jak czytać wykresy z ewaluacji

- **Rozkład podobieństw** — niebieski słupek po prawej to znane twarze,
  pomarańczowy po lewej to obcy. Im mniejsze nachodzenie na siebie, tym
  łatwiej dobrać próg.
- **Kompromis FAR / FRR** — przesuwając próg w prawo, rzadziej wpuszczamy
  obcych (FAR spada), ale częściej odrzucamy swoich (FRR rośnie).
  Czerwona i niebieska linia przecinają się w punkcie EER.
- **Macierz pomyłek** — duże liczby na przekątnej to trafienia; wszystko
  poza przekątną to błędy. Kolumna „Nieznana osoba” pokazuje, ile twarzy
  danej osoby model odrzucił.
- **PCA** — rzutowanie embeddingów na 2 wymiary. Jeśli klastry osób są
  rozdzielone, model dobrze opisuje różnice między ludźmi; punkty obcych
  powinny leżeć poza klastrami.
- **Porównanie metod** — accuracy (zamknięta, bez opcji „nieznana”)
  i EER dla prototypów, k-NN i regresji logistycznej.
- **Przedziały ufności (95%)** — słupek to zmierzona wartość, a czarny
  odcinek to przedział. Krótki odcinek = precyzyjny pomiar; długi = mało
  danych albo wynik blisko 0%/100%, gdzie przedział z natury jest szerszy.
  Jeśli przedziały dwóch metod zachodzą na siebie, nie twierdź, że jedna
  jest lepsza.

### Krok 6 — eksperymenty

Skrypt `08_eksperymenty.py` zadaje pytanie, które jest sednem nauki:
**co się stanie, jeśli zmienimy jedną rzecz?** Zmieniamy tylko jeden
parametr, resztę zostawiamy bez zmian, mierzymy wynik i porównujemy.
Jeśli zmienimy wszystko naraz, nie będziemy wiedzieć, co naprawdę
wpłynęło na wynik.

```powershell
python 08_eksperymenty.py
```

Skrypt przeprowadza cztery eksperymenty:

1. **Liczba zdjęć** — 50, 100, 200 lub wszystkie zdjęcia na osobę.
   Pytanie: czy więcej danych zawsze oznacza lepszy model?
2. **Jasność** — tylko oryginalne zdjęcia vs trzy warianty jasności
   (0,65 / 1,0 / 1,4), tak jak w treningu `03`.
   Pytanie: czy augmentacja jasności naprawdę pomaga?
3. **`k` w k-NN** — 1, 3, 5, 9 i 15 sąsiadów.
   Pytanie: czy patrzeć tylko na najbliższe zdjęcie, czy na kilka
   i uśredniać decyzję?
4. **Próg decyzyjny** — od 0,50 do 0,95 co 0,05.
   Pytanie: gdzie jest granica między „wpuszczam swoich” a „nie wpuszczam
   obcych”?

Dla każdego wariantu liczone są te same metryki co w kroku 5: accuracy
zamknięta (kogo-kim, bez odrzucania), accuracy otwarta (z opcją
„nieznana osoba”), FAR, FRR, EER i AUC — każda z 95% przedziałem ufności.
Próg decyzyjny wybieramy w punkcie EER **na zbiorze walidacyjnym** i
stosujemy bez zmian do **testu** — tam też liczymy wszystkie metryki. Dzięki
temu eksperymenty oceniają uczciwie, a nie na danych, z których wybierano
próg.

Przykładowe wyniki na danych projektu (3 osoby, 615 znanych zdjęć
treningowych + 106 obcych, 130 znanych zdjęć testowych + 22 obcych,
ok. 44 s na GPU):

| Eksperyment | Wariant | Acc. zamk. | Acc. otw. | EER |
| --- | --- | --- | --- | --- |
| Liczba zdjęć | 50 | 100,0% | 100,0% | 0,4% |
| Liczba zdjęć | 100 | 100,0% | 100,0% | 0,0% |
| Liczba zdjęć | 200 / wszystkie | 100,0% | 100,0% | 0,0% |
| Jasność | tylko oryginał | 100,0% | 100,0% | 0,0% |
| Jasność | 3 warianty | 100,0% | 100,0% | 0,0% |
| k-NN | k = 1 / 3 / 5 / 9 / 15 | 100,0% | 100,0% | 0,0% |
| Próg 0,50 | — | 100,0% | 100,0% | FAR 100%, FRR 0% |
| Próg 0,85–0,90 | — | 100,0% | 100,0% | FAR 0%, FRR 0% |
| Próg 0,95 | — | 93,8% | 93,8% | FAR 0%, FRR 6,2% |

Na tych danych accuracy jest **sufitowa** (100% w każdym wariancie), więc
różnice widać dopiero w EER, FAR i w tabeli progów. To też jest lekcja:
przy łatwym zbiorze trzeba patrzeć na trudniejsze miary, a nie tylko na
jedną „ładną” liczbę.

Przedział 95% accuracy dla wariantu „wszystkie” to 97,1–100,0%, czyli ma
szerokość ok. 2,9 pkt proc. **Każda różnica między wariantami mniejsza niż
ta szerokość może być tylko szumem losowania zdjęć testowych**, a nie
prawdziwą różnicą. To dlatego tabela wariantów ma kolumnę CI — bez niej
łatwo przeceniłoby się znaczenie drobnych skoków.

Dwa efekty warte omówienia z klasą:

- **Sufit danych.** Skrypt `03` ogranicza liczbę prototypów do 128 na
  wariant jasności. Dlatego warianty „200” i „wszystkie” mają tyle samo
  prototypów (1152) i dają identyczny wynik — dodatkowe zdjęcia nie
  zmieniają decyzji, dopóki nie podniesiemy tego limitu. „Więcej danych”
  działa tylko do granicy ustawionej przez projekt modelu. Przy 50
  zdjęciach na osobę EER rośnie tylko do 0,4%, a FAR wynosi 3,1% zamiast
  4,7–6,3% — pozornie „lepiej”. Przy 128 zdjęciach testowych jedna
  zaakceptowana twarz zmienia FAR o 0,8 pkt proc., więc takie różnice to
  szum, nie dowód. Na trudniejszym zbiorze różnica byłaby większa.
- **Próg to wybór, nie prawda.** Przy progu 0,50 model wpuszcza
  wszystkich obcych (FAR 100%). Przy 0,85–0,90 nie wpuszcza żadnego
  obcego i nie odrzuca swoich (FAR 0%, FRR 0%). Przy 0,95 zaczyna
  odrzucać 6,2% swoich, bo próg jest zbyt ostry. Nie ma progu idealnego —
  wybór zależy od tego, co w danym zastosowaniu jest gorsze.

Wyniki trafiają do:

```
models/eksperymenty/raport_eksperymentow.json  # wszystkie liczby, wnioski, ostrzeżenia
models/eksperymenty/wyniki.csv                 # tabela do Excela (separator ";")
models/eksperymenty/wykresy/*.png              # cztery wykresy opisane niżej
```

Opcje: `--batch-size 16` (ile zdjęć naraz trafia do sieci), `--seed 42`
(powtarzalność), `--n-bootstrap 300` (losowania bootstrapu dla EER/AUC;
zmniejszenie przyspiesza kosztem mniej stabilnego przedziału) oraz
`--postep` (maszynowe linie postępu dla panelu GUI).

### Jak czytać wykresy z eksperymentów

- **Wpływ liczby zdjęć** — trzy linie: accuracy zamknięta, accuracy
  otwarta i EER (im niżej, tym lepiej). Płaska linia przy 200 i
  „wszystkie” to właśnie efekt limitu prototypów.
- **Wpływ jasności** — słupki obok siebie dla samego oryginału i dla
  trzech wariantów. Jeśli słupki są prawie równe, augmentacja nie wniosła
  wiele *na tym zbiorze* — nie znaczy to, że nigdy nie pomaga.
- **Wpływ `k` w k-NN** — małe `k` jest czułe na pojedyncze zdjęcie
  (szum), duże `k` wygładza decyzję, ale może mieszać osoby podobne.
- **Próg decyzyjny** — trzy linie: accuracy otwarta, FAR i FRR.
  Widać, gdzie FAR spada do zera i ile kosztuje to w FRR.

> **Uwaga metodologiczna.** Podobnie jak w kroku 5, próg EER jest
> wybierany na zbiorze **walidacyjnym**, a metryki liczymy na **testowym**.
> Test nie bierze udziału ani w budowie prototypów, ani w wyborze progu —
> dlatego wynik jest uczciwy. Jest jednak mały, więc pojedyncza pomyłka
> zmienia procent o kilka punktów. Ostrzeżenia są zapisane w raporcie JSON
> i pokazane w panelu.
>
> **Przedziały ufności a wnioski.** W eksperymentach porównujemy warianty,
> które różnią się jednym parametrem. Jeśli ich przedziały ufności zachodzą
> na siebie, wniosek brzmi „na tym zbiorze nie widać różnicy”, a nie
> „parametr X jest lepszy”. To najczęstszy błąd w szkolnych prezentacjach
> wyników — i dlatego raport wypisuje ostrzeżenie o szerokości CI.

### Krok 7 — test trudny

Krok 5 odpowiada na pytanie „jak model działa na zdjęciach z tej samej
sesji?”. Krok 7 zadaje trudniejsze pytanie: **czy model działa też poza
warunkami treningu?** Do tego potrzebny jest osobny zbiór zdjęć, którego
model nigdy nie widział — z innego dnia, innego oświetlenia, innego kąta,
a najlepiej z innego urządzenia.

```powershell
python 09_test_trudny.py
```

Skrypt domyślnie czyta `data/raw_test`, a nie `data/processed/test`.
To celowe: zdjęcia z `data/raw_test` **nie przechodzą przez krok 2**, więc
nie trafiają ani do treningu, ani do walidacji, ani do kalibracji progu.

**Skąd wziąć zdjęcia do testu trudnego?**

- Z konsoli: `python 01_zbieranie_danych.py --osoba jan_kowalski --cel 80
  --folder data/raw_test` (parametr `--folder` zmienia folder docelowy).
- W panelu: zakładka **Dodaj twarz** → przełącznik **Zapisz jako test
  trudny**. Zdjęcia trafią do `data/raw_test/<osoba>/`.
- Zbierz je **później niż dane treningowe** — po kilku dniach, w innym
  pomieszczeniu, przy innym świetle, ewentualnie inną kamerą. Jeśli zbierzesz
  je w tej samej sesji, test nie będzie trudny, choć będzie miał inną nazwę.
- Warto też dodać folder `data/raw_test/nieznajomy/` ze zdjęciami osób
  spoza bazy — bez nich skrypt nie policzy FAR, EER ani AUC.
- Nie musi być dużo: 30–80 zdjęć na osobę wystarczy, żeby zobaczyć kierunek
  zmiany. Pamiętaj jednak, że mała próba = szeroki przedział ufności.

Co robi `09_test_trudny.py`:

1. Wczytuje wzorce i progi z `models/wzorce_osob.json` (model z kroku 3 —
   **nic nie jest dotrenowywane**).
2. Liczy embeddingi zdjęć z `data/raw_test`. Podfoldery o nazwach osób z
   modelu to twarze znane. Foldery spoza modelu (np. `nieznajomy`, ale też
   każda nowa osoba) są traktowane jako **obcy**.
3. Liczy accuracy, FAR, FRR, EER i AUC oraz 95% przedziały ufności, a także
   recall dla każdej osoby i macierz pomyłek.
4. Jeśli istnieje raport z kroku 5 (`models/ewaluacja/raport_ewaluacji.json`),
   porównuje wynik trudny z łatwym i pokazuje różnicę w punktach
   procentowych.
5. Zapisuje raport i wykresy:

```
models/test_trudny/raport_test_trudny.json  # liczby, CI, porównanie, ostrzeżenia
models/test_trudny/wykresy/*.png            # podsumowanie, porównanie, rozkład, macierz
```

Opcje: `--folder data/raw_test` (inny folder testu), `--n-bootstrap 400`
(liczba losowań dla EER/AUC), `--batch-size 32`, `--seed 42` oraz `--postep`
(dla panelu GUI).

**Jak interpretować wynik?**

- Wynik **taki sam jak w kroku 5** (np. nadal 100%) oznacza, że albo nowe
  zdjęcia nie są wystarczająco trudne, albo model naprawdę się generalizuje.
  Sprawdź, czy na pewno różnią się warunki — inaczej test nic nie wnosi.
- Wynik **gorszy** to nie awaria, tylko prawdziwa informacja: model częściowo
  nauczył się warunków sesji, a nie samych twarzy. To najważniejsza lekcja
  tego kroku.
- Brak zdjęć obcych → FAR, EER i AUC są pomijane (`null`), a skrypt wypisuje
  ostrzeżenie. To nie błąd, tylko brak danych do pomiaru.
- Brak zdjęć niektórych osób → skrypt ostrzega, ale liczy dalej na tym, co
  jest. Accuracy dotyczy wtedy tylko obecnych osób.
- **Nie poprawiaj modelu „pod” test trudny.** Jeśli po zobaczeniu wyniku
  zmienisz próg albo dobierzesz zdjęcia, zbiór przestaje być testem, a staje
  się kolejnym zbiorem walidacyjnym. Test trudny to egzamin, nie trening.

### Jak czytać wykresy z testu trudnego

- **Podsumowanie testu trudnego** — słupki accuracy, FAR, FRR i EER z
  pionowymi odcinkami 95% CI. Długi odcinek oznacza, że zdjęć jest mało
  i wynik jest niepewny.
- **Łatwy test vs trudny test** — te same metryki obok siebie. Dopiero ta
  para pokazuje, ile „wart” był łatwy wynik z kroku 5.
- **Rozkład podobieństw** — czy znane twarze z nowych warunków nadal leżą
  po prawej, a obcy po lewej. Jeśli rozkłady się zlewają, próg z kroku 3
  jest za niski dla tych warunków.
- **Macierz pomyłek** — wiersze to prawda, kolumny to decyzja modelu.
  Kolumna „Nieznana osoba” pokazuje, ile razy model odrzucił znaną twarz,
  a wiersz „obcy” — ile razy wpuścił kogoś spoza bazy.

## Przedziały ufności — jak czytać niepewność wyniku

Każda liczba w raportach (`100%`, `0%`, `EER 2,7%`) jest **oszacowaniem
z próby**, a nie prawdą absolutną. Gdybyśmy zebrali inne 130 zdjęć
testowych, wynik mógłby wyjść trochę inny — nawet gdyby model się nie
zmienił. Przedział ufności mówi właśnie, **jak dużej zmiany można się
spodziewać od samego losowania zdjęć**.

W projekcie używamy dwóch metod:

- **Wilsona** — dla odsetków: accuracy, FAR, FRR. To ten sam rachunek, co
  „poparcie 45% ± 3 pkt proc.” w sondażach. Działa dobrze także przy
  wynikach 0% i 100%, gdzie naiwny wzór daje przedział o szerokości zera.
- **Bootstrap** — dla EER i AUC. Losujemy ze zwracaniem tyle samo zdjęć,
  ile mamy, liczymy metrykę, powtarzamy `--n-bootstrap` razy (domyślnie
  400) i odcinamy skrajne 2,5% wyników z każdej strony. To odpowiedź na
  pytanie: „gdyby test wyglądał trochę inaczej, jaki wynik moglibyśmy
  dostać?”. Ziarno `--seed 42` sprawia, że wynik jest powtarzalny.

Przykład z danych projektu (130 znanych zdjęć, 128 obcych):

| Pomiar | Wynik | 95% CI | Jak to czytać |
| --- | --- | --- | --- |
| Accuracy | 100,0% | 97,1–100,0% | prawdziwa skuteczność może być bliżej 97% |
| FAR | 0,0% | 0,0–2,9% | w innych 128 obcych zdjęciach mogłoby wpaść ok. 4 osoby |
| FRR | 0,0% | 0,0–2,9% | model mógłby odrzucić do ok. 4 znanych zdjęć |
| EER | 0,0% | 0,0–0,0% | przy idealnym rozdzieleniu bootstrap też daje same zera |

Ostatni wiersz to ważna pułapka: **przedział 0–0 nie znaczy „pewność
absolutna”**. Przy idealnym rozdzieleniu każda próbka bootstrapu daje EER
0%, więc metoda nie widzi niepewności. Dlatego accuracy, FAR i FRR liczymy
metodą Wilsona, która przy 0 błędach nadal daje sensowny przedział.

Trzy zasady, które warto zapamiętać:

1. **Mała próba = szeroki przedział.** Na mini-teście 8 znanych zdjęć
   accuracy 100% ma przedział 67,6–100,0% — prawie nic nie wiadomo.
2. **Nachodzące przedziały = brak dowodu różnicy.** Jeśli metoda A ma
   97–100%, a metoda B 92–99%, nie można ogłosić, że A jest lepsza.
3. **Przedział nie opisuje pojedynczej osoby.** To niepewność średniej
   dla całego zbioru, a nie „ten uczeń zostanie rozpoznany w 97%”.

## Krok 8 — rejestr rozpoznań i frekwencja

Model odpowiada na pytanie „kto jest przed kamerą?”. Krok 8 zamienia tę
odpowiedź w coś użytecznego: **dziennik obecności**. Panel (zakładka
**Frekwencja**) i skrypt `10_rejestr_obecnosci.py` zapisują rozpoznania do
lokalnej bazy SQLite `data/rejestr/rejestr.db`.

```powershell
python 10_rejestr_obecnosci.py
python 10_rejestr_obecnosci.py --data 2026-11-24
python 10_rejestr_obecnosci.py --ostatnie 20
python 10_rejestr_obecnosci.py --eksport frekwencja.csv --data 2026-11-24
python 10_rejestr_obecnosci.py --wyczysc-dzien 2026-11-24 --tak
python 10_rejestr_obecnosci.py --wyczysc-wszystko --tak
```

**Co trafia do rejestru?** Tylko tekst i liczby: nazwa osoby z modelu, czas
rozpoznania, podobieństwo do wzorca, numer kamery i źródło wpisu (kamera albo
ręcznie). **Nie zapisujemy zdjęć, embeddingów ani emocji** — im mniej danych
osobowych, tym mniej ryzyka. Plik bazy jest w `.gitignore`.

**Dlaczego nie każda klatka?** Rozpoznawanie liczy się kilka razy na sekundę.
Bez ograniczenia baza zapełniłaby się tysiącami identycznych wpisów. Dlatego
ta sama osoba jest zapisywana najwyżej **raz na 5 minut** (`ODSTEP_ZAPISU_S`
w `common/rejestr.py`). To wystarcza, żeby zobaczyć pierwsze i ostatnie
pojawienie się osoby w ciągu dnia.

**Frekwencja dnia** to osoby, które mają co najmniej jedno rozpoznanie w
wybranym dniu. „Nieobecni” to osoby z `models/wzorce_osob.json`, których w
tym dniu nie było. Lista pochodzi z modelu, a nie z folderów w `data/` —
uczniowie z testu trudnego nie są przecież częścią klasy.

**Zasady prywatności i retencji:**

- Zapis można w każdej chwili wyłączyć przełącznikiem w panelu; ustawienie
  jest trwałe i dotyczy też kolejnych uruchomień.
- Wpisy starsze niż **90 dni** są usuwane automatycznie przy starcie i przy
  zapisie (retencję można zmienić w kodzie lub przez `--retencja`).
- Dzień albo cały rejestr można usunąć z panelu lub z konsoli. Usunięcie jest
  trwałe — dlatego wymaga potwierdzenia (wpisania daty lub słowa `WYCZYSC`).
- Rejestr jest lokalny: serwer nasłuchuje tylko na `127.0.0.1`, a baza nie
  opuszcza komputera.
- **Eksport CSV** używa średnika i BOM, więc polskie znaki poprawnie otwierają
  się w Excelu. To wygodny sposób przekazania frekwencji, ale pamiętaj, że
  eksportowany plik też zawiera dane osobowe.

> **Ćwiczenie z etyki.** Zastanówcie się, czy system obecności oparty na
> kamerze jest w Waszej szkole w ogóle dopuszczalny. Kto wyraża zgodę? Jak
> długo wolno trzymać wpisy? Co się stanie, gdy model pomyli dwie osoby?
> Rejestr pokazuje, że techniczna poprawność to dopiero połowa decyzji —
> druga połowa to prawo, zgoda i zaufanie.

## Krok 9 — wyjaśnianie decyzji (XAI)

Model odpowiada „to gracjan (87%)”, ale nie mówi **dlaczego**. Krok 9 dodaje
dwa eksperymenty, które pozwalają zajrzeć do środka decyzji. Nie zmieniają
modelu ani progów — tylko go badają.

```powershell
python 11_wyjasnij.py --zdjecie data/processed/train/gracjan/gracjan_0000.jpg
python 11_wyjasnij.py --zdjecie moje_zdjecie.jpg --top 8 --siatka 8
python 11_wyjasnij.py --zdjecie moje_zdjecie.jpg --bez-zapisu
```

### Dwa rodzaje wyjaśnień

1. **Najbliższe wzorce** — dla badanej twarzy liczymy podobieństwo do
   wszystkich prototypów i pokazujemy te najbliższe. To odpowiedź na pytanie
   „na co model patrzył?”. Każdy wzorzec ma zapisaną ścieżkę zdjęcia
   treningowego i wariant jasności, więc można sprawdzić, czy model nie
   nauczył się czegoś przypadkowego (np. tła).
2. **Mapa okluzji** (occlusion sensitivity) — dzielimy twarz na siatkę
   (domyślnie 6×6). Dla każdej komórki zasłaniamy odpowiadający jej fragment
   szarym kwadratem i mierzymy, o ile spada podobieństwo do wybranej osoby.
   Duży spadek = fragment był ważny. Wynik zapisujemy jako obraz: oryginał
   obok mapy cieplnej (czerwony = najważniejszy).

**To nie jest doskonałe wyjaśnienie.** Sieć nie jest liniowa, a szary kwadrat
wprowadza sztuczne zakłócenia. Mapa pokazuje korelację, nie dowód
przyczynowości. Traktuj ją jak eksperyment: „co się stanie, gdy zasłonię
oczy?” — a nie jak prawdę objawioną.

### Panel GUI

W zakładce **Rozpoznawanie** jest karta **Wyjaśnienie decyzji (XAI)**. Wybierz
twarz z listy (pojawia się, gdy model widzi twarz) i kliknij **Wyjaśnij
decyzję**. Wyjaśnianie trwa zwykle poniżej sekundy na GPU, ale uruchamia się
tylko na żądanie — nie przy każdej klatce. Panel pokazuje ranking kandydatów,
galerię najbliższych wzorców i mapę okluzji.

### Ważne: galeria wzorców wymaga ponownego treningu

Metadane „z którego zdjęcia powstał prototyp” zapisuje dopiero nowa wersja
skryptu `03_trenowanie_modelu.py` (pole `zrodla` w
`models/wzorce_osob.json`). Starszy plik wzorców nadal działa: mapa okluzji i
ranking są liczone, ale galeria miniatur będzie pusta. Aby ją zobaczyć,
uruchom trening ponownie (panel: **Trening** albo
`python 03_trenowanie_modelu.py`).

### Co zapisuje skrypt?

- `models/xai/raport_xai.json` — wynik ostatniego wyjaśnienia (osoba,
  podobieństwo, próg, ranking, mapa, najbliższe wzorce),
- `models/xai/wyjasnienie_*.png` — wizualizacja: oryginał i mapa cieplna.

Oba pliki są w `.gitignore` (folder `models/`). Mapa okluzji nie jest
dodatkowym zbiorem danych treningowych — to tylko diagnostyka.

### Ćwiczenie

1. Wyjaśnij zdjęcie, na którym model się myli. Czy najbliższe wzorce
   pochodzą z tej samej osoby, czy z podobnie wyglądającej?
2. Zasłoń ręką oczy i uruchom XAI ponownie. Czy najważniejszy obszar mapy
   się zmienia?
3. Porównaj mapę dla zdjęcia z `data/processed/train` i dla zdjęcia z
   `data/raw_test` (trudnego). Czy model patrzy na te same fragmenty?

> **Ograniczenie etyczne.** XAI pomaga zrozumieć model, ale nie czyni go
> sprawiedliwym. Jeśli dane treningowe są jednostronne, wyjaśnienie może
> pokazać, że model polega na przypadku (np. okularach albo tle) — i to jest
> właśnie cenna informacja.

## Krok 10 — antyspoofing: czy twarz jest żywa?

Rozpoznawanie odpowiada na pytanie **„kto to jest?”**, ale nie sprawdza, czy
przed kamerą stoi prawdziwy człowiek. Zdjęcie z telefonu, wydruk twarzy albo
film odtworzony na ekranie może oszukać zarówno detektor, jak i model
tożsamości. Ten krok dodaje prosty **antyspoofing**: ocenę, czy twarz wygląda
na żywą, czy na próbę ataku.

```powershell
python 12_antyspoofing.py --zdjecie moje_zdjecie.jpg
python 12_antyspoofing.py --zdjecie zdjecie_z_ekranu.jpg --prog 0.7
python 12_antyspoofing.py --folder data/liveness --prog 0.6
python 12_antyspoofing.py --folder data/liveness --bez-zapisu
```

### Jak działa heurystyka?

To **nie jest trenowana sieć neuronowa**, tylko zestaw cech obrazu, które
odróżniają prawdziwą twarz od typowego ataku. Dzięki temu widać, że nie każdy
problem w AI wymaga głębokiego modelu — czasem wystarczy dobrze zrozumieć
dane.

| Cecha | Co mierzy | Dlaczego pomaga |
| --- | --- | --- |
| **Ostrość** | wariancja laplacjanu | wydruk i rozmyte zdjęcie tracą drobny detal skóry |
| **Piki widma FFT** | najsilniejsze piki po odjęciu tła widma | siatka pikseli monitora tworzy regularne prążki (moiré) |
| **Udział wysokich częstotliwości** | energia drobnych zmian jasności | żywa skóra ma naturalny, drobny szum |
| **Nasycenie i kontrast** | statystyki koloru i jasności | ekran i wydruk często mają „plastikową” paletę |

Dla każdej cechy liczymy **podejrzenie** w skali 0–1 (im wyżej, tym bardziej
wygląda to na atak). Wynik końcowy to:

```text
wynik = 1 - max(podejrzenie_rozmycia, podejrzenie_siatki)
```

czyli decyduje **najbardziej podejrzana** cecha. Domyślny próg to **0,60**:
wynik powyżej progu oznacza „żywa”, poniżej — „podejrzana”. Próg można zmienić
w GUI suwakiem albo parametrem `--prog`.

### Zbieranie próbek

Skrypt i panel zapisują wycięte twarze 224×224 do dwóch folderów:

- `data/liveness/zywe/` — prawdziwe twarze (prefiks `zywa_`),
- `data/liveness/atak/` — zdjęcia z ekranu, wydruki, maski (prefiks `atak_`).

W panelu służy do tego zakładka **Bezpieczeństwo → Żywa twarz**: włącz
podgląd w trybie **Antyspoofing**, a następnie zapisuj próbki przyciskami
**Zapisz żywą** i **Zapisz atak**. Staraj się zebrać po kilkadziesiąt
przykładów z różnych warunków — inaczej metryki będą bardzo niepewne.

### Ocena zbioru i metryki

Przycisk **Oceń zbiór** (lub `--folder`) liczy dla każdej próbki wynik i
porównuje go z progiem. Powstają cztery liczby, znane z systemów
biometrycznych:

- **FAR** (False Acceptance Rate) — ile ataków zostało uznanych za żywe,
- **FRR** (False Rejection Rate) — ile prawdziwych twarzy odrzucono,
- **EER** — próg, przy którym FAR = FRR,
- **AUC** — jak dobrze wynik rozdziela obie klasy (1,0 = idealnie).

Raport trafia do `models/antyspoofing/raport_antyspoofing.json`, a wykresy
`rozklad_wynikow.png` i `podejrzenia.png` pokazują rozkład wyników oraz to,
która cecha najczęściej „ciągnie” decyzję w dół.

> **Ważne ograniczenie.** To heurystyka edukacyjna, nie system bezpieczeństwa.
> Działa dobrze na typowych przykładach (wydruk, zdjęcie z monitora), ale
> można ją oszukać lepszym ekranem, dobrą maską albo odpowiednim oświetleniem.
> Prawdziwe systemy łączą wiele sygnałów: analizę tekstury, odbicia, ruch,
> głębię (kamera stereo/IR) i modele uczone na tysiącach ataków. Ten krok ma
> pokazać **ideę**, a nie zastąpić zabezpieczeń.

### Ćwiczenie

1. Zbierz po 20 próbek „żywych” i „ataków” (zdjęcie z telefonu, wydruk,
   twarz z monitora). Sprawdź, które ataki przechodzą, i zastanów się dlaczego.
2. Zmień próg z 0,60 na 0,75. Co rośnie: FAR czy FRR? Narysuj tabelę.
3. Porównaj `podejrzenia.png` dla wydruku i dla ekranu. Która cecha reaguje
   inaczej?
4. Spróbuj oszukać heurystykę: rozmyj zdjęcie wydruku, dodaj szum, zmień
   jasność. Które zabiegi pomagają, a które psują wynik?

## Krok 11 — aktywny test życia (mrugnięcie i obrót głowy)

Antyspoofing z kroku 10 patrzy na **jedną klatkę**. To szybkie, ale dobry
wydruk albo ekran potrafią oszukać taką heurystykę, bo w pojedynczym obrazie
wyglądają podobnie do prawdziwej twarzy.

Aktywny test życia zadaje użytkownikowi **dwa zadania w czasie**:

1. **Mrugnij** — mierzymy EAR (Eye Aspect Ratio), czyli stosunek wysokości
   oka do jego szerokości. Przy mrugnięciu EAR wyraźnie spada i wraca.
2. **Obróć głowę** — mierzymy przesunięcie czubka nosa względem policzków.
   Gdy twarz jest obrócona, nos przesuwa się na bok.

Do znalezienia 468 punktów twarzy używamy gotowego modelu **MediaPipe Face
Landmarker**. Nie trenujemy go — ten krok uczy, jak połączyć gotowy model
z własną logiką i zbudować prostą **maszynę stanów**.

### Model do pobrania

Plik `face_landmarker.task` nie jest trzymany w Git (folder `common/modele/`
jest ignorowany). Pobierz go i zapisz dokładnie pod tą nazwą:

```text
https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task
```

Docelowa ścieżka: `common/modele/face_landmarker.task`. Potrzebna jest też
biblioteka MediaPipe (`pip install mediapipe`). Gdy modelu brak, aplikacja
nadal działa — panel i skrypt pokazują czytelny komunikat zamiast się
wywalać.

### Uruchomienie

```powershell
# sekwencja zdjęć (np. klatki wyciągnięte z nagrania)
python 13_aktywny_test_zycia.py --folder sciezka/do/klatek

# nagranie wideo
python 13_aktywny_test_zycia.py --wideo mrugniecie.mp4

# kamera na żywo (okno zamyka q lub ESC)
python 13_aktywny_test_zycia.py --kamera 0

# bez heurystyki pasywnej, tylko mrugnięcie i obrót
python 13_aktywny_test_zycia.py --kamera 0 --bez-pasywnej
```

### Jak działa maszyna stanów?

Test przechodzi przez kolejne etapy:

```text
szukam twarzy → kalibracja → mrugnij → obróć głowę → gotowe
                                              ↘ nieudany
```

- **Kalibracja** zbiera kilkanaście klatek i liczy **indywidualny** EAR oraz
  obrót bazowy. Nie każdy ma takie samo oko, więc próg zamknięcia jest
  dopasowany do osoby (około 72% wartości otwartej), a nie ustalony sztywno.
- **Mrugnięcie** wymaga sekwencji „oko zamknięte → oko otwarte”. Pojedyncza
  klatka ze spadkiem EAR nie wystarcza, bo przypadkowy ruch głowy też może
  ją obniżyć.
- **Obrót** wymaga kilku kolejnych klatek z odchyleniem większym niż próg
  (domyślnie 0,14 szerokości twarzy), więc krótki ruch nie wystarcza.
- Gdy twarz zniknie na dłużej niż 2 sekundy albo minie limit czasu, test
  kończy się jako **nieudany** z czytelnym powodem.

### Decyzja łączna: dwa sygnały zamiast jednego

Wynik aktywnego testu łączymy z heurystyką pasywną z kroku 10. Dopiero gdy
**oba** testy mówią „tak”, panel pokazuje „żywa”. To ważna zasada
bezpieczeństwa: pojedynczy sygnał łatwo oszukać, a kilka niezależnych
sygnałów — znacznie trudniej.

### Panel GUI

W zakładce **Bezpieczeństwo → Test życia** wybierz kamerę i kliknij
**Start**. Panel pokazuje:

- aktualne polecenie (kalibracja, mrugnij, obróć głowę),
- pasek postępu i pozostały czas,
- EAR, obrót, progi oraz wynik heurystyki pasywnej,
- decyzję łączną i powód ewentualnego odrzucenia,
- przycisk **Zacznij od nowa** (`POST /api/test-zycia/reset`).

> **Ważne ograniczenie.** To nadal test edukacyjny, a nie zabezpieczenie
> konta czy drzwi. Film przygotowany pod konkretne zadania (nagrane
> mrugnięcie i obrót) teoretycznie może oszukać test. Prawdziwe systemy
> dodają **losowe wyzwania**, analizę głębi, kamery IR i modele uczone na
> tysiącach ataków. Pamiętaj też o dostępności: osoby z niektórymi
> schorzeniami oczu lub twarzy mogą nie wykonać zadania, więc system
> bezpieczeństwa powinien mieć alternatywną ścieżkę.

### Ćwiczenie

1. Nagraj krótkie wideo z mrugnięciem i obrotem. Uruchom `--wideo` i sprawdź,
   czy test je zalicza.
2. Odtwórz to samo wideo na telefonie przed kamerą. Czy test daje się oszukać?
   Co zmieniłoby się, gdyby zadania były losowane przy każdym podejściu?
3. Zmień w kodzie `PROG_OBROTU` i sprawdź, jak wpływa to na trudność zadania.
4. Porównaj wynik aktywny z pasywnym dla tego samego nagrania. Który test
   częściej się myli i dlaczego?

## Krok 12 — uczony antyspoofing

Heurystyka z kroku 10 działa od razu, ale jej progi i cechy wybraliśmy ręcznie.
W tym kroku pokazujemy, jak zrobić krok dalej: **nauczyć model na przykładach**.
Używamy regresji logistycznej — najprostszego klasyfikatora, którego wagi
można odczytać i narysować.

### Po co model, jeśli heurystyka już działa?

- Heurystyka nie uczy się na błędach. Jeśli przepuści wydruk, dalej będzie go
  przepuszczać.
- Model dostaje **przykłady obu klas** i sam dobiera wagi 14 cech (ostrość,
  piki widma, jasność, entropia, gradient, kolor).
- Ten sam zbiór testowy oceniamy **heurystyką i modelem** — dopiero wtedy widać,
  czy uczenie naprawdę coś dało.

### Najważniejsze zasady (i częste błędy)

1. **Podział całymi grupami.** Oryginał, wydruk i ekran tego samego zdjęcia
   muszą trafić do tego samego zbioru. Inaczej model „zapamiętuje” konkretną
   twarz, a nie uczy się różnicy żywa/atak.
2. **Trening / walidacja / test.** Próg decyzyjny wybieramy na walidacji,
   a wynik końcowy mierzymy tylko na teście. Testu nie dotykamy podczas treningu.
3. **Augmentacja tylko na treningu.** Jasność, szum i kompresja JPEG uczą
   odporności, ale nie mogą zmieniać danych walidacyjnych ani testowych.
4. **Uczciwe porównanie.** Heurystyka i model dostają ten sam próg? Nie —
   każda metoda ma próg dobrany na walidacji, inaczej porównanie byłoby
   przypadkowe.

### Jak zebrać dobre próbki

Najważniejsza decyzja to **grupa**. Grupa to jedno źródło: jedna osoba, jeden
wydruk albo jedna sesja przed kamerą. W panelu wpisz ją w polu
**Grupa / sesja** przed zapisem próbek. Wszystkie zdjęcia tej samej osoby —
żywe, wydruk i ekran — zapisuj pod tą samą nazwą, np. `osoba_01`. Dzięki temu
podział na trening/walidację/test nie rozdzieli wariantów jednego źródła.

Praktyczny plan:

- **Minimum 5 grup, najlepiej 10–20.** Przy 5 grupach podział jest bardzo
  kruchy; przy 10+ wynik na teście zaczyna być sensowną estymacją.
- **W każdej grupie zapisz obie klasy:** 10–20 klatek żywej twarzy, a potem
  10–20 klatek wydruku i ekranu tej samej osoby.
- **Różnicuj warunki:** inne osoby, oświetlenie, odległość od kamery, kąty,
  różne wydruki i telefony. Model ma uczyć się różnicy żywa/atak, a nie
  konkretnego zdjęcia.
- **Nie kopiuj tych samych plików** i nie zapisuj serii identycznych klatek —
  to zawyża wynik.
- **Przed treningiem sprawdź zbiór:**

```bash
python 14_uczony_antyspoofing.py --sprawdz
```

Audyt pokaże liczby, grupy, duplikaty i ostrzeżenia (np. za mało grup albo
próbki bez nazwy grupy). Dopiero potem uruchom trening.

### Uruchomienie

```bash
# sprawdzenie zbioru przed treningiem
python 14_uczony_antyspoofing.py --sprawdz

# trening na własnych próbkach z data/liveness
python 14_uczony_antyspoofing.py --trening

# brak próbek? jawnie oznaczony tryb demo (syntetyczne wydruki i ekrany)
python 14_uczony_antyspoofing.py --demo

# ocena zapisanego modelu na folderze z podfolderami zywe/atak
python 14_uczony_antyspoofing.py --ocen --folder data/liveness

# pojedyncze zdjęcie (dla porównania pokaże też heurystykę)
python 14_uczony_antyspoofing.py --zdjecie twarz.jpg

# bez zapisu modelu — tylko wynik w konsoli
python 14_uczony_antyspoofing.py --trening --bez-zapisu
```

Ważne flagi: `--seed` (powtarzalny podział), `--iteracje`, `--alfa`
(regularyzacja), `--tempo` (wielkość kroku gradientu), `--augmentacja`
(liczba dodatkowych wariantów na zdjęcie), `--n-bootstrap` (przedziały
ufności), `--prog` (nadpisuje próg z modelu).

Skrypt 14 nie ma flagi `--preset` — presety (domyślny / szybki / dokładny)
są dostępne w panelu GUI jako szablony uczenia, a do konsoli przekładają się
na zwykłe flagi poniżej. Chcesz krótszy trening? Ustaw je ręcznie, np.:

```bash
# odpowiednik szablonu „szybki” z panelu: 400 kroków, mniej augmentacji, krótszy bootstrap
python 14_uczony_antyspoofing.py --trening --iteracje 400 --augmentacja 1 --n-bootstrap 100

# odpowiednik szablonu „dokladny” z panelu: 1500 kroków, więcej augmentacji, dłuższy bootstrap
python 14_uczony_antyspoofing.py --trening --iteracje 1500 --augmentacja 3 --n-bootstrap 400

# własny wariant: powtarzalny podział (seed) + tempo uczenia
python 14_uczony_antyspoofing.py --trening --iteracje 1200 --tempo 0.05 --seed 42
```

Domyślnie skrypt używa 800 kroków, augmentacji 2, tempa 0.1, seeda 42
i 200 prób bootstrap. **To nie są epoki sieci neuronowej:** regresja logistyczna wykonuje
zadaną liczbę kroków gradientu na całym zbiorze, w NumPy, zawsze na CPU.
Ustawienia są zapisywane w `model.json` i raporcie, żeby było wiadomo, jak
powstał model.

### Co powstaje?

- `models/antyspoofing_uczony/model.json` — czytelny JSON: średnie, odchylenia,
  wagi, bias i próg. Można go otworzyć i sprawdzić, czego model się nauczył.
- `models/antyspoofing_uczony/raport_uczony_antyspoofing.json` — metryki,
  przebieg progów, pomyłki, ostrzeżenia i porównanie z heurystyką.
- Cztery wykresy: rozkład wyników, kompromis FAR/FRR, wagi cech oraz
  porównanie model vs heurystyka.

### Tryb demo — uczciwie oznaczony

W repozytorium nie ma prawdziwych próbek `data/liveness` (to dane osobowe).
`--demo` bierze gotowe zdjęcia twarzy i tworzy z nich:

- oryginał → klasa „żywa”,
- symulowany wydruk (rozmycie, JPEG, niższe nasycenie) → „atak”,
- symulowany ekran (siatka pikseli, moiré, JPEG) → „atak”.

To pozwala przejść cały proces bez danych osobowych, ale **wynik demo nie jest
dowodem skuteczności**. Model uczy się sztucznych śladów, które sami
wygenerowaliśmy. Raport zawsze dodaje ostrzeżenie o danych syntetycznych.

### Panel GUI

W zakładce **Bezpieczeństwo → Żywa twarz** możesz:

- przełączać metodę oceny: **Heurystyka** albo **Model uczony**,
- uruchomić trening **na próbkach** albo **demo** i śledzić log oraz postęp,
- wybrać **szablon uczenia** (domyślny / szybki / dokładny / własny) i w razie
  potrzeby zmienić ręcznie iteracje, alfę, tempo, augmentację, seed i bootstrap;
  pola są blokowane na czas treningu,
- zobaczyć status modelu (accuracy, FAR, AUC, próg, data treningu),
- przy metodzie uczonej panel pokazuje **wkład cech** w decyzję: dodatni
  działa na „żywa”, ujemny na „atak”.

Szablony są tylko punktem wyjścia — każdą liczbę można nadpisać. „Iteracje”
oznaczają kroki gradientu regresji logistycznej, nie epoki sieci; obliczenia
zawsze odbywają się na CPU.

### Ćwiczenie

1. Uruchom `--demo` i zapisz metryki. Powtórz z `--seed 7` oraz `--seed 99`.
   Czy wynik na teście bardzo się zmienia? Co to mówi o małym zbiorze?
2. Wyłącz augmentację (`--augmentacja 0`) i porównaj AUC. Czy augmentacja
   pomaga, czy tylko spowalnia trening?
3. Zmień `--alfa` na `0` i na `1`. Kiedy model zaczyna się przeuczać?
4. Zbierz prawdziwe próbki w panelu i powtórz trening. Porównaj wynik demo
   z wynikiem na danych rzeczywistych — który jest bardziej wiarygodny?
5. Otwórz `model.json` i znajdź cechę o największej wartości bezwzględnej
   wagi. Czy zgadza się z tym, co podpowiada intuicja z kroku 10?

## Krok 13 — fuzja heurystyki i modelu

W kroku 10 mieliśmy heurystykę, a w kroku 12 model uczony. Ten krok pokazuje,
co zrobić, gdy **obie metody mają swoje mocne i słabe strony**. Zamiast
wybierać „na oko”, łączymy ich wyniki i decydujemy na podstawie walidacji.

### Po co łączyć dwie metody?

- Heurystyka jest przejrzysta, ale jej progi wybraliśmy ręcznie.
- Model uczony lepiej wykorzystuje dane, ale przy małym zbiorze bywa niestabilny.
- Jeśli metody patrzą na obraz trochę inaczej, jedna może łapać błędy drugiej.

Fuzja jest celowo prosta:

```text
wynik = waga * heurystyka + (1 - waga) * model
```

Szukamy takiej wagi, przy której na **walidacji** EER jest najmniejszy. Potem
wybieramy próg decyzyjny również na walidacji, a wynik mierzymy **tylko na
teście**. To ta sama zasada co w kroku 12: danych testowych nie używamy do
podejmowania decyzji.

### Co ten krok pokazuje o uczeniu?

1. **Fuzja nie zawsze wygrywa.** Jeśli oba sygnały są bardzo podobne (wysoka
   korelacja), łączenie nic nie da. Raport pokazuje korelację i tabelę metod.
2. **Więcej sygnałów ≠ lepszy wynik.** Czasem najlepsza jest pojedyncza metoda.
   To ważna lekcja: nie dokładaj metod bez sprawdzenia.
3. **Podział danych nadal obowiązuje.** Model z kroku 12 zapisuje, które grupy
   trafiły do treningu, walidacji i testu. Fuzja używa dokładnie tego podziału,
   żeby nie oceniać modelu na zdjęciach, które widział.
4. **Próg jest decyzją.** W zabezpieczeniach zwykle wolimy odrzucić swojego
   użytkownika niż wpuścić atak (mniejszy FAR kosztem większego FRR).

### Uruchomienie

Najpierw wytrenuj model z kroku 12, potem skalibruj fuzję:

```bash
# kalibracja na tych samych próbkach co model
python 15_fuzja_zycia.py --kalibruj

# brak prawdziwych próbek? jawnie oznaczony tryb demo
python 15_fuzja_zycia.py --demo

# ocena zapisanej reguły na folderze z podfolderami zywe/atak
python 15_fuzja_zycia.py --ocen --folder data/liveness

# pojedyncze zdjęcie
python 15_fuzja_zycia.py --zdjecie twarz.jpg

# sam status zapisanej reguły (bez liczenia)
python 15_fuzja_zycia.py --status
```

Ważne flagi: `--seed`, `--n-bootstrap`, `--model`, `--regula`, `--wyjscie`,
`--prog` (nadpisuje próg z reguły), `--bez-zapisu`.

### Co powstaje?

- `models/fuzja_zycia/regula.json` — waga heurystyki i modelu, próg, metryki
  testu i korelacja. Czytelny JSON, można otworzyć i sprawdzić.
- `models/fuzja_zycia/raport_fuzja_zycia.json` — pełne porównanie: heurystyka,
  model, fuzja oraz proste reguły `min`, `max`, `średnia`, `iloczyn`.
- Cztery wykresy: rozkład wyników fuzji, dobór wagi na walidacji, porównanie
  metod i korelacja heurystyki z modelem.

### Panel GUI

W zakładce **Bezpieczeństwo → Żywa twarz** doszła trzecia metoda: **Fuzja**.
Możesz ją włączyć bez restartu kamery. Karta **Fuzja metod (Krok 13)** pozwala:

- skalibrować fuzję na próbkach albo w trybie demo,
- śledzić postęp i log,
- zobaczyć wagę obu metod, próg, accuracy, FAR i AUC.

Przy metodzie **Fuzja** panel pokazuje oba składniki wyniku i ich wagi, więc
widać, skąd wzięła się decyzja.

### Ćwiczenie

1. Porównaj na tym samym teście: heurystykę, model i fuzję. Która metoda ma
   najmniejszy FAR? Która najmniejszy FRR? Czy to ten sam wybór?
2. Sprawdź korelację sygnałów. Czy przy wysokiej korelacji fuzja poprawiła
   wynik? Dlaczego nie musi?
3. Zmień `--seed` i uruchom kalibrację ponownie. Czy wybrana waga bardzo się
   zmienia? Co to mówi o małym zbiorze?
4. Porównaj `min`, `max`, `średnia` i `iloczyn` w tabeli. Czy prosta reguła
   bywa lepsza od uczonej wagi? Jak byś to wyjaśnił?
5. Zbierz więcej grup próbek i powtórz cały proces. Czy fuzja zaczyna wygrywać
   dopiero przy większym zbiorze?

## Krok 14 — kontrola dostępu

Wszystkie poprzednie kroki odpowiadały na osobne pytania: *kto to jest?*
(rozpoznawanie), *czy twarz jest prawdziwa?* (antyspoofing, model uczony,
fuzja) oraz *jak to zapisać?* (rejestr). Ten krok składa je w **jedną bramkę
dostępu** i dokłada **audyt decyzji**.

### Dlaczego samo rozpoznawanie nie wystarcza?

Rozpoznawanie porównuje embedding twarzy z wzorcami. Zdjęcie kolegi ma
niemal identyczny embedding, więc system odpowie „to Ala” z wysokim
podobieństwem — nawet gdy Ala leży wtedy na ławce w innym mieście. Samo
rozpoznawanie odpowiada więc na pytanie „kto wygląda jak Ala?”, a nie „czy
Ala naprawdę stoi przed kamerą?”.

Kontrola dostępu łączy dwa niezależne sygnały:

```text
dostęp = rozpoznana osoba ORAZ żywa twarz
```

Jeśli którykolwiek warunek zawiedzie, system odmawia. To zasada **obrony
wielosygnałowej** — jedna metoda może się mylić, ale dwie niezależne metody
rzadko mylą się w tym samym momencie.

### Cztery możliwe decyzje

| Status | Znaczenie | Co pokazać uczniom |
| --- | --- | --- |
| `przyznany` | osoba znana + żywa twarz | poprawna ścieżka |
| `odrzucony_nieznana` | twarz nie przekroczyła progu podobieństwa | system nie wpuszcza obcych |
| `odrzucony_atak` | osoba rozpoznana, ale życie poniżej progu | zdjęcie/wydruk/ekran |
| `odrzucony_niepewny` | za niskie podobieństwo lub brak oceny życia | ostrożność przy niepewności |

Decyzję podejmuje funkcja `podejmij_decyzje` z `common/kontrola_dostepu.py`.
Kolejność warunków jest celowa: najpierw sprawdzamy tożsamość, potem
opcjonalny minimalny próg podobieństwa, a na końcu życie. Dzięki temu łatwo
pokazać, **który warunek zawiódł** — a nie tylko „nie wpuszczono”.

### Polityka decyzji

Polityka to mały plik JSON (`models/kontrola_dostepu/polityka.json`), który
mówi, jak surowe wyniki zamienić na decyzję:

- `metoda_zycia` — `heurystyka`, `uczony` albo `fuzja` (domyślnie `fuzja`),
- `prog_zycia` — próg dla heurystyki (model i fuzja mają własne progi),
- `min_podobienstwo` — dodatkowy próg ostrożności dla rozpoznania,
- `wymagaj_zycia` — czy w ogóle sprawdzać życie.

Ostatni przełącznik jest najciekawszy dydaktycznie. Po jego **wyłączeniu**
system zachowuje się jak „tylko rozpoznawanie” i wpuszcza zdjęcie znanej
osoby. To najlepszy moment, żeby pokazać uczniom, dlaczego sam embedding to
za mało.

### Audyt decyzji

Decyzje trafiają do **osobnej** bazy SQLite `data/rejestr/audyt_dostepu.db`
(nie mieszamy ich z rejestrem obecności). Zapisujemy tylko tekst i liczby:

- czas, osobę, status, podobieństwo, wynik życia, metodę i powód,
- numer kamery i źródło (`kamera` / `cli` / `panel`).

**Nie zapisujemy zdjęć ani embeddingów.** Wpisy starsze niż 90 dni są
usuwane automatycznie. Ta sama para (osoba, status) nie jest zapisywana
częściej niż co 15 s, żeby kamera nie zapełniła bazy identycznymi wpisami.
Cały audyt można wyczyścić z panelu po wpisaniu słowa `WYCZYSC`.

### Uruchomienie

```bash
# polityka, status modeli i audytu
python 16_kontrola_dostepu.py --status

# symulacja decyzji bez kamery (do lekcji)
python 16_kontrola_dostepu.py --demo

# ocena pojedynczego zdjęcia
python 16_kontrola_dostepu.py --zdjecie twarz.jpg --metoda-zycia fuzja

# ostatnie decyzje z audytu
python 16_kontrola_dostepu.py --audyt --limit 20

# zmiana polityki
python 16_kontrola_dostepu.py --ustaw-polityke --metoda-zycia fuzja \
    --prog-zycia 0.55 --min-podobienstwo 0.5

# wyczyszczenie audytu (wymaga potwierdzenia)
python 16_kontrola_dostepu.py --wyczysc --tak
```

Tryb `--demo` celowo pokazuje **dwie decyzje dla tych samych danych**: raz
z wyłączonym życiem, raz z włączonym. Widać wtedy, że zdjęcie znanej osoby
przechodzi „tylko rozpoznawanie”, ale zostaje odrzucone przez pełną kontrolę.

### Panel GUI

W panelu doszła zakładka **Kontrola dostępu**. Po kliknięciu **Start** kamera
rozpoznaje osoby i ocenia życie, a karta **Decyzja na żywo** pokazuje status
dla każdej twarzy w kadrze. W panelu obok można:

- wybrać metodę oceny życia (heurystyka / model / fuzja),
- włączyć lub wyłączyć wymaganie żywej twarzy,
- ustawić próg życia i minimalne podobieństwo,
- zapisać politykę na stałe,
- przeglądać i czyścić audyt decyzji.

Po zatrzymaniu podglądu audyt nadal jest widoczny — możesz omówić z uczniami
decyzje z całej lekcji.

### Co powstaje?

- `models/kontrola_dostepu/polityka.json` — polityka decyzji,
- `data/rejestr/audyt_dostepu.db` — audyt decyzji (SQLite, bez zdjęć).

### Ćwiczenie

1. Uruchom `--demo`. Które przypadki przechodzą „tylko rozpoznawanie”, a które
   odrzuca pełna kontrola? Dlaczego?
2. W panelu wyłącz **Wymagaj żywej twarzy** i pokaż zdjęcie znanej osoby.
   Co się zmienia? Jak nazwałbyś taki system?
3. Podnieś `min_podobienstwo` do 0,6 i sprawdź, kogo system odrzuca jako
   „niepewnego”. Czy to zawsze błąd?
4. Obejrzyj audyt po kilku minutach pracy. Dlaczego wpisów jest mniej niż
   klatek? Co robi cooldown 15 s?
5. Porównaj metody życia w kontroli dostępu: heurystykę, model i fuzję. Czy
   decyzje się różnią? Która metoda daje więcej fałszywych odmów?

### Ograniczenia i prawdziwe dane

Demo i testy pokazują **logikę decyzji**, a nie skuteczność na prawdziwych
ludziach. Wiarygodne wnioski wymagają:

- wytrenowanego modelu z kroku 12 i skalibrowanej fuzji z kroku 13,
- prawdziwych próbek `data/liveness/zywe` i `data/liveness/atak`,
- kilkudziesięciu różnych osób i warunków oświetlenia.

Prawdziwa kontrola dostępu to znacznie więcej niż ten projekt: kamery IR,
czynnik „coś, co masz”, limity prób, ochrona przed replay i regularny
przegląd progów. Ten etap ma pokazać **architekturę decyzji**, nie gotowy
produkt.

## Krok 15 — test odporności

Ewaluacja (krok 7) mówi, **jak dobrze** model działa na czystych zdjęciach.
Ten krok zadaje inne pytanie: **jak szybko jakość spada**, gdy obraz przestaje
być idealny? W prawdziwej klasie kamera bywa ciemna, rozmazana albo zdjęcie
jest mocno skompresowane. Model, który działa tylko na idealnych kadrach, nie
nadaje się do użycia.

### Jakie zniekształcenia sprawdzamy?

Wszystkie są nakładane programowo na zdjęcia z `data/processed/test` — tylko
numpy, Pillow i OpenCV, bez nowych bibliotek i bez GPU:

| Wariant | Co robimy | Co to symuluje |
| --- | --- | --- |
| `oryginal` | brak zmian | punkt odniesienia |
| `ciemno` | jasność × 0,55 | słabe oświetlenie |
| `jasno` | jasność × 1,55 | okno lub lampa w kadrze |
| `rozmycie` | rozmycie Gaussa | poruszenie ręki, nieostra kamera |
| `jpeg` | JPEG jakość 25 | kompresja zdjęć wysyłanych online |
| `szum` | szum Gaussa | tani czujnik, słabe światło |
| `niska_rozdzielczosc` | 48×48 px i z powrotem | stara kamerka internetowa |
| `obrot` | obrót o 8° | twarz nieidealnie prosto |
| `kadr` | przycięcie 78% i powiększenie | twarz bliżej krawędzi kadru |

Dla każdego wariantu liczymy **te same metryki co w ewaluacji**: accuracy
zamkniętą i otwartą, FAR, FRR, EER i AUC. Progi podobieństwa pochodzą z
`models/wzorce_osob.json` i **nie są zmieniane** — mierzymy gotowy model, a nie
dopasowujemy go do testu. Najważniejsza kolumna to **Δ accuracy**: różnica
względem wariantu `oryginal`.

### Uruchomienie

```bash
# pełny test (wszystkie zdjęcia testowe, wszystkie warianty)
python 17_odpornosc.py

# szybki test na 10 zdjęciach z każdej klasy
python 17_odpornosc.py --limit 10 --n-bootstrap 200

# bez części dotyczącej testu życia
python 17_odpornosc.py --bez-zycia

# wersja dla panelu GUI (maszynowe linie postępu)
python 17_odpornosc.py --postep
```

Wynik:

- `models/odpornosc/raport_odpornosc.json` — metryki, delty, wnioski i ostrzeżenia,
- `models/odpornosc/wykresy/odpornosc_metryki.png` — accuracy/FAR/FRR na wariant,
- `models/odpornosc/wykresy/odpornosc_spadek.png` — który wariant szkodzi najbardziej,
- opcjonalnie `odpornosc_zycie.png` — odporność heurystyki życia.

### Test życia też przechodzi stres-test

Jeśli w `data/liveness/zywe` i `data/liveness/atak` są próbki, ten sam zestaw
zniekształceń przechodzi heurystyka z kroku 10. Liczymy TPR (żywe twarze
zaakceptowane), TNR (ataki odrzucone) i accuracy. Gdy prawdziwych próbek
brakuje, skrypt używa **zestawu demo** i wyraźnie oznacza to w raporcie oraz
panelu. Demo pokazuje mechanizm, ale **nie jest wnioskiem z prawdziwych danych**.

### Panel GUI

Zakładka **Test odporności** uruchamia `17_odpornosc.py --postep` w osobnym
procesie. Pokazuje:

- pasek postępu i log,
- tabelę metryk dla każdego wariantu wraz z Δ accuracy,
- tabelę odporności testu życia (albo informację, że brakuje próbek),
- wnioski i ostrzeżenia,
- wykresy PNG.

### Jak czytać wynik?

- Duży spadek accuracy przy **rozmyciu** i **niskiej rozdzielczości** oznacza,
  że model opiera się na drobnych szczegółach — to typowe dla sieci CNN.
- Wzrost **FAR** przy zniekształceniu jest groźniejszy niż spadek accuracy:
  model zaczyna wpuszczać obcych.
- Spadek **FRR** (mniej odrzuceń swoich) przy jednoczesnym wzroście FAR to
  klasyczny kompromis — model „zgaduje” częściej.
- Wynik na wariantach `ciemno`/`jasno` pokazuje, czy augmentacja jasności z
  kroku 3 naprawdę pomogła.

### Ćwiczenie

1. Uruchom test na wszystkich zdjęciach. Który wariant powoduje największy
   spadek accuracy? Czy to ten sam, który najbardziej zwiększa FAR?
2. Porównaj `--limit 10` i pełny test. Czy wnioski się zmieniają? Co mówi to
   o niepewności małej próby?
3. Dodaj do `data/liveness/zywe` i `data/liveness/atak` po kilka prawdziwych
   próbek i uruchom test bez `--bez-zycia`. Czy heurystyka życia jest równie
   odporna jak rozpoznawanie?
4. Zmień w `common/odpornosc.py` siłę jednego zniekształcenia (np. jakość JPEG
   z 25 na 10) i sprawdź, jak przesuwa się wynik. To pokazuje, że „odporność”
   zależy od przyjętej definicji trudności.

### Ograniczenia

To test **symulowany**: zniekształcenia nakładamy sztucznie, więc nie
odzwierciedlają w pełni prawdziwych warunków (inne światło, inna kamera, inny
dzień). Prawdziwą odporność mierzy krok 9 — test trudny na zdjęciach z
`data/raw_test`. Ten krok najlepiej traktować jako **szybki screening**: mówi,
na co model jest wrażliwy, i podpowiada, jakie zdjęcia warto zebrać.

## Krok 16 — karta modelu i audyt odpowiedzialnego AI

Poprzednie kroki odpowiadały na wąskie pytania: *czy model rozpoznaje?* (07),
*jak wypada na trudnych zdjęciach?* (09), *czy odróżnia żywą twarz?* (12–15),
*jak znosi zniekształcenia?* (17). Każdy raport żyje osobno i łatwo zgubić
całościowy obraz.

Karta modelu to **jeden dokument**, który zbiera te wyniki i dodaje to, czego
nie ma w żadnym pojedynczym raporcie:

- **przeznaczenie** — do czego model wolno używać, a do czego nie,
- **dane** — kto i ile zdjęć widział model,
- **metryki** — najważniejsze liczby z każdego etapu w jednym miejscu,
- **ryzyka** — co może pójść źle i jak to ograniczamy,
- **checklista odpowiedzialnego AI** — co jest zrobione, co wymaga uwagi,
- **ograniczenia i rekomendacje** — uczciwy opis tego, czego projekt jeszcze
  nie potrafi.

To nie jest dokument urzędowy ani certyfikat. To narzędzie dydaktyczne: uczy,
że wdrożenie modelu to nie tylko accuracy, ale też zgoda, prywatność,
monitoring i procedura odwoławcza.

### Co sprawdza audyt?

Skrypt czyta wyłącznie pliki JSON i liczy pliki na dysku — nie ładuje sieci,
nie potrzebuje GPU i nie dotyka zdjęć. Dzięki temu działa w kilka sekund.

| Obszar | Co jest sprawdzane |
| --- | --- |
| Model | plik wzorców, osoby, progi, liczba i wymiar prototypów |
| Dane | liczba zdjęć w `train`/`val`/`test` oraz próbek życia (prawdziwe vs demo) |
| Metryki | accuracy, FAR, FRR, EER i AUC z raportów 07–17 |
| Bezpieczeństwo | antyspoofing, fuzja sygnałów, audyt decyzji dostępu |
| Prywatność | `.gitignore`, usuwanie danych osoby, retencja rejestru i audytu |
| Człowiek w pętli | jawny próg decyzyjny, przedziały ufności, procedura odwoławcza |
| Eksploatacja | monitoring dryfu danych |
| Dokumentacja | kompletność samej karty |

Każda pozycja checklisty ma status **Spełnione**, **Uwaga** albo **Brak** oraz
wagę. Gotowość dokumentacyjna to ważony procent pozycji (spełnione = 1,
uwaga = 0,5, brak = 0). To **nie jest ocena jakości modelu** — wysoki procent
oznacza dobrze udokumentowany projekt, a nie wysoki FAR/FRR.

### Ustawienia treningu w karcie

Jeśli `models/wzorce_osob.json` zawiera pole `ustawienia_treningu` (a zawiera
je każdy model zbudowany po dodaniu presetów), karta wypisuje je w tabeli:
tryb, urządzenie, preset, batch size, margines progu, warianty jasności, limit
prototypów i liczbę workerów. Dzięki temu da się odtworzyć warunki, w jakich
powstał model, bez zaglądania do historii konsoli.

W wierszu **Epoki** karta pokazuje wprost „nie dotyczy (brak douczania
sieci)”. To celowe: rozpoznawanie twarzy w tym projekcie **nie doucza**
MobileNetV3-Small. Sieć jest zamrożona i tylko liczy embeddingi, a „trening”
oznacza policzenie prototypów i kalibrację progu. Epoki pojawiają się
wyłącznie w klasycznym uczeniu sieci neuronowej — tutaj ich nie ma i nie
należy ich dopisywać. Uczony antyspoofing (krok 12) ma natomiast **iteracje**
kroków gradientu, ale to nadal nie epoki.

### Uruchomienie

```bash
# pełny audyt + karta JSON i Markdown + wykres
python 18_karta_modelu.py

# wersja dla panelu GUI (maszynowe linie postępu)
python 18_karta_modelu.py --postep

# bez rysowania wykresu (np. na komputerze bez matplotlib)
python 18_karta_modelu.py --bez-wykresow
```

Wynik:

- `models/karta_modelu/karta_modelu.json` — pełne dane audytu,
- `models/karta_modelu/karta_modelu.md` — czytelna karta do repo lub wydruku,
- `models/karta_modelu/wykresy/karta_gotowosc.png` — gotowość według kategorii.

Pliki są zapisywane **atomowo** (najpierw `.tmp`, potem podmiana), więc
przerwany audyt nie zostawia uszkodzonej karty.

### Panel GUI

Zakładka **Karta modelu** uruchamia `18_karta_modelu.py --postep` w osobnym
procesie. Pokazuje:

- pasek postępu i log,
- podsumowanie: gotowość, osoby, liczbę zdjęć testowych, ryzyka wysokie,
- tabelę metryk ze wszystkich raportów (z oznaczeniem **demo**),
- checklistę odpowiedzialnego AI z kolorami statusów,
- tabelę ryzyk i sposobów ich ograniczania,
- wnioski i rekomendacje,
- ślad audytowy (które raporty są, których brakuje i które są demo),
- wykres gotowości oraz podgląd/pobranie pliku Markdown.

### Przykład: audyt znalazł realny błąd

Pierwsze uruchomienie karty wykryło, że `models/wzorce_osob.json` deklaruje
`wymiar_cech: 384`, a każdy prototyp ma 576 liczb. Przyczyną była linia w
`03_trenowanie_modelu.py`, która brała `shape[0]` (liczbę prototypów) zamiast
`shape[1]` (długość embeddingu). Rozpoznawanie działało poprawnie, bo ta wartość
nie jest używana do liczenia podobieństwa — ale dokumentacja modelu kłamała.
Poprawka jest w `03`, a test regresyjny w `tests/test_karta_modelu.py` pilnuje,
żeby błąd nie wrócił. To dobry przykład, że audyt dokumentacji ma sens nawet
wtedy, gdy model „działa”.

### Jak czytać wynik?

- **Brak raportu to też wynik.** Karta jawnie wypisuje „brak”, zamiast
  pomijać niewygodny temat.
- **Demo ≠ prawda.** Raporty oznaczone jako demo pokazują mechanizm, ale nie
  są dowodem skuteczności na prawdziwych atakach.
- **Mała próba = szerokie wnioski.** Trzy osoby to nie populacja; metryki
  opisują tę konkretną próbę i warunki.
- **Ryzyko wysokie ma pierwszeństwo.** Karta sortuje ryzyka od
  najgroźniejszych, żeby nie zginęły w długiej liście.

### Ćwiczenie

1. Uruchom audyt i sprawdź, które pozycje checklisty są **Brakiem**. Co trzeba
   zrobić, żeby je domknąć?
2. Porównaj gotowość przed i po dodaniu raportu testu trudnego (09). O ile
   procent wzrosła i dlaczego?
3. Otwórz `karta_modelu.md` i wskaż dwa zdania, które są **ograniczeniem**, a
   nie chwaleniem modelu. Dlaczego są ważne?
4. Zmień wagę jednej pozycji w `common/karta_modelu.py` i sprawdź, jak zmienia
   się procent gotowości. Kto powinien decydować o tych wagach?

### Ograniczenia

Karta opisuje **projekt edukacyjny**, a nie system produkcyjny. Nie zastępuje
audytu prawnego, zgody uczestników ani testów na prawdziwych atakach. Jej
zadaniem jest nauczyć uczciwego raportowania: pokazać mocne strony razem z
ograniczeniami, zamiast ukrywać te drugie.

## Jak przygotować dobre materiały treningowe

Jakość danych ma większy wpływ na wynik niż wybór architektury sieci.
Zalecenia:

- **Ilość:** minimum 100–150 zdjęć na osobę, zalecane 200–300.
- **Różnorodność ustawienia głowy:** patrzenie prosto, lekko w lewo/prawo,
  lekko w górę/dół — sieć musi nauczyć się rozpoznawać osobę z różnych
  kątów, nie tylko "en face".
- **Różnorodność tła i oświetlenia:** zbierz dane na różnych tłach i w
  różnych porach dnia / przy
  różnym świetle sztucznym, jeśli to możliwe. Kaskada Haara i sieć
  klasyfikująca są wrażliwe na skrajne warunki oświetleniowe.
- **Mimika i dodatki:** uśmiech, neutralny wyraz twarzy, z okularami/bez
  (jeśli dana osoba je nosi), z różną fryzurą, jeśli się zmienia.
- **Unikaj duplikatów:** seria 50 identycznych, nieruchomych klatek pod
  rząd nie wnosi tyle, co 50 zdjęć z różnicami — lepiej korzystać z trybu
  automatycznego zapisu (`a`) i cały czas lekko się poruszać.
- **Balans klas:** staraj się zbierać podobną liczbę zdjęć dla każdej
  osoby — duża dysproporcja (np. 500 zdjęć jednej osoby, 50 innej) sprawia,
  że model będzie "faworyzował" liczniejszą klasę.
- **RODO / zgody:** to zdjęcia twarzy uczniów — omówcie z klasą kwestie
  zgody na przetwarzanie wizerunku, poinformujcie, że dane są lokalne (nie
  trafiają do repozytorium Git dzięki `.gitignore`), i usuńcie/dodatkowo
  zabezpieczcie folder `data/` po zajęciach.

## Rozwiązywanie problemów (FAQ)

**Błąd `no kernel image is available` przy `torch.cuda.is_available() == True`.**
Zainstaluj stabilne `torch` i `torchvision` z CUDA 13.0 (patrz sekcja
instalacji), a następnie sprawdź mnożenie macierzy na GPU. Samo wykrycie
karty nie oznacza, że zainstalowany wheel obsługuje Blackwell.

**Kamera nie otwiera się / błąd `Nie udalo sie otworzyc kamery`.**
Sprawdź, czy żadna inna aplikacja (Kamera, Teams, Zoom, przeglądarka z
otwartą stroną wideokonferencji) nie korzysta z kamery. Spróbuj innego
portu USB (najlepiej USB 3.0, kolor niebieski). Jeśli w systemie jest
więcej niż jedna kamera, zmień `--kamera 1`, `--kamera 2` itd.

**Program pyta o wybór kamery, ale i tak włącza się zła kamera (np. wbudowana
zamiast RoWave RC16).**
Uruchom `python listuj_kamery.py`, żeby zobaczyć indeksy i maksymalne
rozdzielczości wszystkich wykrytych kamer — RoWave RC16 powinna pokazać
prawdziwe `3840x2160`, a kamera wbudowana w laptop zwykle mniej (np.
`2560x1440`, `1920x1080` czy `1280x720`). Zanotuj właściwy numer i podaj go
jawnie, np. `python 00_test_detekcji.py --kamera 1` — wtedy program nie
będzie pytał interaktywnie.

**Bardzo niskie FPS podczas podglądu.**
Upewnij się, że kamera pracuje w trybie MJPG (skrypt ustawia to
automatycznie) i że USB jest podłączone do portu 3.0. Możesz też zmniejszyć
rozdzielczość podglądu, np. `--szerokosc 1280 --wysokosc 720`.

**Model myli osoby / dużo "Nieznana osoba" dla znanych osób.**
Zbierz więcej i bardziej zróżnicowanych danych treningowych (patrz sekcja
wyżej — różne kąty głowy, oświetlenie), uruchom ponownie krok 3 (kalibracja
progu jest automatyczna) albo obniż próg ręcznie przy starcie kroku 4:
`python 04_rozpoznawanie_na_zywo.py --korekta-progu -0.05` (w panelu GUI
służy do tego suwak **Korekta progu** w zakładce Rozpoznawanie).

**Model rozpoznaje jako znaną osobę kogoś zupełnie innego (albo nawet
fragment czoła/dłoni).** To był częsty problem poprzedniej wersji projektu
(klasyfikacja) — sieć uczyła się rozróżniać *styl* zdjęć zamiast rysów
twarzy (patrz sekcja "Jak to działa"). Aktualne podejście (embeddingi +
skalibrowany próg podobieństwa) jest na to znacznie odporniejsze, ale jeśli
mimo to się zdarza:
- Sprawdźcie wykres `models/kalibracja_progu.png` — czy grupy "własne" i
  "obce" faktycznie się rozdzielają? Jeśli mocno na siebie nachodzą,
  zbierzcie więcej/różnorodniejszych zdjęć danej osoby.
- Podnieście próg ręcznie: `--korekta-progu 0.05` (lub więcej).
- Upewnijcie się, że folder "nieznajomy" (patrz
  `pobierz_zdjecia_nieznajomych.py`) zawiera wystarczająco dużo zdjęć — im
  więcej i różnorodniejszych "obcych" przykładów w kroku 3, tym dokładniej
  skalibrowany próg.
- Detektor potwierdza wykrycie drugą, niezależną kaskadą, aby ograniczyć
  fałszywe ramki na zegarach i kafelkach. Jeśli prawdziwe twarze w oddali są
  pomijane, sprawdź ostrość obiektywu i światło — przy bardzo małej liczbie
  pikseli detekcja pozostaje ograniczona.
- Sprawdźcie jakość zdjęć w `data/raw/<osoba>` — zamazane, ciemne albo
  puste (samo tło, bez wyraźnej twarzy) zdjęcia zaniżają "podobienstwo
  wlasne min" podczas kalibracji, co obniża wyliczony próg i ułatwia
  fałszywe rozpoznania. Usuńcie słabe zdjęcia z `data/raw`, a potem
  koniecznie uruchomcie PONOWNIE `python 02_podzial_danych.py` (żeby
  odświeżyć `data/processed` z aktualnej zawartości `data/raw` — sam
  `03_trenowanie_modelu.py` tego nie robi) i dopiero potem
  `python 03_trenowanie_modelu.py`.

**Model myli mnie z bliską osobą (np. rodzeństwem/dzieckiem), które
fizycznie jest do mnie podobne — pokazuje ją jako mnie z wysokim
procentem, albo tuż pod progiem jako "nieznana osoba".** To nie błąd, tylko
naturalne ograniczenie automatycznej kalibracji: próg jest dobierany na
podstawie zdjęć folderu "nieznajomy" (przypadkowe twarze z internetu) —
a bliscy krewni są znacznie trudniejszym "negatywem" niż losowa obca
twarz, bo mają realnie podobne rysy. Dwa sposoby na poprawę:
1. **Szybki (bez nowych zdjęć):** podnieście margines bezpieczeństwa przy
   kalibracji, np. `python 03_trenowanie_modelu.py --margines-bezpieczenstwa 0.05`
   — ale uważajcie: zbyt duży margines może sprawić, że próg przekroczy
   nawet Wasze WŁASNE najsłabsze podobieństwo (widoczne w logu jako
   "podobienstwo wlasne min") i program zacznie odrzucać też Was. Program
   wypisuje to minimum w logu — dobierzcie margines tak, żeby
   `środek(min_wlasne, maks_obce) + margines` został WYRAŹNIE poniżej
   min_wlasne.
2. **Najskuteczniejszy (edukacyjnie bardzo pouczający — "hard negative
   mining"):** dorzućcie kilka-kilkanaście zdjęć tej podobnej osoby (np.
   rodzeństwa) do folderu `data/raw/nieznajomy/` PRZED krokiem 2/3.
   Kalibracja "zobaczy" wtedy prawdziwie trudny przypadek i dobierze
   wyższy, bezpieczniejszy próg — dokładnie tak, jak w prawdziwych
   systemach rozpoznawania twarzy uczy się je odróżniać bliźnięta czy
   rodzeństwo.

**Podgląd z kamery wygląda na przycięty/przesunięty w prawo-dół, mimo że
kamera "widzi" całą scenę.** To najczęściej NIE jest błąd w kodzie ani
utrata danych z kamery, tylko skalowanie DPI Windows. Jeśli ekran ma
włączone skalowanie (np. 125%/150% w Ustawienia > System > Ekran), a
aplikacja nie zgłosi się jako "DPI aware", Windows sam przeskalowuje/przycina
okna takiej aplikacji — dokładnie to wygląda jak "zły crop" obrazu z kamery.
Ten projekt naprawia to automatycznie (`common/camera.py` wywołuje
`ustaw_swiadomosc_dpi()` już przy starcie każdego skryptu), a dodatkowo:
- Okno podglądu (`cv2.WINDOW_NORMAL`) można teraz swobodnie zmieniać
  rozmiarem myszką (przeciągając krawędź/róg) — obraz automatycznie
  skaluje się do nowego rozmiaru okna, bez przycinania.
- Funkcja `dopasuj_do_ekranu()` w `common/camera.py` dodatkowo zmniejsza
  (nigdy nie powiększa) obraz przy starcie, żeby okno od razu mieściło się
  na ekranie, nawet gdy kamera pracuje w rozdzielczości większej niż ekran
  (np. kamera 4K na ekranie Full HD).
- Ważne: samo skalowanie/zmiana rozmiaru okna dotyczy WYŁĄCZNIE tego, co
  widać na ekranie — detekcja i rozpoznawanie twarzy zawsze działają na
  oryginalnej, pełnej klatce z kamery, więc jakość rozpoznawania się nie
  zmienia.
- Jeśli mimo to nadal brakuje kawałka sceny, to prawdopodobnie
  ograniczenie fizyczne/sterownika samej kamery (np. domyślny cyfrowy
  zoom/crop w ustawieniach kamery w Windows) — sprawdźcie Ustawienia >
  Bluetooth i urządzenia > Kamery > [Wasza kamera] > Ustawienia
  zaawansowane.

**Test trudny nie chce się uruchomić: „Folder data/raw_test nie ma zdjęć
w podfolderach osób”.**
Skrypt `09` czyta wyłącznie `data/raw_test`, a nie `data/raw` ani
`data/processed/test`. Zbierz zdjęcia z `--folder data/raw_test` (albo
włącz **Zapisz jako test trudny** w panelu). Każda osoba musi mieć własny
podfolder, np. `data/raw_test/jan_kowalski/`. Folder `nieznajomy` jest
opcjonalny, ale bez niego nie da się policzyć FAR, EER ani AUC.

**W teście trudnym mam tylko kilka zdjęć i przedziały ufności są ogromne.**
To normalne: przy 8 zdjęciach accuracy 100% ma przedział 67,6–100,0%.
Do wiarygodnego wniosku potrzeba kilkudziesięciu zdjęć na osobę. Możesz też
uruchomić `09` kilka razy z różnymi `--seed`, żeby zobaczyć, jak bardzo
wynik zależy od losowania.

## Pomysły na rozszerzenie projektu (zadania dla uczniów)

- Zamienić kaskadę Haara na nowocześniejszy detektor (np. MediaPipe Face
  Detector) i porównać szybkość/skuteczność.
- Zamienić ogólny ekstraktor cech ImageNet na sieć wytrenowaną
  SPECJALNIE do rozpoznawania twarzy (np. FaceNet/ArcFace) — powinno dać
  jeszcze lepszą separację embeddingów niż obecne podejście.
  To bardziej zaawansowany, ale bardzo pouczający temat "one-shot/few-shot
  learning".
- **Dodać zapis logów rozpoznań** (kto i kiedy został rozpoznany) do pliku
  CSV/bazy danych — prosty system obecności jest już w kroku 8
  (`common/rejestr.py`). Rozbudujcie go: dodajcie drugi tryb zapisu (tylko
  wejście/wyjście), raport tygodniowy albo wykres frekwencji w czasie.
- Poeksperymentować z inną architekturą backbone'u (np.
  `resnet18`, `efficientnet_b0`) i porównać dokładność/szybkość.
- **Zebrać trudniejszy zbiór testowy** (zdjęcia z innego dnia, innego
  urządzenia, gorszego światła) do `data/raw_test` i uruchomić
  `python 09_test_trudny.py`. Sprawdźcie, o ile wynik spadnie względem
  łatwego testu z `07` i czy przedziały ufności nadal się nie nakładają.
  To najważniejsze ćwiczenie z metodologii eksperymentu.
- **Zbadać wpływ progu decyzyjnego na FAR/FRR w praktyce:** przy jakim progu
  system wpuszcza obcych, a przy jakim odmawia dostępu własnym osobom?
- **Zwiększyć `--n-bootstrap`** (np. do 1000) i sprawdzić, czy przedział
  ufności EER/AUC się uspokaja. Zmienić `--seed` i zobaczyć, o ile wynik
  się przesuwa — to pokazuje, że bootstrap też jest losowaniem.
- **Dodać do raportu nową metrykę** (np. dokładność dla każdej minuty
  nagrania albo dla każdego rodzaju oświetlenia) i policzyć dla niej
  przedział ufności. Zastanówcie się, czy metoda Wilsona ma tu sens.
- **Porównać przedziały zamiast średnich:** przygotować tabelę, w której
  dla każdej pary metod sprawdzacie, czy ich przedziały accuracy zachodzą
  na siebie. Wnioski zapisać słowami „nie widać różnicy” albo „różnica
  większa niż niepewność pomiaru”.
- **Rozbudować antyspoofing z kroków 10 i 12:** dodać nową cechę (np. analizę
  odbić światła, ruchu między klatkami albo spójności koloru skóry) do
  heurystyki i do modelu uczonego, a potem sprawdzić, czy poprawia FAR/FRR.
  Model z kroku 12 jest punktem wyjścia — porównajcie wersję z nową cechą
  i bez niej na tym samym teście.

## Materiały dla nauczyciela

W folderze [`materialy_dla_nauczyciela/`](materialy_dla_nauczyciela/) znajduje
się gotowy pakiet do prowadzenia zajęć — niezależny od kodu aplikacji, ale
korzystający z panelu i skryptów projektu:

- **scenariusze lekcji**: trzy lekcje 45-minutowe (wprowadzenie bez kamery,
  detekcja i rozpoznawanie, karta modelu) oraz trzy lekcje 90-minutowe
  (dane i trening, ewaluacja i XAI, bezpieczeństwo i etyka),
- **karty pracy** do wydruku: detekcja, dane, metryki, XAI, antyspoofing,
  etyka i karta modelu,
- **quizy** z kluczem odpowiedzi i wyjaśnieniami,
- **rubryka oceny** pracy grupowej, raportu i prezentacji,
- **słownik pojęć**, checklista przed lekcją i scenariusze awaryjne
  (brak kamery, GPU, internetu lub czasu).

Najlepszy punkt startowy to
[`materialy_dla_nauczyciela/README.md`](materialy_dla_nauczyciela/README.md),
a powiązanie etapów projektu z lekcjami pokazuje
[`mapa_etapow.md`](materialy_dla_nauczyciela/mapa_etapow.md).

> Pakiet zakłada, że zdjęcia twarzy są zbierane świadomie i za zgodą.
> Zasady prywatności, minimalizacji i usuwania danych opisano w README
> pakietu oraz w sekcji o rejestrze obecności.

## Ekran z kawałami sterowany gestem (`05_ekran_z_kawalami.py`)

Ekran na korytarz bez dotykania: **podnieś rękę nad głowę**, żeby przejść dalej
(„Podnieś rękę” – pytanie – podnieś rękę – puenta). Kamera służy wyłącznie do
wykrycia gestu (model pozy MediaPipe, `common/gesture.py`,
`common/modele/pose_landmarker_lite.task`); program nie rozpoznaje osób ani
emocji i nie zapisuje obrazu. Wymaga `pip install mediapipe` - jeśli pip
doinstaluje `opencv-contrib-python` 5.x, usuń je i zainstaluj ponownie
`opencv-python>=4.9,<5.0`. Awaryjnie: SPACJA = dalej, q/ESC = koniec.

## Usuwanie danych osób po zakończeniu

Po zamknięciu podglądu (q/ESC) `04_rozpoznawanie_na_zywo.py` pyta w konsoli, czy
usunąć dane osób. Po wskazaniu osób i wpisaniu `tak` kasuje ich zdjęcia
(`data/raw`, `data/processed`) oraz nieużywane stare pliki modelu, a następnie
uruchamia ponownie `02_podzial_danych.py` i `03_trenowanie_modelu.py`, więc
wzorce powstają już bez tych osób. To samo bez kamery:
`python 06_usun_dane_osoby.py NAZWA [NAZWA ...] --tak` (bez `--tak` tylko podgląd).
