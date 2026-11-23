# 2. Geneteka

[Geneteka](https://geneteka.genealodzy.pl) to baza indeksów aktów urodzeń, małżeństw i zgonów z ksiąg parafialnych i USC, tworzona przez wolontariuszy Polskiego Towarzystwa Genealogicznego. Indeks to przepisane z aktu najważniejsze dane: rok, numer aktu, imiona, nazwiska, rodzice, parafia, często wieś i dokładna data.

Indeks nie jest aktem. Zawiera błędy odczytu i nie obejmuje wszystkich parafii ani lat. Traktuj go jak bardzo dobrą mapę, którą sprawdza się w terenie, czyli w skanie.

## Szukanie w przeglądarce

1. Wybierz województwo (dzisiejsze granice) i rodzaj aktu: urodzenia, małżeństwa, zgony.
2. Wpisz nazwisko, opcjonalnie imię i zakres lat.
3. Zawęź do parafii, jeśli ją znasz. Opcja parafii w pobliżu (15 km) jest bardzo przydatna: ludzie brali śluby i chrzcili dzieci także w sąsiednich parafiach.
4. Drugie nazwisko: przy ślubach to współmałżonek, przy urodzeniach i zgonach nazwisko matki.

### Zasady, które oszczędzają czas

- **Czytaj podpowiedzi.** Ikony przy wierszu pokazują po najechaniu myszą dokładną datę, wiek, „wdowiec po…”, numer domu, adnotacje z marginesu. To najcenniejsza część danych. W drzewie przykładowym adnotacja przy akcie urodzenia z 1915 r. podała, że ojciec dziecka był „synem Wojciecha i Antoniny”. Bez niej nie byłoby następnego pokolenia.
- **Szukaj całej rodziny, nie jednej osoby.** Dla pary rodziców pobierz wszystkie urodzenia ich dzieci, wszystkie śluby (także powtórne) i zgony, również zgony dzieci. Rodzeństwo rozstrzyga, która rodzina o tym samym nazwisku jest Twoja.
- **Formy żeńskie.** Wyszukiwanie dokładne nie łączy form Zakrocki i Zakrocka. Szukaj obu albo wyłącz dokładność.
- **Warianty pisowni.** Jamroz i Jamróz, Jakubski i Jakóbski, Zakrocki i Zakroczczyk. W starszych aktach pisownia jest płynna.
- **Sprawdź zasięg indeksu.** Dla każdej parafii Geneteka pokazuje, jakie lata są zindeksowane. Brak wyniku w latach, których indeks nie obejmuje, nic nie znaczy. Zapisz lukę w uwagach.
- **Nazwisko matki bywa błędne.** Ksiądz albo indeksujący mylili nazwiska. Głosuj: jeśli siedmioro dzieci ma matkę „Gąsior”, a jedno „Kotańska”, to jest pomyłka, a nie druga żona. Ale sprawdź, czy nie było drugiego ślubu.
- **Wiek w aktach zgonu jest przybliżony.** Potrafi być zawyżony o 5–11 lat. Służy do zawężenia lat, nie jako data urodzenia.

### Kolejność dla jednej osoby

1. Akt urodzenia: imię, nazwisko, rok ±3, parafia z okolicą. Daje rodziców.
2. Wszystkie urodzenia z tą parą rodziców. Daje rodzeństwo.
3. Zgony o tym nazwisku w tych latach. Wykrywa dzieci zmarłe wcześnie i powtórnie nadane imiona.
4. Ślub rodziców: zwykle rok lub dwa przed pierwszym dzieckiem, często w parafii panny młodej. Daje rodziców obojga i wiek.
5. Zgony rodziców. Potwierdzają tożsamość i ujawniają drugie małżeństwa.
6. Powtórz dla każdego z rodziców.

## Nie obciążaj serwisu

Geneteka jest darmowa i utrzymywana przez wolontariuszy. Przy zbyt wielu szybkich zapytaniach serwis zaczyna się bronić i zwraca fałszywe wiersze (na przykład nazwiska z zupełnie innego regionu w każdej odpowiedzi). To się zdarzyło w tym projekcie po serii kilkuset szybkich zapytań z przeglądarki.

Zasady przyjęte potem:

- jedno połączenie naraz, nigdy równolegle;
- przerwa co najmniej 1,2 s po każdym zapytaniu, nie więcej niż 20–30 zapytań na minutę;
- ponawianie z rosnącym odstępem (3, 5, 7… s), najwyżej 6 prób;
- zawężanie: jedno województwo, parafia z okolicą zamiast całego województwa (nazwisko Walczyk w całym świętokrzyskim to 3069 urodzeń i 62 strony, a w parafii Czarnca z okolicą 272 i 6 stron);
- zapis każdej odpowiedzi na dysk i korzystanie z kopii, zanim zapytasz ponownie;
- podejrzany wynik oznacza przerwę i zapytanie kontrolne o znany rekord;
- większe zbiory wieczorem lub w nocy.

Cały projekt (ponad 300 osób) kosztował serwis szacunkowo 1000–1500 zapytań w pięć dni. Po przejściu z przeglądarki na Tropiciela podobną gałąź (27 osób) dało się ustalić 30 zapytaniami.

## Narzędzia z konsoli

Wymagają Pythona 3 i programu `curl`. Uruchamiaj z katalogu `narzedzia/geneteka/`.

### gq.py: jedno zapytanie

```bash
python3 gq.py bdm=B ln=Zakrocka fn=Antonina fr=1880 to=1912
```

| Klucz | Znaczenie |
|---|---|
| `bdm` | `B` urodzenia, `S` śluby, `D` zgony |
| `ln`, `fn` | nazwisko i imię |
| `ln2`, `fn2` | drugi małżonek (śluby) albo matka (urodzenia, zgony) |
| `fr`, `to` | zakres lat |
| `w` | kod województwa, domyślnie `13sk` (świętokrzyskie). Inne: `05ld` łódzkie, `12sl` śląskie, `21uk` Ukraina. Kod swojego województwa znajdziesz w adresie strony wyników, parametr `w=` |
| `rid` | identyfikator parafii z adresu wyników |
| `exac` | `1` dokładna pisownia (domyślnie), `0` przybliżona |

Wynik to wiersze w postaci `komórki | … || podpowiedzi`. Ten format wklejaj bez zmian do treści źródła w drzewie.

`gq.py` sam stronicuje, robi przerwy 1,2 s i ponawia niepełne odpowiedzi.

### harvest.py: wszystkie akty dla nazwiska

```bash
python3 harvest.py Zakrocki,Zakrocka "Czarnca|Włoszczowa|Kurzelów"
```

Pobiera urodzenia, śluby i zgony z lat 1600–1921 i zostawia wiersze z podanych parafii. Wynik: `harvest/<Nazwisko>.json`. Nazwisko pobrane raz nie jest pobierane ponownie. Trzeci argument to kod województwa.

Z takim zbiorem na dysku resztę pracy (rodzeństwo, śluby, zgony, kolejne pokolenia) robisz lokalnie, bez dalszych zapytań.

### Tropiciel: szukanie automatyczne

`narzedzia/tropiciel/` to program, który dla podanych osób sam pobiera akty, dopasowuje rodziców, rodzeństwo, śluby i zgony, i zapisuje wynik jako drzewo do otwarcia w edytorze. Nie używa AI. Stosuje te same reguły pewności, zapisuje każdą odpowiedź w SQLite i ma dzienny limit zapytań. Opis w [narzedzia/tropiciel/README.md](../narzedzia/tropiciel/README.md).

Wynik Tropiciela to propozycja do przejrzenia, nie gotowe drzewo.

## Jak to działa technicznie

Dla osób, które chcą napisać własne narzędzie:

- Strona wyników: `https://geneteka.genealodzy.pl/index.php?op=gt&lang=pol&bdm=B&w=13sk&rid=B&search_lastname=…&search_name=…&search_lastname2=…&search_name2=…&from_date=…&to_date=…&exac=1`
- Dane tabeli przychodzą z `https://geneteka.genealodzy.pl/api/getAct.php` z tymi samymi parametrami oraz `draw=1&start=0&length=50`.
- Odpowiedź: JSON `{recordsTotal, recordsFiltered, data: [[komórki HTML], …]}`. Najwyżej 50 wierszy na zapytanie, stronicowanie przez `start=0, 50, 100…`.
- Bez nagłówków jak z przeglądarki serwis zwraca pustą albo uciętą listę. Potrzebne: `User-Agent`, `X-Requested-With: XMLHttpRequest`, `Accept: application/json`, `Referer` równy adresowi strony wyników z tymi samymi parametrami, oraz ciasteczka.
- Podpowiedzi siedzą w atrybutach `title` wewnątrz komórek HTML.

To nie jest oficjalne API. Może się zmienić bez zapowiedzi, więc tym bardziej korzystaj z niego oszczędnie.
