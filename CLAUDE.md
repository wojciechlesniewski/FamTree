# CLAUDE.md

Zasady pracy dla Claude Code w tym repozytorium. Repozytorium zawiera edytor drzewa genealogicznego (`index.html`), narzędzia do Geneteki i poradnik. Użytkownik prowadzi tu własne drzewo rodzinne.

Odpowiadaj w języku użytkownika (domyślnie po polsku).

## Twarde zasady

1. **Pewność.** Każde ustalenie ma procent pewności. Do pól osoby wpisuj tylko fakty z pewnością **≥70%**. Fakty 30–69% trafiają wyłącznie do `uwagi` jako „do potwierdzenia (NN%)” z uzasadnieniem. Poniżej 30% nie zapisuj nic. Skala: `poradnik/4-pewnosc-i-pulapki.md`.
2. **Luki.** Każda luka dostaje w `uwagi` blok: „Badania RRRR-MM-DD: sprawdzono…, brak…, bo…, następny krok…”.
3. **Surowe dowody.** Przy każdym ustaleniu zapisz źródło w `sources` (wiersze z Geneteki 1:1 razem z podpowiedziami, adres zapytania, skan jako dataURL) i przypnij je do osoby w `zrodla` z notatką i procentem.
4. **Pełne dane.** Dla każdej osoby pobieraj wszystko, co dostępne: rodzeństwo, wszystkie małżeństwa, zgony (także dzieci), podpowiedzi z Geneteki.
5. **Nie zmyślaj.** Przypuszczenie musi opierać się na czymś, co użytkownik może sprawdzić. Hipotezy oznaczaj jako hipotezy. Gdy dane rodzinne są dwuznaczne, zapytaj użytkownika.
6. **Dane rodzinne nie trafiają do gita.** Trzymaj je w `data/` (jest w `.gitignore`, tak jak `*.json`, skany i PDF). Nie dodawaj wyjątków do `.gitignore` bez wyraźnej prośby. Do `przyklad/` trafia wyłącznie wynik `tools/anonimizuj.py`, przejrzany przez użytkownika.
7. **Geneteka.** Jedno połączenie, ≥1,2 s przerwy, ponawianie z rosnącym odstępem, ≤25 zapytań na minutę. Najpierw sprawdź, czy wynik nie jest już zapisany na dysku. Szczegóły: `poradnik/2-geneteka.md`.
8. **Nowa wersja zamiast nadpisania.** Każda zmiana drzewa to nowy plik `data/drzewo-RRRR-MM-DD-vNN.json`. Nie przenumerowuj osób: skrypty i notatki odwołują się do stałych id.

## Mapa

| Ścieżka | Co to jest |
|---|---|
| `index.html` | Aplikacja (jeden plik, bez zależności i budowania). Opis: `docs/aplikacja.md` |
| `server.py` | Serwer aplikacji (biblioteka standardowa Pythona): logowanie, drzewa w `data/trees/`. Nie zmieniaj tych plików skryptami: zapisz nową wersję w `data/`, a użytkownik wczyta ją w aplikacji |
| `docs/format-danych.md` | Format JSON drzewa (v2) |
| `przyklad/pakiet.json` | Drzewo przykładowe bez osób żyjących; wzór uwag i źródeł |
| `data/` | Dane użytkownika (poza gitem). `data/pakiet.json` aplikacja wczytuje sama, gdy na serwerze nie ma jeszcze drzew |
| `narzedzia/geneteka/gq.py`, `harvest.py` | Zapytania do Geneteki |
| `narzedzia/tropiciel/` | Automatyczne szukanie przodków bez LLM |
| `narzedzia/drzewo.py` | Klasa `Drzewo`: `osoba()`, `zrodlo()`, `przypnij()`, `marriage()`, `uwaga()`, `bledy()`, `zapisz()` |
| `tools/` | Wydruki PDF i plakaty (reportlab), `anonimizuj.py` |
| `poradnik/` | Poradnik dla ludzi; reguły dopasowania osób w rozdziale 4 |

## Jak pracować

1. Wczytaj najnowszy plik drzewa z `data/`. Przed szukaniem przeczytaj `uwagi` osoby i jej bliskich: tam są wcześniejsze wyniki i luki.
2. Szukaj w Genetece (umiejętność `geneteka-kwerendy`). Zapisuj surowe wyniki w `data/geneteka-zbiory/`.
3. Dopisz ustalenia skryptem korzystającym z `narzedzia/drzewo.py` (umiejętność `drzewo-zasady`). `zapisz()` odmawia zapisu niespójnego drzewa.
4. Podsumuj użytkownikowi: co ustalono (z procentami), czego nie znaleziono, jaki dokument rozstrzygnie wątpliwości.

## Polecenia

Nie ma budowania, linta ani zestawu testów.

```bash
python3 narzedzia/drzewo.py data/drzewo.json              # spójność: wiszące odwołania, cykle, brakujące źródła
python3 narzedzia/drzewo.py                               # samosprawdzenie pomocnika
python3 narzedzia/tropiciel/tropiciel.py test             # samosprawdzenie Tropiciela (bez sieci)
python3 tools/anonimizuj.py test                          # samosprawdzenie anonimizacji

cd narzedzia/geneteka && python3 gq.py bdm=B ln=Kowalski fr=1850 to=1900   # klucze: fn, ln2, fn2, w, rid, exac
python3 server.py                                         # aplikacja z zapisem w data/trees/: http://localhost:8080
python3 server.py test                                    # samosprawdzenie serwera

python3 tools/make_pdf.py data/drzewo.json wynik.pdf <id_osoby>
python3 tools/anonimizuj.py data/drzewo.json data/publiczne.json [--poprawki data/poprawki.json]
```

Po zmianie `index.html` sprawdź w przeglądarce, że drzewo przykładowe się wczytuje i konsola nie pokazuje błędów.
