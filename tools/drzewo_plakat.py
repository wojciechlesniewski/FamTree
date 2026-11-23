"""Plakat szkolny: drzewo genealogiczne jako prawdziwe drzewo (A3 poziomo).
Użycie: python3 drzewo_plakat.py drzewo.json katalog <id_osoby> [<id_rodzeństwa>]
Tworzy: A3 kolor, A3 do kolorowania (kontury), podgląd A4 cz-b, wizualizację z przykładowymi zdjęciami i liśćmi.
"""
import json, math, random, re, sys
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A3, A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

F = "/usr/share/fonts/truetype/dejavu/"
for n, f in [("DV", "DejaVuSans.ttf"), ("DVB", "DejaVuSans-Bold.ttf"), ("DVC", "DejaVuSansCondensed.ttf"),
             ("DVCB", "DejaVuSansCondensed-Bold.ttf"), ("SER", "DejaVuSerif-Bold.ttf"), ("SERI", "DejaVuSerif-Italic.ttf")]:
    pdfmetrics.registerFont(TTFont(n, F + f))

D = json.load(open(sys.argv[1])); OUT = sys.argv[2]
ROOT = int(sys.argv[3]) if len(sys.argv) > 3 else 1
SIB = int(sys.argv[4]) if len(sys.argv) > 4 else None
P = {p["id"]: p for p in D["persons"]}
KTO = f"{P[ROOT].get('imie', '')} {P[ROOT].get('nazwisko', '')}".strip()  # podpis plakatu: osoba wyjściowa

def yr(s):
    m = re.findall(r"(1[5-9]\d\d|20\d\d)", s or ""); return m[0] if m else ""
def years(p):
    if not (p.get("zgData") or "").strip(): return ""
    u, z = yr(p.get("urData")), yr(p.get("zgData"))
    if u and "ok" in (p.get("urData") or ""): u = "ok. " + u
    return f"{u}–{z}" if u and z else (f"zm. {z}" if z else "")
def label(p):
    if not p: return ["?"]
    out = [(p.get("imie") or "").split()[0] if p.get("imie") else "?", p.get("nazwisko") or ""]
    if p.get("rodowe") and p["rodowe"] != p.get("nazwisko"): out.append("z d. " + p["rodowe"])
    y = years(p)
    if y: out.append(y)
    return out

gens = [[ROOT]]
for g in range(4):
    gens.append(sum([[ (P.get(i) or {}).get("ojciecId"), (P.get(i) or {}).get("matkaId")] for i in gens[-1]], []))

# ---------------- geometria (mm, A3 poziomo 420 x 297) ----------------
PW, PH = 420, 297
PHOTO = {0: (44, 54), 1: (38, 47), 2: (34, 42), 3: (30, 37)}
PLATE_H = {0: 13, 1: 12, 2: 12, 3: 13}
BOTTOM = {0: 22, 1: 60, 2: 112, 3: 181}   # dolna krawędź zdjęcia
nodes = {}
for i in range(16):
    x = 12 + (i + 0.5) * (396 / 16)
    t = (x - 210) / 200
    yc = 240 + 28 * (1 - t * t)
    nodes[(4, i)] = dict(x=x, plate=(x - 11.8, yc - 8.5, 23.6, 17), top=yc + 8.5, bot=yc - 8.5)
for g in range(3, -1, -1):
    for i in range(2 ** g):
        x = (nodes[(g + 1, 2 * i)]["x"] + nodes[(g + 1, 2 * i + 1)]["x"]) / 2
        w, h = PHOTO[g]; b = BOTTOM[g]; ph = PLATE_H[g]
        nodes[(g, i)] = dict(x=x, photo=(x - w / 2, b, w, h), plate=(x - (w + 6) / 2, b - ph - 1.5, w + 6, ph),
                             top=b + h, bot=b - ph - 1.5)
SIBN = None
if SIB and P.get(SIB):
    w, h = 30, 37; x = 210 + 52; b = 24
    SIBN = dict(x=x, photo=(x - w / 2, b, w, h), plate=(x - 18, b - 13.5, 36, 12))

def side(g, i):
    return "root" if g == 0 else ("tata" if i < 2 ** g // 2 else "mama")

# ---------------- rysowanie ----------------
def bez(p0, p1, p2, p3, t):
    u = 1 - t
    return (u**3*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t**3*p3[0], u**3*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t**3*p3[1])

def branch(c, k, a, b, w0, w1, fill, stroke, lw):
    """zwężająca się gałąź z punktu a (dół) do b (góra)"""
    dy = b[1] - a[1]
    p0, p1, p2, p3 = a, (a[0], a[1] + dy * 0.55), (b[0], b[1] - dy * 0.55), b
    L, R = [], []
    N = 28
    for j in range(N + 1):
        t = j / N
        x, y = bez(p0, p1, p2, p3, t)
        x2, y2 = bez(p0, p1, p2, p3, min(1, t + 0.01)); x1, y1 = bez(p0, p1, p2, p3, max(0, t - 0.01))
        dx, dyy = x2 - x1, y2 - y1; ln = math.hypot(dx, dyy) or 1
        nx, ny = -dyy / ln, dx / ln
        w = (w0 + (w1 - w0) * t) / 2
        L.append((x + nx * w, y + ny * w)); R.append((x - nx * w, y - ny * w))
    pts = L + R[::-1]
    p = c.beginPath(); p.moveTo(pts[0][0] * mm * k, pts[0][1] * mm * k)
    for q in pts[1:]: p.lineTo(q[0] * mm * k, q[1] * mm * k)
    p.close()
    if fill: c.setFillColorRGB(*fill)
    if stroke: c.setStrokeColorRGB(*stroke); c.setLineWidth(lw * k)
    c.drawPath(p, fill=1 if fill else 0, stroke=1 if stroke else 0)

def textc(c, k, cx, cy, ls, sizes, fonts, col, sub, maxw):
    lh = [s * 1.15 for s in sizes]
    n = len(ls); hs = [lh[min(i, len(lh) - 1)] for i in range(n)]
    y = cy * mm * k + sum(hs) / 2 - hs[0] * 0.8
    for i, t in enumerate(ls):
        s = sizes[min(i, len(sizes) - 1)]; f = fonts[min(i, len(fonts) - 1)]
        while pdfmetrics.stringWidth(t, f, s) > maxw * mm * k and s > 3: s -= 0.2
        c.setFillColorRGB(*(col if i < 2 else sub)); c.setFont(f, s)
        c.drawCentredString(cx * mm * k, y, t)
        if i + 1 < n: y -= hs[i + 1]

STY = {
    "kolor": dict(bark=(0.62, 0.47, 0.33), barkS=(0.42, 0.30, 0.19), crown=[(0.78, 0.89, 0.66), (0.70, 0.85, 0.58), (0.84, 0.92, 0.72)],
                  crownA=0.55, ground=(0.80, 0.88, 0.62), plate=(1, 1, 1), tata=(0.18, 0.42, 0.54), mama=(0.71, 0.33, 0.23),
                  root=(0.55, 0.40, 0.10), photo=(0.98, 0.98, 0.96), ink=(0.13, 0.11, 0.09), sub=(0.38, 0.35, 0.30), dashm=False),
    "kontur": dict(bark=(1, 1, 1), barkS=(0.45, 0.45, 0.45), crown=None, crownA=0, ground=None, plate=(1, 1, 1), tata=(0.2, 0.2, 0.2),
                   mama=(0.2, 0.2, 0.2), root=(0, 0, 0), photo=(1, 1, 1), ink=(0, 0, 0), sub=(0.3, 0.3, 0.3), dashm=True),
    "cb": dict(bark=(0.80, 0.80, 0.80), barkS=(0.35, 0.35, 0.35), crown=[(0.92, 0.92, 0.92)], crownA=1, ground=(0.88, 0.88, 0.88),
               plate=(1, 1, 1), tata=(0.1, 0.1, 0.1), mama=(0.1, 0.1, 0.1), root=(0, 0, 0), photo=(1, 1, 1), ink=(0, 0, 0),
               sub=(0.25, 0.25, 0.25), dashm=True),
}

def crown_blobs():
    rnd = random.Random(7); blobs = []
    for (g, i), n in nodes.items():
        if g < 2: continue
        cy = (n["top"] + n["bot"]) / 2
        r = {2: 34, 3: 28, 4: 20}[g]
        for _ in range({2: 3, 3: 3, 4: 2}[g]):
            blobs.append((n["x"] + rnd.uniform(-12, 12), cy + rnd.uniform(-6, 12), r * rnd.uniform(0.85, 1.15)))
    for x in range(30, 400, 18):  # wypełnienie środka korony
        t = (x - 210) / 190
        blobs.append((x, 150 + 70 * (1 - t * t) * 0.9, 30))
    return blobs

def draw(c, k, style, viz=False):
    S = STY[style]
    # ziemia
    if S["ground"]:
        c.setFillColorRGB(*S["ground"]); p = c.beginPath(); p.moveTo(0, 0); p.lineTo(0, 9 * mm * k)
        p.curveTo(140 * mm * k, 15 * mm * k, 280 * mm * k, 4 * mm * k, PW * mm * k, 11 * mm * k); p.lineTo(PW * mm * k, 0); p.close()
        c.drawPath(p, fill=1, stroke=0)
    # korona
    blobs = crown_blobs()
    if S["crown"]:
        c.saveState(); c.setFillAlpha(S["crownA"])
        for j, (x, y, r) in enumerate(blobs):
            c.setFillColorRGB(*S["crown"][j % len(S["crown"])]); c.circle(x * mm * k, y * mm * k, r * mm * k, stroke=0, fill=1)
        c.restoreState()
    # pień
    r0 = nodes[(0, 0)]
    branch(c, k, (210, -2), (210, r0["photo"][1] + 30), 62, 30, S["bark"], S["barkS"], 0.8)
    for dx in (-34, 34, -18, 20):  # korzenie
        branch(c, k, (210 + dx * 1.1, 1), (210 + dx * 0.25, 18), 4, 12, S["bark"], S["barkS"], 0.6)
    # gałęzie: od dziecka do rodziców
    W = {0: (20, 11), 1: (11, 7), 2: (7, 4.5), 3: (4.5, 2.6)}
    for g in range(4):
        for i in range(2 ** g):
            n = nodes[(g, i)]
            for j in (2 * i, 2 * i + 1):
                m = nodes[(g + 1, j)]
                a = (210, 58) if g == 0 else (n["x"], n["top"] - 6)
                branch(c, k, a, (m["x"], m["bot"] + 2), W[g][0], W[g][1], S["bark"], S["barkS"], 0.6)
    if SIBN:
        branch(c, k, (210, 30), (SIBN["x"], SIBN["photo"][1] + 18), 9, 5, S["bark"], S["barkS"], 0.6)
    # karty
    def card(n, g, i, p, isSib=False):
        sd = "root" if isSib else side(g, i)
        col = S[sd] if sd != "root" else S["root"]
        dashed = S["dashm"] and sd == "mama"
        if "photo" in n:
            x, y, w, h = n["photo"]
            c.setFillColorRGB(*S["photo"]); c.setStrokeColorRGB(*col); c.setLineWidth(1.3 * k)
            if dashed: c.setDash(3 * k, 2 * k)
            c.roundRect(x * mm * k, y * mm * k, w * mm * k, h * mm * k, 2.5 * mm * k, stroke=1, fill=1); c.setDash()
            if viz:  # przykładowe zdjęcie: sylwetka
                c.setFillColorRGB(0.72, 0.70, 0.66); c.roundRect((x + 1.5) * mm * k, (y + 1.5) * mm * k, (w - 3) * mm * k, (h - 3) * mm * k, 1.5 * mm * k, stroke=0, fill=1)
                c.setFillColorRGB(0.55, 0.52, 0.48); cx = x + w / 2
                c.circle(cx * mm * k, (y + h * 0.62) * mm * k, w * 0.2 * mm * k, stroke=0, fill=1)
                c.ellipse((cx - w * 0.33) * mm * k, (y + 1.5) * mm * k, (cx + w * 0.33) * mm * k, (y + h * 0.45) * mm * k, stroke=0, fill=1)
            else:
                c.setFillColorRGB(0.72, 0.72, 0.72); c.setFont("DV", 6.5 * k)
                c.drawCentredString((x + w / 2) * mm * k, (y + h / 2) * mm * k, "miejsce na zdjęcie")
                c.setFont("DV", 5.5 * k); c.drawCentredString((x + w / 2) * mm * k, (y + h / 2 - 3.5) * mm * k, f"{w:.0f} × {h:.0f} mm")
        x, y, w, h = n["plate"]
        c.setFillColorRGB(*S["plate"]); c.setStrokeColorRGB(*col); c.setLineWidth(1 * k)
        if dashed: c.setDash(3 * k, 2 * k)
        c.roundRect(x * mm * k, y * mm * k, w * mm * k, h * mm * k, 2 * mm * k, stroke=1, fill=1); c.setDash()
        ls = label(p) if not isSib else ["brat", (p.get("imie") or "").split()[0], p.get("nazwisko") or ""]
        if g == 4:
            sz, fn = [7.6, 7.0, 6.2, 6.2], ["DVCB", "DVC", "DVC", "DVC"]
        elif "photo" in n:  # imię + nazwisko w jednej linii pod zdjęciem
            first = ls[0] + " " + ls[1] if not isSib else "brat " + ls[1]
            ls = [first] + ls[2:]
            sz = {0: [11.5, 8, 8], 1: [10.5, 7.6, 7.6], 2: [10, 7.4, 7.4], 3: [8.6, 6.8, 6.8]}[g if not isSib else 2]
            fn = ["DVB", "DV", "DV"] if g < 3 else ["DVCB", "DVC", "DVC"]
        textc(c, k, x + w / 2, y + h / 2, ls, [s * k for s in sz], fn, S["ink"], S["sub"], w - 2)
    for (g, i), n in nodes.items():
        card(n, g, i, P.get(gens[g][i]))
    if SIBN: card(SIBN, 0, 0, P[SIB], isSib=True)
    # tytuł (lewy dół) i legenda (prawy dół)
    c.setFillColorRGB(*S["ink"]); c.setFont("SER", 22 * k)
    c.drawString(14 * mm * k, 24 * mm * k, "Drzewo genealogiczne")
    c.setFont("SERI", 15 * k); c.drawString(14 * mm * k, 16 * mm * k, KTO)
    c.setFont("DV", 7 * k); c.setFillColorRGB(*S["sub"])
    for j, t in enumerate(["po lewej rodzina taty, po prawej rodzina mamy",
                           "lata życia podano przy osobach zmarłych"]):
        c.drawRightString((PW - 14) * mm * k, (22 - j * 4) * mm * k, t)
    if viz:  # przykładowe liście ~ wielkość paznokcia (12 x 8 mm)
        rnd = random.Random(3)
        boxes = []
        for n in list(nodes.values()) + ([SIBN] if SIBN else []):
            for key in ("photo", "plate"):
                if key in n: x, y, w, h = n[key]; boxes.append((x - 1, y - 1, x + w + 1, y + h + 1))
        cols = [(0.36, 0.62, 0.25), (0.50, 0.70, 0.22), (0.85, 0.62, 0.16), (0.80, 0.36, 0.15), (0.29, 0.52, 0.22)]
        placed = 0; tries = 0
        while placed < 170 and tries < 6000:
            tries += 1
            bx, by, br = rnd.choice(blobs)
            a = rnd.uniform(0, 2 * math.pi); r = br * math.sqrt(rnd.uniform(0.5, 1.0))
            x, y = bx + r * math.cos(a), by + r * math.sin(a)
            if y < 70 or y > 292 or x < 6 or x > 414: continue
            if any(x0 - 6 < x < x1 + 6 and y0 - 4 < y < y1 + 4 for x0, y0, x1, y1 in boxes): continue
            c.saveState(); c.translate(x * mm * k, y * mm * k); c.rotate(rnd.uniform(0, 360))
            c.setFillColorRGB(*rnd.choice(cols)); c.setStrokeColorRGB(0.2, 0.3, 0.12); c.setLineWidth(0.3 * k)
            p = c.beginPath(); L, Wd = 6 * mm * k, 4 * mm * k
            p.moveTo(-L, 0); p.curveTo(-L * 0.4, Wd, L * 0.4, Wd, L, 0); p.curveTo(L * 0.4, -Wd, -L * 0.4, -Wd, -L, 0)
            c.drawPath(p, fill=1, stroke=1); c.line(-L, 0, L * 0.8, 0); c.restoreState(); placed += 1

def page(fn, size, style, viz=False, title="Drzewo genealogiczne"):
    W, H = landscape(size); k = W / (PW * mm)
    c = canvas.Canvas(fn, pagesize=(W, H)); c.setTitle(title)
    draw(c, k, style, viz); c.showPage(); c.save()

page(f"{OUT}/drzewo-A3-kolor.pdf", A3, "kolor")
page(f"{OUT}/drzewo-A3-kontur-do-kolorowania.pdf", A3, "kontur")
page(f"{OUT}/drzewo-podglad-A4-cb.pdf", A4, "cb")
page(f"{OUT}/drzewo-wizualizacja.pdf", A3, "kolor", viz=True)
print("ok")
