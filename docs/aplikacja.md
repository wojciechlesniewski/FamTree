# Aplikacja „Drzewo rodzinne — edytor”

Jednoplikowa aplikacja przeglądarkowa (`index.html`, bez budowania i zależności) do prowadzenia drzewa genealogicznego od osoby wyjściowej w górę: najmłodsi na dole, rodzeństwo obok.

Dane są na Twoim serwerze, w katalogu `data/`. Nie trafiają nigdzie indziej, poza plikami i linkami, które sam wyślesz.

## Pierwsze kroki

1. Otwórz aplikację. Przy pierwszym uruchomieniu powstanie puste drzewo „Moje drzewo”.
2. Lista drzew u góry: „+ Nowe puste drzewo”. Jedno okno może trzymać wiele drzew.
3. Dodawanie osób: przyciski „+ ojciec”, „+ matka”, „+ rodz.” na karcie (w trybie zwartym w panelu osoby).
4. Dzieci rodzeństwa: przycisk „+ dziecko” na karcie brata lub siostry (dla dalszych pokoleń w panelu osoby). ▼ z liczbą na karcie rozwija dzieci tej osoby, „Dzieci rodzeństwa” na górnym pasku wszystkie naraz.
5. Kliknij kartę, żeby edytować dane, uwagi i przypięte źródła.
6. Śluby: w panelu osoby, sekcja „Śluby”. Drugi rodzic wspólnego dziecka jest tam od razu, wystarczy wpisać datę i miejsce; wpis jest wspólny dla obojga. Ślub z osobą spoza drzewa (kolejne małżeństwo, małżonek rodzeństwa) dodaje „+ dodaj ślub”.
7. Źródła: przycisk „Źródła” → nowe źródło → przypnij do osoby z opisem „co potwierdza” i procentem pewności.
8. Po pracy: „Eksport…” → „Całe drzewo — JSON”. Zapisz plik z datą.

## Funkcje

- **Osoby**: daty i miejsca urodzenia, ślubów (⚭) i śmierci, zamieszkanie, pochówek, liczba rodzeństwa, zawód, uwagi.
- **Biblioteka źródeł i dowodów**: akty, wiersze indeksów (Geneteka), skany i zdjęcia (osadzone w pliku JSON), relacje rodzinne. Każde źródło można przypiąć do wielu osób. Procent pewności widać na karcie.
- **Wiele drzew**: wybór, nowe, zmiana nazwy, duplikat, usuwanie.
- **Drzewo od dowolnej osoby**, także od rodzeństwa: wybrana osoba staje się korzeniem. Wynik jako plik JSON, link z danymi albo nowe drzewo.
- **Link z danymi**: drzewo skompresowane w części `#d=` adresu. Ta część adresu nie jest wysyłana na serwer. Bez załączników, opcjonalnie bez surowej treści źródeł.
- **Eksport**: JSON (jedno drzewo lub wszystkie), GEDCOM ze źródłami (MyHeritage, Ancestry, Gramps), podgląd tekstowy, obraz PNG.
- **Widok**: przesuwanie myszą, zoom (Ctrl/⌘ + kółko, na telefonie dwoma palcami), „Rodzeństwo” (pokaż lub ukryj), „Zwarty” (małe karty), ▲ na karcie zwija gałąź, „Dopasuj”.
- **Oznaczenia**: krótki zapis dalekich przodków (pra³dziadek) i numer przodka według Kekulégo.

## Uruchomienie

```bash
cp .env.example .env            # wpisz hasło (co najmniej 12 znaków)
docker compose up -d --build    # http://localhost:8080
```

- Przeglądarka zapyta o nazwę użytkownika i hasło. Nazwa może być dowolna, hasło to `APP_PASSWORD`.
- Port jest otwarty tylko na samym serwerze (`127.0.0.1`). O dostępie z innych urządzeń decyduje wpis `ports` w `docker-compose.yml`.
- Po zmianie `index.html` lub `server.py` uruchom ponownie z `--build`.

Drzewa są w katalogu `data/` obok plików aplikacji. Docker utworzy go przy pierwszym uruchomieniu.

Bez Dockera i hasła, z dostępem tylko z tego komputera: `python3 server.py`.

## Zapis na serwerze

- Zmiany zapisują się same po chwili. Inne otwarte urządzenia pobierają je w ciągu około 20 sekund.
- Gdy to samo drzewo zmienią naraz dwa urządzenia, aplikacja pyta, którą wersję zostawić. Druga nie ginie: zostaje jako kopia albo w historii.
- Gdy serwer nie odpowiada, aplikacja ponawia zapis. Nie zamykaj wtedy strony. Bez połączenia aplikacja się nie otworzy.

| Ścieżka | Co to jest |
|---|---|
| `data/trees/<id>.json` | aktualne drzewo |
| `data/trees/history/<id>/` | poprzednie wersje (najwyżej co 10 minut i przed usunięciem osób lub drzewa; ostatnie 200). Przywracanie: „Wczytaj…” |
| `data/trees/files/` | skany i zdjęcia, każdy raz. Nie są kasowane, bo mogą być potrzebne w historii |

Kopia zapasowa to kopia katalogu `data/`. Historia leży na tym samym dysku, więc jej nie zastępuje.

## Pierwsze dane

Gdy na serwerze nie ma jeszcze żadnego drzewa, aplikacja wczytuje `data/pakiet.json` (eksport drzewa lub wszystkich drzew), a jeśli go nie ma, tworzy puste drzewo. Ten sam plik można dodać później przyciskiem „Wczytaj plik z serwera” w oknie „Wczytaj…”.

## Publikacja bez osób żyjących

```bash
python3 tools/anonimizuj.py data/drzewo.json data/publiczne.json [--pokolenia 2] [--zmarli-od 4] [--poprawki data/poprawki.json]
```

Co robi:

- ukrywa osobę wyjściową i `--pokolenia` pokoleń nad nią (domyślnie rodziców i dziadków) razem z ich rodzeństwem;
- ukrywa każdego, dla kogo nie ma dowodu śmierci. Dowód to data zgonu, urodzenie ponad 100 lat temu albo pokolenie `--zmarli-od` i dalsze;
- ukryty przodek zostaje jako pusta karta „Osoba prywatna”, żeby gałęzie się nie rozsypały. Ukryte rodzeństwo znika, a dzieci rodzeństwa zawsze, chyba że wpiszesz je do `publiczne`;
- zostawia tylko źródła typu indeks i akt przypięte do osób widocznych. Usuwa wszystkie załączniki (skany często mają własne ograniczenia licencyjne);
- usuwa śluby, w których uczestniczy osoba ukryta lub usunięta. Nazwisko małżonka spoza drzewa zostawia tylko przy ślubie sprzed ponad 100 lat;
- wypisuje fragmenty tekstu zawierające słowa z listy `szukaj` do ręcznego przejrzenia.

Plik poprawek (trzymaj go w `data/`). `utnij` usuwa osobę razem z całą gałęzią jej przodków, na przykład rodzinę współmałżonka, która nie zgodziła się na publikację:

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
