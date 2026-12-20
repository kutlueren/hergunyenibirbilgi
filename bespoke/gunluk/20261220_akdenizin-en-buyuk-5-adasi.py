"""Özel video: 'Akdeniz'in en büyük 5 adası' — üst üste bindirilen ada silüetleri.
Kobalt mavisi bir deniz haritası (ince enlem/boylam ızgarası, köşede pusula gülü). Ortada her adanın
sadeleştirilmiş, gerçek alanıyla ölçekli silüeti belirir; önceki adalar kesik çizgili hayalet konturlar
olarak aynı merkezde kalır, böylece büyüme doğrudan görünür. Kamera her yeni adada geri çekilir (zoom-out):
ada ne kadar büyükse, öncekiler o kadar küçülür. Tanıdık ölçek: kesik çizgili 'İstanbul ili' dairesi
(5.461 km²) ve kartta "≈ X İstanbul". Renk dünyası: Akdeniz kobaltı, kireçtaşı beyazı kara, zeytin yeşili
tepeler, kiremit turuncusu vurgu; #1'de altın ve Etna dumanı.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("akdenizin-en-buyuk-5-adasi")
items = topic["maddeler"]                           # smallest -> #1
N = len(items)
VAL = [m["deger"] for m in items]
IST = 5461                                          # İstanbul ili yüzölçümü, km²
SY = 790                                            # stage centre (screen y)
FIT_W, FIT_H = 600, 520                             # the current island fits into this box
INK = (6, 22, 52)
LIME = (244, 238, 222)                              # limestone land
OLIVE = (122, 140, 78)
TERRA = (226, 104, 58)
SAND = (232, 206, 150)
PANEL = (8, 28, 66)
GHOST = [(255, 170, 120), (170, 220, 255), (200, 240, 170), (255, 220, 140)]

# ---------------------------------------------------------------- simplified outlines (x east, y north; arbitrary units)
RAW = [
    # 5 Girit: long and thin, east-west
    [(-130, 10), (-118, 26), (-90, 20), (-62, 31), (-30, 24), (0, 36), (30, 30), (60, 24), (90, 29), (118, 19), (132, 30),
     (137, 14), (120, 0), (90, -10), (60, -14), (30, -21), (0, -24), (-30, -15), (-60, -12), (-90, -16), (-120, -10), (-134, -2)],
    # 4 Korsika: north-south with the cape finger
    [(0, 92), (8, 80), (10, 60), (25, 40), (35, 10), (40, -20), (35, -50), (25, -75), (10, -92), (-5, -85), (-20, -62),
     (-36, -40), (-42, -10), (-30, 10), (-38, 30), (-20, 45), (-8, 60), (-5, 80)],
    # 3 Kıbrıs: body plus the north-east peninsula
    [(-110, 0), (-95, 25), (-60, 35), (-20, 40), (20, 45), (50, 50), (90, 70), (128, 92), (118, 76), (80, 50), (55, 30),
     (50, 10), (40, -15), (10, -30), (-20, -45), (-50, -40), (-80, -30), (-105, -20)],
    # 2 Sardinya: tall block
    [(-50, 130), (-20, 136), (10, 120), (40, 128), (55, 100), (60, 60), (66, 20), (70, -20), (65, -60), (55, -100), (30, -130),
     (0, -136), (-30, -125), (-56, -110), (-50, -80), (-62, -40), (-70, 0), (-62, 40), (-72, 80), (-60, 110)],
    # 1 the triangle
    [(-140, 60), (-100, 70), (-50, 65), (0, 62), (50, 68), (100, 75), (122, 80), (115, 40), (96, 0), (86, -40), (92, -82),
     (60, -70), (20, -55), (-20, -40), (-60, -15), (-100, 10), (-140, 30), (-152, 45)],
]

def poly_area(p):
    return 0.5 * abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p))))

def smooth(p, it=2):                                 # Chaikin smoothing -> organic coastline
    for _ in range(it):
        q = []
        for i in range(len(p)):
            a, b = p[i], p[(i + 1) % len(p)]
            q += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
        p = q
    return p

def to_km(j):
    p = smooth(RAW[j])
    k = math.sqrt(VAL[j] / poly_area(p))
    cx = sum(x for x, _ in p) / len(p); cy = sum(y for _, y in p) / len(p)
    return [((x - cx) * k, -(y - cy) * k) for x, y in p]      # screen y down

SHAPES = [to_km(j) for j in range(N)]
EXT = [(max(x for x, _ in s) - min(x for x, _ in s), max(y for _, y in s) - min(y for _, y in s)) for s in SHAPES]
IST_R = math.sqrt(IST / math.pi)

def fit_scale(j):                                    # px per km so island j fits the box
    return min(FIT_W / EXT[j][0], FIT_H / EXT[j][1])

# ---------------------------------------------------------------- timeline
tl = Timeline(topic, OUT, extra={"hook": 0.4, "m0": 0.5, "m1": 0.5, "m2": 0.7, "m3": 0.4, "m4": 1.5})
scenes, TOTAL = tl.scenes, tl.total
ZOOM = 1.1

def scale_at(t):
    i, k, a, b = tl.at(t)
    if k == "hook": return fit_scale(0) * 1.25
    if k == "outro": return fit_scale(N - 1)
    j = int(k[1:])
    s0 = fit_scale(j - 1) if j > 0 else fit_scale(0) * 1.25
    return math.exp(lerp(math.log(s0), math.log(fit_scale(j)), ease_io(prog(t, a, a + ZOOM))))

def grow_at(j, t):
    """0..1 how much island j has 'risen' out of the sea."""
    i, k, a, b = tl.at(t)
    if k == "hook": return 0.0
    cur = N if k == "outro" else int(k[1:])
    if j < cur: return 1.0
    if j > cur: return 0.0
    return ease_out(prog(t, a + ZOOM * 0.6, a + ZOOM + 0.7))

# ---------------------------------------------------------------- sea / chart background
def make_sea():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    top, bot = np.array([22, 78, 168], np.float32), np.array([6, 34, 92], np.float32)
    f = (yy / H)[..., None] ** 0.9
    img = top + (bot - top) * f
    r = np.hypot(xx - CX, yy - SY) / 1100
    img *= (1.08 - 0.35 * np.clip(r, 0, 1) ** 1.6)[..., None]
    rng = np.random.default_rng(20)
    nz = np.array(Image.fromarray((rng.random((H // 8, W // 8)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32)
    img += ((nz - 128) / 128 * 6)[..., None]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

SEA = make_sea()
rng = np.random.default_rng(7)
SPARK = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(10, 26), rng.uniform(0, 6.28)) for _ in range(90)]

def draw_chart(d, t, sc):
    """lat/long grid that scales with the camera, and the sparkles."""
    step = 50 * sc                                   # a line every 50 km
    while step < 90: step *= 2
    for k in range(-12, 13):
        x = CX + k * step
        if 0 <= x <= W: d.line([(x, 0), (x, H)], fill=(160, 200, 255, 30), width=2)
        y = SY + k * step
        if 0 <= y <= H: d.line([(0, y), (W, y)], fill=(160, 200, 255, 30), width=2)
    for x, y, ln, ph in SPARK:
        yy = (y + t * 9) % H
        a = int(40 + 40 * math.sin(t * 1.6 + ph))
        d.arc([x - ln, yy - 6, x + ln, yy + 6], 200, 340, fill=(220, 236, 255, max(0, a)), width=2)

def draw_compass(d, x, y, r, t, al):
    if al <= 0: return
    A = lambda v: int(v * al)
    rot = math.radians(6 * math.sin(t * 0.4))
    d.ellipse([x - r, y - r, x + r, y + r], outline=(220, 232, 255, A(90)), width=2)
    for k in range(8):
        th = rot + k * math.pi / 4 - math.pi / 2
        L = r * (0.95 if k % 2 == 0 else 0.55)
        tip = (x + L * math.cos(th), y + L * math.sin(th))
        s1 = (x + 0.14 * r * math.cos(th + math.pi / 2), y + 0.14 * r * math.sin(th + math.pi / 2))
        s2 = (x + 0.14 * r * math.cos(th - math.pi / 2), y + 0.14 * r * math.sin(th - math.pi / 2))
        col = TERRA if k == 0 else (220, 232, 255)
        d.polygon([s1, tip, s2], fill=col + (A(150 if k % 2 == 0 else 90),))
    d.text((x + (r + 22) * math.cos(rot - math.pi / 2), y + (r + 22) * math.sin(rot - math.pi / 2)), "K",
           font=F("bold", 30), fill=(230, 240, 255, A(170)), anchor="mm")

def dashed_poly(d, pts, col, width=3, dash=14, gap=10):
    pts = pts + [pts[0]]
    acc, on = 0.0, True
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = math.hypot(x1 - x0, y1 - y0); s = 0.0
        while s < L:
            seg = min((dash if on else gap) - acc, L - s)
            if on:
                f0, f1 = s / L, (s + seg) / L
                d.line([(x0 + (x1 - x0) * f0, y0 + (y1 - y0) * f0), (x0 + (x1 - x0) * f1, y0 + (y1 - y0) * f1)], fill=col, width=width)
            s += seg; acc += seg
            if acc >= (dash if on else gap): acc, on = 0.0, not on

def scr(j, sc, g=1.0):
    return [(CX + x * sc * g, SY + y * sc * g) for x, y in SHAPES[j]]

def draw_island(img, j, sc, g, t, gold=False):
    """filled island with shallows, beach, land and olive hills; g = rise 0..1."""
    if g <= 0: return
    gg = 0.6 + 0.4 * ease_back(g)
    al = clamp(g * 1.6)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay, "RGBA")
    ld.polygon(scr(j, sc * 1.07, gg), fill=(110, 200, 235, int(120 * al)))
    lay = lay.filter(ImageFilter.GaussianBlur(14))
    ld = ImageDraw.Draw(lay, "RGBA")
    ld.polygon(scr(j, sc * 1.025, gg), fill=SAND + (int(255 * al),))
    ld.polygon(scr(j, sc, gg), fill=(GOLD if gold else LIME) + (int(255 * al),))
    img.alpha_composite(lay)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    r = np.random.default_rng(j + 3)
    pts = SHAPES[j]
    for _ in range(34):                              # olive hills
        a_, b_ = pts[r.integers(len(pts))], pts[r.integers(len(pts))]
        f = r.uniform(0.25, 0.75); u = r.uniform(0.1, 0.75)
        x = (a_[0] * f + b_[0] * (1 - f)) * u; y = (a_[1] * f + b_[1] * (1 - f)) * u
        rr = r.uniform(0.035, 0.075) * min(EXT[j]) * sc * gg
        cx_, cy_ = CX + x * sc * gg, SY + y * sc * gg
        col = (196, 150, 40) if gold else OLIVE
        ld.ellipse([cx_ - rr, cy_ - rr * 0.7, cx_ + rr, cy_ + rr * 0.7], fill=col + (int(255 * al),))
    lay.putalpha(lay.getchannel("A").point(lambda v: int(v * 0.4)))
    img.alpha_composite(lay)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    ld.line(scr(j, sc, gg) + [scr(j, sc, gg)[0]], fill=(TERRA if not gold else (180, 110, 10)) + (int(220 * al),), width=4)
    img.alpha_composite(lay)

def draw_etna(d, j, sc, t, al):
    """volcano on the east of the #1 island with a puff of smoke."""
    if al <= 0: return
    xs = [p[0] for p in SHAPES[j]]; ys = [p[1] for p in SHAPES[j]]
    ex, ey = max(xs) * 0.55, min(ys) * 0.02
    x, y = CX + ex * sc, SY + ey * sc
    A = lambda v: int(v * al)
    d.polygon([(x - 46, y + 30), (x, y - 40), (x + 46, y + 30)], fill=(120, 70, 50, A(255)), outline=INK + (A(200),))
    d.polygon([(x - 13, y - 20), (x, y - 40), (x + 13, y - 20)], fill=(250, 250, 250, A(255)))
    d.ellipse([x - 7, y - 46, x + 7, y - 36], fill=(255, 90, 40, A(255)))
    for k in range(4):
        ph = (t * 0.5 + k * 0.25) % 1
        r = 10 + 26 * ph
        d.ellipse([x + 14 * ph * 3 - r, y - 50 - 90 * ph - r, x + 14 * ph * 3 + r, y - 50 - 90 * ph + r],
                  fill=(235, 235, 240, A(150 * (1 - ph))))

def draw_istanbul(d, sc, al, label=True):
    if al <= 0: return
    r = IST_R * sc
    pts = [(CX + r * math.cos(2 * math.pi * k / 90), SY + r * math.sin(2 * math.pi * k / 90)) for k in range(90)]
    dashed_poly(d, pts, (255, 255, 255, int(200 * al)), width=3)
    if not label: return
    f = F("bold", 32); w = f.getlength("İstanbul ili")
    y = SY + r + 30
    d.rounded_rectangle([CX - w / 2 - 16, y - 24, CX + w / 2 + 16, y + 24], 22, fill=PANEL + (int(200 * al),))
    text(d, (CX, y), "İstanbul ili", f, (255, 255, 255, int(235 * al)))

# ---------------------------------------------------------------- texts
def header(d, t, j, al):
    if al <= 0: return
    A = int(255 * al)
    text(d, (CX, 262), "AKDENİZ'İN EN BÜYÜK ADALARI", F("black", 42), (230, 240, 255, A), stroke=4, stroke_fill=INK + (A,))
    g = grow_at(j, t)
    v = VAL[j] * g
    s = num(int(round(v)))
    col = GOLD if j == N - 1 else (255, 255, 255)
    f1, f2 = F("black", 108), F("bold", 56)
    w1, w2 = f1.getlength(s), f2.getlength(" km²")
    x0 = CX - (w1 + w2) / 2
    d.text((x0, 396), s, font=f1, fill=col + (A,), anchor="ls", stroke_width=6, stroke_fill=INK + (A,))
    d.text((x0 + w1, 396), " km²", font=f2, fill=(255, 255, 255, A), anchor="ls", stroke_width=4, stroke_fill=INK + (A,))

def draw_card(d, t, j, a, b):
    m = items[j]
    ap = ease_out(prog(t, a + ZOOM, a + ZOOM + 0.45)); out = prog(t, b - 0.3, b)
    al = ap * (1 - out)
    if al <= 0: return
    A = lambda x: int(x * al)
    top = 1170 + 50 * (1 - ap)
    col = GOLD if j == N - 1 else TERRA
    d.rounded_rectangle([110, top, 970, top + 345], 34, fill=PANEL + (A(225),), outline=col + (A(235),), width=4)
    text(d, (200, top + 80), f"#{m['sira']}", F("black", 92), col + (A(255),))
    nf = fit_font("black", m["ad"], 600, 66)
    d.text((295, top + 60), m["ad"], font=nf, fill=(255, 255, 255, A(255)), anchor="lm")
    d.text((295, top + 118), m["yer"], font=F("semi", 36), fill=(170, 205, 255, A(245)), anchor="lm")
    for k, line in enumerate(m["bilgi"]):
        d.text((160, top + 196 + k * 50), line, font=F("bold", 38), fill=(255, 255, 255, A(245)), anchor="lm")
    ratio = VAL[j] / IST
    s = f"≈ {num(round(ratio, 1))} İstanbul ili"
    d.text((160, top + 302), s, font=F("bold", 34), fill=col + (A(255),), anchor="lm")

def frame(t):
    i, k, a, b = tl.at(t)
    sc = scale_at(t)
    img = SEA.copy()
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); draw_chart(ImageDraw.Draw(ov), t, sc)
    img.alpha_composite(ov); d = ImageDraw.Draw(img, "RGBA")
    cur = N if k == "outro" else (-1 if k == "hook" else int(k[1:]))
    if k != "outro": draw_compass(d, 870, 1000 if k != "hook" else 1020, 62, t, 0.9)

    if k == "outro":
        # all five side by side, small, each at the same scale
        ap = ease_out(prog(t, a, a + 0.9))
        s2 = lerp(sc, fit_scale(N - 1) * 0.42, ap)
        pos = [(-250, -170), (0, -190), (250, -170), (-170, 150), (170, 150)]
        for j in range(N):
            ox, oy = pos[j][0] * ap, pos[j][1] * ap
            pts = [(CX + ox + x * s2, SY + oy + y * s2) for x, y in SHAPES[j]]
            d.polygon(pts, fill=(GOLD if j == N - 1 else LIME) + (255,), outline=TERRA + (255,))
            lab_y = SY + oy + max(y for _, y in SHAPES[j]) * s2 + 30
            text(d, (CX + ox, lab_y), items[j]["ad"], F("bold", 36), (255, 255, 255, int(255 * ap)), stroke=4, stroke_fill=INK + (220,))
        bp = ease_back(prog(t, a + 0.3, a + 0.8)); bal = clamp(bp)
        d.rounded_rectangle([120, 230, 960, 470], 40, fill=PANEL + (int(225 * bal),), outline=GOLD + (int(210 * bal),), width=4)
        text(d, (CX, 305 + 30 * (1 - bp)), topic["kapanis_ust"], F("black", 76), (255, 255, 255, int(255 * bal)), stroke=5, stroke_fill=INK + (200,))
        text(d, (CX, 405 + 30 * (1 - bp)), topic["kapanis_vurgu"], F("black", 80), GOLD + (int(255 * bal),), stroke=5, stroke_fill=INK + (200,))
        d.rounded_rectangle([170, 1340, 910, 1440], 30, fill=PANEL + (int(210 * bal),))
        text(d, (CX, 1390), "Yorumlara yaz  ·  Takip et", F("bold", 44), (255, 255, 255, int(235 * bal)))
        return img.convert("RGB")

    if k == "hook":
        # a sea with a pulsing '?' where the islands will rise
        out = prog(t, b - 0.45, b)
        pul = 0.5 + 0.5 * math.sin(t * 3)
        r = 150 + 10 * pul
        pts = [(CX + r * math.cos(2 * math.pi * q / 80), SY + 20 + r * math.sin(2 * math.pi * q / 80)) for q in range(80)]
        dashed_poly(d, pts, (255, 255, 255, int(150 * (1 - out))), width=4, dash=18, gap=12)
        text(d, (CX, SY + 20), "?", F("black", 190), (255, 255, 255, int(200 * (1 - out))), stroke=6, stroke_fill=INK + (180,))
        for n_, (s, f, col, y) in enumerate([("AKDENİZ'İN", F("black", 84), (255, 255, 255), 320),
                                              ("EN BÜYÜK", F("black", 112), GOLD, 440),
                                              ("5 ADASI", F("black", 140), (255, 255, 255), 580)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 60 * out + 30 * (1 - ap)), s, f, col + (int(255 * clamp(ap) * (1 - out)),), stroke=7, stroke_fill=INK + (200,))
        hp = ease_out(prog(t, 1.0, 1.5)) * (1 - out)
        d.rounded_rectangle([120, 1150, 960, 1360], 34, fill=PANEL + (int(200 * hp),), outline=TERRA + (int(220 * hp),), width=4)
        for n_, s in enumerate(topic["kanca"]):
            f = fit_font("bold", s, 780, 50)
            text(d, (CX, 1212 + n_ * 82), s, f, (255, 255, 255, int(255 * hp)), stroke=3, stroke_fill=INK + (200,))
        return img.convert("RGB")

    j = cur
    # previous islands: dashed ghost outlines on the same centre
    for q in range(j):
        dashed_poly(d, scr(q, sc), GHOST[q] + (220,), width=4)
    ia = ease_out(prog(t, a + 0.2, a + 0.9)) * (1 - prog(t, b - 0.3, b)) if j <= 1 else 1.0
    draw_island(img, j, sc, grow_at(j, t), t, gold=(j == N - 1))
    d = ImageDraw.Draw(img, "RGBA")
    draw_istanbul(d, sc, 0.9 * ia, label=(j <= 1))
    for q in range(j):                               # ghosts stay visible on top, thinner
        dashed_poly(d, scr(q, sc), GHOST[q] + (150,), width=2)
    if j == N - 1:
        draw_etna(d, j, sc, t, ease_out(prog(t, a + ZOOM + 0.8, a + ZOOM + 1.3)))
    hal = ease_out(prog(t, scenes[0][2] - 0.1, scenes[0][2] + 0.4))
    header(d, t, j, hal * (1 - 0.0))
    draw_card(d, t, j, a, b)
    # ghost legend (names of the previous islands, coloured like their outlines)
    if j > 0:
        lal = ease_out(prog(t, a + ZOOM, a + ZOOM + 0.4)) * (1 - prog(t, b - 0.3, b))
        f = F("bold", 32)
        labs = [items[q]["ad"] for q in range(j)]
        widths = [f.getlength(s) + 44 for s in labs]
        x = CX - (sum(widths) + 18 * (len(labs) - 1)) / 2
        y = 1110
        for q, s in enumerate(labs):
            dashed_poly(d, [(x, y - 4), (x + 26, y - 4), (x + 26, y + 4), (x, y + 4)], GHOST[q] + (int(255 * lal),), width=3, dash=8, gap=5)
            d.text((x + 36, y), s, font=f, fill=(255, 255, 255, int(235 * lal)), anchor="lm", stroke_width=3, stroke_fill=INK + (int(200 * lal),))
            x += widths[q] + 18
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def build_audio():
    bed = soft_music(TOTAL, bpm=80)
    amb = ambient_bed(TOTAL, root=49.0, chord=(196, 246.9, 293.7)); n = min(len(bed), len(amb))
    bed[:n] += 0.3 * amb[:n]
    for j in range(N):
        _, a, b = scenes[j + 1]
        add_sound(bed, a, whoosh())
        add_sound(bed, a + ZOOM + 0.2, pop())
        add_sound(bed, a + ZOOM + 0.7, ping(f=1100 if j < N - 1 else 1480))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        sc_ = scenes
        print(stills(frame, [1.8, sc_[1][2] - 0.5, sc_[2][2] - 0.5, sc_[3][2] - 0.5, sc_[4][2] - 0.5, sc_[5][2] - 0.6, sc_[6][1] + 1.5], OUT))
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
