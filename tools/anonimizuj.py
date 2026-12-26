#!/usr/bin/env python3
"""Wersja drzewa do publikacji: osoby żyjące (lub mogące żyć) znikają, zostają dalsi przodkowie.

python3 tools/anonimizuj.py drzewo.json publiczne.json [--pokolenia 2] [--zmarli-od 4] [--poprawki poprawki.json]

Zasady:
- osoba jest PRYWATNA, gdy leży w pokoleniach 0..--pokolenia od osoby wyjściowej (ona, rodzice, dziadkowie
  i ich rodzeństwo) albo gdy nie ma dowodu, że nie żyje. Dowód: data zgonu, urodzenie ponad 100 lat temu
  albo pokolenie >= --zmarli-od;
- prywatny przodek zostaje jako pusta karta „Osoba prywatna” (żeby gałęzie się nie rozsypały),
  prywatne rodzeństwo jest usuwane, a dzieci rodzeństwa zawsze (chyba że są na liście "publiczne");
- zostają tylko źródła przypięte do osób publicznych, typu indeks/akt (inne typy: tylko z listy "zrodla_zostaw");
  załączniki (skany, zdjęcia) są zawsze usuwane;
- ślub zostaje tylko, gdy wszystkie jego osoby z drzewa są publiczne; nazwisko małżonka spoza drzewa
  zostaje tylko przy ślubie sprzed ponad 100 lat;
- na końcu wypisuje fragmenty tekstu ze słowami z listy "szukaj" — przejrzyj je ręcznie przed publikacją.

poprawki.json (opcjonalny, trzymaj go poza repozytorium):
{"nazwa": "...", "prywatne": [id], "publiczne": [id], "utnij": [id osoby usuwanej z całą gałęzią przodków], "zrodla_usun": [id], "zrodla_zostaw": [id],
 "zamien": [["wyrażenie regularne", "tekst"]], "uwagi_usun": [id osoby], "szukaj": ["Imię", "mama"]}
"""
import argparse, datetime, json, re

PUSTE = ('urData', 'urMiejsce', 'zgData', 'zgMiejsce', 'zam', 'poch', 'lrodz', 'zawod', 'uwagi', 'rodowe')


def rok(s):
    m = re.search(r'\b(1[5-9]\d\d|20\d\d)\b', s or '')
    return int(m.group(1)) if m else None


def anonimizuj(d, pokolenia=2, zmarli_od=4, pop=None, dzis=None):
    pop = pop or {}
    dzis = dzis or datetime.date.today().year
    P = {p['id']: p for p in d['persons']}
    gen = {}

    def idz(i, g):
        if i in P and g < gen.get(i, 999):
            gen[i] = g
            idz(P[i].get('ojciecId'), g + 1); idz(P[i].get('matkaId'), g + 1)
    idz(d['rootId'], 0)

    def prywatna(p):
        if p['id'] in pop.get('publiczne', []): return False
        if p['id'] in pop.get('prywatne', []): return True
        g = gen.get(p['id'], gen.get(p.get('rodzenstwoOf')))
        if g is None or g <= pokolenia: return True   # poza drzewem przodków = nie wiemy, więc prywatna
        ur = rok(p.get('urData'))
        return not (p.get('zgData') or (ur and ur <= dzis - 100) or g >= zmarli_od)

    priv = {i for i, p in P.items() if prywatna(p)}
    wyciete = set()                                   # "utnij": osoba z całą gałęzią przodków i ich rodzeństwem

    def tnij(i):
        if i in P and i not in wyciete:
            wyciete.add(i); tnij(P[i].get('ojciecId')); tnij(P[i].get('matkaId'))
    for i in pop.get('utnij', []): tnij(i)
    wyciete |= {i for i, p in P.items() if p.get('rodzenstwoOf') in wyciete}
    osoby = []
    for p in d['persons']:
        if p['id'] in wyciete: continue
        p = dict(p)
        for k in ('ojciecId', 'matkaId'):
            if p.get(k) in wyciete: p[k] = None
        if p['id'] in priv:
            if p.get('rodzenstwoOf') is not None or p['id'] not in gen: continue   # siblings and their descendants
            p.update({k: '' for k in PUSTE}, imie='Osoba prywatna', nazwisko='', zrodla=[])
        if p['id'] in pop.get('uwagi_usun', []): p['uwagi'] = ''
        osoby.append(p)

    zostali = {p['id'] for p in osoby}
    for p in osoby:
        for k in ('ojciecId', 'matkaId'):
            if p.get(k) not in zostali: p[k] = None

    uzyte = {z['s'] for p in osoby for z in p['zrodla']}
    zrodla = []
    for s in d['sources']:
        typowe = str(s.get('typ', '')).startswith(('indeks', 'akt')) or s['id'] in pop.get('zrodla_zostaw', [])
        if s['id'] in uzyte and typowe and s['id'] not in pop.get('zrodla_usun', []):
            zrodla.append({**s, 'pliki': []})
    zost = {s['id'] for s in zrodla}
    for p in osoby: p['zrodla'] = [z for z in p['zrodla'] if z['s'] in zost]

    public_ids = {p['id'] for p in osoby} - priv
    marriages = []
    for s in d.get('marriages', []):
        if s.get('personId') not in public_ids or (s.get('spouseId') is not None and s['spouseId'] not in public_ids): continue
        year = rok(s.get('date'))
        marriages.append(s if year and year <= dzis - 100 else {**s, 'spouseName': ''})

    out = {**d, 'persons': osoby, 'sources': zrodla, 'marriages': marriages, 'id': 'przyklad-publiczny',
           'name': pop.get('nazwa', 'Drzewo przykładowe (bez osób żyjących)')}
    txt = json.dumps(out, ensure_ascii=False)
    for wz, na in pop.get('zamien', []): txt = re.sub(wz, na, txt)
    out = json.loads(txt)
    return out, len(priv)


def trafienia(out, slowa):
    if not slowa: return []
    wz = re.compile('|'.join(slowa))
    hits = []
    for kto, rekordy in (('osoba', out['persons']), ('źródło', out['sources'])):
        for r in rekordy:
            t = json.dumps(r, ensure_ascii=False)
            hits += [f"{kto} {r['id']}: …{t[max(0, m.start() - 70):m.end() + 70]}…" for m in wz.finditer(t)]
    return hits


def test():
    P = lambda i, **k: dict({'id': i, 'imie': f'I{i}', 'nazwisko': 'N', 'ojciecId': None, 'matkaId': None,
                             'rodzenstwoOf': None, 'zrodla': [], **{x: '' for x in PUSTE}}, **k)
    d = {'rootId': 1, 'persons': [
        P(1, ojciecId=2), P(2, ojciecId=3), P(3, ojciecId=4, uwagi='tajne'), P(9, rodzenstwoOf=3),
        P(4, ojciecId=5, zgData='2001', zrodla=[{'s': 1}, {'s': 2}]), P(8, rodzenstwoOf=4), P(7, rodzenstwoOf=4, urData='1901'),
        P(5, zrodla=[{'s': 1}]), P(10, ojciecId=7, uwagi='tajne'), P(11, ojciecId=10, zgData='1950')],
        'sources': [{'id': 1, 'typ': 'indeks', 'pliki': [{'data': 'x'}]}, {'id': 2, 'typ': 'relacja'}, {'id': 3, 'typ': 'indeks'}],
        'marriages': [{'personId': 1, 'spouseId': None, 'spouseName': 'tajne', 'date': '1900'}, {'personId': 4, 'spouseId': 3, 'date': '1950'},
                      {'personId': 4, 'spouseId': None, 'spouseName': 'tajne', 'date': '1960'}, {'personId': 4, 'spouseId': 5, 'date': '1890'},
                      {'personId': 5, 'spouseId': None, 'spouseName': 'Jawna', 'date': '1880'}]}
    o, n = anonimizuj(d, dzis=2026)
    Q = {p['id']: p for p in o['persons']}
    assert set(Q) == {1, 2, 3, 4, 7, 5}, set(Q)             # 9 i 8: rodzeństwo bez dowodu zgonu znika
    assert Q[3]['imie'] == 'Osoba prywatna' and Q[3]['uwagi'] == '' and Q[3]['ojciecId'] == 4
    assert Q[4]['imie'] == 'I4' and Q[4]['zrodla'] == [{'s': 1}]   # relacja (2) odpada
    assert [s['id'] for s in o['sources']] == [1] and o['sources'][0]['pliki'] == []
    assert 'tajne' not in json.dumps(o)
    assert [(s['date'], s.get('spouseName')) for s in o['marriages']] == [('1960', ''), ('1890', None), ('1880', 'Jawna')], o['marriages']
    o, n = anonimizuj(d, pop={'utnij': [4]}, dzis=2026)
    assert {p['id'] for p in o['persons']} == {1, 2, 3} and o['persons'][2]['ojciecId'] is None and o['sources'] == [] and o['marriages'] == []
    print('test OK')


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['test']: test(); sys.exit()
    a = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    a.add_argument('wejscie'); a.add_argument('wyjscie')
    a.add_argument('--pokolenia', type=int, default=2); a.add_argument('--zmarli-od', type=int, default=4)
    a.add_argument('--poprawki')
    a = a.parse_args()
    pop = json.load(open(a.poprawki, encoding='utf-8')) if a.poprawki else {}
    out, n = anonimizuj(json.load(open(a.wejscie, encoding='utf-8')), a.pokolenia, a.zmarli_od, pop)
    json.dump(out, open(a.wyjscie, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print(f"osoby: {len(out['persons'])} (ukryto lub usunięto {n}), źródła: {len(out['sources'])}")
    for h in trafienia(out, pop.get('szukaj')): print('SPRAWDŹ', h)
