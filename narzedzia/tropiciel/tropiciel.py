#!/usr/bin/env python3
"""Tropiciel: samodzielnie szuka przodków w Genetece i zapisuje drzewo w formacie v2 edytora.

Model LLM (albo człowiek) przygotowuje tylko plik startowy (seed.json). Resztę robi ten program:
pobiera indeksy U/M/Z dla nazwisk, dopasowuje akty lokalnie i schodzi pokolenie w górę.

  python3 tropiciel.py szukaj seed.json [wynik.json]
  python3 tropiciel.py licznik seed.json      # ile zapytań poszło do Geneteki
  python3 tropiciel.py test                   # samosprawdzenie bez sieci

Oszczędzanie Geneteki:
  - zapytanie o parafię (rid) + okolicę 15 km (near=1), a nie o całe województwo (ok. 10x mniej stron),
  - wyszukiwanie niedokładne (bez exac): -ski/-ska, warianty i nazwisko matki w jednym zapytaniu,
  - każda strona zapisana w SQLite; drugi raz to samo zapytanie nie idzie do serwisu,
  - jedno połączenie, >= 3 s przerwy, limit dzienny, uczciwy User-Agent, stop przy podejrzanych wynikach.
"""
import json, re, difflib, sqlite3, sys, time, html, unicodedata, datetime, os, urllib.request, urllib.parse, urllib.error

UA = 'drzewo-rodzinne-tropiciel/0.1 (+https://github.com/mwalczykpl/drzewo-rodzinne)'
BASE = 'https://geneteka.genealodzy.pl/'
PRZERWA = 3.0          # s między zapytaniami (<= 20/min)
STRON_MAX = 40         # maks. stron (po 50 wierszy, tyle daje serwer) na jedno nazwisko/typ/parafię
DZIS = datetime.date.today().isoformat()


class Limit(Exception): pass
class Podejrzane(Exception): pass


# ---------------- normalizacja ----------------
def bez_ogonkow(s):
    s = (s or '').lower().replace('ł', 'l')
    return ''.join(c for c in unicodedata.normalize('NFD', s) if unicodedata.category(c) != 'Mn')

def klucz(nazwisko):
    """Wspólny klucz dla form męskich, żeńskich i 'ówna'."""
    k = bez_ogonkow(nazwisko.split()[0] if nazwisko and nazwisko.split() else '')
    for a, b in (('dzka', 'dzki'), ('cka', 'cki'), ('ska', 'ski'), ('owna', ''), ('anka', '')):
        if k.endswith(a) and len(k) > len(a) + 2: return k[:-len(a)] + b
    return k

def nazw_eq(a, b):
    """Nazwiska rodowe: ten sam klucz albo drobna różnica pisowni (Januszewska/Januszowska, Czernik/Czernich)."""
    ka, kb = klucz(a), klucz(b)
    return bool(ka) and (ka == kb or difflib.SequenceMatcher(None, ka, kb).ratio() >= 0.8)

def imie_eq(a, b):
    f = lambda x: bez_ogonkow((x or '').split()[0] if (x or '').split() else '').replace('y', 'i')
    return bool(f(a)) and f(a) == f(b)

def forma(nazwisko, plec):
    for m, k in (('dzki', 'dzka'), ('cki', 'cka'), ('ski', 'ska')):
        if plec == 'K' and nazwisko.endswith(m): return nazwisko[:-len(m)] + k
        if plec == 'M' and nazwisko.endswith(k): return nazwisko[:-len(k)] + m
    return nazwisko

def rok_z(s):
    """'1899' / '17.01.1899' / 'ok. 1878' -> (rok, tolerancja)."""
    m = re.search(r'(\d{4})', s or '')
    if not m: return None, None
    return int(m.group(1)), (3 if 'ok' in s else 1)


# ---------------- uprzejmy klient z pamięcią ----------------
class Klient:
    def __init__(self, baza, limit_dzienny):
        self.db = sqlite3.connect(baza)
        self.db.execute('create table if not exists cache(url text primary key, ts text, body text)')
        self.db.execute('create table if not exists log(ts text, url text, status text)')
        self.limit = limit_dzienny
        self.ostatnie = 0.0

    def dzis(self):
        return self.db.execute("select count(*) from log where ts like ?", (DZIS + '%',)).fetchone()[0]

    def get(self, url, ref=None, ajax=False):
        r = self.db.execute('select body from cache where url=?', (url,)).fetchone()
        if r: return r[0]
        if self.dzis() >= self.limit: raise Limit(f'limit dzienny {self.limit} zapytań')
        h = {'User-Agent': UA}
        if ajax: h.update({'X-Requested-With': 'XMLHttpRequest', 'Referer': ref, 'Accept': 'application/json'})
        for proba in range(4):
            time.sleep(max(0, self.ostatnie + PRZERWA - time.time()))
            self.ostatnie = time.time()
            try:
                body = urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60).read().decode('utf-8', 'replace')
                if ajax: json.loads(body)
                self._log(url, 'ok'); break
            except (urllib.error.URLError, ValueError, TimeoutError) as e:
                self._log(url, f'błąd: {e}')
                time.sleep(30 * 2 ** proba)
        else:
            raise Podejrzane(f'serwis nie odpowiada poprawnie: {url}')
        self.db.execute('insert or replace into cache values(?,?,?)', (url, datetime.datetime.now().isoformat(), body))
        self.db.commit()
        return body

    def _log(self, url, st):
        self.db.execute('insert into log values(?,?,?)', (datetime.datetime.now().isoformat(), url, st)); self.db.commit()


# ---------------- Geneteka ----------------
def parafie(klient, region):
    """{nazwa: {'B': rid, 'S': rid, 'D': rid, 'lata': '(U ..., M ..., Z ...)'}} z formularza wyszukiwarki."""
    h = klient.get(BASE + 'index.php?' + urllib.parse.urlencode({'op': 'gt', 'lang': 'pol', 'w': region, 'bdm': 'B'}))
    sel = h[h.find('id="sel_rid"'):]; sel = sel[:sel.find('</select>')]
    out = {}
    for a, t in re.findall(r'<option ([^>]*)>([^<]*)', sel):
        d = dict(re.findall(r'data-(\w+)="([^"]*)"', a))
        if 'b' in d: out[t.strip()] = {'B': d['b'], 'S': d['s'], 'D': d['d'], 'lata': d.get('years', '')}
    return out

def komorka(c):
    tips = [html.unescape(t) for t in re.findall(r'title="([^"]*)"', c or '')
            if t and not re.search('Indeks dodał|Zgłoś|przechowywania|[Ss]kan', t)]
    t = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', c or ''))).strip()
    return t, tips

def wiersz(r):
    """Wiersz API -> (komórki, tekst 1:1 z podpowiedziami jak w gq.py)."""
    cells, tips = [], []
    for c in r:
        t, tp = komorka(str(c)); cells.append(t); tips += tp
    raw = ' | '.join(cells) + (' || ' + ' ; '.join(re.sub(r'\s+', ' ', x) for x in tips) if tips else '')
    return cells, ' '.join(tips), raw

def akt(typ, cells, tips, raw, url):
    c = cells + [''] * 10
    rok = int(c[0]) if c[0].isdigit() else None
    uw = re.search(r'Uwagi:(.*?)(?:Data |Miejscowość:|Inne nazwiska:|$)', tips)
    a = {'typ': typ, 'rok': rok, 'nr': c[1], 'raw': raw, 'url': url, 'uwagi': uw.group(1).strip() if uw else '',
         'data': (re.search(r'Data \w+: (\d{2}\.\d{2}\.\d{4})', tips) or [None, ''])[1]}
    if typ == 'S':
        a.update(imie=c[2], nazwisko=c[3], rodzice1=c[4], imie2=c[5], nazwisko2=c[6], rodzice2=c[7], parafia=c[8],
                 miejsce=(re.search(r'Miejscowość: (.*?)\s*(?:Data |Uwagi:|$)', tips) or [None, ''])[1])
    else:
        a.update(imie=c[2], nazwisko=c[3], ojciec=c[4], matka=c[5], matka_naz=c[6], parafia=c[7], miejsce=c[8])
    return a


class Indeks:
    """Akty pobrane z Geneteki (albo z pamięci) dla nazwisk w okolicy parafii startowych."""
    def __init__(self, klient, cfg):
        self.k, self.cfg, self.akty, self.zebrane, self.raw = klient, cfg, [], set(), set()
        self.par = parafie(klient, cfg['region']) if klient else {}
        brak = [p for p in cfg['parafie'] if klient and p not in self.par]
        if brak: sys.exit(f'Nieznane parafie w regionie {cfg["region"]}: {brak}')

    def zbierz(self, nazwisko):
        if klucz(nazwisko) in self.zebrane or not self.k: return
        self.zebrane.add(klucz(nazwisko))
        for par in self.cfg['parafie']:
            for typ in 'BSD':
                p = {'op': 'gt', 'lang': 'pol', 'bdm': typ, 'w': self.cfg['region'], 'rid': self.par[par][typ],
                     'search_lastname': forma(nazwisko, 'M'), 'search_name': '', 'search_lastname2': '',
                     'search_name2': '', 'from_date': '', 'to_date': ''}
                if self.cfg.get('w_poblizu', True): p['near'] = 1
                ref = BASE + 'index.php?' + urllib.parse.urlencode(p)
                start, razem = 0, 1
                while start < razem and start < 50 * STRON_MAX:
                    j = json.loads(self.k.get(BASE + 'api/getAct.php?' + urllib.parse.urlencode(dict(p, draw=1, start=start, length=50)), ref, ajax=True))
                    razem = j.get('recordsFiltered') or 0
                    nowe = [wiersz(r) for r in j.get('data', [])]
                    trafne = sum(klucz(nazwisko)[:4] in bez_ogonkow(raw) for _, _, raw in nowe)
                    if nowe and trafne < len(nowe) / 2:
                        raise Podejrzane(f'{nazwisko}/{typ}: tylko {trafne}/{len(nowe)} wierszy z tym nazwiskiem (ochrona serwisu?)')
                    for cells, tips, raw in nowe:
                        if raw not in self.raw:
                            self.raw.add(raw); self.akty.append(akt(typ, cells, tips, raw, ref))
                    start += 50
                    if not nowe: break


# ---------------- dopasowanie ----------------
def rodzice_z(s):
    """'Walenty, Tekla Januszewska' -> ('Walenty', 'Tekla', 'Januszewska')."""
    o, _, m = (s or '').partition(',')
    m = m.split()
    return o.strip(), (m[0] if m else ''), ' '.join(m[1:])

def wieki(uwagi):
    # ponytail: pierwsze dwie liczby 14-90 w uwagach = wiek młodego i młodej; parser zapisów typu "l. 21 l 18"
    w = [int(x) for x in re.findall(r'\b(\d{2})\b', uwagi) if 14 <= int(x) <= 90]
    return (w + [None, None])[:2]

def wiek_zm(uwagi):
    """'l. 68' -> 68; 'm. 10' (miesiące) albo 'd. 3' (dni) -> 0; brak -> None."""
    w = re.search(r'\bl\.?\s*(\d{1,3})\b', uwagi)
    if w: return int(w.group(1))
    return 0 if re.search(r'\b(m|d|mies|tyg)\.?\s*\d', uwagi) else None

def ocena(kand, s_fn):
    """Lista (akt, procent); premia za jedynego kandydata."""
    wyn = [(a, s_fn(a)) for a in kand]
    wyn = [(a, s) for a, s in wyn if s is not None]
    jedyny = len(wyn) == 1
    return sorted([(a, max(0, min(95, s + (20 if jedyny else 0)))) for a, s in wyn], key=lambda x: -x[1])

def szukaj_ur(ix, o):
    if o.get('rok') is None: return []
    def s(a):
        if a['typ'] != 'B' or not a['rok'] or abs(a['rok'] - o['rok']) > o['tol']: return None
        if not imie_eq(a['imie'], o['imie']) or klucz(a['nazwisko']) != klucz(o['nazwisko']): return None
        p = 55
        if o.get('ojciec'): p += 15 if imie_eq(a['ojciec'], o['ojciec']) else -30
        if o.get('matka'): p += 10 if imie_eq(a['matka'], o['matka']) else -20
        if o.get('matka_rodowe') and a['matka_naz']: p += 5 if nazw_eq(a['matka_naz'], o['matka_rodowe']) else -15
        return p
    return ocena(ix.akty, s)

def szukaj_zg(ix, o):
    if o.get('rok') is None: return []
    nazw = {klucz(o['nazwisko'])} | ({klucz(o['maz_nazwisko'])} if o.get('maz_nazwisko') else set())
    def s(a):
        if a['typ'] != 'D' or not a['rok'] or not (o['rok'] <= a['rok'] <= o['rok'] + 105): return None
        if not imie_eq(a['imie'], o['imie']) or klucz(a['nazwisko']) not in nazw: return None
        p, dowod = 35, False
        if o.get('ojciec') and a['ojciec']:
            ok = imie_eq(a['ojciec'], o['ojciec']); p += 25 if ok else -30; dowod |= ok
        if o.get('matka') and a['matka']:
            ok = imie_eq(a['matka'], o['matka']); p += 15 if ok else -20; dowod |= ok
        malz = o.get('malzonek')
        if malz and re.search(r'\b(ż|żona|m|mąż|wd|wdowa|wdowiec)\.?\s+' + re.escape(bez_ogonkow(malz)), bez_ogonkow(a['uwagi'])):
            p += 25; dowod = True
        w = wiek_zm(a['uwagi'])
        if w is not None:
            r = abs(a['rok'] - w - o['rok'])
            if w < 10 and r > 2: return None   # wiek dziecka w akcie zgonu jest dokładny
            p += 15 if r <= 5 else -30; dowod |= r <= 5
        return p if dowod else None
    return ocena(ix.akty, s)

def szukaj_slub(ix, ojc, mat, nazw, mat_rod, przed):
    def s(a):
        if a['typ'] != 'S' or not a['rok'] or not (przed - 30 <= a['rok'] <= przed + 1): return None
        if not (imie_eq(a['imie'], ojc) and klucz(a['nazwisko']) == klucz(nazw) and imie_eq(a['imie2'], mat)): return None
        p = 50
        if mat_rod: p += 15 if nazw_eq(a['nazwisko2'], mat_rod) else -25
        return p
    return ocena(ix.akty, s)

def rodzenstwo(ix, b):
    """Urodzenia tej samej pary (imiona rodziców, nazwisko, parafia). Nazwisko matki nie musi się zgadzać:
    indeksy często je przekręcają, więc rozstrzyga głosowanie w rozwin()."""
    return sorted([a for a in ix.akty if a['typ'] == 'B' and a is not b and a['rok'] and b['rok']
                   and abs(a['rok'] - b['rok']) <= 25 and klucz(a['nazwisko']) == klucz(b['nazwisko'])
                   and a['parafia'] == b['parafia'] and imie_eq(a['ojciec'], b['ojciec']) and imie_eq(a['matka'], b['matka'])],
                  key=lambda a: a['rok'])

def glosuj(nazwiska):
    """Najczęstsze nazwisko (po kluczu); remis wygrywa pierwsze z listy."""
    n = [x for x in nazwiska if x]
    if not n: return ''
    return max(n, key=lambda x: sum(nazw_eq(x, y) for y in n))


# ---------------- budowa drzewa v2 ----------------
class Drzewo:
    def __init__(self, nazwa):
        self.d = {'app': 'drzewo-rodzinne', 'version': 2, 'id': f'tropiciel-{DZIS}', 'name': nazwa,
                  'rootId': 1, 'nextId': 1, 'nextSrcId': 1, 'persons': [], 'sources': [], 'updated': DZIS}
        self.P, self.src = {}, {}

    def osoba(self, **kw):
        i = self.d['nextId']; self.d['nextId'] += 1
        p = {'id': i, 'imie': '', 'nazwisko': '', 'rodowe': '', 'plec': '', 'urData': '', 'urMiejsce': '', 'zgData': '',
             'zgMiejsce': '', 'zam': '', 'poch': '', 'lrodz': '', 'zawod': '', 'uwagi': '', 'ojciecId': None,
             'matkaId': None, 'rodzenstwoOf': None, 'zrodla': []}
        p.update(kw); self.d['persons'].append(p); self.P[i] = p; return i

    def zrodlo(self, a):
        if a['raw'] not in self.src:
            i = self.d['nextSrcId']; self.d['nextSrcId'] += 1
            typ = {'B': 'urodzenie', 'S': 'ślub', 'D': 'zgon'}[a['typ']]
            self.d['sources'].append({'id': i, 'typ': 'indeks', 'tytul': f"{a['imie']} {a['nazwisko']}, {typ} {a['rok']}, {a['parafia']}",
                                      'data': a['data'] or str(a['rok']), 'miejsce': f"{a.get('miejsce') or ''}, par. {a['parafia']}".strip(', '),
                                      'sygnatura': f"akt {a['nr']}" if a['nr'] else '', 'archiwum': 'Geneteka', 'url': a['url'],
                                      'tresc': a['raw'], 'uwagi': 'Pobrane automatycznie przez Tropiciela.', 'pliki': [], 'dodano': DZIS})
            self.src[a['raw']] = i
        return self.src[a['raw']]

    def notka(self, pid, t):
        self.P[pid]['uwagi'] = ((self.P[pid]['uwagi'] or '') + '\n' + t).strip()

    def fakt(self, pid, a, p, pola, opis):
        """Pola >= 70% do osoby, 30-69% do uwag, < 30% pomijane (zasada 1)."""
        if p < 30: return
        self.P[pid]['zrodla'].append({'s': self.zrodlo(a), 'n': opis, 'p': p})
        if p >= 70: self.P[pid].update({k: v for k, v in pola.items() if v})
        else: self.notka(pid, f'Do potwierdzenia ({p}%): {opis} [{a["raw"]}]')


def miejsce(a): return f"{a['miejsce']}, par. {a['parafia']}" if a.get('miejsce') else f"par. {a['parafia']}"

def luka(ix, co, typ, o):
    pokr = '; '.join(f"{n} {ix.par[n]['lata']}" for n in ix.cfg['parafie'] if n in ix.par)
    return (f"Badania {DZIS}: sprawdzono Geneteka {typ}, nazwisko {o['nazwisko']} z wariantami, parafie "
            f"{', '.join(ix.cfg['parafie'])}{' + 15 km' if ix.cfg.get('w_poblizu', True) else ''}, lata ok. {o.get('rok')}; "
            f"brak {co}, bo poza zakresem indeksów (zasięg: {pokr}), w innej parafii albo pod inną pisownią; "
            f"następny krok: szersza okolica lub księgi w szukajwarchiwach.gov.pl.")


def rozwin(ix, dr, pid, o, glebokosc, maks):
    """o: imie, nazwisko (rodowe), plec, rok, tol, ojciec, matka, matka_rodowe, malzonek, maz_nazwisko."""
    ix.zbierz(o['nazwisko'])
    if o.get('maz_nazwisko'): ix.zbierz(o['maz_nazwisko'])
    ur = szukaj_ur(ix, o)
    b = None
    if ur and ur[0][1] >= 70 and (len(ur) == 1 or ur[1][1] < ur[0][1] - 10):
        b, p = ur[0]
        dr.fakt(pid, b, p, {'urData': b['data'] or str(b['rok']), 'urMiejsce': miejsce(b)}, f"akt urodzenia {b['rok']} nr {b['nr']}")
        o.update(ojciec=b['ojciec'] or o.get('ojciec'), matka=b['matka'] or o.get('matka'), matka_rodowe=b['matka_naz'] or o.get('matka_rodowe'), rok=b['rok'], tol=0)
    else:
        for a, p in ur[:5]: dr.fakt(pid, a, min(p, 69), {}, f"kandydat na akt urodzenia {a['rok']}")
        dr.notka(pid, luka(ix, 'jednoznacznego aktu urodzenia' if ur else 'aktu urodzenia', 'U', o))
    zg = szukaj_zg(ix, o)
    if zg and (len(zg) == 1 or zg[1][1] < zg[0][1] - 10):
        a, p = zg[0]; dr.fakt(pid, a, p, {'zgData': a['data'] or str(a['rok']), 'zgMiejsce': miejsce(a)}, f"akt zgonu {a['rok']} nr {a['nr']}")
    else:
        for a, p in zg[:3]: dr.fakt(pid, a, min(p, 69), {}, f"kandydat na akt zgonu {a['rok']}")
    if not b:
        return
    rodz = rodzenstwo(ix, b)
    przed_ur = min([b['rok']] + [a['rok'] for a in rodz])
    sl = szukaj_slub(ix, o['ojciec'], o['matka'], o['nazwisko'], None, przed_ur) if o.get('ojciec') else []
    sl1 = [a['nazwisko2'] for a, p in sl[:1] if len(sl) == 1]
    rod = glosuj(sl1 + [b['matka_naz']] + [a['matka_naz'] for a in rodz])
    if rod:
        o['matka_rodowe'] = rod
        if b['matka_naz'] and not nazw_eq(b['matka_naz'], rod):
            dr.notka(pid, f"Rozbieżność: w akcie urodzenia matka „{b['matka_naz']}”, w aktach rodzeństwa/ślubu rodziców „{rod}” (przyjęto {rod}).")
    for a in rodz:
        inna = a['matka_naz'] and rod and not nazw_eq(a['matka_naz'], rod)
        sid = dr.osoba(imie=a['imie'], nazwisko=a['nazwisko'], rodzenstwoOf=pid)
        dr.fakt(sid, a, 60 if inna else 90, {'urData': a['data'] or str(a['rok']), 'urMiejsce': miejsce(a)},
                'akt urodzenia (ta sama para rodziców' + (f"; matka zapisana „{a['matka_naz']}”, nie „{rod}”)" if inna else ')'))
        so = {'imie': a['imie'], 'nazwisko': a['nazwisko'], 'rok': a['rok'], 'tol': 0, 'ojciec': a['ojciec'], 'matka': a['matka']}
        z = szukaj_zg(ix, so)
        if z and (len(z) == 1 or z[1][1] < z[0][1] - 10):
            zz, p = z[0]; dr.fakt(sid, zz, p, {'zgData': zz['data'] or str(zz['rok']), 'zgMiejsce': miejsce(zz)}, f"akt zgonu {zz['rok']}")
    # zgony dzieci tej pary bez pasującego aktu urodzenia -> osobne karty rodzeństwa
    uzyte = {z['s'] for x in dr.P.values() for z in x['zrodla']}
    for a in ix.akty:
        if (a['typ'] == 'D' and a['rok'] and abs(a['rok'] - b['rok']) <= 30 and dr.src.get(a['raw']) not in uzyte
                and klucz(a['nazwisko']) == klucz(b['nazwisko']) and imie_eq(a['ojciec'], b['ojciec']) and imie_eq(a['matka'], b['matka'])
                and (not a['matka_naz'] or not rod or nazw_eq(a['matka_naz'], rod))):
            w = wiek_zm(a['uwagi'])
            sid = dr.osoba(imie=a['imie'], nazwisko=a['nazwisko'], rodzenstwoOf=pid, urData=f"ok. {a['rok'] - w}" if w is not None else '')
            dr.fakt(sid, a, 85, {'zgData': a['data'] or str(a['rok']), 'zgMiejsce': miejsce(a)}, 'akt zgonu dziecka tej pary (aktu urodzenia nie znaleziono)')
    if glebokosc >= maks or not o.get('ojciec'):
        return
    pierwsze = min([b['rok']] + [a['rok'] for a in rodz])
    sl = szukaj_slub(ix, o['ojciec'], o['matka'], o['nazwisko'], o.get('matka_rodowe'), pierwsze)
    s = sl[0] if sl and sl[0][1] >= 30 and (len(sl) == 1 or sl[1][1] < sl[0][1] - 10) else None
    mrod = o.get('matka_rodowe') or (s[0]['nazwisko2'] if s and s[1] >= 70 else '')
    oj = dr.osoba(imie=o['ojciec'], nazwisko=forma(o['nazwisko'], 'M'), plec='M')
    ma = dr.osoba(imie=o['matka'], nazwisko=forma(o['nazwisko'], 'K'), rodowe=forma(mrod, 'K'), plec='K')
    dr.P[pid].update(ojciecId=oj, matkaId=ma)
    for x in (oj, ma): dr.fakt(x, b, 90, {}, f"rodzic w akcie urodzenia dziecka {b['rok']}")
    oo = {'imie': o['ojciec'], 'nazwisko': forma(o['nazwisko'], 'M'), 'plec': 'M', 'rok': pierwsze - 28, 'tol': 12, 'malzonek': o['matka']}
    mo = {'imie': o['matka'], 'nazwisko': forma(mrod, 'K') if mrod else '', 'plec': 'K', 'rok': pierwsze - 24, 'tol': 12,
          'malzonek': o['ojciec'], 'maz_nazwisko': forma(o['nazwisko'], 'K')}
    if s:
        a, p = s
        for x in (oj, ma): dr.fakt(x, a, p, {}, f"ślub {a['data'] or a['rok']}, {miejsce(a)}")
        w1, w2 = wieki(a['uwagi'])
        if p >= 70:
            for x, w, r in ((oo, w1, a['rodzice1']), (mo, w2, a['rodzice2'])):
                if w: x.update(rok=a['rok'] - w, tol=3)
                x['ojciec'], x['matka'], x['matka_rodowe'] = rodzice_z(r)
    else:
        dr.notka(oj, luka(ix, 'aktu ślubu z ' + o['matka'], 'M', oo))
    rozwin(ix, dr, oj, oo, glebokosc + 1, maks)
    if mo['nazwisko']:
        rozwin(ix, dr, ma, mo, glebokosc + 1, maks)
    else:
        dr.notka(ma, f"Badania {DZIS}: nazwisko rodowe nieznane (brak w akcie urodzenia dziecka i brak aktu ślubu), więc nie szukano dalej; następny krok: akt ślubu rodziców.")


def szukaj(seed_path, wynik=None):
    cfg = json.load(open(seed_path, encoding='utf-8'))
    katalog = os.path.dirname(os.path.abspath(seed_path))
    k = Klient(os.path.join(katalog, cfg.get('baza', 'tropiciel.sqlite')), cfg.get('limit_dzienny', 300))
    ix = Indeks(k, cfg)
    dr = Drzewo(cfg.get('nazwa', 'Tropiciel ' + DZIS))
    przed = k.dzis()
    try:
        for o in cfg['osoby']:
            o = dict(o); o['rok'], o['tol'] = rok_z(o.get('ur'))
            pid = dr.osoba(imie=o['imie'], nazwisko=o['nazwisko'], rodowe=o.get('rodowe', ''), plec=o.get('plec', ''))
            if o.get('rodowe'): o.update(maz_nazwisko=o['nazwisko'], nazwisko=o['rodowe'])
            rozwin(ix, dr, pid, o, 0, cfg.get('pokolenia', 3))
    except (Limit, Podejrzane) as e:
        print(f'PRZERWANO: {e}. Zapisuję to, co jest; ponowne uruchomienie wznowi z pamięci.')
        dr.notka(1, f'Tropiciel {DZIS}: przeszukiwanie przerwane ({e}); uruchom ponownie.')
    wynik = wynik or os.path.join(katalog, f'wynik-{DZIS}.json')
    json.dump(dr.d, open(wynik, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'{len(dr.d["persons"])} osób, {len(dr.d["sources"])} źródeł -> {wynik}')
    print(f'zapytania do Geneteki: {k.dzis() - przed} w tym uruchomieniu, {k.dzis()} dziś (limit {k.limit}); '
          f'akty w pamięci: {len(ix.akty)}')


def licznik(seed_path):
    cfg = json.load(open(seed_path, encoding='utf-8'))
    db = sqlite3.connect(os.path.join(os.path.dirname(os.path.abspath(seed_path)), cfg.get('baza', 'tropiciel.sqlite')))
    for d, n, e in db.execute("select substr(ts,1,10), count(*), sum(status!='ok') from log group by 1 order by 1"):
        print(f'{d}: {n} zapytań, {e} błędów')
    print('stron w pamięci:', db.execute('select count(*) from cache').fetchone()[0])


# ---------------- samosprawdzenie (bez sieci) ----------------
def test():
    R = lambda *c, t='': (list(c), t, ' | '.join(c) + ' || ' + t)
    rows = [('B', R('1899', '4', 'Antonina', 'Zakrocka', 'Andrzej', 'Marianna', 'Kotańska', 'Czarnca', 'Łachów', t='Data urodzenia: 17.01.1899 r.')),
            ('B', R('1897', '21', 'Agata', 'Zakrocka', 'Andrzej', 'Marianna', 'Gąsior', 'Czarnca', 'Łachów')),
            ('B', R('1871', '9', 'Antonina', 'Zakrocka', 'Ignacy', 'Małgorzata', 'Czernik', 'Czarnca', 'Łachów')),
            ('B', R('1868', '76', 'Andrzej', 'Zakrocki', 'Ignacy', 'Małgorzata', 'Czernik', 'Czarnca', 'Łachów', t='Data urodzenia: 18.11.1868 r.')),
            ('S', R('1896', '9', 'Andrzej', 'Zakrocki', 'Ignacy, Małgorzata Czernik', 'Marianna', 'Gąsior', 'Grzegorz, Katarzyna Kotulska', 'Włoszczowa', t='Uwagi: l. 25 i 18 Data ślubu: 11.02.1896 r.')),
            ('D', R('1905', '3', 'Ewa', 'Zakrocka', 'Andrzej', 'Marianna', 'Gąsior', 'Czarnca', 'Łachów', t='Uwagi: l. 4 Data zgonu: 26.11.1905 r.')),
            ('B', R('1903', '8', 'Stanisław', 'Zakrocki', 'Andrzej', 'Marianna', 'Gąsior', 'Czarnca', 'Łachów')),
            ('D', R('1911', '5', 'Stanisław', 'Zakrocki', 'Andrzej', 'Marianna', 'Gąsior', 'Czarnca', 'Łachów', t='Uwagi: m. 10 Data zgonu: 23.10.1911 r.')),
            ('B', R('1900', '7', 'Ewa', 'Zakrocka', 'Andrzej', 'Marianna', 'Gąsior', 'Czarnca', 'Łachów'))]
    ix = Indeks(None, {'region': '13sk', 'parafie': ['Czarnca']})
    ix.akty = [akt(t, *r, url='') for t, r in rows]
    assert klucz('Zakrocka') == klucz('Zakrocki') and imie_eq('Maryanna', 'Marianna') and forma('Gąsior', 'K') == 'Gąsior'
    assert rodzice_z('Walenty, Tekla Januszewska') == ('Walenty', 'Tekla', 'Januszewska') and wieki('l. 25 i 18') == [25, 18]
    dr = Drzewo('test')
    pid = dr.osoba(imie='Antonina', nazwisko='Zakrocka', plec='K')
    rozwin(ix, dr, pid, {'imie': 'Antonina', 'nazwisko': 'Zakrocka', 'plec': 'K', 'rok': 1899, 'tol': 2}, 0, 2)
    P = dr.P
    assert P[1]['urData'] == '17.01.1899' and P[1]['ojciecId'] and P[1]['matkaId'], P[1]
    oj, ma = P[P[1]['ojciecId']], P[P[1]['matkaId']]
    assert oj['imie'] == 'Andrzej' and oj['urData'] == '18.11.1868' and ma['rodowe'] == 'Gąsior', (oj, ma)
    sib = {p['imie']: p for p in P.values() if p['rodzenstwoOf'] == 1}
    assert [x['urData'] for x in P.values() if x['zgData'] == '23.10.1911'] == ['ok. 1911']  # zgon niemowlęcia = osobne dziecko
    assert set(sib) == {'Agata', 'Ewa', 'Stanisław'} and not [x for x in P.values() if x['imie'] == 'Stanisław' and x['urData'] == '1903'][0]['zgData'] and nazw_eq('Januszewska', 'Januszowski') and sib['Ewa']['zgData'] == '26.11.1905', sib
    assert 'Rozbieżność' in P[1]['uwagi']  # błąd indeksu „Kotańska” przegłosowany przez rodzeństwo i ślub
    assert P[oj['ojciecId']]['imie'] == 'Ignacy' and P[oj['matkaId']]['rodowe'] == 'Czernik'
    assert all(z['s'] in {s['id'] for s in dr.d['sources']} for p in P.values() for z in p['zrodla'])
    assert 'Antonina' not in [p['imie'] for p in sib.values()]  # Antonina 1871 to inna para rodziców
    print('test OK:', len(P), 'osób,', len(dr.d['sources']), 'źródeł')


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['test']: test()
    elif a[:1] == ['szukaj'] and len(a) >= 2: szukaj(a[1], a[2] if len(a) > 2 else None)
    elif a[:1] == ['licznik'] and len(a) >= 2: licznik(a[1])
    else: print(__doc__)
