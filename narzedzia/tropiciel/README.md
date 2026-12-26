# Tropiciel

Szuka przodków w Genetece i zapisuje wynik jako drzewo v2 (otwiera się w edytorze przez „Wczytaj…”).
Model LLM przygotowuje tylko `seed.json`. Wyszukiwanie, dopasowanie i budowę drzewa robi program, bez LLM.
Python 3, bez zależności.

```bash
python3 tropiciel.py szukaj ../../data/tropiciel/seed.json   # -> data/tropiciel/wynik-RRRR-MM-DD.json
python3 tropiciel.py licznik ../../data/tropiciel/seed.json  # zapytania do Geneteki na dzień
python3 tropiciel.py test                                     # samosprawdzenie bez sieci
```

Dane (seed, pamięć `tropiciel.sqlite`, wyniki) trzymaj w `data/tropiciel/`. Katalog `data/` jest w `.gitignore`, więc nie trafi do repozytorium.

## seed.json

Gotowy przykład bez komentarzy: `seed-przyklad.json`.

```json
{
  "region": "13sk",                 // kod województwa w Genetece
  "parafie": ["Czarnca"],           // nazwy dokładnie jak w liście parafii Geneteki
  "w_poblizu": true,                // + parafie w promieniu 15 km
  "pokolenia": 2,                   // ile pokoleń w górę od osób startowych
  "limit_dzienny": 300,
  "osoby": [{"imie": "Antonina", "nazwisko": "Zakrocka", "plec": "K", "ur": "ok. 1899"}]
}
```

Opcjonalnie dla osoby: `ojciec`, `matka`, `matka_rodowe`, a dla zamężnej kobiety `rodowe` (wtedy `nazwisko` to nazwisko po mężu).

## Jak oszczędza Genetekę

Serwer zwraca najwyżej 50 wierszy na zapytanie, więc liczba zapytań zależy od liczby wyników. Dlatego program:

- pyta o **parafię + 15 km** (`rid`, `near=1`), a nie o całe województwo. Walczyk w województwie: 3069 urodzeń (62 strony). Walczyk w Czarncy z okolicą: 272 (6 stron);
- szuka **niedokładnie**: jedno zapytanie obejmuje formy -ski i -ska, warianty pisowni i akty, w których nazwisko ma matka;
- pobiera nazwisko raz (U, M i Z), a potem **dopasowuje wszystko lokalnie**: osobę, rodzeństwo, ślub rodziców, zgony, kolejne pokolenie;
- zapisuje każdą stronę w SQLite. Ponowne uruchomienie (np. po zmianie reguł) nie wysyła żadnych zapytań;
- jedno połączenie, ≥3 s przerwy, limit dzienny, User-Agent z adresem projektu. Zatrzymuje się, gdy wyniki wyglądają na fałszywe (ochrona serwisu).

Próba 11.11.2026 (Antonina Zakrocka, 2 pokolenia): 30 zapytań, 1087 aktów, 27 osób. Tę samą rodzinę ustalano wcześniej ręcznie przez kilkaset zapytań.

## Reguły dopasowania

- Pewność wg zasad projektu: pola osoby ≥70%, 30–69% w `uwagi` jako „Do potwierdzenia (NN%)”, <30% pomijane. Każdy fakt ma źródło z wierszem z Geneteki 1:1.
- Nazwisko rodowe matki ustala **głosowanie**: akty wszystkich dzieci pary i ślub rodziców. Pojedynczy błąd indeksu (np. „Kotańska” zamiast „Gąsior”) trafia do uwag jako rozbieżność.
- Wiek z aktu zgonu: u dorosłych tolerancja 5 lat. U dzieci (`m. 10`, `d. 3`) wiek jest dokładny, więc rozbieżność wyklucza dopasowanie.
- Zgon dziecka pary bez aktu urodzenia staje się osobną kartą rodzeństwa.
- Brak aktu daje blok „Badania RRRR-MM-DD: sprawdzono…, brak…, bo…, następny krok…” z zasięgiem lat indeksu parafii.

Wynik to propozycja do przejrzenia, a nie gotowa wersja drzewa. Przejrzyj ją w edytorze i przenieś ustalenia do swojego drzewa (ręcznie albo skryptem z `narzedzia/drzewo.py`).
