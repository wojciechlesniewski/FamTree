---
name: geneteka-kwerendy
description: Use when searching Polish parish/civil records in Geneteka (geneteka.genealodzy.pl) for a family tree — births, marriages, deaths, siblings, harvesting a surname around a parish.
---

# Kwerendy w Genetece

Narzędzia: `narzedzia/geneteka/gq.py` (pojedyncza kwerenda z pełnym stronicowaniem), `narzedzia/geneteka/harvest.py` (zbiór U/M/Z dla nazwisk z filtrem parafii), `narzedzia/tropiciel/` (automatyczne rozwijanie przodków z pamięcią SQLite). Opis dla ludzi: `poradnik/2-geneteka.md`.

## Zasady
1. API: `https://geneteka.genealodzy.pl/api/getAct.php` z parametrami wyszukiwarki + `draw,start,length`. Wymagane nagłówki przeglądarkowe (User-Agent, `X-Requested-With: XMLHttpRequest`, `Referer` = adres `index.php?…`) i cookies — inaczej dane są niepełne. `gq.py` to robi.
2. Uprzejmość: jedno połączenie, ≥1,2 s przerwy, ponawianie z rosnącym odstępem, ≤25 zapytań/min. Zapisuj wyniki do `data/geneteka-zbiory/` i korzystaj z nich, zanim zapytasz ponownie. Licz zapytania i podaj liczbę w podsumowaniu.
3. Zawężaj: parafia z okolicą zamiast całego województwa; zbiór nazwiska raz, potem dopasowanie lokalne.
4. Pobieraj WSZYSTKO dla rodziny: wszystkie urodzenia pary rodziców (rodzeństwo), wszystkie śluby (także wdowieństwa), zgony dorosłych i dzieci. Formy żeńskie nazwiska szukaj osobno (-ska/-cka) albo niedokładnie (`exac=0`).
5. Zawsze czytaj podpowiedzi (atrybut `title` w komórkach: dokładne daty, wiek, adnotacje, inne nazwiska) — `gq.rows()` dokleja je po `||`.
6. Kody: `bdm` B/S/D; `w` to kod województwa z adresu wyników (`13sk` świętokrzyskie, `05ld` łódzkie, `12sl` śląskie, `21uk` Ukraina); `rid` parafia; `exac=1` dokładnie.
7. Sprawdź zasięg lat indeksu parafii. Brak wyniku poza zasięgiem to luka indeksu, nie dowód — zapisz to w bloku „Badania…”.
8. Podejrzany wynik (np. nazwiska z innego regionu w każdej kwerendzie) = ochrona serwisu → przerwa i zapytanie kontrolne o znany rekord. Nie zapisuj takich wierszy.

## Przykład
```bash
cd narzedzia/geneteka
python3 gq.py bdm=B ln=Zakrocka fn=Antonina fr=1880 to=1912
python3 gq.py bdm=S ln=Zakrocki ln2=Gąsior fr=1890 to=1900
python3 harvest.py Kowalski,Kowalska "Parafia1|Parafia2"   # zapisuje harvest/<Nazwisko>.json
```
Wiersze wyniku (`komórki | … || podpowiedzi`) wklejaj 1:1 do `sources[].tresc`.
