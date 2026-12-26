# Format danych (wersja 2)

```jsonc
{
  "app": "drzewo-rodzinne", "version": 2,
  "id": "unikalny-id", "name": "Nazwa drzewa",
  "rootId": 1, "nextId": 124, "nextSrcId": 46,
  "persons": [{
    "id": 1, "imie": "", "nazwisko": "", "rodowe": "", "plec": "M|K|",
    "urData": "", "urMiejsce": "", "zgData": "", "zgMiejsce": "",
    "zam": "", "poch": "", "lrodz": "", "zawod": "", "uwagi": "",
    "ojciecId": null, "matkaId": null,
    "rodzenstwoOf": null,           // id osoby, której to rodzeństwo (karta obok)
    "zrodla": [{ "s": 3, "n": "co to źródło potwierdza", "p": 90 }]   // p = pewność 0–100 %
  }],
  "sources": [{
    "id": 3, "typ": "akt-ur|akt-sl|akt-zg|indeks|dokument|zdjecie|nagrobek|relacja|korespondencja|notatka|inne",
    "tytul": "", "data": "", "miejsce": "", "sygnatura": "", "archiwum": "", "url": "",
    "tresc": "surowe dane / transkrypcja 1:1",
    "uwagi": "", "dodano": "rrrr-mm-dd",
    "pliki": [{ "name": "skan.jpg", "mime": "image/jpeg", "data": "data:image/jpeg;base64,…" }]
  }],
  "marriages": [{                   // jeden wpis na ślub, wspólny dla pary
    "personId": 22, "spouseId": 23,  // małżonek z drzewa; null, gdy go w drzewie nie ma
    "spouseName": "",                // imię i nazwisko, gdy spouseId = null
    "date": "", "place": ""
  }]
}
```

- Kopia wielu drzew: `{"app":"drzewo-rodzinne","kind":"kolekcja","version":2,"trees":[…]}`.
- Pliki w wersji 1 (bez `sources`) są wczytywane i migrowane automatycznie; puste pola można pomijać.
- Dziecko osoby z rodzeństwa to zwykła osoba, która ma tę osobę w `ojciecId` albo `matkaId` i puste `rodzenstwoOf`.
- `marriages` można pominąć (starsze pliki go nie mają). Osoba może mieć wiele wpisów. Dowód (`akt-sl`) przypnij do osób w `zrodla`.
- Na serwerze (`data/trees/*.json`) załącznik ma puste `data` i pole `fileId`: nazwę pliku w `data/trees/files/`. Eksport z aplikacji ma skany w środku.
- Zasada: w polach osoby tylko fakty potwierdzone; hipotezy w `uwagi` z dopiskiem „do potwierdzenia”, a dowód jako źródło.


## Link z danymi
`<adres aplikacji>#d=<kod>` — `kod` to drzewo (format v2, bez `pliki` w źródłach, opcjonalnie z pustym `tresc`) zserializowane do JSON, skompresowane `deflate-raw` (CompressionStream) i zakodowane base64url bez dopełnienia. Aplikacja po starcie lub zmianie `#` dekoduje kod, pyta o dodanie drzewa i czyści adres. Gdy drzewo o tym `id` już istnieje, dodaje kopię z nowym `id`.
