# Sprint 11 — dashboard porównania modeli (C5)

Cel: domknąć lukę C5 z roadmapy. Panel pokazuje trzy metody na tych samych
syntetycznych twarzach, ich macierze pomyłek obok siebie oraz FAR/FRR przy
wspólnym progu pewności. Uczeń może przesunąć suwak i zobaczyć, jak zmienia
się kompromis między fałszywymi akceptacjami a odrzuceniami.

## Status

| ID | Zadanie | Owner | Status | Pliki / efekt |
| --- | --- | --- | --- | --- |
| S11-1 | Moduł porównania trzech metod | `ml` | zrobione | `common/porownanie_modeli.py`, `tests/test_porownanie_modeli.py` |
| S11-2 | Endpoint i widok GUI | `frontend` | zrobione | `gui/server.py`, `gui/templates/index.html`, `gui/static/js/app.js` |
| S11-3 | i18n PL/EN | `frontend` | zrobione | `gui/static/i18n/pl.json`, `gui/static/i18n/en.json` |
| S11-4 | Dokumentacja | `materialy` | zrobione | `README.md`, `gui/README.md` |

## Co porównujemy

Na tym samym podziale train/test (stratyfikowanym, z seeda):

1. **Regresja logistyczna** na cechach pikseli 32×32,
2. **1-NN** na tych samych cechach,
3. **mała sieć MLP** (jedna warstwa ukryta, 32 neurony).

Dla każdej metody:

- accuracy,
- F1 macro,
- FAR i FRR przy wybranym progu pewności,
- macierz pomyłek (wiersze = prawda, kolumny = predykcja).

## FAR/FRR — ważne zastrzeżenie

To **proxy edukacyjne**, nie pełna metryka weryfikacji biometrycznej:

- **FAR** — odsetek błędnych odpowiedzi, które mimo to przekroczyły próg
  pewności (model „pewnie się myli”),
- **FRR** — odsetek poprawnych odpowiedzi, które spadły poniżej progu
  (model „nie jest pewny, choć ma rację”).

Dzięki temu suwak progu pokazuje realny kompromis, ale wyniku nie można
porównywać z raportem FAR/FRR prawdziwego systemu.

## Endpoint

```text
GET /api/porownanie-modeli?prog=0.6
```

- `prog` musi być w zakresie 0.05–0.99,
- brak `data/sandbox/metryki.csv` → 400 z czytelnym komunikatem,
- odpowiedź zawiera `wynik.metody` (3 pozycje), `wynik.klasy` i `wynik.uwaga`.

Endpoint liczy wszystko lokalnie i nie zapisuje modeli ani danych.

## Testy

```powershell
python -m pytest -q tests/test_porownanie_modeli.py tests/test_api.py
```

Zakres:

- trzy metody i ich identyfikatory,
- zakresy metryk 0–1 i wymiary macierzy 3×3,
- walidacja `test_size`, `prog` i liczby klas,
- wczytywanie sandboxa i czytelny błąd bez danych,
- endpoint: poprawny wynik, zły próg → 400, brak sandboxa → 400,
- i18n: `nav.porownanie-modeli` i tytuł/podtytuł w PL i EN.

## Ograniczenia

- Mała próbka syntetyczna: różnice 1–2 punktów mogą być przypadkiem.
- MLP trenuje się przy każdym żądaniu; na większym sandboxie może to potrwać.
- Trzy metody nie wyczerpują tematu — brak np. embeddingów MobileNet.
- FAR/FRR są liczone na zamkniętym zbiorze osób, a nie na parach
  genuine/impostor z prawdziwego systemu.

## Następne kroki

1. Ewentualne porównanie z embeddingami MobileNet (gdy cache jest dostępny).
2. Podniesienie progu pokrycia po testach GUI.
3. Przegląd materiałów nauczyciela pod kątem nowego widoku.
