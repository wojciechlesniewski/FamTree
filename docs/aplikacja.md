# Aplikacja „Drzewo rodzinne — edytor”

Jednoplikowa aplikacja przeglądarkowa (`index.html`, bez budowania i zależności) do prowadzenia drzewa genealogicznego od osoby wyjściowej w górę: najmłodsi na dole, rodzeństwo obok.

Dane nie opuszczają przeglądarki (poza plikami i linkami, które sam wyślesz). Nie ma serwera ani bazy. Kopią bezpieczeństwa jest eksport JSON.

## Pierwsze kroki

1. Otwórz aplikację. Przy pierwszym uruchomieniu wczyta się drzewo przykładowe.
2. Lista drzew u góry: „+ Nowe puste drzewo”. Jedno okno może trzymać wiele drzew.
3. Dodawanie osób: przyciski „+ ojciec”, „+ matka”, „+ rodz.” na karcie (w trybie zwartym w panelu osoby).
4. Kliknij kartę, żeby edytować dane, uwagi i przypięte źródła.
5. Śluby: w panelu osoby, sekcja „Śluby”. Drugi rodzic wspólnego dziecka jest tam od razu, wystarczy wpisać datę i miejsce; wpis jest wspólny dla obojga. Ślub z osobą spoza drzewa (kolejne małżeństwo, małżonek rodzeństwa) dodaje „+ dodaj ślub”.
6. Źródła: przycisk „Źródła” → nowe źródło → przypnij do osoby z opisem „co potwierdza” i procentem pewności.
7. Po pracy: „Eksport…” → „Całe drzewo — JSON”. Zapisz plik z datą.

## Funkcje

- **Osoby**: daty i miejsca urodzenia, ślubów (⚭) i śmierci, zamieszkanie, pochówek, liczba rodzeństwa, zawód, uwagi.
- **Biblioteka źródeł i dowodów**: akty, wiersze indeksów (Geneteka), skany i zdjęcia (osadzone w pliku JSON), relacje rodzinne. Każde źródło można przypiąć do wielu osób. Procent pewności widać na karcie.
- **Wiele drzew** w przeglądarce (IndexedDB): wybór, nowe, zmiana nazwy, duplikat, usuwanie.
- **Drzewo od dowolnej osoby**, także od rodzeństwa: wybrana osoba staje się korzeniem. Wynik jako plik JSON, link z danymi albo nowe drzewo.
- **Link z danymi**: drzewo skompresowane w części `#d=` adresu. Ta część adresu nie jest wysyłana na serwer. Bez załączników, opcjonalnie bez surowej treści źródeł.
- **Eksport**: JSON (jedno drzewo lub wszystkie), GEDCOM ze źródłami (MyHeritage, Ancestry, Gramps), podgląd tekstowy, obraz PNG.
- **Widok**: przesuwanie myszą, zoom (Ctrl/⌘ + kółko), „Rodzeństwo” (pokaż lub ukryj), „Zwarty” (małe karty), ▲ na karcie zwija gałąź, „Dopasuj”.
- **Oznaczenia**: krótki zapis dalekich przodków (pra³dziadek) i numer przodka według Kekulégo.

## Uruchomienie

- Online: GitHub Pages tego repozytorium.
- Z dysku: otwórz `index.html` w przeglądarce.
- Lokalny serwer (potrzebny do automatycznego wczytywania pliku z danymi):
  ```bash
  python3 -m http.server 8080   # http://localhost:8080
  ```

- Docker Compose (to samo bez Pythona, startuje też po restarcie Dockera):
  ```bash
  docker compose up -d --build   # http://localhost:8080
  PORT=9000 docker compose up -d # inny port
  docker compose down            # zatrzymanie
  ```
  Katalogi `dane/` i `przyklad/` są podpięte tylko do odczytu, więc nowy `dane/pakiet.json` wystarczy wgrać i odświeżyć stronę. Po zmianie `index.html` uruchom ponownie z `--build`. Aplikacja jest dostępna tylko z tego komputera (`127.0.0.1`), bo w `dane/` są prywatne dane rodziny.

Dane w IndexedDB są przypisane do adresu. Drzewo zapisane na `localhost` nie będzie widoczne pod innym adresem. Przenoś je eksportem i importem JSON.

## Plik z danymi obok aplikacji

Przy starcie aplikacja szuka kolejno:

1. `dane/pakiet.json`: Twoje dane (eksport drzewa lub wszystkich drzew). Katalog `dane/` jest w `.gitignore`.
2. `przyklad/pakiet.json`: drzewo przykładowe z repozytorium.

Znaleziony plik wczytuje się sam, a nowsza wersja pliku zastępuje starszą, o ile nie masz lokalnych zmian. W oknie „Wczytaj…” jest też przycisk „Wczytaj plik z serwera”.

## Własny hosting

To zwykły plik statyczny:

- **GitHub Pages, Netlify, Cloudflare Pages**: katalog publikacji `/`, bez komendy budowania.
- **Własny serwer**:
  ```bash
  docker build -t drzewo . && docker run -d -p 8080:80 --restart unless-stopped drzewo
  ```
  albo skopiuj `index.html` do katalogu nginx lub Apache.

Jeśli kładziesz na publicznym serwerze `dane/pakiet.json` z prawdziwymi danymi, każdy, kto zna adres, może go pobrać. Zabezpiecz serwer hasłem albo opublikuj wersję bez osób żyjących.

## Publikacja bez osób żyjących

```bash
python3 tools/anonimizuj.py dane/drzewo.json dane/publiczne.json [--pokolenia 2] [--zmarli-od 4] [--poprawki dane/poprawki.json]
```

Co robi:

- ukrywa osobę wyjściową i `--pokolenia` pokoleń nad nią (domyślnie rodziców i dziadków) razem z ich rodzeństwem;
- ukrywa każdego, dla kogo nie ma dowodu śmierci. Dowód to data zgonu, urodzenie ponad 100 lat temu albo pokolenie `--zmarli-od` i dalsze;
- ukryty przodek zostaje jako pusta karta „Osoba prywatna”, żeby gałęzie się nie rozsypały. Ukryte rodzeństwo znika;
- zostawia tylko źródła typu indeks i akt przypięte do osób widocznych. Usuwa wszystkie załączniki (skany często mają własne ograniczenia licencyjne);
- usuwa śluby, w których uczestniczy osoba ukryta lub usunięta. Nazwisko małżonka spoza drzewa zostawia tylko przy ślubie sprzed ponad 100 lat;
- wypisuje fragmenty tekstu zawierające słowa z listy `szukaj` do ręcznego przejrzenia.

Plik poprawek (trzymaj go w `dane/`). `utnij` usuwa osobę razem z całą gałęzią jej przodków, na przykład rodzinę współmałżonka, która nie zgodziła się na publikację:

```json
{
  "nazwa": "Nazwa drzewa publicznego",
  "prywatne": [12],
  "publiczne": [34],
  "utnij": [4],
  "zrodla_usun": [5],
  "zrodla_zostaw": [47],
  "uwagi_usun": [8],
  "zamien": [["\\(relacja Jana\\)", "(relacja rodzinna)"]],
  "szukaj": ["Jan", "mama", "ciocia", "tel\\."]
}
```

Skrypt nie zastąpi czytania. Uwagi przy zmarłych przodkach często wspominają żyjących („wg relacji…”, „prababka Anny”). Wpisz imiona żyjących krewnych do `szukaj`, popraw trafienia regułami `zamien` i uruchom ponownie, aż lista będzie czysta.

## Wydruki

Wymagają `pip install reportlab` i czcionek DejaVu.

```bash
python3 tools/make_pdf.py drzewo.json wynik.pdf <id_osoby>                          # gałąź przodków
python3 tools/plakat_szkolny.py drzewo.json katalog <id_osoby> [<id_rodzeństwa>]    # plakat 5 pokoleń, A3 i podgląd A4
python3 tools/drzewo_plakat.py drzewo.json katalog <id_osoby> [<id_rodzeństwa>]     # plakat w kształcie drzewa z miejscami na zdjęcia
```

## Format danych

[format-danych.md](format-danych.md)
