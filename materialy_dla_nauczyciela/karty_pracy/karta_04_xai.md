# Karta pracy 4 — XAI: na co patrzy model?

**Imię i nazwisko:** ______________________________  **Klasa:** ________  **Data:** ____________

**Cel:** zbadać, które fragmenty twarzy wpływają na decyzję modelu, i ocenić
wiarygodność wyjaśnienia.

## Część A — wybór dwóch przypadków

Wybierz dwa zdjęcia:

- **A:** takie, które model rozpoznał poprawnie,
- **B:** takie, które model rozpoznał błędnie lub miał niskie podobieństwo.

| | Zdjęcie A | Zdjęcie B |
| --- | --- | --- |
| Osoba / plik | | |
| Przewidziana osoba | | |
| Podobieństwo | | |
| Czy poprawnie? | | |

## Część B — najbliższe wzorce

Uruchom XAI w panelu (**Rozpoznawanie → Wyjaśnienie decyzji**) lub:

```powershell
python 11_wyjasnij.py --zdjecie sciezka\do\zdjecia.jpg --top 5 --siatka 6
```

Zapisz, skąd pochodzą najbliższe wzorce.

| Miejsce | Osoba | Podobieństwo | Czy wzorzec wygląda podobnie? |
| --- | --- | --- | --- |
| 1 | | | |
| 2 | | | |
| 3 | | | |
| 4 | | | |
| 5 | | | |

**Czy wśród wzorców są zdjęcia innej osoby? Co to może oznaczać?**

_______________________________________________________________________________

## Część C — mapa okluzji

Na mapie cieplnej czerwony oznacza fragment najważniejszy dla decyzji.

1. Który obszar twarzy jest najważniejszy dla zdjęcia A?

_______________________________________________________________________________

2. Który obszar jest najważniejszy dla zdjęcia B?

_______________________________________________________________________________

3. Czy model patrzy na oczy, nos, usta, tło, włosy? Zaznacz:

- [ ] oczy
- [ ] nos
- [ ] usta
- [ ] policzki
- [ ] czoło
- [ ] włosy
- [ ] tło
- [ ] inne: ____________________

## Część D — krytyka wyjaśnienia

Odpowiedz krótko:

1. Dlaczego mapa okluzji **nie jest dowodem** przyczyny decyzji?

_______________________________________________________________________________

2. Jakie zakłócenie wprowadza szary kwadrat zasłaniający fragment twarzy?

_______________________________________________________________________________

3. Czy wyjaśnienie może ujawnić, że model nauczył się czegoś przypadkowego
   (np. tła)? Podaj przykład.

_______________________________________________________________________________

## Część E — wniosek

**Czy to wyjaśnienie zwiększa Twoje zaufanie do modelu? Dlaczego?**

_______________________________________________________________________________

_______________________________________________________________________________

**Jedno pytanie, które chcesz zadać twórcom systemu:**

_______________________________________________________________________________
