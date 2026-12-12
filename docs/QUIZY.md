# Quizy interaktywne

W panelu jest zakładka **Quiz**. Uczeń wybiera zestaw pytań, odpowiada,
dostaje natychmiastowe wyjaśnienie, a na końcu widzi wynik. Nauczyciel może
wyeksportować wyniki do CSV.

## Zestawy

- **Podstawy** — detekcja, embedding, próg, dane treningowe i testowe.
- **Metryki i XAI** — accuracy, FAR/FRR, EER, AUC, przedmiot ufności,
  overfitting, XAI.
- **Bezpieczeństwo i etyka** — ataki prezentacyjne, liveness, RODO, AI Act,
  nadzór człowieka.
- **Karta modelu i odpowiedzialne AI** — dokumentacja, ryzyka, dryf danych,
  procedura odwoławcza.

Bank pytań: `materialy_dla_nauczyciela/quizy/quizy.json`. Można go edytować
bez zmiany kodu — panel wczyta nowe pytania po odświeżeniu.

## Zasady

- Po każdej odpowiedzi widać, czy jest poprawna, jaka jest poprawna
  odpowiedź i krótkie wyjaśnienie.
- Na końcu uczeń widzi wynik `X / Y` i procent.
- Identyfikator jest **opcjonalny** (np. „grupa 1”). Nie trzeba podawać
  imienia i nazwiska.
- Wyniki są zapisywane tylko lokalnie w `data/quiz/wyniki.jsonl`.
- Eksport CSV: przycisk w panelu albo `GET /api/quiz/eksport.csv`.
- `data/quiz/` jest ignorowane przez Git.

## Endpointy

```text
GET  /api/quiz/lista             lista quizów
GET  /api/quiz/<id>              pytania bez klucza odpowiedzi
POST /api/quiz/odpowiedz         sprawdzenie jednej odpowiedzi
POST /api/quiz/zapisz            zapis wyniku (JSONL)
GET  /api/quiz/eksport.csv       eksport wyników
```

## Uwagi dla nauczyciela

- Quiz nie zastępuje rozmowy o wynikach; wyjaśnienia są punktem wyjścia.
- Jeśli klasa nie omawiała zagadnienia, usuń pytanie z JSON-a albo pomiń
  quiz.
- Wyniki są lokalne; przed udostępnieniem CSV sprawdź, czy identyfikatory
  nie zawierają danych osobowych.
