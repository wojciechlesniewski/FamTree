"""Pomocnik do skryptów dopisujących ustalenia do drzewa (format v2, docs/format-danych.md).

    from drzewo import Drzewo
    t = Drzewo('dane/drzewo.json')
    s = t.zrodlo('Akt ur. 4/1899 — Antonina Zakrocka', '1899', 'Łachów, par. Czarnca', url, 'wiersz z Geneteki 1:1', 'interpretacja')
    o = t.osoba(imie='Andrzej', nazwisko='Zakrocki', plec='M')
    t.przypnij(o, s, 'ojciec wg aktu', 90); t.P[14]['ojciecId'] = o
    t.marriage(o, 15, '1896', 'Włoszczowa')          # małżonek: id osoby z drzewa albo tekst 'Imię Nazwisko'
    t.uwaga(14, 'Badania 2026-11-11: sprawdzono…, brak…, bo…, następny krok…')
    t.zapisz('dane/drzewo-2026-11-11-v2.json')      # zapis tylko wtedy, gdy drzewo jest spójne

python3 drzewo.py plik.json   -> sprawdza spójność istniejącego pliku
"""
import datetime, json, sys

POLA = ('imie', 'nazwisko', 'rodowe', 'plec', 'urData', 'urMiejsce', 'zgData', 'zgMiejsce', 'zam', 'poch', 'lrodz', 'zawod', 'uwagi')


class Drzewo:
    def __init__(self, plik=None):
        self.d = json.load(open(plik, encoding='utf-8')) if plik else {
            'app': 'drzewo-rodzinne', 'version': 2, 'id': 'drzewo', 'name': 'Drzewo', 'rootId': 1, 'nextId': 1, 'nextSrcId': 1, 'persons': [], 'sources': [], 'marriages': []}
        self.d.setdefault('marriages', [])
        self.P = {p['id']: p for p in self.d['persons']}
        self.dzis = datetime.date.today().isoformat()

    def osoba(self, **kw):
        i = self.d['nextId']; self.d['nextId'] += 1
        p = {'id': i, **{k: '' for k in POLA}, 'ojciecId': None, 'matkaId': None, 'rodzenstwoOf': None, 'zrodla': [], **kw}
        self.d['persons'].append(p); self.P[i] = p
        return i

    def zrodlo(self, tytul, data='', miejsce='', url='', tresc='', uwagi='', typ='indeks', archiwum='Geneteka'):
        i = self.d['nextSrcId']; self.d['nextSrcId'] += 1
        self.d['sources'].append(dict(id=i, typ=typ, tytul=tytul, data=data, miejsce=miejsce, sygnatura='', archiwum=archiwum,
                                      url=url, tresc=tresc, uwagi=uwagi, pliki=[], dodano=self.dzis))
        return i

    def przypnij(self, osoba, zrodlo, notatka, procent):
        self.P[osoba]['zrodla'].append({'s': zrodlo, 'n': notatka, 'p': procent})

    def marriage(self, person, spouse, date='', place=''):
        """One record per couple: do not add it again from the spouse's side."""
        in_tree = isinstance(spouse, int)
        self.d['marriages'].append({'personId': person, 'spouseId': spouse if in_tree else None,
                                    'spouseName': '' if in_tree else (spouse or ''), 'date': date, 'place': place})

    def uwaga(self, osoba, tekst):
        self.P[osoba]['uwagi'] = ((self.P[osoba].get('uwagi') or '') + '\n' + tekst).strip()

    def bledy(self):
        P, S = self.P, {s['id'] for s in self.d['sources']}
        b = [f"osoba {p['id']}: {k} wskazuje na brakującą osobę {p[k]}" for p in P.values()
             for k in ('ojciecId', 'matkaId', 'rodzenstwoOf') if p.get(k) is not None and p[k] not in P]
        b += [f"osoba {p['id']}: brak źródła {z['s']}" for p in P.values() for z in p['zrodla'] if z['s'] not in S]
        b += [f"ślub {n}: wskazuje na brakującą osobę {i}" for n, s in enumerate(self.d['marriages'], 1)
              for i in [s.get('personId')] + [m for m in [s.get('spouseId')] if m is not None] if i not in P]

        def cykl(i, droga=()):
            return i in droga or any(cykl(P[i][k], droga + (i,)) for k in ('ojciecId', 'matkaId') if P[i].get(k) in P)
        b += [f"osoba {i}: jest własnym przodkiem" for i in P if cykl(i)]
        if self.d['rootId'] not in P: b.append('rootId wskazuje na brakującą osobę')
        return b

    def zapisz(self, plik):
        b = self.bledy()
        if b: raise SystemExit('Drzewo niespójne, nie zapisano:\n' + '\n'.join(b))
        self.d['updated'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        json.dump(self.d, open(plik, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    if len(sys.argv) > 1:
        t = Drzewo(sys.argv[1]); b = t.bledy()
        print(f"{len(t.P)} osób, {len(t.d['sources'])} źródeł, błędy: {len(b)}"); print('\n'.join(b)); sys.exit(bool(b))
    t = Drzewo(); a = t.osoba(imie='A'); o = t.osoba(imie='B'); t.P[a]['ojciecId'] = o
    t.przypnij(a, t.zrodlo('test'), 'n', 90); assert t.bledy() == []
    t.marriage(o, 'Jan X', '1896'); t.marriage(o, a); assert t.bledy() == []
    t.marriage(o, 99); assert len(t.bledy()) == 1; t.d['marriages'].pop()
    t.P[o]['ojciecId'] = a; assert any('przodkiem' in x for x in t.bledy())
    t.P[o]['ojciecId'] = 99; t.P[a]['zrodla'].append({'s': 7}); assert len(t.bledy()) == 2
    print('test OK')
