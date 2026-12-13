# AGENTS.md — zasady pracy agentów

Ten plik jest źródłem prawdy dla wszystkich agentów pracujących w tym
repozytorium. Czytaj go przed każdą zmianą. Pliki w `.opencode/agents/*.md`
opisują **rolę** agenta; ten plik opisuje **zasady projektu**.

## 1. Co to za projekt

Polski projekt edukacyjny: rozpoznawanie twarzy krok po kroku, od detekcji,
przez dane i ewaluację, po XAI, antyspoofing, kontrolę dostępu i kartę modelu.
Celem nadrzędnym jest **nauczanie AI w technikum**, a nie produkcja systemu
biometrycznego.

Główne dokumenty:

- `README.md` — pełny tutorial i opis etapów 0–16.
- `materialy_dla_nauczyciela/README.md` — pakiet dla nauczyciela.
- `gui/README.md` — panel GUI i API.
- `docs/PLAN_ROZWOJU_EDUKACYJNEGO.md` — mapa drogowa rozwoju edukacyjnego.
- `docs/PLAN_SUBAGENTOW.md` — podział zadań i szablony delegacji.
- `docs/MODELE.md` — aktualne modele agentów i dziennik zmian.

## 2. Komendy, których używamy

```powershell
# instalacja
pip install -r requirements.txt
pip install -r requirements-dev.txt

# testy
python -m pytest -q
python -m pytest -q tests/test_dokumentacja.py

# panel
python gui/main.py
.\Uruchom panel.bat

# szybki podgląd
python 00_test_detekcji.py
python listuj_kamery.py

# typowy przepływ
python 02_podzial_danych.py
python 03_trenowanie_modelu.py --preset cpu
python 07_ewaluacja.py
python 18_karta_modelu.py

# antyspoofing
python 14_uczony_antyspoofing.py --trening

# laboratoria sandbox i ich sprawdzanie
python -m projekt lab 1 --sprawdz
python -m projekt lab 6 --sprawdz --json

# watchdog zasobów (podgląd / wykonanie)
python scripts/watchdog.py --dry-run
python scripts/watchdog.py --yes

# dziennik eksperymentów
python -m projekt runs list
python -m projekt runs show <id>
python -m projekt runs compare <id1> <id2>

# pilotaż i pomiar efektów
python -m projekt pilotaz --csv arkusz_zbiorczy.csv

# czyszczenie danych po lekcji
python -m projekt cleanup            # podgląd (dry-run)
python -m projekt cleanup --yes      # usuwa dane, modele, logi i wyniki
```

Wszystkie komendy z powyższej listy są zaimplementowane. Nie dopisuj do
dokumentacji komend, których nie ma w `projekt/cli.py`.

## 3. Mapa kodu

| Ścieżka | Rola |
| --- | --- |
| `00_...`–`18_...` | kolejne etapy projektu; cienkie skrypty CLI, ważne dydaktycznie |
| `common/` | wspólna logika: model, embeddingi, metryki, XAI, liveness, ustawienia |
| `detection/`, `src/detection/` | detektory twarzy |
| `gui/` | panel Flask + HTML/JS/CSS + menedżery procesów |
| `tests/` | testy jednostkowe i API; bez GPU, kamery i internetu |
| `materialy_dla_nauczyciela/` | scenariusze, karty pracy, quizy, rubryka |
| `docs/` | plany rozwoju, modele, dokumentacja techniczna |
| `scripts/` | narzędzia operacyjne, m.in. watchdog zasobów |
| `data/`, `models/`, `common/modele/` | dane i modele — **nie commitować** |

## 4. Zasady twarde

1. **Prywatność.** Nie dodawaj prawdziwych twarzy do testów, dokumentacji ani
   repozytorium. Testy używają `tmp_path`, danych syntetycznych lub
   `monkeypatch`.
2. **Dane i modele.** Nie commituj `data/`, `models/`, `common/modele/`,
   `.venv/`, logów ani plików tymczasowych. `data/**` i `models/**` są
   ignorowane przez Git, ale nadal sprawdzaj `git status`.
3. **Bezpieczeństwo.** Nie dodawaj sekretów, kluczy API ani adresów z
   poświadczeniami. Nie uruchamiaj `git push`, `git reset --hard` ani
   destrukcyjnych komend bez zgody użytkownika.
4. **Zgodność wstecz.** Zachowaj działanie istniejących skryptów CLI i API.
   Nowe ustawienia dodawaj jako opcjonalne, z sensownym defaultem.
5. **Testy.** Każda zmiana logiki wymaga testu. Testy nie mogą wymagać GPU,
   kamery, internetu ani modeli z `common/modele/`.
6. **Język.** Dokumentacja, komentarze i teksty dla użytkownika po polsku.
   Identyfikatory w kodzie zgodnie z istniejącym stylem (często polskie).
7. **Zależności.** Nie dodawaj nowej zależności runtime bez uzasadnienia.
   Preferuj standardową bibliotekę i to, co już jest w `requirements.txt`.
8. **Dydaktyka.** Każda zmiana w kodzie, która zmienia zachowanie widoczne dla
   ucznia, wymaga aktualizacji `README.md` lub materiałów nauczyciela.
9. **Etyka.** Nie oceniaj wyglądu, emocji ani „wiarygodności” osób. Emocje są
   opcjonalne i domyślnie wyłączone.
10. **Model główny.** Głównym mózgiem jest `opencode-go/deepseek-v4.1-flash`.
    Nie zmieniaj go bez wyraźnej prośby użytkownika.

## 5. Polityka modeli

- **Mózg/orchestrator:** `opencode-go/deepseek-v4.1-flash#high` (agent `mozg`).
- **Subagenci:** darmowe modele z providera `opencode-go`, wybierane według
  `docs/MODELE.md`; dopuszczalne są modele tymczasowe i beta.
- **Kurator modeli:** agent `kurator-modeli` codziennie sprawdza, czy
  przypięte modele nadal mają koszt 0 i status `active`/`beta`. Jeśli nie —
  podmienia je i aktualizuje `docs/MODELE.md`.
- **Fallback:** jeśli nie ma żadnego darmowego modelu, kurator **nie zmienia
  konfiguracji po cichu**; zgłasza problem mózgowi (`mozg`) i czeka na decyzję.
- **Warianty:** `#high` dla rozumowania i kodu, `#medium` dla prostych zadań
  dokumentacyjnych. Jeśli model nie wspiera wariantu, usuń `#wariant`.
- **Koszt:** subagent nie może być droższy niż 0 USD za tokeny wejścia i
  wyjścia. „Brak ceny” nie oznacza „darmowy”.

## 6. Subagenci — kiedy kogo używać

| Agent | Kiedy | Ograniczenia |
| --- | --- | --- |
| `bezpieczenstwo` | audyt bezpieczeństwa, prywatności, RODO/AI Act, zgód, model card, biasu | nie edytuje kodu; może edytować `docs/`, `materialy_dla_nauczyciela/`, `zgoda_*.md` |
| `rozwoj` | rozwój i ulepszenia: roadmapa, architektura, implementacja, refaktor | właściciel kierunku rozwoju; nie edytuje `data/`, `models/`, `.opencode/` |
| `testy` | testy, regresje, CI, pokrycie | nie edytuje danych/modeli |
| `recenzent` | niezależny review kodu i ryzyk | read-only |
| `materialy` | scenariusze, karty pracy, quizy, rubryki, README | nie edytuje kodu |
| `ml` | dane syntetyczne, metryki, notebooki, eksperymenty | nie edytuje `data/raw`, `data/processed`, `models/` |
| `frontend` | GUI, HTML/JS/CSS, UX, dostępność | nie edytuje danych/modeli |
| `kurator-modeli` | codzienna podmiana modeli i `docs/MODELE.md` | tylko `.opencode/agents/**`, `opencode.jsonc`, `docs/MODELE.md` |
| `mozg` | orkiestracja, scalanie, decyzje, eskalacja | główny model; nie commituje danych |

Pełna macierz zadań i szablony delegacji: `docs/PLAN_SUBAGENTOW.md`.

## 7. Proces pracy

1. **Zrozum cel.** `mozg` czyta roadmapę i ustala zakres.
2. **Zaplanuj zmianę.** `rozwoj` (lub `bezpieczenstwo` dla tematów ryzyka)
   proponuje plan, pliki i kryteria akceptacji.
3. **Implementuj.** `rozwoj`, `ml` lub `frontend` wykonuje zmianę.
4. **Sprawdź.** `testy` uruchamia testy i dopisuje brakujące.
5. **Zrecenzuj.** `recenzent` zgłasza problemy w kolejności ważności;
   `bezpieczenstwo` robi audyt, jeśli zmiana dotyka danych, uprawnień lub
   wizerunku.
6. **Uzupełnij dydaktykę.** `materialy` aktualizuje dokumentację i materiały.
7. **Scal.** `mozg` podejmuje decyzję i raportuje użytkownikowi.

Zasady delegacji:

- Podaj kontekst, pliki, zakres, ograniczenia i kryteria akceptacji.
- Jedno zadanie = jeden właściciel pliku. Nie pozwól dwóm agentom edytować
  tego samego pliku równolegle.
- Subagent nie tworzy kolejnych subagentów (domyślna głębokość 1).
- Wynik subagenta ma być zwięzły: co zrobiono, jakie pliki, testy, ryzyka.
- Jeśli subagent utknie, `mozg` przejmuje zadanie lub je zawęża.

## 8. Definition of Done

Zmiana jest gotowa, gdy:

- kod działa i `python -m pytest -q` przechodzi,
- nowe ścieżki mają testy (albo wyjaśniono, dlaczego nie),
- dokumentacja dla ucznia/nauczyciela jest aktualna,
- nie ma nowych danych osobowych ani modeli w Git,
- `git status` nie pokazuje przypadkowych plików z `data/` lub `models/`,
- recenzent nie zgłosił blokerów,
- dla zmian dotykających danych, uprawnień lub wizerunku — audyt
  `bezpieczenstwo` nie zgłosił blokerów,
- dla materiałów edukacyjnych: są cele, czas, przebieg, kryteria sukcesu
  i plan B.

## 9. Bezpieczeństwo i dane

- Przed testem z prawdziwą kamerą sprawdź `python listuj_kamery.py`.
- Po demonstracji uruchom `python 06_usun_dane_osoby.py ... --tak` lub
  przyszły `python -m projekt cleanup --yes`.
- Pamiętaj, że `models/xai/` i `models/ewaluacja/pomylki/` mogą zawierać
  wizerunek. Nie zakładaj, że usunięcie `data/` wystarcza.
- W dokumentacji nie obiecuj „pełnej anonimowości”, jeśli kod zapisuje
  embeddingi, mapy XAI lub zrzuty błędów.

## 10. Watchdog zasobów

Automat `Watchdog komend i automacji` uruchamia się co 15 minut i wykonuje
`python scripts/watchdog.py --yes`.

Co robi:

- listuje uruchomione komendy shell w katalogu projektu (`/api/shell`),
- zabija tylko komendy, które działają dłużej niż 30 minut i przez co
  najmniej 5 sekund nie zużyły CPU ani nie powiększyły wyjścia,
- nie rusza długotrwałych, dozwolonych zadań (trening, testy, serwery,
  instalacje, notebooki),
- pauzuje automaty po 3 kolejnych nieudanych uruchomieniach,
- zapisuje wszystko w `logs/watchdog.log` (katalog jest ignorowany przez Git).

Ręcznie:

```powershell
python scripts/watchdog.py --dry-run
python scripts/watchdog.py --yes
```

Nie wyłączaj watchdoga bez powodu. Jeśli zabija coś, co jest potrzebne,
dopisz wzorzec do listy `DOZWOLONE` w `scripts/watchdog.py` i opisz zmianę
w `docs/PLAN_SUBAGENTOW.md`.

## 11. Polityka pushy

- Push wykonuj **po zielonym zestawie testów** i domkniętym, spójnym
  kamieniu milowym — nie po każdym drobnym edytowaniu.
- Przed pushem sprawdź `git status -sb` i `git diff --name-only origin/main..HEAD`.
- Nigdy nie pushuj `data/`, `models/`, `common/modele/`, `logs/`, sekretów
  ani wygenerowanych danych sandbox.
- Nie pushuj nieśledzonego `zgoda_pokaz_na_lekcji.md` bez wyraźnej prośby.
- Nie używaj `git push --force` ani nie przepisuj historii.
- Po pushu sprawdź, że `main...origin/main` nie ma already ahead/behind.
- Jeśli testy nie przechodzą albo praca jest w toku — zostaw commit lokalnie
  i nie pushuj.

## 12. Polityka kontekstu

- Przy przejściu do kolejnego etapu/sprintu **kompaktuj albo czyść kontekst**,
  żeby nie przepalać tokenów na historię poprzedniego etapu.
- Najpierw domknij etap: zielone testy, commit, push i wpis w
  `docs/SPRINT_*.md`.
- Potem użyj `/compact` albo rozpocznij nową sesję z krótkim handoffem.
- Handoff powinien zawierać: cel etapu, ostatni commit, wynik testów, znane
  ryzyka i następny krok.
- Nie przenoś do nowej sesji dużych diffów, logów ani całych plików.
  Źródłem prawdy są `AGENTS.md`, `docs/SPRINT_*.md` i kod.
- Jeśli kontekst rośnie w trakcie etapu, najpierw zapisz stan w
  `docs/SPRINT_*.md`, a dopiero potem kompaktuj.
- Nie kompaktuj w środku niezakończonej zmiany, jeśli grozi to utratą
  ważnych ustaleń — najpierw je zapisz.

## 13. Odnośniki

- `docs/PLAN_ROZWOJU_EDUKACYJNEGO.md` — co i w jakiej kolejności rozwijać.
- `docs/PLAN_SUBAGENTOW.md` — kto co robi i jak delegować.
- `docs/MODELE.md` — aktualne modele i dziennik zmian.
- `materialy_dla_nauczyciela/README.md` — pakiet dla nauczyciela.
