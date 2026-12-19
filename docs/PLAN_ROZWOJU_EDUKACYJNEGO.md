# Plan rozwoju edukacyjnego projektu „Rozpoznawanie twarzy”

Dokument opisuje, jak z obecnego, dobrego projektu technicznego zrobić
**bardzo dobre narzędzie do nauki AI w technikum**. Plan jest podzielony na
fazy, priorytety i konkretne zadania. Można go realizować etapami — każda
faza daje samodzielną wartość.

---

## 1. Streszczenie

Projekt ma już mocny fundament: pełny cykl rozpoznawania twarzy, 18 etapów,
panel GUI, metryki, XAI, antyspoofing, kartę modelu, testy, CI oraz pakiet
materiałów dla nauczyciela. To więcej niż typowe „demo AI”.

Największe luki edukacyjne to:

1. **Brak widocznego treningu sieci** — rozpoznawanie opiera się na
   zamrożonym MobileNetV3 i prototypach, więc uczniowie nie zobaczą epok,
   funkcji straty, overfittingu ani uczenia gradientowego w głównym module.
2. **Wizerunek jako bariera wejścia** — bez zgód i zdjęć trudno zacząć;
   brak w pełni syntetycznego, bezpiecznego zbioru do ćwiczeń.
3. **Przewaga pokazu nad samodzielnym eksperymentem** — GUI świetnie
   demonstruje, ale brakuje laboratoriów „zmień jedną rzecz i zobacz efekt”.
4. **Brak spójnego oceniania i informacji zwrotnej** — quizy są statyczne,
   brak dziennika wyników, auto-sprawdzania laboratoriów i panelu nauczyciela.
5. **Bariery organizacyjne** — konfiguracja środowiska, brak jednej komendy
   „sprawdź i uruchom”, brak automatycznego czyszczenia danych po lekcji.

Proponowana kolejność: najpierw **fundamenty i bezpieczny sandbox**
(2–3 tygodnie), potem **rdzeń dydaktyczny: laboratoria i ocenianie**
(6–8 tygodni), następnie **głębsze AI i projekty** (8–12 tygodni), a na końcu
**skalowanie, dostępność i społeczność** (3–6 miesięcy).

---

## 2. Punkt wyjścia: co już jest mocne

Nie warto tego przebudowywać — warto na tym budować.

- **Autentyczny system**, a nie zabawka: detekcja, embeddingi, progi,
  ewaluacja, XAI, liveness, kontrola dostępu, karta modelu.
- **Podejście procesowe**: dane → podział → trening → ewaluacja → wyjaśnianie
  → bezpieczeństwo → dokumentacja.
- **Gotowy pakiet nauczyciela**: scenariusze 45/90 min, karty pracy, quizy,
  rubryka, słownik, scenariusze awaryjne.
- **Panel GUI** prowadzący większość etapów oraz skrypty CLI „co pod spodem”.
- **Kultura inżynierska**: testy, CI, kontrola linków w dokumentacji.
- **Etyka i prywatność** obecne od początku, a nie doklejone na końcu.

---

## 3. Definicja „bardzo dobrego narzędzia” (cele i KPI)

### 3.1. Cele edukacyjne

Po pełnym cyklu uczeń technikum potrafi:

- odróżnić AI, uczenie maszynowe i klasyczne programowanie,
- wyjaśnić detekcję, rozpoznawanie, embedding i próg decyzyjny,
- samodzielnie przygotować i podzielić dane oraz rozpoznać ryzyko przecieku
  danych (data leakage),
- wytrenować prosty model, odczytać krzywą straty i rozpoznać overfitting,
- interpretować accuracy, FAR/FRR, ROC/AUC, EER i przedziały ufności,
- wyjaśnić ograniczenia XAI (korelacja ≠ przyczynowość),
- wskazać ryzyka bezpieczeństwa (atak prezentacyjny, adversarial) i sposoby
  obrony,
- opisać model kartą modelu oraz powiązać go z RODO i AI Act,
- pracować powtarzalnie: seed, konfiguracja, wersje, dziennik eksperymentów.

### 3.2. Mierniki sukcesu (propozycja)

| Obszar | Miernik | Cel |
| --- | --- | --- |
| Wiedza | test wstępny → końcowy (20 pytań) | średni wzrost ≥ 30 p.p. |
| Umiejętności | ukończone laboratoria | ≥ 90% uczniów kończy min. 3 z 6 |
| Projekt | ocena wg rubryki | ≥ 70% grup na poziomie „dobry” lub wyżej |
| Nauczyciel | czas przygotowania lekcji | ≤ 20 min |
| Technika | pełny demo na CPU | ≤ 10 min |
| Dostępność | lekcja bez kamery i na 8 GB RAM | 100% scenariuszy |
| Użyteczność | SUS | ≥ 75 pkt |
| Prywatność | dane osobowe po `cleanup` | 0 plików; test automatyczny |

### 3.3. Założenia

- Odbiór: technikum, profile informatyczne, klasy 1–4, grupy 10–30 osób.
- Sprzęt: głównie laptopy szkolne bez GPU; część stanowisk z NVIDIA.
- Czas: 1–5 lekcji oraz projekt semestralny.
- Środowisko: offline, Windows, Python, bez chmury i bez wysyłania zdjęć.
- Język: polski jako główny; angielski jako opcja późniejsza.

---

## 4. Zasady projektowe

1. **Najpierw zrozumienie, potem narzędzia.** Każde laboratorium zaczyna się
   od pytania badawczego, nie od API.
2. **Jedna zmiana na eksperyment.** Uczeń zmienia jeden parametr i porównuje
   wynik, zamiast klikać wszystko naraz.
3. **Bezpieczne dane domyślnie.** Syntetyczny sandbox jest pierwszym
   doświadczeniem; prawdziwe twarze tylko świadomie i za zgodą.
4. **Widoczny proces.** Strata, metryki, wykresy i log decyzji są częścią
   lekcji, nie ukrytym detalem.
5. **Powtarzalność.** Seed, konfiguracja, wersja kodu i zapisany wynik.
6. **Etyka w każdym module.** Nie osobna lekcja „o etyce”, lecz pytania przy
   danych, progach, metrykach i wdrożeniu.
7. **Nauczyciel jako facilitator.** Jedna komenda, gotowy plan B, jasne
   kryteria sukcesu.
8. **Dostępność i włączanie.** Brak kamery, słaby sprzęt i niechęć do
   pokazywania twarzy nie mogą wykluczać z lekcji.

---

## 5. Docelowa ścieżka ucznia

| Poziom | Temat | Czas | Najważniejsze efekty |
| --- | --- | --- | --- |
| 0 | AI wokół nas, detekcja twarzy | 45 min | AI vs programowanie, detekcja vs rozpoznawanie |
| 1 | Dane, embeddingi, próg | 90 min | dane, podział, podobieństwo, próg |
| 2 | Trening i metryki | 2 × 90 min | strata, epoki, overfitting, FAR/FRR, ROC |
| 3 | XAI, bezpieczeństwo, etyka | 2 × 90 min | wyjaśnianie, liveness, RODO, AI Act |
| 4 | Projekt badawczy | semestr | pytanie, eksperyment, raport, prezentacja |

Każdy poziom powinien mieć trzy warstwy:

- **obserwuj** (dla osób, które zaczynają),
- **zmień i zmierz** (dla większości),
- **zaprojektuj** (dla uczniów zaawansowanych).

---

## 6. Mapa drogowa

### Faza 0 — Fundamenty i szybkie wygrane (2–3 tygodnie)

Cel: każdy nauczyciel uruchamia projekt w ≤ 15 minut, a każdy uczeń zaczyna
bez kamer i bez danych osobowych.

Zadania:

- `pyproject.toml` + `Makefile`/`tasks.py` + `ruff` + próg pokrycia testami.
- `python -m projekt doctor` — sprawdza Pythona, zależności, modele, kamerę,
  GPU, miejsce na dysku, prawa zapisu i obecność danych.
- `python -m projekt demo` — jedna komenda: generuje dane syntetyczne,
  trenuje, liczy metryki i otwiera panel.
- `python -m projekt cleanup` — bezpieczne czyszczenie `data/`, `models/`,
  `models/xai/`, `models/ewaluacja/`, logów i rejestru; domyślnie dry-run,
  `--yes` wykonuje, na końcu raport „co zostało”。
- Generator **syntetycznych twarzy** (PIL): owal, oczy, nos, usta, okulary,
  czapka, uśmiech — bez osób rzeczywistych. Umożliwia cały cykl bez RODO.
- Generator **kształtów/cyfr** dla przyszłego laboratorium małej sieci.
- Naprawa niespójności dokumentacji i CLI (np. `--preset` w skrypcie 14).
- `CONTRIBUTING.md`, szablony issue/PR, szkielet `docs/`.
- Macierz kompetencji v0: etap ↔ efekt uczenia ↔ forma oceny.
- CI: test linków (już jest), test „smoke demo” na danych syntetycznych,
  uruchamianie jednego notebooka.

**Kryterium wyjścia:** na czystym komputerze `doctor` + `demo` kończą się
sukcesem; `cleanup --yes` nie zostawia danych osobowych; dokumentacja nie
obiecała nieistniejącej funkcji.

### Faza 1 — Rdzeń dydaktyczny: laboratoria i ocenianie (6–8 tygodni)

Cel: uczeń nie tylko ogląda, ale sam eksperymentuje i dostaje informację
zwrotną.

Zadania:

- **Sześć notebooków** (Jupyter, uruchamianych w CI przez `papermill` lub
  `nbmake`), po jednym na kluczowy koncept:
  1. `01_dane_i_bias` — eksploracja, balans klas, jasność, podział, leakage.
  2. `02_embeddingi_i_podobienstwo` — kosinus, prototypy, próg, wizualizacja 2D.
  3. `03_metryki` — macierz pomyłek, FAR/FRR, ROC, EER, przedziały ufności.
  4. `04_xai` — okluzja, najbliższe prototypy, korelacja vs przyczynowość.
  5. `05_liveness` — cechy, heurystyka vs regresja logistyczna, próg.
  6. `06_karta_modelu` — audyt, ryzyka, RODO/AI Act, karta modelu.
- Każdy notebook: cele, 3–5 zadań, sekcja „sprawdź się” z asercjami,
  zadanie dodatkowe i miejsce na wniosek ucznia.
- **Tryb sandbox w GUI** — ten sam panel, ale na danych syntetycznych,
  bez kamery i bez zdjęć osób.
- **Interaktywny eksplorator progu** — suwak progu z wykresem FAR/FRR,
  tabelą błędów i pytaniem „który błąd jest gorszy w tej sytuacji?”.
- **Wizualizacja przestrzeni embeddingów** — PCA/t-SNE, kolor = osoba,
  podświetlenie pomyłek.
- **Dziennik eksperymentów** — `wyniki/runs/<id>/` z `config.json`,
  `metryki.json`, wykresami i seedem; CLI `projekt runs list/compare`.
- **Auto-sprawdzanie laboratoriów** — `python -m projekt lab 03 --sprawdz`
  lub asercje w notebooku; wynik zapisany dla nauczyciela.
- **Quizy interaktywne w GUI** — bank pytań JSON, natychmiastowa informacja
  zwrotna, zapis wyniku i eksport CSV.
- **Panel nauczyciela** — lista uczniów/grup, ukończone laboratoria, wyniki
  quizów, najczęstsze błędy; eksport bez danych wrażliwych.

**Kryterium wyjścia:** klasa przechodzi cały cykl na danych syntetycznych;
każde laboratorium ma oczekiwany wynik i test w CI; nauczyciel widzi postęp
grupy bez ręcznego zbierania plików.

### Faza 2 — Głębsze AI i zaangażowanie (8–12 tygodni)

Cel: uczniowie zobaczą prawdziwe uczenie sieci i zmierzą się z bezpieczeństwem
oraz biasem.

Zadania:

- **Laboratorium małej sieci** (`lab/tiny_model/`): MLP/CNN w PyTorch na
  syntetycznych kształtach lub cyfrach; epoki, strata, learning rate,
  early stopping, augmentacja, overfitting; porównanie z zamrożonymi
  embeddingami.
- **Laboratorium biasu i sprawiedliwości**: metryki w podgrupach
  (jasność, kontrast, okulary/czapka na danych syntetycznych), różnice
  wyników, „kogo system pomija?”.
- **Laboratorium red team**: atak prezentacyjny, próba oszukania liveness,
  podstawowe adversarial examples (FGSM) na małej sieci; zasady etyczne
  i szablon raportu.
- **Laboratorium aktywnego uczenia**: mało etykiet, wybór niepewnych próbek,
  porównanie z losowym próbkowaniem.
- **Dashboard porównania modeli**: prototypy vs k-NN vs regresja logistyczna,
  macierze pomyłek obok siebie, kompromis FAR/FRR.
- **Katalog projektów zaliczeniowych** (10 tematów, 3 poziomy trudności,
  szablony, przykładowe rozwiązania, rubryki).
- **Panel nauczyciela v2**: typowe błędy uczniów, rekomendacje powtórek,
  eksport ocen.

**Kryterium wyjścia:** uczeń samodzielnie trenuje małą sieć, czyta krzywą
straty i wyjaśnia overfitting; zespół przeprowadza mini red team i opisuje
wnioski; projekty są oceniane spójną rubryką.

### Faza 3 — Skala, dostępność i społeczność (3–6 miesięcy)

Cel: narzędzie działa w każdej szkole i nie wymaga autora.

Zadania:

- **Angielska wersja dokumentacji i interfejsu** (przynajmniej kluczowych
  ścieżek), opcjonalnie ukraińska.
- **Audyt dostępności**: klawiatura, czytnik ekranu, kontrast, powiększanie,
  komunikaty błędów zrozumiałe bez koloru.
- **Tryb niskosprzętowy**: CPU, 8 GB RAM, brak kamery, mały dysk.
- **Offline bundle** modeli z sumami kontrolnymi i licencjami.
- **Eksport do LMS** (Moodle/Google Classroom) — CSV/SCORM/LTI w zakresie
  potrzebnym do ocen.
- **Szkolenie nauczycieli**: 3 krótkie filmy (setup, lekcja 1, ocenianie),
  przewodnik „train the trainer”, lista typowych problemów.
- **Galeria projektów i lekcji** oraz wersjonowanie programu nauczania.
- **Badanie pilotażowe** w 2–3 szkołach: pre/post, SUS, wywiady, poprawki.

**Kryterium wyjścia:** zewnętrzna szkoła wdraża projekt bez kontaktu z autorem;
audyt dostępności zaliczony; raport z pilotażu pokazuje wzrost wiedzy.

---

## 7. Backlog priorytetowy

Legenda: P0 = zrobić najpierw, P1 = rdzeń, P2 = rozwój, P3 = później;
S/M/L = mały/średni/duży wysiłek.

| ID | Zadanie | Prio | Wpływ | Wysiłek | Kryterium akceptacji |
| --- | --- | --- | --- | --- | --- |
| A1 | `doctor` — preflight środowiska | P0 | 5 | S | wykrywa brak modeli, kamery, GPU, miejsca; czytelny raport |
| A2 | `demo` — jedna komenda od zera | P0 | 5 | S | generuje dane, trenuje, otwiera panel w ≤ 10 min |
| A3 | `cleanup` z dry-run i testem | P0 | 5 | S | po `--yes` zero danych w `data/`, `models/`, `xai`, `ewaluacja` |
| A4 | Sandbox: syntetyczne twarze | P0 | 5 | M | cały cykl bez osób rzeczywistych i bez kamery |
| A5 | Naprawa dokumentacji/CLI | P0 | 3 | S | każda komenda z README działa |
| A6 | `pyproject` + `ruff` + coverage | P0 | 3 | S | CI egzekwuje lint i próg pokrycia |
| B1 | Macierz kompetencji | P1 | 5 | S | etap ↔ efekt ↔ ocena dla całego cyklu |
| B2 | 6 notebooków laboratoryjnych | P1 | 5 | L | każdy ma cele, zadania, asercje, test w CI |
| B3 | Eksplorator progu FAR/FRR | P1 | 5 | M | suwak, wykres, tabela błędów, pytania |
| B4 | Wizualizacja embeddingów | P1 | 4 | M | PCA/t-SNE z podświetleniem pomyłek |
| B5 | Dziennik eksperymentów | P1 | 5 | M | seed/config/metryki/artefakty; `runs compare` |
| B6 | Quizy interaktywne | P1 | 4 | M | feedback, zapis wyniku, eksport CSV |
| B7 | Auto-sprawdzanie laboratoriów | P1 | 5 | M | `projekt lab N --sprawdz` z wynikiem |
| B8 | Panel nauczyciela v1 | P1 | 5 | M | postęp grupy, typowe błędy, eksport |
| C1 | Laboratorium małej sieci | P2 | 5 | L | epoki, strata, overfitting, porównanie z embeddingami |
| C2 | Laboratorium biasu | P2 | 5 | M | metryki w podgrupach, raport i dyskusja |
| C3 | Laboratorium red team | P2 | 5 | M | scenariusze ataków, raport, zasady etyki |
| C4 | Aktywne uczenie | P2 | 4 | M | porównanie z losowym próbkowaniem |
| C5 | Dashboard porównania modeli | P2 | 4 | M | 3 metody, macierze obok siebie, FAR/FRR |
| C6 | Katalog projektów | P2 | 5 | M | 10 tematów, szablony, rubryki |
| D1 | i18n (EN) | P3 | 3 | L | kluczowe ścieżki po angielsku |
| D2 | Audyt dostępności | P3 | 4 | M | checklist WCAG, testy z czytnikiem |
| D3 | Tryb niskosprzętowy | P3 | 4 | M | 8 GB RAM, CPU, bez kamery |
| D4 | Eksport LMS | P3 | 4 | M | CSV/SCORM/LTI dla ocen |
| D5 | Szkolenie nauczycieli | P3 | 5 | M | 3 filmy + przewodnik |
| D6 | Pilotaż i raport | P3 | 5 | L | pre/post, SUS, wywiady, wnioski |

---

## 8. Zmiany techniczne (enablery)

### 8.1. Nowy pakiet CLI `projekt/`

Cienka warstwa nad istniejącymi skryptami, bez przepisywania logiki:

```
projekt/
  cli.py          # python -m projekt ...
  doctor.py       # preflight
  demo.py         # sandbox + trening + panel
  cleanup.py      # bezpieczne usuwanie danych
  sandbox.py      # generator danych syntetycznych
  runs.py         # dziennik eksperymentów
  labs.py         # sprawdzanie laboratoriów
```

Skrypty `00_...`–`18_...` zostają bez zmian — są ważne dydaktycznie
(„co pod spodem”).

### 8.2. Konfiguracja i powtarzalność

- Rozszerzyć `gui/config.yaml` o profile: `sandbox`, `cpu`, `gpu`, `klasa`.
- Każdy eksperyment zapisuje: seed, wersję kodu (commit), konfigurację,
  wersje bibliotek, metryki i ścieżki artefaktów.
- `wyniki/runs/<data>_<id>/` jako standard; `.gitignore` dla artefaktów.

### 8.3. Dane syntetyczne

- `sandbox/twarze.py` — generator twarzy z atrybutami (okulary, czapka,
  uśmiech, jasność, kontrast).
- `sandbox/ksztalty.py` — zbiór dla małej sieci (kształt, kolor, rozmiar).
- Licencja i opis w `data/sandbox/README.md`; dane generowane lokalnie,
  niecommitowane.

### 8.4. Notebooki i CI

- `requirements-notebooks.txt` (jupyter, nbformat, nbmake/papermill).
- CI uruchamia przynajmniej jeden notebook „smoke” na danych syntetycznych.
- Testy dokumentacji już istnieją — warto dodać test, że komendy z README
  mają odpowiadające flagi w `--help`.

### 8.5. Prywatność i porządki

- `cleanup` usuwa: `data/raw`, `data/raw_test`, `data/processed`,
  `data/liveness`, `data/rejestr`, `models/xai`, `models/ewaluacja`,
  `models/*.json`, logi.
- Test automatyczny: po `cleanup --yes` wersjonowane ścieżki są puste.
- `doctor` ostrzega, gdy `git status` pokazuje pliki z `data/` lub `models/`.

---

## 9. Nowe materiały edukacyjne (lista)

- `docs/nauczyciel/` — przewodnik wdrożenia, plan lekcji, FAQ, typowe błędy.
- `docs/uczen/` — „ściąga” pojęć, instrukcje laboratoryjne, checklisty.
- `docs/laboratoria/` — opisy 6 laboratoriów i kryteria zaliczenia.
- `materialy_dla_nauczyciela/ocenianie/test_wstepny.md` i `test_koncowy.md`
  (20 pytań, klucz, mapa pojęć).
- `materialy_dla_nauczyciela/projekty/` — katalog tematów, szablony raportu,
  przykładowe rozwiązania.
- `materialy_dla_nauczyciela/prezentacje/` — slajdy na 45/90 min.
- `materialy_dla_nauczyciela/wideo/` — 3 krótkie nagrania instruktażowe.
- `docs/referencje/` — krótka bibliografia i słownik EN/PL.

---

## 10. Pomiar efektów

1. **Pre/post test** (20 pytań) na początku i końcu cyklu — ten sam zestaw,
   losowa kolejność odpowiedzi.
2. **Karty samooceny** przed/po każdym laboratorium (skala 1–5).
3. **Wyniki laboratoriów** (auto-check) i quizów — eksport CSV.
4. **Rubryka projektu** — wiedza, dane, analiza, etyka, komunikacja.
5. **SUS** po cyklu (10 pytań) + 3 pytania otwarte.
6. **Dziennik nauczyciela** — czas przygotowania, czas lekcji, problemy.
7. **Pilotaż** w 2–3 klasach; raport z wnioskami i listą poprawek.

Warto ustalić próg „sukcesu” przed pilotażem, np. wzrost wiedzy ≥ 30 p.p.,
SUS ≥ 75, ≥ 90% ukończonych laboratoriów.

---

## 11. Ryzyka i mitygacje

| Ryzyko | Skutek | Mitygacja |
| --- | --- | --- |
| RODO i wizerunek | brak zgód, rezygnacja szkół | sandbox domyślnie, zgody, `cleanup`, brak chmury |
| Słaby sprzęt | lekcja się nie udaje | tryb CPU, `doctor`, plan B bez kamery |
| Brak czasu nauczyciela | projekt nie jest używany | jedna komenda, gotowe scenariusze, filmy |
| Rozrost zakresu | projekt niedokończony | fazy, MVP, kryteria wyjścia |
| Krucha infrastruktura | regresje | testy, CI, wersjonowanie, `doctor` |
| Lęk przed kamerą | wykluczenie uczniów | dane syntetyczne, role obserwatora |
| Nadmierne zaufanie do AI | błędne wnioski | karta modelu, XAI, metryki, dyskusja |
| Wypalenie maintainera | porzucenie projektu | dokumentacja, CONTRIBUTING, społeczność |

---

## 12. Najbliższe 2 tygodnie — 10 zadań

1. Naprawić `--preset` w skrypcie 14 albo usunąć błędne przykłady z README.
2. Dodać `python -m projekt doctor`.
3. Dodać `python -m projekt cleanup` z dry-run i testem.
4. Dodać generator syntetycznych twarzy + tryb sandbox.
5. Dodać `pyproject.toml`, `ruff`, próg pokrycia i `Makefile`.
6. Dodać `python -m projekt demo`.
7. Napisać macierz kompetencji v0 (etap ↔ efekt ↔ ocena).
8. Dodać eksplorator progu FAR/FRR do GUI.
9. Dodać pierwszy notebook (`01_dane_i_bias`) i uruchomić go w CI.
10. Dodać `CONTRIBUTING.md`, szablony issue/PR i szkielet `docs/`.

Po tych zadaniach projekt będzie miał **bezpieczny start bez danych
osobowych**, **jedną komendę uruchomienia**, **automatyczne porządki** i
**pierwsze laboratorium** — czyli fundament pod dalsze fazy.

---

## 13. Załącznik: mapowanie etapów na kompetencje

Szczegółowa wersja z efektami uczenia i sposobem oceny (F/S/P) znajduje się
w [`materialy_dla_nauczyciela/macierz_kompetencji.md`](../materialy_dla_nauczyciela/macierz_kompetencji.md).

| Etap projektu | Kompetencja ucznia | Forma sprawdzenia |
| --- | --- | --- |
| 0 Detekcja | rozumie detekcję i próg pewności | obserwacja + quiz 1 |
| 1–2 Dane i podział | planuje dane, dzieli na train/val/test | karta 2 + notebook 1 |
| 3 Trening/wzorce | rozumie embedding, prototyp, próg | notebook 2 + quiz 2 |
| 4 Rozpoznawanie | interpretuje podobieństwo i pomyłki | karta 3 + obserwacja |
| 5–7 Ewaluacja/eksperymenty | liczy i interpretuje metryki, porównuje warianty | notebook 3 + raport |
| 8 Rejestr | rozumie dane osobowe, retencję, minimalizację | karta 5 + dyskusja |
| 9 XAI | odróżnia korelację od przyczyny | notebook 4 + karta 4 |
| 10–13 Liveness/fuzja | rozumie atak prezentacyjny i obronę wielosygnałową | notebook 5 + red team |
| 14 Kontrola dostępu | projektuje politykę i audyt | karta 5 + projekt |
| 15 Odporność | rozumie stres-test i generalizację | raport + dyskusja |
| 16 Karta modelu | dokumentuje ryzyka i ograniczenia | notebook 6 + karta 6 |
| 17–18 Rozszerzenia | samodzielnie stawia pytanie i bada je | projekt + rubryka |

---

## 14. Uwagi końcowe

- **Nie przepisywać wszystkiego od zera.** Obecne skrypty i GUI są wartością
  dydaktyczną — nowe elementy powinny je uzupełniać, a nie zastępować.
- **Najpierw sandbox, potem twarze.** To obniża próg wejścia i ryzyko
  prawne, a nie umniejsza nauce.
- **Największy skok jakości da laboratorium małej sieci** — uczniowie
  zobaczą prawdziwe uczenie, którego obecnie brakuje w głównym module.
- **Mierzyć efekty.** Bez pre/post i pilotażu trudno odróżnić „ładne demo”
  od „skutecznego narzędzia edukacyjnego”.

---

## 15. Realizacja: subagenci i modele

Plan wykonawczy znajduje się w `docs/PLAN_SUBAGENTOW.md`, a aktualne modele
w `docs/MODELE.md`. Najważniejsze ustalenia:

- **Mózg:** `mozg` na `opencode-go/deepseek-v4.1-flash#high`.
- **Właściciel bezpieczeństwa:** `bezpieczenstwo` — RODO, AI Act, zgody,
  retencja, bias, red team.
- **Właściciel rozwoju:** `rozwoj` — roadmapa, architektura, implementacja.
- **Wsparcie:** `testy`, `recenzent`, `materialy`, `ml`, `frontend`.
- **Kurator modeli:** codzienna podmiana darmowych modeli `opencode-go`
  i aktualizacja `docs/MODELE.md`.

Zadania A1–D6 z tego dokumentu mają przypisanych właścicieli i kryteria
akceptacji w macierzy w `docs/PLAN_SUBAGENTOW.md`.

---

## 16. Stan realizacji

Poniższa tabela podsumowuje kamienie milowe zakończone w repozytorium.
Szczegóły każdego etapu są w `docs/SPRINT_*.md`.

| Sprint | Zakres | Główne efekty |
| --- | --- | --- |
| 0–4 | fundamenty i laboratoria | `doctor`, `demo`, sandbox, laby 01–05, testy, quizy, panel nauczyciela, katalog projektów, i18n, LMS, pilotaż |
| 5 | A3 | `python -m projekt cleanup` z dry-run i raportem pozostałości |
| 6 | B5 (GUI) | dziennik eksperymentów w panelu: lista, szczegóły, porównanie |
| 7 | C4 | lab 06: aktywne uczenie kontra losowe etykiety |
| 8 | A6 | `pyproject.toml`, ruff, próg pokrycia 55% i CI |
| 9 | B2 | sześć notebooków 01–06 z asercjami i testem wykonania |
| 10 | B7 | `python -m projekt lab N --sprawdz` dla labów 01–06 |
| 11 | C5 | dashboard porównania trzech metod, macierze i FAR/FRR |
| 12 | B1 | macierz kompetencji: etap ↔ efekt ↔ ocena |
| 13 | UX wejścia i pętla wyników | README „3 komendy”, zapis wyników labów i `lab_zaliczone` w LMS, ekran „Zacznij tutaj”, `doctor --bez-kamery`, dostępność GUI, `--scal` w raporcie nauczyciela, dług techniczny |

### Zadania wymagające człowieka

Te elementy są przygotowane, ale nie mogą być wykonane autonomicznie:

- **D2 — ręczny audyt dostępności:** test z czytnikiem ekranu, kontrastem,
  powiększeniem 200% i telefonem. Automatyczny audyt
  (`scripts/audyt_dostepnosci.py`) już działa.
- **D5 — filmy instruktażowe:** przewodnik i scenariusze są gotowe,
  nagrania wymagają osoby przed kamerą.
- **D6 — pilotaż w szkołach:** protokół, arkusz i analiza
  (`python -m projekt pilotaz`) są gotowe; potrzebne są klasy, zgody i
  nauczyciel.
- **Test z prawdziwą kamerą i zgodami:** sandbox i testy nie zastępują
  sprawdzenia sprzętu oraz procedury zgód w konkretnej szkole.

### Następne kroki

1. Przeprowadzić pilotaż i zebrać pre/post/SUS.
2. Uzupełnić filmy i materiały wideo.
3. Dalsze podnoszenie progu pokrycia (obecnie 60% po testach GUI).
4. Rozbudować notebooki 07–09 (XAI, liveness, karta modelu) o kolejne zadania.
