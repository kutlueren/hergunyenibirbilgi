"""Özel video: 'Dünyanın en büyük 5 stadyumu' — gece, kuşbakışı tek bir stadyum kasesi.
Ortada hep aynı boyutta bir saha durur (tanıdık ölçek), etrafındaki tribün halkaları kapasiteye göre büyür.
Her maddede projektörler yanar ve koltuklar içten dışa halka halka taraftar noktalarıyla dolar
(1 nokta = 100 kişi); sahanın ortasında skorbord gibi bir kişi sayacı döner. Önceki stadyumun dış sınırı
soluk kesik çizgi olarak kalır, mercan rengi kesik halka Türkiye'nin en büyüğü Atatürk Olimpiyat Stadı'nı
(≈ 75 bin) gösterir. Rungrado'da çiçek yaprağı çatı çizilir; #1'de saha kriket ovaline döner, noktalar altın.
Renk dünyası: gece laciverti-yeşili, zümrüt çim, beyaz projektör ışıkları, her stadyumda farklı taraftar
renkleri. Kamera: çok yavaş yakınlaşma, projektör huzmeleri hafifçe salınır.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("dunyanin-en-buyuk-5-stadyumu")
items = topic["maddeler"]
N = len(items)
VAL = [m["deger"] for m in items]
PER_DOT = 100

NIGHT = (8, 18, 26)
CREAM = (245, 240, 228)
CORAL = (255, 112, 90)
TURF = (22, 120, 62)
TURF2 = (28, 138, 72)
SEAT = (52, 60, 72)
LIGHT = (235, 245, 255)
CARD = (16, 30, 40)

# fan colours per stadium (smallest -> #1)
FANS = [
    [(214, 40, 56), (190, 192, 198)],
    [(90, 140, 240), (240, 244, 250)],
    [(255, 206, 40), (70, 110, 230)],
    [(232, 50, 60), (245, 245, 245), (90, 150, 240)],
    [GOLD, (255, 236, 160), (255, 150, 40)],
]

tl = Timeline(topic, OUT, extra={"hook": 0.4, "m0": 0.6, "m1": 0.6, "m2": 0.6, "m3": 0.6, f"m{N-1}": 1.4})
scenes, TOTAL = tl.scenes, tl.total

# ------------------------------------------------------------------ bowl geometry
CY = 820
A0, B0 = 192, 236                                    # inner ellipse (around the field)
RING = 14.5                                          # distance between seat rows
DOT_GAP = 13.0                                       # distance between seats in a row
DR = 4.6                                             # seat dot radius

def ell_perim(a, b):
    h = ((a - b) / (a + b)) ** 2
    return math.pi * (a + b) * (1 + 3 * h / (10 + math.sqrt(4 - 3 * h)))

def build_seats(n_max):
    pts, rings = [], []
    k = 0
    while len(pts) < n_max:
        a, b = A0 + 18 + k * RING, B0 + 18 + k * RING
        n = int(ell_perim(a, b) / DOT_GAP)
        start = len(pts)
        for i in range(n):
            th = -math.pi / 2 + 2 * math.pi * i / n + (0.5 * (k % 2)) * 2 * math.pi / n
            pts.append((CX + a * math.cos(th), CY + b * math.sin(th), k))
        rings.append((start, len(pts), a, b))
        k += 1
    return pts, rings

NDOT = [round(v / PER_DOT) for v in VAL]
SEATS, RINGS = build_seats(max(NDOT) + 200)
rng = np.random.default_rng(11)
TW_PH = rng.uniform(0, 2 * math.pi, len(SEATS))
TW_F = rng.uniform(0.6, 2.2, len(SEATS))
COLIDX = rng.integers(0, 3, len(SEATS))

def rings_for(n):
    """Number of seat rows needed for n dots, and the outer semi-axes of the last row."""
    for k, (s, e, a, b) in enumerate(RINGS):
        if e >= n:
            return k + 1, a, b
    return len(RINGS), RINGS[-1][2], RINGS[-1][3]

TR_N = 750                                           # Atatürk Olimpiyat Stadı ≈ 75 bin
OUTER = [rings_for(n) for n in NDOT]

# ------------------------------------------------------------------ static background
def make_bg():
    Wb, Hb = W + 60, H + 100
    yy, xx = np.mgrid[0:Hb, 0:Wb].astype(np.float32)
    cx, cy = Wb / 2, CY + 50
    base = np.zeros((Hb, Wb, 3), np.float32) + np.array(NIGHT, np.float32)
    r = np.hypot((xx - cx) / 620, (yy - cy) / 760)
    glow = np.exp(-r ** 2 * 1.6)
    base += glow[..., None] * np.array([16, 40, 46], np.float32)
    top = np.clip(1 - yy / 700, 0, 1) ** 2
    base += top[..., None] * np.array([6, 10, 30], np.float32)
    nz = np.random.default_rng(3).standard_normal((Hb, Wb)).astype(np.float32) * 2.2
    base += nz[..., None]
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    # a few city lights far away
    d = ImageDraw.Draw(img)
    r2 = np.random.default_rng(9)
    for _ in range(140):
        x = r2.uniform(0, Wb); y = r2.uniform(0, Hb)
        if abs(x - cx) < 470 and abs(y - cy) < 560: continue
        s = r2.uniform(1, 2.6); c = int(r2.uniform(60, 140))
        d.ellipse([x - s, y - s, x + s, y + s], fill=(c + 40, c + 20, c - 20, 255))
    return img

BG = make_bg()
OX, OY = 30, 50                                      # offset of the screen inside BG

def make_glow():
    """Soft white floodlight pools for the four towers (precomputed)."""
    g = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(g)
    for (x, y) in TOWERS:
        for rr, a in ((260, 10), (180, 14), (110, 18), (60, 30)):
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=min(255, a + 0))
    return g.filter(ImageFilter.GaussianBlur(40))

TOWERS = [(CX - 395, CY - 405), (CX + 395, CY - 405), (CX - 395, CY + 395), (CX + 395, CY + 395)]
GLOW = make_glow()

# ------------------------------------------------------------------ drawing helpers
def dashed_ellipse(d, a, b, col, width=4, dash=0.05, gap=0.04, phase=0.0):
    th = phase
    while th < 2 * math.pi + phase:
        t1 = min(th + dash, 2 * math.pi + phase)
        pts = [(CX + a * math.cos(u), CY + b * math.sin(u)) for u in np.linspace(th, t1, 5)]
        d.line(pts, fill=col, width=width)
        th = t1 + gap

def draw_field(d, al, cricket):
    a = int(255 * al)
    # inner concrete rim
    d.ellipse([CX - A0 - 4, CY - B0 - 4, CX + A0 + 4, CY + B0 + 4], fill=(30, 40, 48, a))
    if cricket:
        d.ellipse([CX - A0 + 8, CY - B0 + 8, CX + A0 - 8, CY + B0 - 8], fill=TURF + (a,))
        for k in range(6):
            rr = 1 - k * 0.15
            if k % 2 == 0:
                d.ellipse([CX - (A0 - 8) * rr, CY - (B0 - 8) * rr, CX + (A0 - 8) * rr, CY + (B0 - 8) * rr], fill=TURF2 + (a,))
            else:
                d.ellipse([CX - (A0 - 8) * rr, CY - (B0 - 8) * rr, CX + (A0 - 8) * rr, CY + (B0 - 8) * rr], fill=TURF + (a,))
        d.ellipse([CX - 110, CY - 135, CX + 110, CY + 135], outline=(230, 240, 230, int(150 * al)), width=3)
        d.rectangle([CX - 16, CY - 62, CX + 16, CY + 62], fill=(196, 170, 120, a))
        for yy in (CY - 50, CY + 50):
            d.line([(CX - 22, yy), (CX + 22, yy)], fill=(250, 250, 250, a), width=3)
    else:
        d.ellipse([CX - A0 + 8, CY - B0 + 8, CX + A0 - 8, CY + B0 - 8], fill=(20, 92, 50, a))
        fx, fy = 128, 168
        for k in range(10):
            y0 = CY - fy + k * 2 * fy / 10
            d.rectangle([CX - fx, y0, CX + fx, y0 + 2 * fy / 10], fill=(TURF if k % 2 else TURF2) + (a,))
        lc = (235, 245, 235, int(200 * al))
        d.rectangle([CX - fx, CY - fy, CX + fx, CY + fy], outline=lc, width=3)
        d.line([(CX - fx, CY), (CX + fx, CY)], fill=lc, width=3)
        d.ellipse([CX - 40, CY - 40, CX + 40, CY + 40], outline=lc, width=3)
        for s in (-1, 1):
            d.rectangle([CX - 62, CY + s * fy - (40 if s > 0 else 0), CX + 62, CY + s * fy + (0 if s > 0 else 40)], outline=lc, width=3)

def draw_towers(d, t, al):
    if al <= 0: return
    for n_, (x, y) in enumerate(TOWERS):
        d.rectangle([x - 26, y - 14, x + 26, y + 14], fill=(200, 210, 220, int(255 * al)), outline=(90, 100, 110, int(255 * al)), width=2)
        for k in range(4):
            d.ellipse([x - 22 + k * 12, y - 6, x - 12 + k * 12, y + 4], fill=(255, 255, 240, int(255 * al)))

def petals(d, a, b, al):
    """Rungrado: a ring of flower-petal arches around the bowl."""
    n = 16
    col = (240, 240, 250, int(200 * al))
    for k in range(n):
        t0 = 2 * math.pi * k / n; t1 = 2 * math.pi * (k + 1) / n
        pts = []
        for u in np.linspace(0, 1, 14):
            th = t0 + (t1 - t0) * u
            bump = 1 + 0.09 * math.sin(math.pi * u)
            pts.append((CX + (a + 26) * bump * math.cos(th), CY + (b + 26) * bump * math.sin(th)))
        d.line(pts, fill=col, width=5)
        d.line([(CX + (a + 26) * math.cos(t0), CY + (b + 26) * math.sin(t0)),
                (CX + (a - 6) * math.cos(t0), CY + (b - 6) * math.sin(t0))], fill=(240, 240, 250, int(110 * al)), width=3)

def fill_window(j, a):
    dur = 2.0 + 1.3 * (NDOT[j] - 900) / (NDOT[-1] - 900)
    return a + 0.55, a + 0.55 + dur

def filled_count(t, j):
    k, a, b = scenes[j + 1]
    f0, f1 = fill_window(j, a)
    p = prog(t, f0, f1)
    q = ease_io(p) * 0.35 + p * 0.65
    return int(round(NDOT[j] * q)), p

def draw_seats(d, t, n_seats, n_filled, palette, al, empty_al=1.0):
    """Exactly n_seats seats (1 seat = 100 people), the first n_filled of them taken."""
    for idx, (x, y, k) in enumerate(SEATS):
        if idx >= n_seats: break
        ra = al
        if idx < n_filled:
            c = palette[COLIDX[idx] % len(palette)]
            tw = 0.82 + 0.18 * math.sin(t * TW_F[idx] * 3 + TW_PH[idx])
            col = (int(c[0] * tw), int(c[1] * tw), int(c[2] * tw), int(255 * ra))
            r = DR
        else:
            col = SEAT + (int(255 * ra * empty_al),)
            r = DR - 1.0
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)

def tr_ring(d, al, label_al):
    if al <= 0: return
    n, a, b = rings_for(TR_N)
    dashed_ellipse(d, a + 8, b + 8, CORAL + (int(230 * al),), width=4, phase=0.02)
    if label_al > 0:
        y = 1236
        d.line([(196, y), (222, y)], fill=CORAL + (int(255 * label_al),), width=5)
        d.line([(232, y), (258, y)], fill=CORAL + (int(255 * label_al),), width=5)
        d.text((272, y), "Atatürk Olimpiyat Stadı ≈ 75 bin", font=F("bold", 34), fill=CORAL + (int(255 * label_al),), anchor="lm",
               stroke_width=3, stroke_fill=NIGHT + (int(220 * label_al),))

def draw_counter(d, t, j, al):
    if al <= 0: return
    nf, p = filled_count(t, j)
    v = VAL[j] if p >= 1 else nf * PER_DOT
    s = num(v)
    f = fit_font("black", "132.000", 232, 66)
    d.rounded_rectangle([CX - 140, CY - 70, CX + 140, CY + 70], 22, fill=(6, 14, 18, int(215 * al)),
                        outline=((GOLD if j == N - 1 else LIGHT) + (int(200 * al),)), width=3)
    col = (GOLD if (p >= 1 and j == N - 1) else (CREAM if p < 1 else (140, 230, 160)))
    text(d, (CX, CY - 16), s, f, col + (int(255 * al),))
    text(d, (CX, CY + 40), "kişi", F("bold", 36), (200, 210, 214, int(255 * al)))

def draw_header(d, t, j):
    k, a, b = scenes[j + 1]
    ap = ease_back(prog(t, a, a + 0.5)); out = prog(t, b - 0.3, b); al = clamp(ap) * (1 - out)
    if al <= 0: return
    text(d, (CX, 285 + 20 * (1 - ap)), f"{items[j]['sira']}. SIRA", F("black", 80), ((GOLD if j == N - 1 else CREAM) + (int(255 * al),)),
         stroke=5, stroke_fill=NIGHT + (int(230 * al),))
    text(d, (CX, 362), "1 nokta = 100 kişi", F("bold", 36), (170, 200, 205, int(255 * al)), stroke=3, stroke_fill=NIGHT + (int(220 * al),))

def draw_card(d, t, j):
    k, a, b = scenes[j + 1]; m = items[j]
    f1 = fill_window(j, a)[1]
    ap = ease_out(prog(t, f1 - 0.05, f1 + 0.4)); out = prog(t, b - 0.35, b)
    al = ap * (1 - out)
    if al <= 0: return
    top = 1272 + 40 * (1 - ap)
    acc = GOLD if j == N - 1 else CORAL
    d.rounded_rectangle([110, top, 970, top + 262], 30, fill=CARD + (int(240 * al),), outline=acc + (int(230 * al),), width=4)
    text(d, (200, top + 70), f"#{m['sira']}", F("black", 80), acc + (int(255 * al),))
    d.text((280, top + 52), m["ad"], font=fit_font("black", m["ad"], 660, 56), fill=CREAM + (int(255 * al),), anchor="lm")
    sub = f"{num(m['deger'])} kişi · {m['yer']}"
    d.text((280, top + 102), sub, font=fit_font("semi", sub, 660, 36), fill=acc + (int(255 * al),), anchor="lm")
    for n_, line in enumerate(m["bilgi"]):
        d.text((160, top + 168 + n_ * 50), line, font=F("bold", 40), fill=CREAM + (int(240 * al),), anchor="lm")

def camera(t):
    s = 1.0 + 0.025 * (t / TOTAL)
    ox = OX + 10 * math.sin(t * 0.15); oy = OY + 14 * math.sin(t * 0.11 + 1)
    w, h = W / s, H / s
    return BG.crop((int(ox + (W - w) / 2), int(oy + (H - h) / 2), int(ox + (W + w) / 2), int(oy + (H + h) / 2))).resize((W, H), Image.BILINEAR)

def lights(img, lv):
    if lv <= 0: return
    g = GLOW.point(lambda v: int(v * lv))
    white = Image.new("RGBA", (W, H), (230, 240, 255, 0)); white.putalpha(g)
    img.alpha_composite(white)

# ------------------------------------------------------------------ frame
def frame(t):
    i, k, a, b = tl.at(t)
    img = camera(t)
    if k == "hook":
        out = prog(t, b - 0.5, b)
        lv = sum(ease_out(prog(t, 1.0 + 0.35 * n_, 1.2 + 0.35 * n_)) for n_ in range(4)) / 4
        lights(img, lv * (1 - out))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        ba = 1 - out
        draw_field(d, ba, False)
        draw_seats(d, t, RINGS[3][1], 0, FANS[0], ba)
        draw_towers(d, t, ba)
        for n_, (s, f, col, y) in enumerate([("DÜNYANIN", F("black", 66), CREAM, 250), ("EN BÜYÜK", F("black", 112), (140, 230, 160), 345),
                                              ("5 STADYUMU", F("black", 112), CREAM, 460)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            al = clamp(ap) * (1 - out)
            text(d, (CX, y - 50 * out + 30 * (1 - ap)), s, f, col + (int(255 * al),), stroke=6, stroke_fill=NIGHT + (int(240 * al),))
        hp = ease_out(prog(t, 1.6, 2.1)) * (1 - out)
        if hp > 0:
            d.rounded_rectangle([120, 1275, 960, 1485], 32, fill=CARD + (int(240 * hp),), outline=CORAL + (int(230 * hp),), width=4)
            for n_, s in enumerate(topic["kanca"]):
                text(d, (CX, 1335 + n_ * 90), s, fit_font("black" if n_ else "bold", s, 780, 58 if n_ else 50),
                     (CORAL if n_ else CREAM) + (int(255 * hp),))
        img.alpha_composite(lay)
    elif k == "outro":
        lights(img, 1.0)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        j = N - 1
        draw_field(d, 1.0, True)
        draw_seats(d, t, NDOT[j], NDOT[j], FANS[j], 1.0)
        draw_towers(d, t, 1.0)
        ap = ease_back(prog(t, a + 0.1, a + 0.6)); al = clamp(ap)
        text(d, (CX, 270 + 30 * (1 - ap)), topic["kapanis_ust"], fit_font("black", topic["kapanis_ust"], 780, 72), CREAM + (int(255 * al),),
             stroke=6, stroke_fill=NIGHT + (int(240 * al),))
        text(d, (CX, 370 + 30 * (1 - ap)), topic["kapanis_vurgu"], fit_font("black", topic["kapanis_vurgu"], 800, 84), (140, 230, 160, int(255 * al)),
             stroke=6, stroke_fill=NIGHT + (int(240 * al),))
        cp = ease_out(prog(t, a + 0.6, a + 1.1))
        if cp > 0:
            d.rounded_rectangle([170, 1300, 910, 1420], 30, fill=(22, 120, 62, int(245 * cp)), outline=(140, 230, 160, int(255 * cp)), width=3)
            text(d, (CX, 1360), "Yorumlara yaz  ·  Takip et", F("bold", 46), (255, 255, 255, int(255 * cp)))
        img.alpha_composite(lay)
    else:
        j = int(k[1:])
        nr, oa, ob = OUTER[j]
        prev_n = NDOT[j - 1] if j > 0 else RINGS[3][1]
        seats = int(lerp(prev_n, NDOT[j], ease_out(prog(t, a, a + 0.6))))
        lv = ease_out(prog(t, a, a + 0.4)) if j == 0 else 1.0
        lights(img, lv * (0.75 + 0.25 * prog(t, *fill_window(j, a))))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        draw_field(d, 1.0, j == N - 1)
        nf, p = filled_count(t, j)
        draw_seats(d, t, seats, nf, FANS[j], 1.0)
        if j == 3:
            pa = ease_out(prog(t, fill_window(j, a)[1], fill_window(j, a)[1] + 0.6))
            if pa > 0: petals(d, oa, ob, pa)
        if j > 0:
            pn, pa_, pb_ = OUTER[j - 1]
            dashed_ellipse(d, pa_ + 8, pb_ + 8, (200, 215, 225, 120), width=3, dash=0.03, gap=0.05)
        tr_al = ease_out(prog(t, a + 0.2, a + 0.7)) if j == 0 else 1.0
        tr_ring(d, tr_al, tr_al * (1 - ease_out(prog(t, fill_window(j, a)[1] - 0.1, fill_window(j, a)[1] + 0.3))))
        draw_towers(d, t, 1.0)
        draw_header(d, t, j)
        al = prog(t, a, a + 0.35) * (1 - prog(t, b - 0.3, b))
        draw_counter(d, t, j, al)
        draw_card(d, t, j)
        img.alpha_composite(lay)
    return img.convert("RGB")

# ------------------------------------------------------------------ audio
def crowd(total, sr=44100):
    """Soft crowd murmur that swells while the seats fill."""
    n = int((total + 1) * sr); r = np.random.default_rng(31)
    nz = r.standard_normal(n)
    lp = np.convolve(nz, np.ones(18) / 18, mode="same")
    bp = lp - np.convolve(lp, np.ones(160) / 160, mode="same")
    t = np.arange(n) / sr
    mod = 0.7 + 0.3 * np.sin(2 * np.pi * 0.9 * t + np.sin(2 * np.pi * 0.31 * t))
    env = np.zeros(n)
    for j in range(N):
        f0, f1 = fill_window(j, scenes[j + 1][1])
        s, e = int(f0 * sr), int((f1 + 0.6) * sr)
        ramp = np.linspace(0.2, 1, e - s) ** 1.5
        m = int(0.5 * sr); ramp[-m:] *= np.linspace(1, 0, m)
        env[s:e] = np.maximum(env[s:e], ramp)
    return bp * mod * env * 0.22

def clunk(sr=44100):
    x = np.arange(int(0.3 * sr)) / sr
    return 0.3 * np.sin(2 * np.pi * 95 * x) * np.exp(-x / 0.05) + 0.08 * np.random.default_rng(2).standard_normal(len(x)) * np.exp(-x / 0.015)

def build_audio():
    bed = soft_music(TOTAL, bpm=92) * 0.95 + ambient_bed(TOTAL, root=55.0, chord=(220, 277.2, 329.6), seed=17) * 0.22
    cr = crowd(TOTAL); bed[:len(cr)] += cr[:len(bed)]
    for n_ in range(4):
        add_sound(bed, 1.0 + 0.35 * n_, clunk())
    for j in range(N):
        k, a, b = scenes[j + 1]
        f0, f1 = fill_window(j, a)
        add_sound(bed, a + 0.05, whoosh(dur=0.6, seed=40 + j) * 0.5)
        add_sound(bed, f1, ping(f=1046 if j < N - 1 else 784))
        add_sound(bed, f1 + 0.05, pop() * 0.6)
    add_sound(bed, scenes[-1][1] + 0.1, whoosh(dur=1.0, seed=70) * 0.6)
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        ts = [2.4, scenes[0][2] - 0.8]
        for j in (0, 3, 4):
            k, a, b = scenes[j + 1]; ts.append(fill_window(j, a)[1] + 1.0)
        k, a, b = scenes[5]; ts.insert(4, fill_window(4, a)[0] + 1.2)
        ts.append(scenes[-1][1] + 2.0)
        print([round(x, 1) for x in ts], round(TOTAL, 1), OUTER)
        print(stills(frame, ts, OUT)); sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, round(TOTAL, 1), check(out, topic))
