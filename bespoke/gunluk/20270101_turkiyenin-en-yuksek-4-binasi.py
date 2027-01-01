"""Özel video: 'Türkiye'nin en yüksek 4 binası' — mimari mavi kopya (blueprint) paftası.
Prusya mavisi bir çizim kâğıdı: ince beyaz ızgara, üstte pafta başlığı. Solda tanıdık ölçek olarak Galata Kulesi
(67 m) baştan beri çizili durur. Her maddede binanın cephe çizimi tabandan yukarıya doğru kat kat "çizilir":
parlak bir tarama çizgisi yükselir, arkasında dış hatlar, kat çizgileri ve cam dikmeleri belirir, yanında ölçü
çizgisi (ok uçlarıyla) uzar ve tepede metre sayacı akar. Çizim yükseldikçe arkadaki ızgara aşağı kayar (kamera
yukarı bakıyormuş hissi). #2 sahnesinde kâğıda "Eyfel Kulesi · 330 m" kesik yatay çizgisi çizilir. En sağda #1'in
yeri baştan beri kesik çizgili "?" yuvası olarak bekler; #1 çizilince Metropol'ün tepesinden ok ile "+51 m" farkı
gösterilir ve #1 Eyfel çizgisini geçer. Tüm ölçek sabit: 1 m = 2 px, yani boylar doğrudan kıyaslanır.
Renk dünyası: Prusya mavisi / lacivert kâğıt, tebeşir beyazı çizgiler; buz camgöbeği (#4), nane (#3),
mercan (#2), #1 altın. Kamera: ızgara paralaksı + sahne boyunca çok hafif yakınlaşma.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("turkiyenin-en-yuksek-4-binasi")
items = topic["maddeler"]                     # smallest -> #1
N = len(items)
VAL = [m["deger"] for m in items]
UNIT = topic["birim"]

CHALK = (232, 242, 255)
DIM = (170, 200, 240)
PANEL = (8, 26, 66)
COLS = [(110, 222, 255), (125, 240, 190), (255, 146, 120), GOLD]
GAL = (190, 205, 230)

S = 2.0                                        # px per metre (fixed scale: 40 px grid = 20 m)
BASE = 1200                                    # ground line
SLOT = [CX + (q - 2) * 165 for q in range(5)]  # Galata, #4, #3, #2, #1 (symmetric around CX)
XS = SLOT[1:]
GX = SLOT[0]
EIFFEL = 330
GALATA = 67

tl = Timeline(topic, OUT, extra={"hook": 0.4, "m0": 0.6, "m1": 0.6, "m2": 0.8, "m3": 2.4, "outro": 1.0})
scenes, TOTAL = tl.scenes, tl.total
D0 = 0.5
DRAW = [1.7, 1.8, 1.9, 2.6]

def sc_start(j): return scenes[j + 1][1]
def yof(m): return BASE - m * S

def built(t, j):
    """fraction of building j drawn at time t."""
    if j < 0: return 0.0
    a = sc_start(j) + D0
    return ease_io(prog(t, a, a + DRAW[j]))

def done_t(j): return sc_start(j) + D0 + DRAW[j]

# ---------------------------------------------------------------- background
def _paper():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - CX) / 1.15) ** 2 + ((yy - 760) * 0.8) ** 2) / 1250
    d = np.clip(d, 0, 1)[..., None]
    inner = np.array([24, 70, 140.0]); outer = np.array([6, 22, 58.0])
    c = inner + (outer - inner) * d ** 0.85
    r = np.random.default_rng(7)
    c += r.normal(0, 2.2, (H, W, 1))                                  # paper grain
    return Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
PAPER = _paper()

def grid(d, off):
    """Blueprint grid; off = vertical scroll (px)."""
    o = off % 200
    for y in np.arange(-200 + o, H + 200, 40):
        major = abs(((y - o) / 200) - round((y - o) / 200)) < 1e-6
        d.line([(0, y), (W, y)], fill=(200, 225, 255, 48 if major else 18), width=2 if major else 1)
    for x in range(20, W, 40):
        major = (x - 20) % 200 == 0
        d.line([(x, 0), (x, H)], fill=(200, 225, 255, 48 if major else 18), width=2 if major else 1)

def cam_off(t):
    """grid scroll: follows the height currently being drawn (camera tilting up)."""
    h = 0.0
    for j in range(N):
        h += VAL[j] * 0.35 * built(t, j)
    return h * S * 0.35 + 6 * math.sin(t * 0.5)

def ground(d, t):
    d.line([(60, BASE), (W - 60, BASE)], fill=CHALK + (230,), width=4)
    for x in range(60, W - 60, 22):                                   # hatched ground
        d.line([(x, BASE + 4), (x - 16, BASE + 22)], fill=CHALK + (70,), width=2)

# ---------------------------------------------------------------- building geometry (metres, x offsets px)
def shape(j):
    """List of polygons [(dx, m), ...] + list of extra lines, for building j (or 'g' for Galata)."""
    if j == "g":
        h = GALATA
        body = [(-22, 0), (22, 0), (22, .62 * h), (27, .64 * h), (27, .70 * h), (20, .72 * h), (0, h), (-20, .72 * h), (-27, .70 * h), (-27, .64 * h), (-22, .62 * h)]
        return [body], [], 22
    h = VAL[j]
    if j == 0:        # slanted-top slab + antenna
        body = [(-48, 0), (48, 0), (48, .84 * h), (-48, .93 * h)]
        return [body], [((-20, .91 * h), (-20, h))], 48
    if j == 1:        # twin towers
        a = [(-55, 0), (-10, 0), (-10, .96 * h), (-16, h), (-49, h), (-55, .96 * h)]
        b = [(10, 0), (55, 0), (55, .96 * h), (49, h), (16, h), (10, .96 * h)]
        return [a, b], [], 55
    if j == 2:        # body + tapered crown + spire
        body = [(-50, 0), (50, 0), (50, .80 * h), (30, .90 * h), (-30, .90 * h), (-50, .80 * h)]
        return [body], [((0, .90 * h), (0, h))], 50
    # #1: tall body with chamfered top
    body = [(-52, 0), (52, 0), (52, .86 * h), (22, .985 * h), (22, h), (-22, h), (-22, .985 * h), (-52, .86 * h)]
    return [body], [], 52

def clip_poly(pts, ycut):
    """keep the part of polygon pts (screen coords) with y >= ycut."""
    out = []
    n = len(pts)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        pin, qin = p[1] >= ycut, q[1] >= ycut
        if pin: out.append(p)
        if pin != qin:
            f = (ycut - p[1]) / (q[1] - p[1])
            out.append((p[0] + f * (q[0] - p[0]), ycut))
    return out

def draw_building(d, x, j, frac, col, al=1.0, glow=True):
    if frac <= 0 or al <= 0: return None
    polys, lines, hw = shape(j)
    h = GALATA if j == "g" else VAL[j]
    ycut = yof(h * frac) - 0.5
    A = int(255 * al)
    for poly in polys:
        sp = [(x + dx, yof(m)) for dx, m in poly]
        cp = clip_poly(sp, ycut)
        if len(cp) >= 3:
            d.polygon(cp, fill=col + (int(38 * al),))
            # floor lines every 12 m, mullions
            xs = [p[0] for p in sp]; l, r = min(xs), max(xs)
            ytop = min(p[1] for p in sp)
            for mm in np.arange(12, h, 12):
                y = yof(mm)
                if y < ycut or y < ytop + 4: continue
                # width of polygon at y: approximate by body bounds (shapes are near-rect below crown)
                d.line([(l + 4, y), (r - 4, y)], fill=CHALK + (int(55 * al),), width=1)
            step = 16
            for xx in np.arange(l + step, r - 4, step):
                d.line([(xx, max(ycut, yof(.75 * h) if j != "g" else yof(.6 * h))), (xx, BASE - 3)], fill=CHALK + (int(40 * al),), width=1)
            d.line(cp + [cp[0]], fill=col + (A,), width=4, joint="curve")
    for (dx1, m1), (dx2, m2) in lines:
        y1, y2 = yof(m1), max(yof(m2), ycut)
        if y2 < y1:
            d.line([(x + dx1, y1), (x + dx2, y2)], fill=col + (A,), width=4)
    if glow and frac < 0.999:                                          # scan line
        d.line([(x - hw - 30, ycut), (x + hw + 30, ycut)], fill=(255, 255, 255, int(200 * al)), width=3)
        d.line([(x - hw - 50, ycut), (x + hw + 50, ycut)], fill=(255, 255, 255, int(60 * al)), width=9)
    return ycut

def dim_line(d, x, m, col, al):
    """vertical dimension line from ground to height m, right side of the building at x."""
    if al <= 0 or m <= 0: return
    y0, y1 = BASE, yof(m)
    A = int(220 * al)
    d.line([(x, y0), (x, y1)], fill=col + (A,), width=2)
    d.line([(x - 9, y1), (x + 9, y1)], fill=col + (A,), width=2)
    d.line([(x - 9, y0), (x + 9, y0)], fill=col + (A,), width=2)
    d.polygon([(x, y1), (x - 6, y1 + 14), (x + 6, y1 + 14)], fill=col + (A,))

def value_label(d, x, top, v, col, al, size=40):
    if al <= 0: return
    text(d, (x, top - 30), f"{num(int(round(v)))} {UNIT}", F("black", size), col + (int(255 * al),),
         stroke=5, stroke_fill=(4, 14, 40, 230))

def rank_badge(d, j, al):
    if al <= 0: return
    x = XS[j]
    d.rounded_rectangle([x - 42, BASE + 14, x + 42, BASE + 58], 14, fill=PANEL + (int(230 * al),), outline=COLS[j] + (int(230 * al),), width=3)
    text(d, (x, BASE + 36), f"#{N - j}", F("black", 34), COLS[j] + (int(255 * al),))

def galata(d, al):
    if al <= 0: return
    draw_building(d, GX, "g", 1.0, GAL, al, glow=False)
    top = yof(GALATA)
    text(d, (GX, top - 30), f"{GALATA} m", F("black", 36), GAL + (int(255 * al),), stroke=4, stroke_fill=(4, 14, 40, 230))
    text(d, (GX, top - 112), "Galata", F("bold", 34), CHALK + (int(240 * al),), stroke=4, stroke_fill=(4, 14, 40, 230))
    text(d, (GX, top - 74), "Kulesi", F("bold", 34), CHALK + (int(240 * al),), stroke=4, stroke_fill=(4, 14, 40, 230))

def ghost(d, al):
    if al <= 0: return
    x = XS[3]; l, r = x - 52, x + 52; top = 560
    c = CHALK + (int(110 * al),)
    for y in range(top, BASE - 8, 26):
        d.line([(l, y), (l, y + 13)], fill=c, width=3); d.line([(r, y), (r, y + 13)], fill=c, width=3)
    for xx in range(int(l), int(r), 26):
        d.line([(xx, top), (xx + 13, top)], fill=c, width=3)
    text(d, (x, (top + BASE) / 2), "?", F("black", 100), CHALK + (int(160 * al),))

def eiffel_line(d, p):
    if p <= 0: return
    y = yof(EIFFEL)
    xe = lerp(140, 940, p)
    for xx in range(140, int(xe), 24):
        d.line([(xx, y), (min(xx + 13, xe), y)], fill=CHALK + (200,), width=3)
    al = prog(p, 0.4, 1.0)
    d.text((148, y - 12), "Eyfel Kulesi · 330 m", font=F("bold", 34), fill=CHALK + (int(245 * al),), anchor="ls",
           stroke_width=4, stroke_fill=(4, 14, 40, 230))

def header(d, al):
    if al <= 0: return
    text(d, (CX, 262), "YÜKSEKLİK PAFTASI", F("black", 62), CHALK + (int(255 * al),), stroke=5, stroke_fill=(4, 14, 40, 220))
    text(d, (CX, 330), "ölçekli çizim · 1 kare = 20 m", F("semi", 36), DIM + (int(240 * al),), stroke=3, stroke_fill=(4, 14, 40, 200))

def draw_card(d, t, j, a, b):
    m = items[j]
    ap = ease_out(prog(t, a + 0.5, a + 0.95)); out = prog(t, b - 0.4, b)
    al = ap * (1 - out)
    if al <= 0: return
    top = 1276 + 40 * (1 - ap)
    acc = COLS[j]
    d.rounded_rectangle([110, top, 970, top + 244], 28, fill=PANEL + (int(240 * al),), outline=acc + (int(230 * al),), width=4)
    text(d, (186, top + 50), f"#{N - j}", F("black", 66), acc + (int(255 * al),))
    d.text((252, top + 50), m["ad"], font=fit_font("black", m["ad"], 680, 56), fill=CHALK + (int(255 * al),), anchor="lm")
    vs = f"{num(VAL[j])} {UNIT}"; ys = m["yer"]
    fv, fy = F("black", 46), F("bold", 36)
    sep = "   ·   "
    wv, ws, wy = fv.getlength(vs), fy.getlength(sep), fy.getlength(ys)
    x0 = CX - (wv + ws + wy) / 2
    d.text((x0, top + 112), vs, font=fv, fill=acc + (int(255 * al),), anchor="lm")
    d.text((x0 + wv, top + 112), sep, font=fy, fill=DIM + (int(245 * al),), anchor="lm")
    d.text((x0 + wv + ws, top + 112), ys, font=fy, fill=DIM + (int(245 * al),), anchor="lm")
    text(d, (CX, top + 176), " ".join(m["bilgi"]) if fy.getlength(" ".join(m["bilgi"])) < 800 else m["bilgi"][0],
         F("bold", 38), CHALK + (int(245 * al),))
    if fy.getlength(" ".join(m["bilgi"])) >= 800:
        text(d, (CX, top + 218), m["bilgi"][1], F("bold", 38), CHALK + (int(245 * al),))

def diff_bracket(d, p):
    """#1 vs #2: dashed from Metropol top to #1 side, arrow up to #1's top, '+51 m' pill."""
    if p <= 0: return
    y2, y1 = yof(VAL[2]), yof(VAL[3])
    xa = XS[3] - 52 - 18
    A = int(235 * p)
    for xx in range(int(XS[2] + 50), int(xa), 16):
        d.line([(xx, y2), (xx + 8, y2)], fill=GOLD + (A,), width=3)
    ye = lerp(y2, y1, ease_out(prog(p, 0.2, 1.0)))
    d.line([(xa, y2), (xa, ye)], fill=GOLD + (A,), width=4)
    d.polygon([(xa, ye - 4), (xa - 9, ye + 14), (xa + 9, ye + 14)], fill=GOLD + (A,))
    d.line([(xa - 10, y2), (xa + 10, y2)], fill=GOLD + (A,), width=3)
    pa = prog(p, 0.6, 1.0)
    if pa > 0:
        s = f"+{VAL[3] - VAL[2]} {UNIT}"
        cx, cy = 668, 452
        d.rounded_rectangle([cx - 78, cy - 30, cx + 78, cy + 30], 30, fill=(40, 30, 0, int(235 * pa)), outline=GOLD + (int(255 * pa),), width=3)
        text(d, (cx, cy), s, F("black", 40), GOLD + (int(255 * pa),))

# ---------------------------------------------------------------- frame
def frame(t):
    i, k, a, b = tl.at(t)
    img = PAPER.copy()
    d = ImageDraw.Draw(img, "RGBA")
    grid(d, cam_off(t))

    if k == "hook":
        out = prog(t, b - 0.4, b)
        # generic skyline sketch drawing itself across the sheet
        rr = np.random.default_rng(12)
        jit = rr.uniform(-40, 40, 6)
        ground(d, t)
        for q in range(-5, 6):
            w = 64; xs = CX + q * 76 - w / 2
            hh = 110 + 250 * (1 - abs(q) / 5.5) ** 1.2 + jit[abs(q)]
            p = ease_io(prog(t, 0.2 + (5 - abs(q)) * 0.12, 1.2 + (5 - abs(q)) * 0.12))
            if p > 0:
                top = BASE - hh * 1.6 * p
                al = int(150 * (1 - out))
                d.rectangle([xs, top, xs + w, BASE], fill=(200, 225, 255, int(22 * (1 - out))), outline=CHALK + (al,), width=3)
                for yy in np.arange(BASE - 24, top + 6, -24):
                    d.line([(xs + 6, yy), (xs + w - 6, yy)], fill=CHALK + (int(40 * (1 - out)),), width=1)
                if p < 0.99:
                    d.line([(xs - 12, top), (xs + w + 12, top)], fill=(255, 255, 255, int(210 * (1 - out))), width=3)
        for n_, (s, sz, col, y) in enumerate([(topic["baslik"][0], 74, CHALK, 300),
                                               (topic["baslik"][1], 98, GOLD, 398),
                                               (topic["baslik"][2], 86, CHALK, 496)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y + 30 * (1 - ap)), s, fit_font("black", s, 800, sz), col + (int(255 * clamp(ap) * (1 - out)),),
                 stroke=7, stroke_fill=(4, 14, 40, 225))
        hp = ease_out(prog(t, 1.0, 1.5)) * (1 - out)
        d.rounded_rectangle([120, 1290, 960, 1500], 32, fill=PANEL + (int(240 * hp),), outline=GOLD + (int(220 * hp),), width=4)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1352 + n_ * 84), s, fit_font("black" if n_ else "bold", s, 780, 56 if n_ else 48),
                 (GOLD if n_ else CHALK) + (int(255 * hp),))
        return img

    ground(d, t)
    if k == "outro":
        galata(d, 1.0)
        eiffel_line(d, 1.0)
        for j in range(N):
            top = draw_building(d, XS[j], j, 1.0, COLS[j], glow=False)
            dim_line(d, XS[j] + shape(j)[2] + 14, VAL[j], COLS[j], 0.8)
            value_label(d, XS[j], top, VAL[j], COLS[j], 1.0, 44 if j == 3 else 40)
            rank_badge(d, j, 1.0)
        bp = ease_back(prog(t, a + 0.1, a + 0.6)); bal = clamp(bp)
        text(d, (CX, 262 + 30 * (1 - bp)), topic["kapanis_ust"], F("black", 64), CHALK + (int(255 * bal),), stroke=6, stroke_fill=(4, 14, 40, 220))
        text(d, (CX, 340 + 30 * (1 - bp)), topic["kapanis_vurgu"], F("black", 72), GOLD + (int(255 * bal),), stroke=6, stroke_fill=(4, 14, 40, 220))
        lp = ease_out(prog(t, a + 0.3, a + 0.8))
        d.rounded_rectangle([110, 1282, 970, 1530], 28, fill=PANEL + (int(240 * lp),), outline=GOLD + (int(160 * lp),), width=3)
        for jj in range(N):
            j = N - 1 - jj
            y = 1322 + jj * 56
            p = ease_out(prog(t, a + 0.5 + jj * 0.12, a + 1.0 + jj * 0.12))
            d.text((150, y), f"#{N - j}", font=F("black", 36), fill=COLS[j] + (int(255 * p),), anchor="lm")
            d.text((230, y), items[j]["ad"], font=fit_font("bold", items[j]["ad"], 500, 36), fill=CHALK + (int(255 * p),), anchor="lm")
            d.text((930, y), f"{num(VAL[j])} {UNIT}", font=F("black", 36), fill=COLS[j] + (int(255 * p),), anchor="rm")
        return img

    j = int(k[1:])
    hal = ease_out(prog(t, scenes[1][1] - 0.1, scenes[1][1] + 0.4))
    header(d, hal)
    galata(d, hal)
    ghost(d, hal * (1 - prog(t, sc_start(3) + 0.1, sc_start(3) + 0.5)))
    if j >= 2:
        eiffel_line(d, 1.0 if j > 2 else ease_io(prog(t, done_t(2) + 0.3, done_t(2) + 1.3)))
    for q in range(j + 1):
        fr = built(t, q)
        top = draw_building(d, XS[q], q, fr, COLS[q])
        if top is None: continue
        dim_line(d, XS[q] + shape(q)[2] + 14, VAL[q] * fr, COLS[q], 0.8)
        value_label(d, XS[q], top, VAL[q] * fr, COLS[q], 1.0 if q < j else ease_out(prog(t, a + D0, a + D0 + 0.3)),
                    44 if q == 3 else 40)
        rank_badge(d, q, 1.0 if q < j else ease_out(prog(t, a + 0.3, a + 0.7)))
    if j == 3:
        dn = done_t(3)
        diff_bracket(d, ease_out(prog(t, dn + 0.2, dn + 1.2)))
        sp = prog(t, dn, dn + 2.2)                                     # sparkles at #1's top
        if 0 < sp < 1:
            rr_ = np.random.default_rng(9)
            topy = yof(VAL[3])
            for q in range(22):
                qx = XS[3] + rr_.uniform(-80, 80); qy = rr_.uniform(topy - 40, topy + 320)
                ph = clamp(sp * 2.2 - q / 22)
                if 0 < ph < 1:
                    s_ = 14 * math.sin(math.pi * ph)
                    d.polygon([(qx, qy - s_), (qx + s_ * .3, qy), (qx, qy + s_), (qx - s_ * .3, qy)], fill=(255, 246, 200, 235))
                    d.polygon([(qx - s_, qy), (qx, qy - s_ * .3), (qx + s_, qy), (qx, qy + s_ * .3)], fill=(255, 246, 200, 235))
    draw_card(d, t, j, a, b)
    return img

# ---------------------------------------------------------------- audio
def pen(dur, seed, sr=44100):
    """soft pen-on-paper scratch."""
    n = int(dur * sr); x = np.arange(n) / sr
    r = np.random.default_rng(seed)
    nz = r.standard_normal(n)
    nz = nz - np.convolve(nz, np.ones(6) / 6, mode="same")           # high-pass-ish
    env = (0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 3.1 * x))) * np.minimum(1, x / 0.08) * np.minimum(1, (dur - x) / 0.15)
    return 0.05 * nz * env

def build_audio():
    bed = soft_music(TOTAL, bpm=88)
    amb = ambient_bed(TOTAL, root=49.0, chord=(196.0, 246.9, 293.7), seed=17); n = min(len(bed), len(amb))
    bed[:n] += 0.25 * amb[:n]
    add_sound(bed, 0.3, pen(2.0, 3) * 0.7)
    for j in range(N):
        a = sc_start(j)
        add_sound(bed, max(0, a - 0.25), whoosh(seed=5 + j) * 0.5)
        add_sound(bed, a + 0.55, pop())
        add_sound(bed, a + D0, pen(DRAW[j], 10 + j))
        add_sound(bed, done_t(j) + 0.02, ping(f=1100 if j < N - 1 else 1480))
    add_sound(bed, done_t(2) + 0.3, pen(1.0, 40) * 0.6)
    add_sound(bed, done_t(3) + 0.9, pop() * 0.8)
    add_sound(bed, scenes[-1][1] - 0.3, whoosh(seed=9))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        sc_ = scenes
        print(stills(frame, [2.4, sc_[1][1] + 1.4, sc_[2][1] + 3.0, sc_[3][1] + 4.0, sc_[4][1] + 1.6,
                             sc_[4][1] + 4.6, sc_[5][1] + 2.0], OUT))
        print("toplam", TOTAL, [(k, round(a, 1), round(b, 1)) for k, a, b in scenes])
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
