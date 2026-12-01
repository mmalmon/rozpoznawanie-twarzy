# Scenariusze awaryjne

Gdy coś nie działa, nie odwołuj lekcji — zmień formę. Poniżej plan B.

## Brak kamery

**Objaw:** kamera zajęta, uszkodzona albo brak zgody na podgląd.

**Plan B:**

1. Pokaż gotowe zdjęcia z `data/processed/train` i uruchom na nich analizę.
2. Użyj `python 12_antyspoofing.py --zdjecie plik.jpg` do oceny życia.
3. Uruchom `python 11_wyjasnij.py --zdjecie plik.jpg` i omów XAI.
4. Zamiast demonstracji na żywo poproś uczniów o analizę raportów
   `models/ewaluacja/raport.json` i `models/test_trudny/raport_test_trudny.json`.

**Ćwiczenie zastępcze:** karta pracy 1 wypełniana na podstawie zdjęć
i opisów, a nie własnej twarzy.

## Brak GPU

**Objaw:** trening trwa bardzo długo albo komputer się grzeje.

**Plan B:**

1. Ogranicz zbiór do 2 osób i 20–30 zdjęć na osobę.
2. Pokaż wcześniej wytrenowany model i gotowe raporty.
3. Zamiast treningu omów log i wykresy z `models/eksperymenty`.
4. Wykonaj tylko detekcję i antyspoofing (działają szybciej).

## Brak internetu

**Objaw:** nie można pobrać modeli ani bibliotek.

**Plan B:**

1. Modele powinny być już w `common/modele/` — sprawdź wcześniej.
2. Jeśli brakuje modeli, detekcja użyje kaskady Haara.
3. Emocje i MediaPipe można pominąć.
4. Wszystkie materiały lekcyjne są lokalne (Markdown, zdjęcia, raporty).

## Brak wytrenowanego modelu

**Objaw:** brak `models/wzorce_osob.json` lub błąd wczytywania.

**Plan B:**

1. Uruchom `python 02_podzial_danych.py`, a potem `python 03_trenowanie_modelu.py`.
2. Jeśli to niemożliwe, pokaż samą detekcję i wyjaśnij różnicę.
3. Omów, jak wyglądałby trening, na podstawie logów z poprzednich zajęć.
4. Uczniowie mogą wykonać kartę 2 jako plan badawczy, bez treningu.

## Za mało czasu (20–25 min)

**Plan B:**

1. 5 min — wprowadzenie i pytanie kluczowe.
2. 10 min — jedna demonstracja (detekcja albo antyspoofing).
3. 5 min — karta pracy w skrócie (2 pytania).
4. 5 min — exit ticket i podsumowanie.

Nie próbuj zmieścić całego scenariusza. Lepiej zrobić jedną rzecz dobrze.

## Duża klasa (25–35 osób)

**Plan B:**

1. Podziel klasę na grupy 3–4 osobowe.
2. Jedna grupa demonstruje, reszta wypełnia kartę i zadaje pytania.
3. Zmieniaj grupy co 5–7 minut.
4. Przygotuj 2–3 stanowiska lub użyj jednego komputera z projektorem.

## Uczniowie nie chcą pokazywać twarzy

**Plan B:**

1. Zaproponuj rolę obserwatora, analityka lub prezentera.
2. Użyj zdjęć zastępczych (za zgodą) lub zdjęć obiektów.
3. Nie wywieraj presji i nie komentuj decyzji uczniów.
4. Omów, dlaczego dobrowolność jest ważna w systemach biometrycznych.

## Projektor nie działa

**Plan B:**

1. Rozdaj wydruki raportów i wykresów.
2. Uczniowie analizują je w grupach.
3. Nauczyciel pokazuje wyniki na swoim ekranie, a grupy podchodzą pojedynczo.
4. Wróć do demonstracji na następnej lekcji.

## Dane zniknęły lub są uszkodzone

**Plan B:**

1. Sprawdź `data/raw` i `data/processed`.
2. Uruchom ponownie `02_podzial_danych.py`.
3. Jeśli brakuje zdjęć, użyj mniejszego zbioru lub zdjęć zastępczych.
4. Omów z klasą, dlaczego warto robić kopie zapasowe i wersjonować wyniki.

## Temat jest zbyt trudny dla klasy

**Plan B:**

1. Skróć do poziomu „co widzi kamera?” i „dlaczego czasem się myli?”.
2. Pomiń metryki i XAI.
3. Zostaw antyspoofing jako ciekawostkę.
4. Wróć do trudniejszych tematów po opanowaniu podstaw.

## Temat jest zbyt łatwy dla klasy

**Plan B:**

1. Dodaj eksperyment: porównaj dwa progi i policz FAR/FRR.
2. Poproś o krytykę raportu i wskazanie ograniczeń.
3. Zleć zaprojektowanie własnego testu ataku i obrony.
4. Rozszerz o dyskusję AI Act i politykę wdrożenia.
