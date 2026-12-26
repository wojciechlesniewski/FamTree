# 5. Praca z Claude

Drzewo przykładowe powstało we współpracy z Claude (asystent AI firmy Anthropic): najpierw w rozmowie na claude.ai, potem w Claude Code w konsoli. Ten rozdział opisuje, jak ustawić taką pracę, żeby wynik był rzetelny.

## Do czego AI się nadaje, a do czego nie

| Dobrze | Źle |
|---|---|
| Odczyt zdjęć dokumentów, nagrobków, odręcznych notatek | Pamiętanie faktów „z głowy”: bez źródła model potrafi zmyślić akt, którego nie ma |
| Odczyt i tłumaczenie aktów rosyjskich i łacińskich ze skanu | Rozstrzyganie między dwoma kandydatami bez dodatkowego dokumentu |
| Systematyczne przeszukiwanie indeksów według reguł | Wiedza o Twojej rodzinie: tę masz Ty i Twoi krewni |
| Wykrywanie sprzeczności (wiek, powtórne imiona, drugie małżeństwa) | Dostęp do USC i ksiąg niezindeksowanych |
| Prowadzenie notatek: co sprawdzono, czego brak, co dalej | |

Najważniejsza zasada: **AI proponuje, człowiek zatwierdza.** Każda propozycja ma mieć dowód, który możesz sam otworzyć i sprawdzić.

## Zasady, które trzeba narzucić

Bez nich asystent chętnie wypełni luki prawdopodobnymi danymi. Te zasady są zapisane w pliku `CLAUDE.md` w tym repozytorium i Claude Code czyta je przy starcie:

1. **Pewność.** Każde ustalenie ma procent. Do pól osoby tylko 70% i więcej. Od 30 do 69% tylko do uwag jako „do potwierdzenia (NN%)”. Poniżej 30% nic.
2. **Luki.** Każda luka dostaje blok „Badania RRRR-MM-DD: sprawdzono…, brak…, bo…, następny krok…”.
3. **Surowe dowody.** Wiersze z Geneteki 1:1 razem z podpowiedziami, skan jako załącznik, źródło przypięte do osoby z notatką i procentem.
4. **Pełne dane.** Dla każdej osoby rodzeństwo, wszystkie małżeństwa, zgony (także dzieci).
5. **Nie zmyślaj.** Przypuszczenie musi opierać się na czymś, co da się sprawdzić. Hipotezy oznaczone jako hipotezy.
6. **Pytaj, zamiast zgadywać.** Gdy notatka rodzinna jest dwuznaczna, pytanie do człowieka zajmuje minutę, a błędne założenie psuje całą gałąź.
7. **Uprzejmość wobec serwisów.** Przerwy między zapytaniami, pamięć wyników, limit dzienny.

## Claude Code w konsoli

```bash
git clone https://github.com/mwalczykpl/drzewo-rodzinne
cd drzewo-rodzinne
mkdir dane            # tu trzymasz swoje drzewo; katalog jest w .gitignore
claude
```

Claude Code wczyta `CLAUDE.md` i dwie umiejętności z `.claude/skills/`:

| Umiejętność | Kiedy się włącza | Co zawiera |
|---|---|---|
| `geneteka-kwerendy` | Przy szukaniu w Genetece | Jak pytać, nagłówki, limity, kody, czytanie podpowiedzi, rozpoznawanie fałszywych wyników |
| `drzewo-zasady` | Przy dopisywaniu osób, źródeł i uwag | Progi pewności, bloki „Badania…”, surowe dowody, walidacja, wersjonowanie plików |

Umiejętność to zwykły plik `SKILL.md` z opisem, kiedy jej użyć, i z instrukcją. Możesz je edytować: dopisać swoje parafie, kody województw, własne reguły.

### Przykładowe polecenia

- „Mam odpis aktu zgonu dziadka (zdjęcie w `data/skany/odpis.jpg`). Odczytaj go, załóż drzewo w `data/drzewo.json` i dopisz dziadka ze źródłem.”
- „Rozwiń przodków osoby 14. Najpierw sprawdź uwagi przy niej, potem pobierz rodzeństwo, ślub rodziców i zgony.”
- „Pobierz wszystkie akty nazwisk Zakrocki i Zakrocka z parafii Czarnca i okolicy, zapisz zbiór i pokaż rodziny, które z niego wynikają.”
- „Przejrzyj drzewo i wypisz osoby, które mają rodziców wpisanych z pewnością poniżej 85%. Co mogłoby je potwierdzić?”
- „Oto skan aktu po rosyjsku. Zrób odpis 1:1 i tłumaczenie, niepewne miejsca oznacz `[?]`.”
- „Wczytaj eksport z aplikacji z `~/Downloads/…json`, porównaj z `data/drzewo.json` i zapisz nową wersję.”

### Jak Claude zapisuje ustalenia

Każda sesja kończy się nową wersją pliku (`data/drzewo-RRRR-MM-DD-vNN.json`), nigdy nadpisaniem starej. Zmiany wprowadza krótki skrypt korzystający z `narzedzia/drzewo.py`:

```python
from drzewo import Drzewo
t = Drzewo('data/drzewo-2026-11-10-v3.json')
s = t.zrodlo('Akt ur. 76/1868 — Andrzej Zakrocki', '1868', 'Łachów, par. Czarnca', url,
             '1868 | 76 | Andrzej | Zakrocki | Ignacy | Małgorzata | Czernik | Czarnca | Łachów || Data urodzenia: 18.11.1868 r.',
             'Jedyny Andrzej Zakrocki w parafii w latach 1860–1875.')
ojciec = t.osoba(imie='Ignacy', nazwisko='Zakrocki', plec='M')
t.P[15]['ojciecId'] = ojciec
t.przypnij(15, s, 'ur. 18.11.1868, s. Ignacego i Małgorzaty', 95)
t.zapisz('data/drzewo-2026-11-11-v4.json')    # odmówi zapisu, gdy drzewo jest niespójne
```

Skrypt zostaje jako zapis tego, co i dlaczego zmieniono. Plik otwierasz w aplikacji przez „Wczytaj…”.

## Claude w przeglądarce (claude.ai)

Bez konsoli też się da:

1. Załóż projekt i wklej do instrukcji projektu zasady z `CLAUDE.md`.
2. Wgraj zdjęcia dokumentów i eksport drzewa z aplikacji (JSON).
3. Proś o odczyt dokumentów, analizę sprzeczności, listę pytań do rodziny, plan poszukiwań.
4. Wyniki wyszukiwania z Geneteki wklejaj jako tekst, razem z podpowiedziami.

Asystent w przeglądarce nie odpyta Geneteki tak wygodnie jak skrypt, ale do odczytu dokumentów i rozumowania wystarczy.

## Czego nauczyła ta praca

- **Jedno pytanie do człowieka zamiast zgadywania.** W notatkach rodzinnych to samo imię pojawiało się w dwóch miejscach. Założenie, że to dwie osoby, było błędne. Wyjaśniło to jedno pytanie.
- **Pełny zbiór zamiast pojedynczych zapytań.** Błąd z dwiema Genowefami ([rozdział 4](4-pewnosc-i-pulapki.md#powtórnie-nadane-imię)) wziął się z szukania jednej osoby zamiast całej rodziny.
- **Program bez AI bywa lepszy.** Tropiciel ustalił 30 zapytaniami to, co w rozmowie zajęło kilkaset, i przy okazji wykrył dwóch różnych Stanisławów, których człowiek i model uznali za jedną osobę.
- **Notatki badawcze osobno od opowieści.** Jeśli piszesz historię rodziny dla bliskich, trzymaj przypuszczenia użyte w opowieści na osobnej liście „do potwierdzenia albo usunięcia”.
- **Model nie pamięta poprzedniej sesji.** Wszystko, co ma przetrwać, musi być w pliku: w drzewie, w uwagach, w notatkach do dalszych poszukiwań.
