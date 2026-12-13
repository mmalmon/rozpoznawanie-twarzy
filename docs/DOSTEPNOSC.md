# Dostępność panelu i materiałów

Ten dokument opisuje, jak sprawdzić, czy projekt jest używalny dla osób
z niepełnosprawnościami, i co już zostało zrobione. Nie jest certyfikatem
WCAG — jest praktyczną checklistą dla nauczyciela i autora zmian.

## 1. Zakres

Audyt obejmuje przede wszystkim **panel GUI** (`gui/`), bo tam uczeń
klika i czyta. Materiały Markdown są sprawdzane ręcznie: nagłówki,
kontrast w wydruku, opisy obrazów i jasne instrukcje.

Poza zakresem:

- automatyczne opisywanie obrazu z kamery (to nie jest realistyczne),
- pełna zgodność z WCAG AAA,
- testy z użytkownikami z niepełnosprawnościami (to etap pilotażu D6).

## 2. Co jest zrobione w kodzie

| Obszar | Rozwiązanie | Plik |
| --- | --- | --- |
| Język strony | `<html lang="pl">` | `gui/templates/index.html` |
| Pominięcie nawigacji | link „Przejdź do treści” + `<main id="trescGlowna">` | `gui/templates/index.html` |
| Fokus klawiatury | wyraźna obwódka `:focus-visible` | `gui/static/css/app.css` |
| Ruch | respektowanie `prefers-reduced-motion` | `gui/static/css/app.css` |
| Kontrast | wsparcie `prefers-contrast: more` | `gui/static/css/app.css` |
| Komunikaty | region `role="status" aria-live="polite"` | `gui/templates/index.html` |
| Obrazy | każdy `<img>` ma `alt` | `gui/templates/index.html` |
| Formularze | każde pole ma `<label for>` lub `aria-label` | `gui/templates/index.html` |
| Nawigacja | `aria-label="Nawigacja główna"` | `gui/templates/index.html` |

Automatyczny audyt:

```powershell
python scripts/audyt_dostepnosci.py
```

Kod wyjścia 0 oznacza brak błędów w zakresie automatycznym. Ostrzeżenia
nie blokują, ale warto je przejrzeć. Skrypt sprawdza też, czy link
„Przejdź do treści” prowadzi do istniejącego `id`.

## 3. Checklist WCAG 2.1 AA (skrócona)

Legenda: **T** = test automatyczny, **R** = test ręczny.

### Postrzeganie

- [ ] **1.1.1** Każdy obraz ma tekst alternatywny. (T)
- [ ] **1.3.1** Nagłówki tworzą logiczną hierarchię (h1 → h2 → h3). (R)
- [ ] **1.4.1** Kolor nie jest jedynym nośnikiem informacji — status ma
      też tekst („Zatrzymano”, „Błąd”). (R)
- [ ] **1.4.3** Kontrast tekstu min. 4,5:1. (R — narzędzie np. Contrast
      Checker)
- [ ] **1.4.4** Tekst można powiększyć do 200% bez utraty funkcji. (R)
- [ ] **1.4.11** Kontrast elementów interfejsu (przyciski, obramowania)
      min. 3:1. (R)

### Obsługa

- [ ] **2.1.1** Wszystko da się zrobić klawiaturą. (R)
- [ ] **2.1.2** Nie ma pułapek fokusu (Tab nie utyka w jednym miejscu). (R)
- [ ] **2.4.1** Jest link pomijający nawigację. (T)
- [ ] **2.4.3** Kolejność fokusu jest logiczna. (R)
- [ ] **2.4.7** Fokus jest widoczny. (T + R)
- [ ] **2.5.1** Cel dotyku/kliknięcia ma min. 24×24 px. (R — na telefonie)

### Zrozumiałość

- [ ] **3.1.1** Język strony jest zadeklarowany. (T)
- [ ] **3.2.1** Fokus nie zmienia kontekstu bez działania użytkownika. (R)
- [ ] **3.3.1** Błąd formularza jest opisany tekstem, nie tylko kolorem. (R)
- [ ] **3.3.2** Formularze mają etykiety i podpowiedzi. (T)

### Solidność

- [ ] **4.1.2** Komponenty mają nazwę, rolę i wartość (ARIA). (T + R)
- [ ] **4.1.3** Komunikaty statusu są ogłaszane przez `aria-live`. (T + R)

## 4. Test ręczny z klawiaturą (5 minut)

1. Otwórz panel: `python gui/main.py`.
2. Naciśnij `Tab` od początku strony. Sprawdź, czy pierwszy jest link
   „Przejdź do treści”, czy ma widoczną obwódkę i czy `Enter` przenosi
   fokus do treści.
3. Przejdź `Tabem` przez menu, przyciski Start/Stop, suwaki i formularze.
   Nic nie może „uciec” ani zniknąć z fokusu.
4. Na suwakach użyj strzałek — wartość ma się zmieniać, a etykieta obok
   aktualizować.
5. Sprawdź, czy `Shift+Tab` wraca tą samą drogą.

## 5. Test ręczny z czytnikiem ekranu (10 minut)

Windows:

1. Włącz Narrator (`Ctrl+Win+Enter`) albo NVDA.
2. Otwórz panel i przejdź nagłówki skrótem `H`.
3. Sprawdź, czy słychać:
   - tytuł strony i nazwę nawigacji,
   - etykiety pól („Urządzenie”, „Próg pewności”),
   - status („Zatrzymano”, liczba twarzy),
   - komunikaty po kliknięciu Start/Stop.
4. Uruchom quiz i sprawdź, czy pytanie, odpowiedzi i wynik są czytane
   w sensownej kolejności.

Jeśli coś jest czytane jako „przycisk” bez nazwy, dopisz `aria-label`
w szablonie i uruchom audyt ponownie.

## 6. Kontrast i powiększanie

- W Windows włącz **Ustawienia → Ułatwienia dostępu → Kontrast** i sprawdź,
  czy panel pozostaje czytelny (mamy regułę `prefers-contrast: more`).
- W przeglądarce ustaw powiększenie 200% (`Ctrl++`). Układ może się
  zawijać, ale przyciski i tabele muszą pozostać używalne.
- Sprawdź panel na szerokości telefonu (narzędzia deweloperskie → tryb
  urządzenia). Menu ma przycisk `aria-label="Pokaż/ukryj menu"`.

## 7. Materiały dla uczniów

- Każda karta pracy ma cele, kroki i kryteria sukcesu.
- Tabele mają nagłówki kolumn.
- Kolor nie jest jedynym oznaczeniem wyniku — zawsze jest liczba i słowo.
- Wykresy mają opis w tekście; nie polegaj tylko na obrazku.
- Linki są opisowe („karta pracy”, nie „kliknij tutaj”).

## 8. Znane ograniczenia

- Podgląd z kamery to strumień obrazu; czytnik ekranu nie opisze, co jest
  na klatce. Dlatego liczby (twarze, FPS, status) są dostępne tekstowo.
- Automatyczny audyt nie sprawdza kontrastu kolorów ani kolejności fokusu.
  To wymaga testu ręcznego.
- Materiały PDF i wydruki wymagają osobnego sprawdzenia kontrastu druku.
- Panel nie jest w pełni przetestowany z każdym czytnikiem ekranu.
  Zgłoszenia błędów są mile widziane.

## 9. Wynik testu ręcznego (do wypełnienia w szkole)

Automatyczny audyt nie zastępuje testu z człowiekiem. Poniższą tabelę
wypełnia nauczyciel po przejściu sekcji 4–6. Wpis trafia do raportu pilotażu
(`docs/PILOTAZ.md`), nie do repozytorium z danymi uczniów.

| Test | Data | System / czytnik | Wynik | Uwagi |
| --- | --- | --- | --- | --- |
| Klawiatura (Tab, Shift+Tab, Enter) | | | | |
| Narrator / NVDA — nagłówki i etykiety | | | | |
| Kontrast systemowy | | | | |
| Powiększenie 200% | | | | |
| Widok telefonu (24×24 px) | | | | |

Jeśli test wykaże problem, opisz go według sekcji 10 i dodaj poprawkę do
`docs/SPRINT_4.md` (lub nowszego sprintu).

## 10. Zgłaszanie problemów

W zgłoszeniu podaj:

- system i przeglądarkę,
- czytnik ekranu (nazwa i wersja),
- krok, w którym występuje problem,
- oczekiwane i rzeczywiste zachowanie,
- zrzut ekranu bez danych osobowych.

Nie publikuj zrzutów z prawdziwymi twarzami ani identyfikatorami uczniów.
