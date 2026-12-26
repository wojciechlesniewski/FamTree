---
name: drzewo-zasady
description: Use when adding or changing people, sources or notes in a family tree JSON (format v2 of the "Drzewo rodzinne" editor) — confidence rules, notes on gaps, raw evidence, validation, versioning.
---

# Zasady zapisu do drzewa

Dane użytkownika: `data/` (poza gitem). Format: `docs/format-danych.md`. Pomocnik: `narzedzia/drzewo.py`. Wzór dobrze opisanych osób i źródeł: `przyklad/pakiet.json`.

## Reguły
1. Pewność: pola osoby tylko ≥70%; 30–69% tylko w `uwagi` jako „do potwierdzenia (NN%)”; <30% nie zapisuj. Pewność łańcucha ogranicza najsłabsze ogniwo.
2. Luki: blok w `uwagi`: „Badania RRRR-MM-DD: sprawdzono…, brak…, bo…, następny krok…”.
3. Dowód: źródło w `sources` (surowe wiersze 1:1 w `tresc`, interpretacja w `uwagi`, URL zapytania), przypięte do osoby w `zrodla` jako `{s, n, p}`.
4. Rodzeństwo: osoby z `rodzenstwoOf` = id osoby z linii prostej. Przy pokrewieństwie (ta sama para przodków dwiema drogami) osoba z rodzeństwa, która okazuje się przodkiem, dostaje `ojciecId`/`matkaId` i `rodzenstwoOf=null`.
5. Przed przypisaniem osoby sprawdź zgony rodzeństwa (powtórne imiona) i porównaj wiek z różnych aktów. Wiek dorosłych w aktach zgonu bywa zawyżony o 5–11 lat; wiek małych dzieci jest dokładny.
6. Nazwisko rodowe matki ustala głosowanie aktów wszystkich dzieci i ślubu rodziców; pojedynczą rozbieżność opisz w uwagach.
7. Dwóch kandydatów = nie wybieraj; oba warianty do uwag z procentami i dokumentem, który rozstrzygnie.
8. Nie zmyślaj; hipotezy tylko w uwagach z procentem i uzasadnieniem. Relacja rodzinna sprzeczna z aktami: w polu akt, w uwagach relacja.

## Zapis
Napisz krótki skrypt (zostaje jako ślad zmian):

```python
import sys; sys.path.insert(0, 'narzedzia')
from drzewo import Drzewo
t = Drzewo('data/drzewo-2026-11-10-v3.json')
s = t.zrodlo(tytul, data, miejsce, url, tresc_1do1, interpretacja)   # typ='indeks', archiwum='Geneteka'
o = t.osoba(imie='Ignacy', nazwisko='Zakrocki', plec='M', urData='24.07.1830', urMiejsce='Łachów, par. Czarnca')
t.P[15]['ojciecId'] = o
t.przypnij(o, s, 'ur. 24.07.1830, s. Walentego i Tekli', 95)
t.marriage(o, 17, '1851', 'Czarnca')   # jeden wpis na parę; małżonek: id albo tekst, gdy nie ma go w drzewie
t.uwaga(o, 'Badania 2026-11-11: …')
t.zapisz('data/drzewo-2026-11-11-v4.json')
```

## Po każdej zmianie
1. `zapisz()` sprawdza: brak wiszących referencji, brak cykli, istniejące `zrodla[].s`. Nie obchodź tej kontroli.
2. Nowa wersja pliku z datą i numerem; starej nie nadpisuj. Nie przenumerowuj osób.
3. Jeśli użytkownik prowadzi notatki do dalszych poszukiwań, dopisz pytania otwarte i rozbieżności.
4. Dane rodzinne nie trafiają do gita.
