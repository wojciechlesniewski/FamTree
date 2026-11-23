# Drzewo rodzinne: edytor, narzędzia i poradnik szukania przodków

W pięć dni, zaczynając od kilku kartek z notatkami i dwóch odpisów aktów zgonu, udało się zbudować drzewo ponad 300 osób sięgające początku XVIII wieku. To repozytorium zawiera wszystko, co do tego posłużyło:

- **aplikację** do prowadzenia drzewa (jeden plik `index.html`, bez instalacji i bez serwera),
- **poradnik**: od czego zacząć, jak szukać w Genetece i w archiwach, jak oceniać pewność ustaleń,
- **narzędzia** do odpytywania Geneteki z konsoli,
- **umiejętności (skills) i zasady dla Claude Code**, żeby asystent AI szukał rzetelnie i niczego nie zmyślał,
- **drzewo przykładowe**: prawdziwy wynik takiej pracy, bez osób żyjących.

## Zobacz przykład

**[Otwórz aplikację z drzewem przykładowym](https://mwalczykpl.github.io/drzewo-rodzinne/)**

Drzewo przykładowe (`przyklad/pakiet.json`) ma 242 osoby i 95 źródeł, a najstarsza data w nim to 1723 r. Obejmuje okolice Włoszczowy (parafie Czarnca, Kluczewsko, Kurzelów, Łopuszno). Osoby żyjące są ukryte jako puste karty „Osoba prywatna”, a skany dokumentów usunięte. Kliknij dowolną osobę, żeby zobaczyć:

- przypięte źródła z surowymi wierszami indeksu i procentem pewności,
- uwagi z blokami „Badania RRRR-MM-DD: sprawdzono…, brak…, następny krok…” przy każdej luce,
- hipotezy opisane jako hipotezy („do potwierdzenia (60%)”).

Aplikacja działa w całości w przeglądarce. Twoje dane nie trafiają na żaden serwer.

## Zacznij własne drzewo

1. Otwórz aplikację (link wyżej albo pobierz repozytorium i otwórz `index.html`).
2. Na liście drzew wybierz „+ Nowe puste drzewo”. Wpisz siebie, rodziców i dziadków.
3. Przeczytaj [poradnik/1-od-czego-zaczac.md](poradnik/1-od-czego-zaczac.md): co zebrać od rodziny, zanim usiądziesz do internetu.
4. Po każdej sesji: „Eksport…” → „Całe drzewo — JSON”. Przeglądarka nie jest kopią zapasową.

## Poradnik

| Rozdział | O czym |
|---|---|
| [1. Od czego zacząć](poradnik/1-od-czego-zaczac.md) | Minimum informacji, pytania do rodziny, kolejność szukania |
| [2. Geneteka](poradnik/2-geneteka.md) | Jak szukać w indeksach, co kryją podpowiedzi, jak nie obciążać serwisu, narzędzia z konsoli |
| [3. Inne źródła](poradnik/3-inne-zrodla.md) | USC, skany metryk, archiwa, Kresy, nagrobki, język aktów |
| [4. Pewność i pułapki](poradnik/4-pewnosc-i-pulapki.md) | Skala pewności, reguły dopasowania osób, typowe błędy na prawdziwych przykładach |
| [5. Praca z Claude](poradnik/5-praca-z-claude.md) | Jak prowadzić poszukiwania z asystentem AI: zasady, skills, przykładowe polecenia |
| [6. Studium przypadku](poradnik/6-studium-przypadku.md) | Od odpisu aktu zgonu z 2012 r. do ślubu z 1780 r., krok po kroku |

## Co jest w repozytorium

| Ścieżka | Co to jest |
|---|---|
| `index.html` | Aplikacja „Drzewo rodzinne — edytor”. Opis: [docs/aplikacja.md](docs/aplikacja.md) |
| `docs/format-danych.md` | Format pliku JSON drzewa |
| `przyklad/pakiet.json` | Drzewo przykładowe (aplikacja wczytuje je sama, gdy nie ma własnych danych) |
| `poradnik/` | Poradnik szukania przodków |
| `narzedzia/geneteka/` | `gq.py`: zapytanie do Geneteki z konsoli; `harvest.py`: wszystkie akty dla nazwiska |
| `narzedzia/tropiciel/` | Tropiciel: automatyczne szukanie przodków w Genetece, bez AI |
| `narzedzia/drzewo.py` | Pomocnik do skryptów dopisujących osoby i źródła, ze sprawdzaniem spójności |
| `tools/` | Wydruki PDF, plakaty A3, `anonimizuj.py` (wersja drzewa do publikacji) |
| `CLAUDE.md`, `.claude/skills/` | Zasady i umiejętności dla Claude Code |

Narzędzia wymagają tylko Pythona 3 (wydruki PDF dodatkowo `reportlab`).

## Prywatność

- Własne dane trzymaj w katalogu `dane/`. Jest w `.gitignore`, tak samo jak wszystkie pliki `*.json`, skany i PDF.
- Zanim pokażesz komuś drzewo publicznie, usuń z niego osoby żyjące:
  ```bash
  python3 tools/anonimizuj.py dane/drzewo.json dane/publiczne.json
  ```
  Skrypt ukrywa osobę wyjściową, jej rodziców i dziadków oraz każdego, kto może żyć, usuwa skany i wypisuje fragmenty tekstu do ręcznego przejrzenia. Opis w [docs/aplikacja.md](docs/aplikacja.md#publikacja-bez-osób-żyjących).
- Dane osób zmarłych nie podlegają RODO, ale w uwagach często pojawiają się żyjący krewni („wg relacji cioci…”). Przeczytaj wynik przed publikacją.

## Podziękowania

Indeksy, z których powstało drzewo przykładowe, stworzyli wolontariusze [Geneteki](https://geneteka.genealodzy.pl) i Polskiego Towarzystwa Genealogicznego. Jeśli te narzędzia Ci pomogą, rozważ wsparcie PTG darowizną albo własnym indeksowaniem. I odpytuj serwis spokojnie: [zasady są tutaj](poradnik/2-geneteka.md#nie-obciążaj-serwisu).

## Licencja

Kod: MIT (plik `LICENSE`). Poradnik i drzewo przykładowe: CC BY 4.0.
