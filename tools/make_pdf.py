import json, sys
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
                                Table, TableStyle, KeepTogether, PageBreak, NextPageTemplate)
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT

SRC, OUT, ROOT = sys.argv[1], sys.argv[2], int(sys.argv[3])

F = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("DV", F + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DVB", F + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DVI", F + "DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFont(TTFont("DVC", F + "DejaVuSansCondensed.ttf"))
pdfmetrics.registerFont(TTFont("DVCB", F + "DejaVuSansCondensed-Bold.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DVB", italic="DVI", boldItalic="DVB")

db = json.load(open(SRC))
P = {p["id"]: p for p in db["persons"]}
def sibs(i): return [p for p in db["persons"] if p.get("rodzenstwoOf") == i]

INK = colors.HexColor("#1f1c17"); MUTED = colors.HexColor("#6f685c"); LINE = colors.HexColor("#8e8676")
M = colors.HexColor("#2f6b8a"); K = colors.HexColor("#b5543a"); BORDER = colors.HexColor("#d8d1c2")
BG_M = colors.HexColor("#eef4f8"); BG_K = colors.HexColor("#faefeb"); BG_N = colors.HexColor("#f5f2eb")

def name(p, zd=True):
    n = " ".join(x for x in [p["imie"], p["nazwisko"]] if x) or "(imię nieznane)"
    if zd and p["rodowe"]: n += f" zd. {p['rodowe']}"
    return n
def dates(p):
    b = ", ".join(x for x in [p["urData"], p["urMiejsce"]] if x)
    d = ", ".join(x for x in [p["zgData"], p["zgMiejsce"]] if x)
    out = []
    if b: out.append("* " + b)
    if d: out.append("† " + d)
    return "  ".join(out)
def role(gen, plec):
    if gen == 0: return "osoba wyjściowa"
    if gen == 1: return "matka" if plec == "K" else "ojciec"
    base = "babcia" if plec == "K" else "dziadek"
    return ("pra" * (gen - 2)) + base if gen > 2 else base

# ---------- zbierz gałąź ----------
gens = {}  # gen -> list of (slot, person)
def walk(i, gen, slot):
    if i is None or i not in P: return
    gens.setdefault(gen, []).append((slot, P[i]))
    walk(P[i]["ojciecId"], gen + 1, slot * 2)
    walk(P[i]["matkaId"], gen + 1, slot * 2 + 1)
walk(ROOT, 0, 0)
GMAX = max(gens)
root = P[ROOT]

# ---------- strona 1: schemat (landscape) ----------
W, H = landscape(A4)
c = canvas.Canvas(OUT, pagesize=landscape(A4))
c.setTitle(f"Przodkowie — {name(root)}"); c.setAuthor("Drzewo rodzinne")

def header(cv, title, sub, w):
    cv.setFillColor(INK); cv.setFont("DVB", 15); cv.drawString(14*mm, H - 14*mm, title)
    cv.setFillColor(MUTED); cv.setFont("DV", 9); cv.drawString(14*mm, H - 19.5*mm, sub)
    cv.setStrokeColor(BORDER); cv.setLineWidth(0.6); cv.line(14*mm, H - 22*mm, w - 14*mm, H - 22*mm)

header(c, f"Przodkowie — {name(root)}", f"Schemat {GMAX+1} pokoleń · linie męskie na niebiesko, żeńskie na czerwono · stan na {db.get('updated','')[:10]}", W)

left, right = 14*mm, W - 14*mm
top, bottom = H - 27*mm, 12*mm
ncols = GMAX + 1
gapx = 7*mm
colw = (right - left - gapx * (ncols - 1)) / ncols
leaf_rows = 2 ** GMAX
rowh = (top - bottom) / leaf_rows
boxh = min(rowh - 1.2*mm, 16*mm)

pos = {}
def box(cv, x, yc, w, h, p, gen):
    plec = p.get("plec")
    cv.setFillColor(BG_K if plec == "K" else BG_M if plec == "M" else BG_N)
    cv.setStrokeColor(K if plec == "K" else M if plec == "M" else BORDER); cv.setLineWidth(0.9)
    cv.roundRect(x, yc - h/2, w, h, 2.2*mm, fill=1, stroke=1)
    small = h < 11*mm
    fr, fn, fe = (5.4, 7.4, 5.6) if small else (6.2, 8.6, 6.4)
    maxw = w - 4*mm
    cv.setFillColor(MUTED); cv.setFont("DVC", fr)
    cv.drawString(x + 2*mm, yc + h/2 - 2.4*mm, role(gen, plec).upper())
    nm = " ".join(x for x in [p["imie"], p["nazwisko"]] if x) or "(imię nieznane)"
    fs = fn
    while pdfmetrics.stringWidth(nm, "DVCB", fs) > maxw and fs > 5.5: fs -= 0.3
    cv.setFillColor(INK); cv.setFont("DVCB", fs); cv.drawString(x + 2*mm, yc - 0.9*mm, nm)
    extra = []
    if p["rodowe"]: extra.append("zd. " + p["rodowe"])
    dt = dates(p)
    if dt: extra.append(dt)
    if extra:
        cv.setFillColor(MUTED); cv.setFont("DVC", fe)
        s = " · ".join(extra)
        while pdfmetrics.stringWidth(s, "DVC", fe) > maxw and len(s) > 4: s = s[:-2]
        cv.drawString(x + 2*mm, yc - h/2 + 1.4*mm, s)

for gen in range(ncols):
    x = left + gen * (colw + gapx)
    span = 2 ** (GMAX - gen)  # ile wierszy liściowych zajmuje slot w tym pokoleniu
    for slot, p in gens.get(gen, []):
        yc = top - (slot * span + span/2) * rowh
        pos[(gen, slot)] = (x, yc)
        box(c, x, yc, colw, boxh, p, gen)
# linie
c.setStrokeColor(LINE); c.setLineWidth(0.8)
for gen in range(ncols - 1):
    for slot, p in gens.get(gen, []):
        x, yc = pos[(gen, slot)]
        kids = [(gen+1, slot*2), (gen+1, slot*2+1)]
        pts = [pos[k] for k in kids if k in pos]
        if not pts: continue
        xr = x + colw; xm = xr + gapx/2
        c.line(xr, yc, xm, yc)
        ys = [py for _, py in pts] + [yc]
        c.line(xm, min(ys), xm, max(ys))
        for px, py in pts: c.line(xm, py, px, py)
c.setFillColor(MUTED); c.setFont("DV", 7)
c.drawRightString(right, 6*mm, "Rodzeństwo i uwagi — na kolejnych stronach")
c.showPage()
c.save()

# ---------- strony 2+: wykaz (portrait) ----------
from pypdf import PdfReader, PdfWriter
import io
buf = io.BytesIO()
PW, PH = A4
st = ParagraphStyle("b", fontName="DV", fontSize=9.2, leading=12.5, textColor=INK)
st_h1 = ParagraphStyle("h1", fontName="DVB", fontSize=15, leading=19, textColor=INK, spaceAfter=2)
st_sub = ParagraphStyle("sub", fontName="DV", fontSize=9, leading=12, textColor=MUTED, spaceAfter=10)
st_gen = ParagraphStyle("gen", fontName="DVB", fontSize=11.5, leading=15, textColor=INK, spaceBefore=10, spaceAfter=4, keepWithNext=1)
st_name = ParagraphStyle("nm", fontName="DVB", fontSize=10, leading=13, textColor=INK)
st_role = ParagraphStyle("rl", fontName="DV", fontSize=7.5, leading=10, textColor=MUTED)
st_small = ParagraphStyle("sm", fontName="DV", fontSize=8.6, leading=11.5, textColor=INK)
st_mut = ParagraphStyle("mu", fontName="DV", fontSize=8.4, leading=11, textColor=MUTED)

def on_page(cv, doc):
    cv.setFillColor(MUTED); cv.setFont("DV", 7.5)
    cv.drawString(16*mm, 9*mm, f"Przodkowie — {name(root)}")
    cv.drawRightString(PW - 16*mm, 9*mm, f"str. {doc.page + 1}")

doc = BaseDocTemplate(buf, pagesize=A4, leftMargin=16*mm, rightMargin=16*mm, topMargin=16*mm, bottomMargin=16*mm)
doc.addPageTemplates([PageTemplate(id="p", frames=[Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="f")], onPage=on_page)])
story = [Paragraph("Wykaz osób według pokoleń", st_h1),
         Paragraph("Każdy wpis: rola względem osoby wyjściowej, imię i nazwisko (nazwisko rodowe), daty, zamieszkanie, rodzeństwo, uwagi. Puste pola pominięto.", st_sub)]

GEN_NAMES = {0: "Osoba wyjściowa", 1: "Rodzice", 2: "Dziadkowie", 3: "Pradziadkowie", 4: "Prapradziadkowie", 5: "Praprapradziadkowie"}
def esc(s): return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

for gen in range(ncols):
    story.append(Paragraph(f"{GEN_NAMES.get(gen, 'Pokolenie '+str(gen))}", st_gen))
    rows = []
    for slot, p in sorted(gens[gen]):
        plec = p.get("plec")
        left_cell = [Paragraph(esc(role(gen, plec)).upper(), st_role), Paragraph(esc(name(p)), st_name)]
        det = []
        dt = dates(p)
        if dt: det.append(esc(dt))
        if p["zam"]: det.append("zam. " + esc(p["zam"]))
        if p["poch"]: det.append("poch. " + esc(p["poch"]))
        if p["zawod"]: det.append(esc(p["zawod"]))
        ss = sibs(p["id"])
        total = p["lrodz"]
        if ss or (total not in ("", None)):
            parts = []
            for s in ss:
                t = esc(name(s))
                if s.get("uwagi", "").strip(): t += f" <font color='#6f685c'>({esc(s['uwagi'].strip())})</font>"
                parts.append(t)
            lab = "Rodzeństwo"
            if total not in ("", None):
                lab += f" ({total}" + (f", znane imiona: {len(ss)}" if ss and int(total) > len(ss) else "") + ")"
            det.append(f"<b>{lab}:</b> " + ("; ".join(parts) if parts else "imiona nieznane"))
        if p.get("uwagi", "").strip() and gen > 0:
            det.append(f"<i>{esc(p['uwagi'].strip())}</i>")
        right_cell = [Paragraph(d, st_small) for d in det] or [Paragraph("brak dalszych danych", st_mut)]
        rows.append([left_cell, right_cell])
    t = Table(rows, colWidths=[58*mm, doc.width - 58*mm])
    t.setStyle(TableStyle([
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("LINEBELOW", (0,0), (-1,-2), 0.4, BORDER),
        ("TOPPADDING", (0,0), (-1,-1), 4), ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING", (0,0), (-1,-1), 2), ("RIGHTPADDING", (0,0), (-1,-1), 4),
    ]))
    story.append(t)

# brakujące
missing = [name(p) for gen in range(ncols) for slot, p in gens[gen] if not p["ojciecId"] and not p["matkaId"]]
if missing:
    story.append(Paragraph("Do ustalenia", st_gen))
    story.append(Paragraph("Nieznani rodzice: " + "; ".join(esc(m) for m in missing) + ".", st_mut))

doc.build(story)

# scal
w = PdfWriter()
for pg in PdfReader(OUT).pages: w.add_page(pg)
buf.seek(0)
for pg in PdfReader(buf).pages: w.add_page(pg)
w.add_metadata({"/Title": f"Przodkowie — {name(root)}"})
with open(OUT, "wb") as f: w.write(f)
print("OK", len(w.pages), "pages")
