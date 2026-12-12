# Katalog projektów zaliczeniowych

Dziesięć tematów projektów dla technikum. Każdy projekt korzysta z danych
syntetycznych albo z gotowych elementów projektu, więc nie wymaga zgód na
wizerunek i nie wymaga kamery. Poziom trudności: **S** (prosty), **M**
(średni), **L** (trudniejszy).

Do każdego projektu użyj szablonu `SZABLON.md` i oceń według `RUBRYKA.md`.
Czas typowy: 4–8 godzin lekcyjnych w grupach 2–3-osobowych.

## Zasady wspólne

- Nie używaj prawdziwych zdjęć osób bez pisemnej zgody.
- Nie publikuj danych, modeli ani raportów z danymi osobowymi.
- Wyniki zapisuj w `wyniki/` (katalog ignorowany przez Git).
- Każdy projekt kończy się krótką prezentacją (5–7 minut) i wnioskami.
- Podaj ograniczenia: na jakich danych działa, a na jakich nie.

## 1. Detekcja twarzy bez kamery (S)

**Pytanie:** Jak detektor Haar radzi sobie z rysunkami twarzy z sandboxa?

**Dane i narzędzia:** `common/sandbox.py`, OpenCV Haar, `detection/`.

**Kroki:** wygeneruj 3 osoby po 12 zdjęć, uruchom detekcję, policz, ile
twarzy wykryto, sprawdź wpływ jasności i okularów.

**Produkt:** tabela wykrywalności, przykładowe ramki, wniosek o ograniczeniach.

**Ryzyko:** detektor może nie wykrywać rysunków — to też jest wynik.

## 2. Mała sieć kontra embeddingi (M)

**Pytanie:** Która metoda lepiej rozpoznaje syntetyczne osoby: MLP czy
najbliższy sąsiad na embeddingach?

**Dane i narzędzia:** `lab_02_mala_siec.py`, `lab_03_embeddingi.py`.

**Kroki:** uruchom oba laboratoria na tych samych danych i seedzie, porównaj
accuracy, macierze pomyłek i czas.

**Produkt:** tabela porównawcza, dwa wykresy, wniosek kiedy która metoda
ma sens.

**Ryzyko:** różne podziały danych — ustal ten sam seed i test_size.

## 3. Próg decyzyjny FAR/FRR (M)

**Pytanie:** Jak zmiana progu zmienia liczbę fałszywych akceptacji i odrzuceń?

**Dane i narzędzia:** zakładka **Próg decyzyjny** w panelu albo własna
symulacja na `common/metryki.py`.

**Kroki:** przygotuj tabelę progów, policz FAR/FRR, znajdź próg równowagi,
opisz kontekst (kontrola dostępu vs. zabawa).

**Produkt:** wykres FAR/FRR, rekomendacja progu i uzasadnienie.

**Ryzyko:** nie traktuj symulacji jako wyniku prawdziwego modelu.

## 4. Bias w podgrupach (M)

**Pytanie:** Czy model myli się częściej w okularach, czapce albo przy
słabym oświetleniu?

**Dane i narzędzia:** `scripts/lab_04_bias.py`, `common/bias.py`.

**Kroki:** uruchom lab na 5 osobach, porównaj accuracy i przedziały ufności,
wskaż najgorszą grupę, zaproponuj poprawkę danych.

**Produkt:** raport z tabelą podgrup, wykres i dyskusja ograniczeń.

**Ryzyko:** małe grupy — nie wyciągaj wniosków z n=1.

## 5. Red team: odporność na warunki (M)

**Pytanie:** Który symulowany atak najbardziej psuje model i dlaczego?

**Dane i narzędzia:** `scripts/lab_05_red_team.py`, `common/red_team.py`.

**Kroki:** uruchom lab, porównaj accuracy i odsetek niepewnych odpowiedzi,
zaproponuj dwie obrony (np. augmentacja, próg pewności).

**Produkt:** tabela ataków, wykres, zasady etyki i wnioski.

**Ryzyko:** nie testuj ataków na cudzych systemach; tylko sandbox.

## 6. XAI: co widzi model? (M)

**Pytanie:** Czy mapa cieplna wskazuje twarz, czy tło?

**Dane i narzędzia:** `common/xai.py`, zakładka XAI w panelu.

**Kroki:** wybierz 3 poprawne i 3 błędne predykcje, opisz mapy, wskaż
przypadki, w których model patrzy na niewłaściwe miejsce.

**Produkt:** zestaw map, opis i wniosek o zaufaniu do modelu.

**Ryzyko:** mapa XAI nie dowodzi, że model „myśli” jak człowiek.

## 7. Antyspoofing: żywa twarz (M)

**Pytanie:** Jak proste heurystyki odróżniają żywą twarz od zdjęcia?

**Dane i narzędzia:** `common/liveness.py`, `common/fuzja_zycia.py`,
zakładka Antyspoofing.

**Kroki:** przetestuj zdjęcia syntetyczne i ich kopie (rozmycie, brak
ruchu), opisz, kiedy heurystyka zawodzi.

**Produkt:** tabela decyzji, opis fałszywych alarmów, rekomendacje.

**Ryzyko:** to nie jest zabezpieczenie produkcyjne.

## 8. Karta modelu i AI Act (M)

**Pytanie:** Co musi zawierać uczciwa karta modelu dla systemu edukacyjnego?

**Dane i narzędzia:** `18_karta_modelu.py`, `common/karta_modelu.py`,
`docs/` i materiały o AI Act.

**Kroki:** wypełnij kartę dla swojego modelu, wskaż przeznaczenie,
ograniczenia, dane, metryki i ryzyka.

**Produkt:** karta modelu (1–2 strony) i lista pytań, na które nie ma
odpowiedzi.

**Ryzyko:** nie obiecuj „pełnej anonimowości”, jeśli kod zapisuje embeddingi.

## 9. Symulacja kontroli dostępu (L)

**Pytanie:** Jak połączyć rozpoznawanie, próg i antyspoofing w jeden system?

**Dane i narzędzia:** `common/kontrola_dostepu.py`, `common/audyt_dostepu.py`,
panel GUI.

**Kroki:** zaprojektuj scenariusz wejścia, ustaw próg, dodaj dziennik,
przetestuj przypadki: osoba znana, nieznana, zdjęcie, brak twarzy.

**Produkt:** diagram decyzji, tabela testów, dziennik zdarzeń.

**Ryzyko:** nie zbieraj prawdziwych danych; użyj sandboxa.

## 10. Kampania o prywatności (S/M)

**Pytanie:** Jak wytłumaczyć rówieśnikom, gdzie kończy się zabawa, a zaczyna
nadzór?

**Dane i narzędzia:** materiały nauczyciela, quizy, karta modelu, RODO/AI Act.

**Kroki:** przygotuj plakat lub 3-slajdową prezentację, quiz i listę zasad
„czego nie robić”.

**Produkt:** plakat/prezentacja, quiz, krótka dyskusja w klasie.

**Ryzyko:** nie używaj wizerunku osób bez zgody; nie strasz, tylko wyjaśniaj.

## Jak wybrać temat

- Klasy początkujące: 1, 3, 10.
- Klasy po labach 01–05: 2, 4, 5, 6.
- Projekty ambitne: 7, 8, 9.
- Tematy można łączyć, ale każdy projekt musi mieć jedno pytanie badawcze.
