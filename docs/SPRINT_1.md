# Sprint 1 — „Zobaczyć, jak model się uczy”

Cel: uczeń przechodzi od prostego klasyfikatora do małej sieci neuronowej
i rozumie epoki, stratę oraz overfitting.

## Status

| ID | Zadanie | Owner | Status | Pliki / efekt |
| --- | --- | --- | --- | --- |
| S1-1 | Laboratorium małej sieci (MLP) | `ml` | zrobione | `scripts/lab_02_mala_siec.py`, `tests/test_lab_02.py`, `docs/SANDBOX.md` |
| S1-2 | Eksplorator progu FAR/FRR | `frontend` | zrobione | `gui/server.py`, `gui/templates/index.html`, `gui/static/js/app.js`, `tests/test_api.py` |
| S1-3 | Wizualizacja embeddingów | `ml` + `frontend` | zrobione | `scripts/lab_03_embeddingi.py`, `tests/test_lab_03.py`, GUI Sandbox |
| S1-4 | Dziennik eksperymentów | `rozwoj` | zrobione | `common/eksperymenty.py`, `projekt/runs.py`, `tests/test_eksperymenty.py`, `tests/test_projekt_runs.py` |
| S1-5 | Quizy interaktywne | `frontend` + `materialy` | zrobione | `common/quizy.py`, `gui/server.py`, `gui/templates/index.html`, `gui/static/js/app.js`, `tests/test_quizy.py` |

## Lab 02 — co daje

```powershell
python -m common.sandbox --katalog data/sandbox --osoby 5 --zdjec 12
python scripts/lab_02_mala_siec.py --dane data/sandbox --epoki 30
```

Uczeń widzi:

- co epokę stratę i accuracy na treningu oraz walidacji,
- moment, w którym trening osiąga 1.0, a walidacja przestaje rosnąć
  (overfitting),
- macierz pomyłek na teście,
- wykres `data/sandbox/wyniki/lab_02_krzywe.png`.

Ważne ograniczenie: to zamknięty zbiór syntetycznych osób. Model uczy się
rozpoznawać osoby z tego zbioru; nie rozpozna nowej osoby. Wynik nie dowodzi
skuteczności na prawdziwych twarzach.

## Co poprawiono po pierwszym uruchomieniu

Pierwsza wersja labu 02 nie uczyła się (strata stała na poziomie `ln(5)`),
bo generator rysował wszystkie osoby niemal tak samo, a sieć widziała głównie
jednolite tło. Poprawki:

1. Generator nadaje każdej syntetycznej osobie **stałe proporcje twarzy**
   (szerokość, rozstaw oczu, nos, usta).
2. Lab 02 **standaryzuje każdy obraz** (odejmuje średnią i dzieli przez
   odchylenie), dzięki czemu sieć widzi geometrię, a nie jasność tła.
3. Domyślna liczba zdjęć w demo wzrosła z 8 do 12 na osobę.

Po tych zmianach lab 02 na 5 osobach × 24 zdjęcia osiąga ok. 0.92 accuracy
na teście, przy train accuracy 1.0 — to dobry materiał do rozmowy o
overfittingu.

## Eksplorator progu FAR/FRR (S1-2)

W panelu jest nowa zakładka **Próg decyzyjny**. To symulacja edukacyjna:
dwie populacje podobieństw („swoi” i „obcy”), suwak progu i suwak separacji.
Uczeń widzi na żywo:

- FAR (fałszywe dopuszczenie obcego),
- FRR (odrzucenie swojego),
- accuracy i EER,
- histogram z linią progu,
- tabelę TP/FP/TN/FN.

Endpoint:

```text
GET /api/prog/symulacja?prog=0.6&separacja=1.0&seed=42
```

To nie jest wynik prawdziwego modelu — celowo, żeby można było ćwiczyć
kompromis FAR/FRR bez danych osobowych.

## Wizualizacja cech (S1-3)

Lab 03 redukuje cechy do dwóch wymiarów (PCA albo t-SNE) i rysuje punkty:

- kolor = syntetyczna osoba,
- kształt = okulary / bez okularów,
- czarny krzyżyk = pomyłka najbliższego sąsiada (1-NN leave-one-out).

Domyślnie używa prawdziwych embeddingów MobileNetV3-Small, jeśli wagi są
w cache PyTorcha; w przeciwnym razie przechodzi na cechy pikseli 32×32, żeby
działać offline. W GUI jest przycisk **Uruchom wizualizację** w zakładce
Sandbox.

Testy: **358 passed** w lokalnym venvie testowym.

## Dziennik eksperymentów (S1-4)

Laboratoria mogą zapisywać wyniki flagą `--zapisz-run`:

```powershell
python scripts/lab_01_okulary.py --dane data/sandbox --zapisz-run
python scripts/lab_02_mala_siec.py --dane data/sandbox --epoki 30 --zapisz-run
python scripts/lab_03_embeddingi.py --dane data/sandbox --zapisz-run
```

Run trafia do `wyniki/runs/<id>/` z `run.json` (konfiguracja, metryki, commit
Git, artefakty). Porównanie:

```powershell
python -m projekt runs list
python -m projekt runs show <id>
python -m projekt runs compare <id1> <id2>
```

Szczegóły: `docs/EKSPERYMENTY.md`.

## Quizy interaktywne (S1-5)

W panelu jest zakładka **Quiz**:

- cztery zestawy pytań (podstawy, metryki/XAI, bezpieczeństwo/etyka,
  karta modelu),
- natychmiastowe wyjaśnienie po każdej odpowiedzi,
- wynik na końcu i opcjonalny identyfikator,
- zapis lokalny do `data/quiz/wyniki.jsonl`,
- eksport CSV dla nauczyciela.

Bank pytań: `materialy_dla_nauczyciela/quizy/quizy.json`. Szczegóły:
`docs/QUIZY.md`.

Testy: **358 passed** w lokalnym venvie testowym.

## Następne kroki

1. Pilot lekcji 0 w 1–2 klasach — po stronie nauczyciela.
2. Zbieranie opinii i korekta materiałów na podstawie pilotażu.
