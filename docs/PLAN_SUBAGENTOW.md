# Plan pracy subagentów

Ten dokument opisuje, **kto co robi** przy realizacji
`docs/PLAN_ROZWOJU_EDUKACYJNEGO.md` oraz jak delegować zadania, żeby uniknąć
konfliktów i chaosu.

## 1. Zasady nadrzędne

- **Jeden mózg:** `mozg` (`opencode-go/deepseek-v4.1-flash#high`) planuje,
  deleguje i scala. Nie implementuje dużych zmian sam.
- **Dwóch właścicieli tematycznych:**
  - `bezpieczenstwo` — bezpieczeństwo, prywatność, RODO/AI Act, zgody, bias,
  - `rozwoj` — rozwój i ulepszenia: roadmapa, architektura, implementacja.
- **Reszta to specjaliści:** `testy`, `recenzent`, `materialy`, `ml`,
  `frontend`, `kurator-modeli`.
- **Jeden plik = jeden właściciel.** Nie uruchamiaj dwóch agentów, które mogą
  edytować ten sam plik.
- **Subagent nie tworzy subagentów** (domyślna głębokość 1). To `mozg`
  decyduje o kolejnym kroku.
- **Darmowe modele subagentów.** Główny mózg jest płatny (deepseek), ale
  subagenci używają wyłącznie darmowych modeli `opencode-go`. Wyjątki wymagają
  zgody użytkownika.

## 2. Roster

| Agent | Model | Rola | Uprawnienia | Kiedy używać |
| --- | --- | --- | --- | --- |
| `mozg` | `opencode-go/deepseek-v4.1-flash#high` | mózg, orkiestracja, scalanie | wszystko poza danymi/modelami; subagenci | start zadania, decyzje, konflikty |
| `bezpieczenstwo` | `opencode-go/muse-ember-1.1-free#high` | audyt bezpieczeństwa i prywatności | czyta kod; edytuje tylko `docs/`, `materialy_dla_nauczyciela/`, `zgoda_*.md` | dane, uprawnienia, wizerunek, RODO, AI Act, bias, red team |
| `rozwoj` | `opencode-go/muse-ember-1.1-free#high` | rozwój i ulepszenia, implementacja | edytuje kod poza `data/`, `models/`, `.opencode/` | nowe funkcje, refaktor, architektura, roadmapa |
| `testy` | `opencode-go/muse-ember-1.1-free#high` | testy, CI, regresje | edytuje testy i kod pomocniczy; nie dane/modele | po każdej zmianie logiki |
| `recenzent` | `opencode-go/muse-ember-1.1-free#high` | niezależny review | read-only | przed scaleniem |
| `materialy` | `opencode-go/muse-ember-1.1-free#medium` | scenariusze, karty, quizy, README | edytuje tylko `materialy_dla_nauczyciela/`, `docs/`, `README.md`, `zgoda_*.md` | zmiany widoczne dla ucznia/nauczyciela |
| `ml` | `opencode-go/muse-ember-1.1-free#high` | dane syntetyczne, metryki, notebooki | edytuje kod i `data/sandbox/`; nie `data/raw`, `data/processed`, `models/` | laboratoria, eksperymenty, metryki |
| `frontend` | `opencode-go/muse-ember-1.1-free#high` | GUI, UX, dostępność | edytuje `gui/**` i dokumentację; nie dane/modele | panel, wykresy, formularze, quizy |
| `kurator-modeli` | `opencode-go/muse-ember-1.1-free#high` | codzienna podmiana modeli | tylko `.opencode/agents/**`, `opencode.jsonc`, `docs/MODELE.md` | zmiana modeli, dziennik |
| _fallback_ | `opencode-go/subq-savant-1.4-free#high` | awaryjny model | — | gdy `muse-ember` zniknie lub stanie się płatny |

> **Uwaga:** `beam-contributor` i `iceman-contributor-free` są blokowane
> przez politykę organizacji „trains on request data”. Nie używaj ich, dopóki
> ta opcja nie zostanie włączona w konsoli OpenCode.

Aktualne przypięcia i dziennik: `docs/MODELE.md`.

## 3. Macierz zadań

Legenda: **L** = lead (właściciel), **W** = wsparcie.

| ID | Zadanie | L | W | Kryterium akceptacji |
| --- | --- | --- | --- | --- |
| A1 | `projekt doctor` — preflight | rozwoj | testy | wykrywa brak modeli, kamery, GPU, miejsca; czytelny raport |
| A2 | `projekt demo` — jedna komenda | rozwoj | ml | generuje dane, trenuje, otwiera panel ≤ 10 min |
| A3 | `projekt cleanup` — bezpieczne czyszczenie | rozwoj | bezpieczenstwo, testy | po `--yes` zero danych w `data/`, `models/`, `xai`, `ewaluacja` |
| A4 | Sandbox: syntetyczne twarze | ml | rozwoj, bezpieczenstwo | cały cykl bez osób i kamery |
| A5 | Naprawa dokumentacji/CLI | materialy | rozwoj | każda komenda z README działa |
| A6 | `pyproject` + `ruff` + coverage | rozwoj | testy | CI egzekwuje lint i próg pokrycia |
| B1 | Macierz kompetencji | materialy | rozwoj | etap ↔ efekt ↔ ocena |
| B2 | 6 notebooków laboratoryjnych | ml | materialy, testy | cele, zadania, asercje, test w CI |
| B3 | Eksplorator progu FAR/FRR | frontend | ml | suwak, wykres, tabela błędów, pytania |
| B4 | Wizualizacja embeddingów | ml | frontend | PCA/t-SNE z podświetleniem pomyłek |
| B5 | Dziennik eksperymentów | rozwoj | ml, testy | seed/config/metryki/artefakty; `runs compare` |
| B6 | Quizy interaktywne | frontend | materialy | feedback, zapis wyniku, eksport CSV |
| B7 | Auto-sprawdzanie laboratoriów | testy | ml | `projekt lab N --sprawdz` z wynikiem |
| B8 | Panel nauczyciela v1 | rozwoj | frontend, testy | postęp grupy, błędy, eksport |
| C1 | Laboratorium małej sieci | ml | rozwoj, testy | epoki, strata, overfitting, porównanie |
| C2 | Laboratorium biasu | ml | bezpieczenstwo | metryki w podgrupach, raport, dyskusja |
| C3 | Laboratorium red team | bezpieczenstwo | ml | ataki, raport, zasady etyki |
| C4 | Aktywne uczenie | ml | rozwoj | porównanie z losowym próbkowaniem |
| C5 | Dashboard porównania modeli | frontend | ml, rozwoj | 3 metody, macierze obok siebie |
| C6 | Katalog projektów | materialy | rozwoj | 10 tematów, szablony, rubryki |
| D1 | i18n (EN) | materialy | frontend | kluczowe ścieżki po angielsku |
| D2 | Audyt dostępności | frontend | bezpieczenstwo | checklist WCAG, test z czytnikiem |
| D3 | Tryb niskosprzętowy | rozwoj | testy | 8 GB RAM, CPU, bez kamery |
| D4 | Eksport LMS | rozwoj | materialy | CSV/SCORM/LTI dla ocen |
| D5 | Szkolenie nauczycieli | materialy | rozwoj | 3 filmy + przewodnik |
| D6 | Pilotaż i raport | materialy | bezpieczenstwo, rozwoj | pre/post, SUS, wywiady, wnioski |

## 4. Kolejność i równoległość

### Faza 0 — fundamenty

- `rozwoj`: A1 → A2 → A3 → A6 (sekwencyjnie, bo dotykają wspólnych plików).
- `ml`: A4 (sandbox) równolegle z A1/A2, bo dotyka `data/sandbox/` i
  `common/` w nowych plikach.
- `bezpieczenstwo`: audyt A3/A4 (retencja, dane w XAI/ewaluacji).
- `materialy`: A5 (dokumentacja) po ustaleniu nazw komend.
- `testy`: testy A1–A4 po każdej zmianie.

### Faza 1 — rdzeń dydaktyczny

- `ml`: B2 (notebooki) + B4 (embeddingi) — mogą iść równolegle.
- `frontend`: B3 (próg) + B6 (quizy) — równolegle, ale po ustaleniu API.
- `rozwoj`: B5 (dziennik) + B8 (panel nauczyciela).
- `testy`: B7 (auto-check) po B2/B5.
- `materialy`: B1 (macierz) wcześnie, żeby reszta miała odniesienie.

### Faza 2 — głębsze AI

- `ml`: C1 (mała sieć) → C4 (aktywne uczenie).
- `bezpieczenstwo`: C3 (red team) równolegle z C1; C2 (bias) po C1.
- `frontend`: C5 (porównanie modeli) po C1.
- `materialy`: C6 (katalog projektów) po C1.

### Faza 3 — skala

- `materialy`: D1, D5, D6.
- `frontend`: D2.
- `rozwoj`: D3, D4.
- `bezpieczenstwo`: audyt D6 (dane z pilotażu, zgody, retencja).

## 5. Własność plików

| Obszar | Właściciel | Uwagi |
| --- | --- | --- |
| `common/**`, `00_...`–`18_...`, `pyproject.toml`, `Makefile` | `rozwoj` | `ml` może dodawać nowe moduły ML po uzgodnieniu |
| `scripts/**` | `rozwoj` | narzędzia operacyjne, m.in. `watchdog.py` |
| `gui/**` | `frontend` | `rozwoj` tylko za zgodą, aby uniknąć konfliktów |
| `tests/**` | `testy` | `rozwoj`/`ml`/`frontend` mogą dopisywać testy w swoich zmianach |
| `materialy_dla_nauczyciela/**`, `README.md`, `docs/**` | `materialy` | wyjątek: `docs/MODELE.md` |
| `docs/MODELE.md`, `.opencode/**`, `opencode.jsonc` | `kurator-modeli` | tylko ten agent zmienia modele |
| `zgoda_*.md` | `bezpieczenstwo` | we współpracy z `materialy` |
| `data/sandbox/**` | `ml` | dane generowane, niecommitowane |

## 6. Szablony delegacji

### Do `rozwoj`

```text
Zadanie: <A1/B5/...>
Cel: <co ma działać>
Pliki: <lista>
Ograniczenia: <CPU, bez nowych zależności, zgodność wstecz>
Kryteria akceptacji: <testy, zachowanie, docs>
Nie edytuj: data/, models/, .opencode/
Zwróć: plan, diff, testy, ryzyka.
```

### Do `bezpieczenstwo`

```text
Zadanie: audyt <obszar>
Zakres: <pliki/endpointy/dane>
Sprawdź: RODO, retencję, logi, XAI/ewaluację, uprawnienia, bias.
Nie edytuj kodu. Zwróć: ryzyka, warunki, skutki, mitygacje, blokery.
```

### Do `ml`

```text
Zadanie: <laboratorium/eksperyment>
Pytanie badawcze: <...>
Dane: <syntetyczne/tmp_path>
Metryki: <accuracy, FAR/FRR, ROC/AUC, EER, CI>
Ograniczenia: seed, CPU, bez internetu, bez prawdziwych twarzy.
Zwróć: notebook/kod, wyniki, ograniczenia, testy.
```

### Do `frontend`

```text
Zadanie: <widok/komponent>
Pliki: gui/...
Wymagania: offline, Bootstrap 5, vanilla JS, ARIA, polskie etykiety.
Nie psuj API. Zaktualizuj testy API.
Zwróć: widoki, zmiany API, dostępność, testy.
```

### Do `testy`

```text
Zakres: <zmiana>
Napisz/uruchom testy: <ścieżki>
Wymagania: bez GPU/kamery/internetu, tmp_path/monkeypatch.
Zwróć: wynik pytest, luki, ryzyka.
```

### Do `materialy`

```text
Zadanie: <scenariusz/karta/quiz>
Poziom: <technikum, klasa>
Czas: <45/90 min>
Efekty: <...>
Wymagania: cele, przebieg, pytania, kryteria sukcesu, plan B, odpowiedzi.
Nie edytuj kodu. Linki muszą istnieć.
```

### Do `recenzent`

```text
Zrecenzuj zmianę: <zakres/pliki>.
Priorytet: błędy, bezpieczeństwo, regresje, testy.
Nie edytuj. Zwróć blokery/ważne/drobne z plik:linia.
```

### Do `kurator-modeli`

```text
Mapowanie: <stary -> nowy>.
Edytuj tylko .opencode/agents/*.md, docs/MODELE.md.
Zachowaj prompty i uprawnienia. Zaktualizuj dziennik.
```

## 7. Codzienny kurator modeli

- Automat `Codzienne sprawdzanie darmowych modeli` uruchamia się codziennie
  o **07:00 Europe/Warsaw**.
- Sprawdza `opencode-go` przez `tools.opencode.models`:
  - koszt wejścia/wyjścia/cache = 0,
  - status `active` lub `beta`.
- Jeśli wszystkie przypięte modele są nadal darmowe — **nic nie robi**.
- Jeśli model zniknął, jest płatny lub `deprecated` — wybiera następcę
  według priorytetu z `docs/MODELE.md` i wysyła mapowanie do
  `kurator-modeli`.
- Jeśli **nie ma żadnego** darmowego modelu — nie zmienia konfiguracji;
  zgłasza problem `mozg` i czeka na decyzję użytkownika.
- Kurator aktualizuje `docs/MODELE.md` i dopisuje wpis do dziennika.

## 8. Eskalacja i zatrzymanie

- `bezpieczenstwo` zgłasza **bloker**, gdy:
  - dane osobowe trafiają do repo/logów,
  - brakuje zgody lub retencji,
  - endpoint pozwala na niekontrolowany dostęp,
  - model card obiecuje więcej, niż system robi.
- `recenzent` zgłasza **bloker**, gdy:
  - zmiana psuje testy lub zgodność wstecz,
  - brakuje obsługi błędu/edge case’a,
  - test jest kruchy lub zależny od środowiska.
- `mozg` wstrzymuje scalenie do wyjaśnienia blokera.
- Jeśli zadanie wymaga dwóch właścicieli plików, `mozg` dzieli je na mniejsze
  części lub wyznacza jednego właściciela.

## 9. Definition of Done

- `python -m pytest -q` przechodzi.
- Nowe ścieżki mają testy.
- Dokumentacja i materiały są aktualne.
- Brak danych/modeli w Git.
- `recenzent` nie zgłasza blokerów.
- `bezpieczenstwo` nie zgłasza blokerów, jeśli zmiana dotyczy danych,
  uprawnień lub wizerunku.
- `docs/MODELE.md` jest aktualne, jeśli zmieniono modele.

## 10. Watchdog komend i automacji

Projekt ma drugi automat: **`Watchdog komend i automacji`**.

- **Harmonogram:** co 15 minut (`Europe/Warsaw`).
- **Akcja:** `python scripts/watchdog.py --yes`.
- **Log:** `logs/watchdog.log` (ignorowany przez Git).
- **Stan:** `logs/watchdog_state.json`.

Co sprawdza:

1. **Uruchomione komendy shell** w katalogu projektu (`/api/shell`).
   - Kandydat do zatrzymania: działa > 30 min i przez 5 s nie zużył CPU
     ani nie powiększył wyjścia.
   - Nie rusza: treningu, ewaluacji, testów, notebooków, serwerów GUI,
     instalacji pakietów, `git clone/fetch`.
   - Zatrzymanie: `DELETE /api/shell/{id}`; w razie problemu loguje błąd.
2. **Automaty** (`/api/experimental/automation`).
   - Jeśli automat trzeci raz z rzędu kończy się `failed`, zostaje
     wstrzymany (`pause`) i wpisany do logu.
   - Watchdog nie pauzuje samego siebie.

Ręcznie:

```powershell
python scripts/watchdog.py --dry-run
python scripts/watchdog.py --yes
```

Zasady bezpieczeństwa:

- Domyślnie dry-run; `--yes` wykonuje akcje.
- Próg 30 minut i brak CPU/wyjścia jest celowo konserwatywny.
- Jeśli watchdog zabije potrzebną komendę, dopisz jej wzorzec do
  `DOZWOLONE` w `scripts/watchdog.py` i opisz zmianę tutaj.
- Watchdog nie zabija sesji agentów ani terminali PTY; tylko bezczynne
  komendy shell i błędne automaty.
