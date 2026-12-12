# Sprint 1 — „Zobaczyć, jak model się uczy”

Cel: uczeń przechodzi od prostego klasyfikatora do małej sieci neuronowej
i rozumie epoki, stratę oraz overfitting.

## Status

| ID | Zadanie | Owner | Status | Pliki / efekt |
| --- | --- | --- | --- | --- |
| S1-1 | Laboratorium małej sieci (MLP) | `ml` | zrobione | `scripts/lab_02_mala_siec.py`, `tests/test_lab_02.py`, `docs/SANDBOX.md` |
| S1-2 | Eksplorator progu FAR/FRR | `frontend` | zrobione | `gui/server.py`, `gui/templates/index.html`, `gui/static/js/app.js`, `tests/test_api.py` |
| S1-3 | Wizualizacja embeddingów | `ml` + `frontend` | planowane | PCA/t-SNE |
| S1-4 | Dziennik eksperymentów | `rozwoj` | planowane | `wyniki/runs/` + porównanie |
| S1-5 | Quizy interaktywne | `frontend` + `materialy` | planowane | feedback + eksport |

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

## Następne kroki

1. Wizualizacja embeddingów (S1-3).
2. Dziennik eksperymentów (S1-4).
3. Quizy interaktywne (S1-5).
4. Pilot lekcji 0 w 1–2 klasach — po stronie nauczyciela.
