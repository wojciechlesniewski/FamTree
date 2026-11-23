import json, math, sys
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A3, A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

F = "/usr/share/fonts/truetype/dejavu/"
for n, f in [("DV", "DejaVuSans.ttf"), ("DVB", "DejaVuSans-Bold.ttf"), ("DVC", "DejaVuSansCondensed.ttf"),
             ("DVCB", "DejaVuSansCondensed-Bold.ttf"), ("SER", "DejaVuSerif-Bold.ttf")]:
    pdfmetrics.registerFont(TTFont(n, F + f))

D = json.load(open(sys.argv[1]))
P = {p["id"]: p for p in D["persons"]}
ROOT = int(sys.argv[3]) if len(sys.argv) > 3 else 1
SIB = int(sys.argv[4]) if len(sys.argv) > 4 else None
KTO = f"{P[ROOT].get('imie', '')} {P[ROOT].get('nazwisko', '')}".strip()  # podpis plakatu: osoba wyjściowa

def years(p):
    z = (p.get("zgData") or "").strip()
    if not z:
        return ""  # żyjący lub brak danych: bez dat
    def yr(s):
        import re
        m = re.findall(r"(1[5-9]\d\d|20\d\d)", s or "")
        return m[0] if m else ""
    u = yr(p.get("urData")); zz = yr(z)
    if "ok" in (p.get("urData") or "") and u: u = "ok. " + u
    if u and zz: return f"{u}–{zz}"
    if zz: return f"zm. {zz}"
    return ""

def lines(p, short=False):
    imie = (p.get("imie") or "").split()[0] if short else (p.get("imie") or "")
    naz = p.get("nazwisko") or ""
    out = [imie, naz]
    if p.get("rodowe") and p.get("rodowe") != naz:
        out.append("z d. " + p["rodowe"])
    y = years(p)
    if y: out.append(y)
    return out

# pokolenia: lista id w kolejności ojciec-matka od lewej
gens = [[ROOT]]
for g in range(4):
    nxt = []
    for pid in gens[-1]:
        p = P.get(pid) or {}
        nxt += [p.get("ojciecId"), p.get("matkaId")]
    gens.append(nxt)

# ---------- kolory ----------
def palette(bw):
    if bw:
        return dict(tata=(0.86, 0.86, 0.86), mama=(1, 1, 1), root=(0.72, 0.72, 0.72), line=(0, 0, 0),
                    ink=(0, 0, 0), sub=(0.25, 0.25, 0.25), btata=(0.2, 0.2, 0.2), bmama=(0.2, 0.2, 0.2), dash_mama=True)
    return dict(tata=(0.85, 0.92, 0.95), mama=(0.99, 0.89, 0.84), root=(1, 0.93, 0.70), line=(0.45, 0.42, 0.37),
                ink=(0.12, 0.11, 0.09), sub=(0.38, 0.35, 0.30), btata=(0.18, 0.42, 0.54), bmama=(0.71, 0.33, 0.23), dash_mama=False)

def side_of(gen, idx):
    if gen == 0: return "root"
    half = 2 ** gen // 2
    return "tata" if idx < half else "mama"

def setfill(c, rgb): c.setFillColorRGB(*rgb)
def setstroke(c, rgb): c.setStrokeColorRGB(*rgb)

def text_block(c, cx, cy, ls, sizes, fonts, col, sub, maxw=None):
    lh = [s * 1.18 for s in sizes]
    tot = sum(lh)
    y = cy + tot / 2 - lh[0] * 0.82
    for i, t in enumerate(ls):
        s = sizes[min(i, len(sizes) - 1)]; f = fonts[min(i, len(fonts) - 1)]
        if maxw:
            while pdfmetrics.stringWidth(t, f, s) > maxw and s > 4: s -= 0.25
        setfill(c, col if i < 2 else sub)
        c.setFont(f, s); c.drawCentredString(cx, y, t)
        y -= lh[min(i + 1, len(lh) - 1)]

# ---------- wersja A: klasyczne drzewo ----------
def draw_A(c, W, H, bw):
    pal = palette(bw); k = W / (420 * mm)  # skala względem A3
    M = 12 * mm * k
    # tytuł
    setfill(c, pal["ink"]); c.setFont("SER", 26 * k)
    c.drawCentredString(W / 2, H - 22 * mm * k, "Drzewo genealogiczne: " + KTO)
    c.setFont("DV", 10 * k); setfill(c, pal["sub"])
    c.drawCentredString(W / 2, H - 29 * mm * k, "pięć pokoleń · po lewej rodzina taty, po prawej rodzina mamy")
    rowh = [28, 28, 32, 38, 44]  # mm, gen0..gen4
    gap = 18
    ytop = H - 40 * mm * k
    ys = {}
    y = ytop
    for g in range(4, -1, -1):
        ys[g] = y - rowh[g] * mm * k  # dolna krawędź
        y = ys[g] - gap * mm * k
    usable = W - 2 * M
    slotw = usable / 16
    cx = {}
    for i in range(16): cx[(4, i)] = M + (i + 0.5) * slotw
    for g in range(3, -1, -1):
        for i in range(2 ** g): cx[(g, i)] = (cx[(g + 1, 2 * i)] + cx[(g + 1, 2 * i + 1)]) / 2
    cardw = {0: 62, 1: 66, 2: 70, 3: 47, 4: 23.4}
    sizes = {0: ([15, 12, 9, 9], ["DVB", "DV", "DV", "DV"]), 1: ([13, 11, 9, 9], ["DVB", "DV", "DV", "DV"]),
             2: ([12, 10.5, 8.5, 8.5], ["DVB", "DV", "DV", "DV"]), 3: ([11, 10, 8.4, 8.4], ["DVCB", "DVC", "DVC", "DVC"]),
             4: ([9.4, 8.6, 7.4, 7.4], ["DVCB", "DVC", "DVC", "DVC"])}
    roles = {0: "", 1: "rodzice", 2: "dziadkowie", 3: "pradziadkowie", 4: "prapradziadkowie"}
    # linie
    setstroke(c, pal["line"]); c.setLineWidth(0.9 * k); c.setDash()
    for g in range(0, 4):
        for i in range(2 ** g):
            x = cx[(g, i)]; top = ys[g] + rowh[g] * mm * k
            pb = ys[g + 1]; mid = (top + pb) / 2
            xf, xm = cx[(g + 1, 2 * i)], cx[(g + 1, 2 * i + 1)]
            c.line(x, top, x, mid); c.line(xf, mid, xm, mid); c.line(xf, mid, xf, pb); c.line(xm, mid, xm, pb)
    # karty
    for g in range(5):
        for i, pid in enumerate(gens[g]):
            p = P.get(pid)
            w = cardw[g] * mm * k; h = rowh[g] * mm * k
            x0 = cx[(g, i)] - w / 2; y0 = ys[g]
            sd = side_of(g, i)
            setfill(c, pal[sd]); setstroke(c, pal["b" + sd] if sd != "root" else pal["ink"])
            c.setLineWidth((1.4 if g < 3 else 0.9) * k)
            if bw and sd == "mama": c.setDash(3 * k, 2 * k)
            c.roundRect(x0, y0, w, h, 3 * mm * k, stroke=1, fill=1); c.setDash()
            ls = lines(p, short=(g == 4)) if p else ["?"]
            sz, fn = sizes[g]
            text_block(c, x0 + w / 2, y0 + h / 2, ls, [s * k for s in sz], fn, pal["ink"], pal["sub"], maxw=w - 2.5 * mm * k)
        if roles[g]:
            setfill(c, pal["sub"]); c.setFont("DVB", 8 * k)
            c.drawString(M, ys[g] + rowh[g] * mm * k + 2.5 * mm * k, roles[g].upper())
    # brat obok osoby wyjściowej
    s = P.get(SIB) if SIB else None
    if s:
        w = 46 * mm * k; h = 20 * mm * k
        x0 = cx[(0, 0)] + cardw[0] * mm * k / 2 + 14 * mm * k; y0 = ys[0] + (rowh[0] * mm * k - h) / 2
        setstroke(c, pal["line"]); c.setDash(2 * k, 2 * k); c.line(cx[(0, 0)] + cardw[0] * mm * k / 2, y0 + h / 2, x0, y0 + h / 2); c.setDash()
        setfill(c, pal["root"]); setstroke(c, pal["ink"]); c.setLineWidth(0.9 * k)
        c.roundRect(x0, y0, w, h, 3 * mm * k, stroke=1, fill=1)
        text_block(c, x0 + w / 2, y0 + h / 2, ["brat", f"{s['imie']} {s['nazwisko']}"], [8 * k, 11 * k], ["DV", "DVB"], pal["ink"], pal["ink"])
    # legenda boczna
    setfill(c, pal["sub"]); c.setFont("DV", 7.5 * k)
    c.drawString(M, M * 0.8, "Lata życia podano tylko dla osób zmarłych. Źródła: akty metrykalne (Geneteka), dokumenty i relacje rodzinne.")

# ---------- wersja B: wachlarz ----------
def draw_B(c, W, H, bw):
    pal = palette(bw); k = W / (420 * mm)
    cxp, cyp = W / 2, 30 * mm * k
    R = [0, 34, 72, 110, 150, 205]  # mm: promienie granic: centrum(0..34), gen1(34..72) ...
    R = [r * mm * k for r in R]
    setfill(c, pal["ink"]); c.setFont("SER", 24 * k)
    c.drawString(14 * mm * k, H - 20 * mm * k, "Drzewo genealogiczne")
    c.setFont("SER", 16 * k); c.drawString(14 * mm * k, H - 28 * mm * k, KTO)
    c.setFont("DV", 9 * k); setfill(c, pal["sub"])
    c.drawRightString(W - 14 * mm * k, H - 20 * mm * k, "po lewej rodzina taty · po prawej rodzina mamy")
    c.drawRightString(W - 14 * mm * k, H - 25 * mm * k, "lata życia tylko dla osób zmarłych")

    def wedge(r0, r1, a0, a1, fill, stroke, dashed):
        p = c.beginPath()
        p.moveTo(cxp + r1 * math.cos(math.radians(a0)), cyp + r1 * math.sin(math.radians(a0)))
        p.arcTo(cxp - r1, cyp - r1, cxp + r1, cyp + r1, startAng=a0, extent=a1 - a0)
        p.lineTo(cxp + r0 * math.cos(math.radians(a1)), cyp + r0 * math.sin(math.radians(a1)))
        if r0 > 0: p.arcTo(cxp - r0, cyp - r0, cxp + r0, cyp + r0, startAng=a1, extent=a0 - a1)
        p.close()
        setfill(c, fill); setstroke(c, stroke); c.setLineWidth(0.9 * k)
        if dashed: c.setDash(3 * k, 2 * k)
        c.drawPath(p, stroke=1, fill=1); c.setDash()

    sizes = {1: ([12.5, 11, 9, 9], ["DVB", "DV", "DV", "DV"]), 2: ([11, 10, 8.5, 8.5], ["DVB", "DV", "DV", "DV"]),
             3: ([9.5, 8.8, 7.6, 7.6], ["DVCB", "DVC", "DVC", "DVC"]), 4: ([9, 8.4, 7.4, 7.4], ["DVCB", "DVC", "DVC", "DVC"])}
    for g in range(1, 5):
        n = 2 ** g; da = 180 / n
        for i, pid in enumerate(gens[g]):
            a1 = 180 - i * da; a0 = a1 - da
            sd = side_of(g, i)
            wedge(R[g], R[g + 1], a0, a1, pal[sd], pal["b" + sd], bw and sd == "mama")
            p = P.get(pid); ls = lines(p, short=(g == 4)) if p else ["?"]
            am = math.radians((a0 + a1) / 2); rm = (R[g] + R[g + 1]) / 2
            c.saveState(); c.translate(cxp + rm * math.cos(am), cyp + rm * math.sin(am))
            deg = math.degrees(am)
            if g <= 2:  # tekst styczny
                c.rotate(deg - 90); maxw = rm * math.radians(da) * 0.86
            else:       # tekst promieniowy
                c.rotate(deg if deg <= 90 else deg - 180); maxw = (R[g + 1] - R[g]) * 0.9
            sz, fn = sizes[g]
            text_block(c, 0, 0, ls, [s * k for s in sz], fn, pal["ink"], pal["sub"], maxw=maxw)
            c.restoreState()
    # środek: osoba wyjściowa
    wedge(0, R[1], 0, 180, pal["root"], pal["ink"], False)
    k1 = P[ROOT]
    text_block(c, cxp, cyp + R[1] * 0.42, [k1["imie"], k1["nazwisko"]], [14 * k, 12 * k], ["DVB", "DV"], pal["ink"], pal["ink"])
    # podpisy pokoleń na osi poziomej
    setfill(c, pal["sub"]); c.setFont("DVB", 7 * k)
    names = {1: "rodzice", 2: "dziadkowie", 3: "pradziadkowie", 4: "prapradziadkowie"}
    for g in range(1, 5):
        rm = (R[g] + R[g + 1]) / 2
        c.drawCentredString(cxp - rm, cyp - 5 * mm * k, names[g]); c.drawCentredString(cxp + rm, cyp - 5 * mm * k, names[g])
    s = P.get(SIB) if SIB else None
    if s:
        setfill(c, pal["ink"]); c.setFont("DV", 10 * k)
        c.drawCentredString(cxp, cyp - 6 * mm * k, f"brat: {s['imie']} {s['nazwisko']}")

def make(fn, page, draw, bw):
    W, H = landscape(page)
    c = canvas.Canvas(fn, pagesize=(W, H)); c.setTitle("Drzewo genealogiczne: " + KTO)
    draw(c, W, H, bw); c.showPage(); c.save()

def make_preview(fn):
    W, H = landscape(A4)
    c = canvas.Canvas(fn, pagesize=(W, H)); c.setTitle("Podgląd A4 cz-b")
    for d in (draw_A, draw_B):
        d(c, W, H, True); c.showPage()
    c.save()

out = sys.argv[2]
make(out + "/drzewo-A-A3-kolor.pdf", A3, draw_A, False)
make(out + "/drzewo-B-wachlarz-A3-kolor.pdf", A3, draw_B, False)
make_preview(out + "/drzewo-podglad-A4-czarno-bialy.pdf")
print("ok")
