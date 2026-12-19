# Checklista przed lekcją i po lekcji

## Tydzień przed

- [ ] Wybierz scenariusz i dopasuj go do liczby godzin.
- [ ] Sprawdź, czy w szkole jest zgoda na wykorzystanie wizerunku uczniów.
- [ ] Ustal, kto zbiera dane i kto ma dostęp do folderów `data/` i `models/`.
- [ ] Zaplanuj termin usunięcia danych po projekcie.
- [ ] Wydrukuj karty pracy i quizy (po jednym na ucznia lub parę).
- [ ] Przygotuj zdjęcia zastępcze dla osób, które nie chcą pokazywać twarzy.
- [ ] Przetestuj cały scenariusz na swoim komputerze.

## Dzień przed

- [ ] Uruchom `Uruchom panel.bat` lub `python gui/main.py`.
- [ ] Sprawdź kamerę: `python listuj_kamery.py`.
- [ ] Sprawdź, czy są modele w `common/modele/`:
  - `face_detection_yunet_2023mar.onnx`,
  - `emotion-ferplus-8.onnx` (tylko jeśli włączasz emocje),
  - `pose_landmarker_lite.task` (tylko dla ekranu z kawałami).
- [ ] Sprawdź, czy model jest wytrenowany (`models/wzorce_osob.json`).
- [ ] Przygotuj zapasowy raport, jeśli trening lub kamera zawiodą.
- [ ] Sprawdź głośniki/projektor, jeśli pokazujesz film.

## Przed wejściem uczniów

- [ ] Zamknij inne aplikacje korzystające z kamery (Teams, Zoom, Kamera).
- [ ] Ustaw kamerę tak, żeby nie obejmowała prywatnych części sali.
- [ ] Wyłącz powiadomienia i komunikatory.
- [ ] Otwórz panel na zakładce potrzebnej do lekcji.
- [ ] Przygotuj kartę pracy i długopis dla siebie (do notowania obserwacji).
- [ ] Przypomnij sobie plan B (brak kamery/GPU/czasu).

## W trakcie

- [ ] Nie zmuszaj nikogo do pokazywania twarzy.
- [ ] Mów „próbka” i „warunki”, nie oceniaj wyglądu osób.
- [ ] Zapisuj ciekawe pomyłki do omówienia.
- [ ] Pilnuj czasu — demonstracja łatwo się rozciąga.
- [ ] Zostaw 5 minut na podsumowanie i exit ticket.

## Po lekcji

- [ ] Zamknij podgląd kamery (zwolnij urządzenie).
- [ ] Usuń próbki, których nie potrzebujesz na kolejnych zajęciach.
- [ ] Sprawdź, czy zdjęcia nie trafiły do Git (`git status`).
- [ ] **Przed czyszczeniem** wyeksportuj oceny i raport nauczyciela
  (`python -m projekt nauczyciel --csv oceny.csv --md raport.md`), bo
  `cleanup` usuwa też `data/quiz/`, `data/lab/` i `wyniki/runs/`.
- [ ] Po demonstracji z prawdziwą kamerą uruchom `python -m projekt cleanup`
  (podgląd), a potem `python -m projekt cleanup --yes`. Zostaw
  `--zachowaj-modele`, jeśli następna lekcja ma używać tego samego modelu.
- [ ] Zapisz, co się udało, a co trzeba poprawić.
- [ ] Jeśli uczniowie zgłosili wątpliwości etyczne, wróć do nich na następnej lekcji.
- [ ] Przy dłuższym projekcie zaplanuj przegląd danych i ich usunięcie.

## Szybkie komendy

```powershell
# uruchomienie panelu
python gui/main.py

# lista kamer
python listuj_kamery.py

# szybki test detekcji
python 00_test_detekcji.py

# zbieranie danych dla jednej osoby
python 01_zbieranie_danych.py --osoba uczen_01 --cel 30

# podział i trening
python 02_podzial_danych.py
python 03_trenowanie_modelu.py

# ewaluacja i test trudny
python 07_ewaluacja.py
python 09_test_trudny.py --folder data/raw_test

# XAI i antyspoofing
python 11_wyjasnij.py --zdjecie data/processed/train/uczen_01/uczen_01_0000.jpg
python 12_antyspoofing.py --folder data/liveness
```

## Czerwone flagi

- Kamera jest zajęta przez inną aplikację → zamknij ją i uruchom ponownie.
- Brak modeli → detekcja spadnie na wolniejszą kaskadę Haara.
- Brak `models/wzorce_osob.json` → najpierw trening (etap 2–3).
- Bardzo długi trening → użyj mniejszego zbioru lub wcześniej wytrenowanego modelu.
- Uczniowie śmieją się z pomyłek → przypomnij zasady i wróć do analizy przyczyn.
