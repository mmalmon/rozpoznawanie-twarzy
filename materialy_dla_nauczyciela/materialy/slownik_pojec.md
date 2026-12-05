# Słownik pojęć

Krótkie definicje pojęć używanych w projekcie. Można rozdać uczniom na
początku cyklu i uzupełniać własnymi przykładami.

| Pojęcie | Znaczenie | Gdzie w projekcie |
| --- | --- | --- |
| **Sztuczna inteligencja (AI)** | Dziedzina informatyki zajmująca się systemami, które wykonują zadania wymagające inteligencji. | cały projekt |
| **Uczenie maszynowe (ML)** | Metoda, w której program uczy się z danych, zamiast mieć ręcznie zapisane reguły. | trening, ewaluacja |
| **Sieć neuronowa** | Model złożony z warstw przekształceń; w projekcie liczy embeddingi twarzy. | `common/model.py` |
| **Detekcja twarzy** | Znalezienie na obrazie miejsca, gdzie jest twarz. Odpowiada „gdzie?”, nie „kto?”. | `common/face_detector.py` |
| **Rozpoznawanie / klasyfikacja** | Przypisanie twarzy do osoby lub klasy „nieznana”. | `common/rozpoznawanie.py` |
| **Embedding** | Wektor liczb opisujący cechy twarzy; podobne twarze mają podobne wektory. | `03_trenowanie_modelu.py` |
| **Prototyp** | Uśredniony embedding osoby, używany jako wzorzec do porównania. | `models/wzorce_osob.json` |
| **Próg decyzyjny** | Wartość graniczna; podobieństwo powyżej progu oznacza akceptację. | panel, `03`, `04` |
| **Zbiór treningowy (train)** | Dane, na których model się uczy. | `data/processed/train` |
| **Zbiór walidacyjny (val)** | Dane do kalibracji progów i wyboru wariantu. | `data/processed/val` |
| **Zbiór testowy (test)** | Dane odłożone do końcowej oceny; nie wolno na nich trenować. | `data/processed/test` |
| **Overfitting** | Model dobrze wypada na treningu, a słabo na nowych danych. | `07`, `09` |
| **Underfitting** | Model jest zbyt prosty lub źle wytrenowany i słabo wypada wszędzie. | `07` |
| **Accuracy** | Odsetek wszystkich poprawnych decyzji. | `07_ewaluacja.py` |
| **Macierz pomyłek** | Tabela pokazująca, ile decyzji było poprawnych, a ile fałszywych. | `models/ewaluacja` |
| **FAR** | False Acceptance Rate — odsetek obcych/ataków zaakceptowanych. | `07`, `12` |
| **FRR** | False Rejection Rate — odsetek swoich osób odrzuconych. | `07`, `12` |
| **EER** | Equal Error Rate — próg, przy którym FAR = FRR. | `07`, `12` |
| **AUC** | Miara jakości rankingu podobieństw; 1,0 = idealnie, 0,5 = losowo. | `07`, `12` |
| **Bootstrap** | Losowanie próbek ze zwracaniem, używane do szacowania niepewności. | `common/metryki.py` |
| **Przedział ufności (CI)** | Zakres, w którym z danym prawdopodobieństwem mieści się prawdziwa wartość. | `07`, `09`, `12` |
| **k-NN** | Klasyfikator „k najbliższych sąsiadów”; porównuje embedding z wzorcami. | `07` |
| **Regresja logistyczna** | Prosty model liniowy używany w projekcie do porównania metod. | `07` |
| **XAI** | Explainable AI — metody wyjaśniania decyzji modelu. | `11_wyjasnij.py` |
| **Mapa okluzji** | Obraz pokazujący, które fragmenty twarzy najbardziej zmieniają decyzję po zasłonięciu. | `common/xai.py` |
| **Atak prezentacyjny** | Przedstawienie zdjęcia, wydruku, ekranu lub maski zamiast żywej twarzy. | `12_antyspoofing.py` |
| **Liveness detection** | Sprawdzanie, czy twarz jest żywa, a nie sztuczną repliką. | `common/liveness.py` |
| **Moiré** | Regularne prążki powstające przy fotografowaniu ekranu. | `common/liveness.py` |
| **FFT** | Szybka transformata Fouriera; pozwala analizować częstotliwości obrazu. | `common/liveness.py` |
| **Dane osobowe** | Informacje o zidentyfikowanej lub możliwej do zidentyfikowania osobie. | cały projekt |
| **Wizerunek** | Wygląd osoby pozwalający ją rozpoznać; zdjęcie twarzy jest danymi biometrycznymi. | zbieranie danych |
| **RODO** | Ogólne rozporządzenie o ochronie danych (UE) 2016/679. | rejestr, zgody |
| **AI Act** | Rozporządzenie UE o sztucznej inteligencji; reguluje m.in. systemy wysokiego ryzyka. | dyskusja etyczna |
| **Minimalizacja danych** | Zasada zbierania tylko danych niezbędnych do celu. | rejestr, zbieranie |
| **Retencja** | Okres przechowywania danych; po nim dane należy usunąć. | `common/rejestr.py` |
| **Nadzór człowieka** | Wymóg, by ważne decyzje systemu mogła sprawdzić i zakwestionować osoba. | dyskusja etyczna |
| **Karta modelu** | Dokument opisujący przeznaczenie, dane, metryki, ryzyka i ograniczenia modelu. Nie jest certyfikatem. | `18_karta_modelu.py`, panel → Karta modelu |
| **Gotowość dokumentacyjna** | Ważony procent spełnionych pozycji checklisty (spełnione = 1, uwaga = 0,5, brak = 0). Nie mierzy jakości modelu. | `common/karta_modelu.py` |
| **Dryf danych (data drift)** | Zmiana warunków, kamer lub osób po wdrożeniu, która może obniżyć jakość bez widocznej awarii. | rekomendacje karty modelu |
| **Procedura odwoławcza** | Ścieżka, dzięki której osoba odrzucona przez system może poprosić człowieka o weryfikację decyzji. | karta modelu, dyskusja etyczna |
| **Ślad audytowy** | Zapis, które raporty, dane i decyzje były podstawą oceny; pozwala odtworzyć rozumowanie. | `models/karta_modelu/karta_modelu.md` |

> Uwaga: definicje RODO i AI Act są uproszczone edukacyjnie. Przy realnym
> wdrożeniu sprawdź aktualne przepisy i skonsultuj się z administratorem
> danych.
