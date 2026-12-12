# Modele agentów

Ten plik jest źródłem prawdy o **aktualnych modelach** przypisanych do
agentów. Aktualizuje go `kurator-modeli` po każdej zmianie. Nie edytuj go
ręcznie, jeśli nie jesteś kuratorem.

## 1. Zasady

- **Mózg:** `opencode-go/deepseek-v4.1-flash#high` (płatny, wybór użytkownika).
- **Subagenci:** wyłącznie darmowe modele `opencode-go` (koszt 0/0/0).
- **Dopuszczalne statusy:** `active` i `beta`; `deprecated` i `alpha` są
  odrzucane.
- **Warianty:** `#high` dla rozumowania/kodu, `#medium` dla prostych zadań
  dokumentacyjnych. Jeśli model nie wspiera wariantu, usuń `#wariant`.
- **Brak ceny ≠ darmowy.** Model bez danych o koszcie jest odrzucany.
- **Sprawdzanie:** codziennie o 07:00 Europe/Warsaw (automat
  `Codzienne sprawdzanie darmowych modeli`).
- **Brak darmowych modeli:** kurator nie zmienia konfiguracji po cichu;
  zgłasza problem `mozg`.

## 2. Aktualne przypięcia

| Rola | Agent | Model | Wariant | Status | Fallback |
| --- | --- | --- | --- | --- | --- |
| mózg | `mozg` | `opencode-go/deepseek-v4.1-flash` | `#high` | płatny (wybór użytkownika) | — |
| bezpieczeństwo | `bezpieczenstwo` | `opencode-go/muse-ember-1.1-free` | `#high` | darmowy | `opencode-go/subq-savant-1.4-free#high` |
| rozwój | `rozwoj` | `opencode-go/muse-ember-1.1-free` | `#high` | darmowy | `opencode-go/subq-savant-1.4-free#high` |
| testy | `testy` | `opencode-go/muse-ember-1.1-free` | `#high` | darmowy | `opencode-go/subq-savant-1.4-free#high` |
| recenzent | `recenzent` | `opencode-go/muse-ember-1.1-free` | `#high` | darmowy | `opencode-go/subq-savant-1.4-free#high` |
| materiały | `materialy` | `opencode-go/muse-ember-1.1-free` | `#medium` | darmowy | `opencode-go/subq-savant-1.4-free#high` |
| ML | `ml` | `opencode-go/muse-ember-1.1-free` | `#high` | darmowy | `opencode-go/subq-savant-1.4-free#high` |
| frontend | `frontend` | `opencode-go/muse-ember-1.1-free` | `#high` | darmowy | `opencode-go/subq-savant-1.4-free#high` |
| kurator | `kurator-modeli` | `opencode-go/muse-ember-1.1-free` | `#high` | darmowy | `opencode-go/subq-savant-1.4-free#high` |
| awaryjny | — | `opencode-go/subq-savant-1.4-free` | `#high` | darmowy | — |

## 3. Priorytet podmian

Gdy model zniknie lub stanie się płatny:

1. **Rozumowanie/audyt/review:** `muse-ember-1.1-free` → `subq-savant-1.4-free`.
2. **Kod/testy/ML/frontend:** `muse-ember-1.1-free` → `subq-savant-1.4-free`.
3. **Dokumentacja:** `muse-ember-1.1-free` (medium) → `subq-savant-1.4-free`
   (high).

Modele `beam-contributor` i `iceman-contributor-free` są **niedozwolone**
w tej organizacji, dopóki nie zostanie włączone „Allow paid endpoints that
train on request data”. Nie wybieraj ich w automatycznych podmianach.

Nie wybieraj modelu, który właśnie stał się płatny lub ma status
`deprecated`. Nie zmieniaj modelu mózgu.

## 4. Dziennik zmian

| Data | Agent | Stary model | Nowy model | Powód |
| --- | --- | --- | --- | --- |
| 2026-12-12 | — | — | — | Utworzenie pliku i pierwszych przypięć |
| 2026-12-12 | `rozwoj`, `testy`, `ml`, `frontend` | `beam-contributor` | `muse-ember-1.1-free` | Provider `beam-contributor`/`subq-savant` blokował subagentów polityką „trains on request data”; `muse-ember` działa |
| 2026-12-12 | `_fallback_` | `iceman-contributor-free` | `subq-savant-1.4-free` | `beam-contributor` i `iceman-contributor-free` wymagają włączenia „trains on request data”; `muse-ember` i `subq-savant` działają bez tego |

## 5. Jak sprawdzić ręcznie

W OpenCode poproś o uruchomienie automatu lub sprawdź listę modeli:

```text
Sprawdź darmowe modele opencode-go: koszt 0, status active/beta.
Porównaj z docs/MODELE.md i zgłoś różnice.
```

Albo użyj narzędzia `models` w sesji Code Mode z filtrem
`provider: "opencode-go"`, `type: "chat"`.
