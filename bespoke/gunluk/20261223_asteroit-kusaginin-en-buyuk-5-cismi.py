"""Özel video: 'Asteroit kuşağının en büyük 5 cismi' — kuşağın içinden geçen bir keşif aracının tarama ekranı.
Kamera kuşağın içinde yana doğru uçar: üç katmanlı kaya akışı (paralaks) her yeni hedefte hızlanır. Her cisim
sağdan yaklaşıp ortada durur (Pallas eğik yörüngesine uygun olarak çapraz bir yoldan gelir), buz mavisi nişangâh
kilitlenir, tarama çizgisi cismin üzerinden geçer, altında çap ölçüsü sayarak dolar. Bütün cisimler aynı ölçekte
(0,6 px/km) çizilir; altta sabit bir 'İstanbul–Ankara kuş uçuşu 350 km' çubuğu tanıdık ölçektir, kartta
"≈ X × İstanbul–Ankara". Sahne bitince cisim üstteki katalog satırındaki yerine küçülerek uçar.
#1'de nişangâh altına döner, etrafında kuşak kütlesinin 3'te 1'ini gösteren bir halka dolar.
Renk dünyası: lacivert-kömür uzay, sol üstte sıcak Güneş parıltısı, buz mavisi HUD, mercan turuncusu vurgu, #1 altın.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("asteroit-kusaginin-en-buyuk-5-cismi")
items = topic["maddeler"]                     # smallest -> #1
N = len(items)
DIA = [m["deger"] for m in items]
S = 0.6                                       # px per km
RAD = [d * S / 2 for d in DIA]
CY = 760                                      # object centre
IA_KM = 350                                   # İstanbul–Ankara, great-circle

HUD = (125, 228, 255)
CORAL = (255, 138, 92)
WHITE = (255, 255, 255)
DIM = (170, 190, 215)

tl = Timeline(topic, OUT, extra={"hook": 0.5, "m0": 0.5, "m1": 0.5, "m2": 1.0, "m3": 0.8, "m4": 1.4})
scenes, TOTAL = tl.scenes, tl.total

ARR, LOCK, SCAN0, MEAS0, CARD0 = 1.15, 1.0, 1.3, 1.5, 1.6

# ---------------------------------------------------------------- background
rng = np.random.default_rng(23)
def _bg():
    ys, xs = np.mgrid[0:H, 0:W * 2]
    base = np.zeros((H, W * 2, 3), float)
    base[:] = (8, 11, 22)
    g = np.exp(-((ys - 1000) / 900.0) ** 2)[..., None] * np.array([10, 14, 26])   # faint band of the belt plane
    base += g
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    for _ in range(900):
        x, y = rng.uniform(0, W * 2), rng.uniform(0, H); r = rng.choice([0.8, 1.1, 1.5, 2.0], p=[.5, .3, .15, .05])
        a = int(rng.uniform(70, 230)); c = (220, 230, 255) if rng.uniform() < .8 else (255, 220, 190)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (a,))
    return img
BG = _bg()

def _sun():
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for r, a in ((520, 18), (380, 26), (250, 40), (150, 70), (80, 140)):
        d.ellipse([-120 - r, 120 - r, -120 + r, 120 + r], fill=(255, 200, 140, a))
    return lay.filter(ImageFilter.GaussianBlur(40))
SUN = _sun()

def noise_tex(n, seed, octaves=(4, 9, 20, 44)):
    r = np.random.default_rng(seed); out = np.zeros((n, n))
    for k, o in enumerate(octaves):
        g = r.uniform(-1, 1, (o, o))
        im = Image.fromarray(((g + 1) * 127.5).astype(np.uint8)).resize((n, n), Image.BICUBIC)
        out += (np.asarray(im) / 127.5 - 1) / (1.6 ** k)
    return out

LX, LY, LZ = -0.62, -0.48, 0.62
_l = math.sqrt(LX * LX + LY * LY + LZ * LZ); LX, LY, LZ = LX / _l, LY / _l, LZ / _l

def make_body(R, seed, color, amps=(), craters=8, flat_bottom=0.0, spots=None, crater_list=None, tex_amp=0.18):
    """Shaded irregular body as RGBA sprite of size 2*ceil(R*1.15)."""
    pad = int(math.ceil(R * 1.15)) + 3; n = 2 * pad
    ys, xs = np.mgrid[0:n, 0:n].astype(float)
    x = xs - pad; y = ys - pad
    th = np.arctan2(y, x)
    rf = np.ones_like(th)
    for k, a, ph in amps:
        rf += a * np.cos(k * th + ph)
    if flat_bottom:
        rf -= flat_bottom * np.clip(np.sin(th), 0, None) ** 3
    rth = R * rf
    rho = np.sqrt(x * x + y * y) / rth
    inside = np.clip((1 - rho) * rth + 0.5, 0, 1)
    rr = np.clip(rho, 0, 0.999)
    nx, ny = x / rth, y / rth; nz = np.sqrt(np.clip(1 - rr * rr, 0, 1))
    lam = nx * LX + ny * LY + nz * LZ
    r = np.random.default_rng(seed)
    cl = list(crater_list or [])
    for _ in range(craters):
        cl.append((r.uniform(-0.75, 0.75), r.uniform(-0.75, 0.75), r.uniform(0.07, 0.24)))
    u0, v0 = x / R, y / R
    for cx, cy, cr in cl:
        u, v = (u0 - cx) / cr, (v0 - cy) / cr; q = np.sqrt(u * u + v * v)
        m = q < 1
        lam = np.where(m, lam - 0.45 * (u * LX + v * LY) * q - 0.06, lam)
        rim = (q >= 1) & (q < 1.25)
        lam = np.where(rim, lam + 0.10 * (1 - (q - 1) / 0.25) * -(u * LX + v * LY) / np.maximum(q, 1e-3), lam)
    tex = noise_tex(n, seed + 1)
    shade = np.clip(lam, 0, 1) ** 0.9 * (1 + tex_amp * tex) + 0.05
    col = np.array(color, float)[None, None, :] * shade[..., None]
    if spots:
        for sx, sy, sr in spots:
            q = np.sqrt((u0 - sx) ** 2 + (v0 - sy) ** 2) / sr
            glow = np.exp(-q * q * 2.2) * np.clip(lam + 0.4, 0, 1)
            col += glow[..., None] * np.array([230, 238, 250])
    # thin limb glow on the sunlit side
    limb = np.clip(1 - np.abs(1 - rho) * rth / 2.5, 0, 1) * np.clip(-(x * 0 + nx * LX + ny * LY) * 1.4, 0, 1)
    col += limb[..., None] * np.array([60, 55, 50])
    a = (inside * 255).astype(np.uint8)
    rgb = np.clip(col, 0, 255).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, a]), "RGBA")

BODY_SPEC = [
    dict(seed=31, color=(150, 140, 132), amps=((2, 0.035, 0.4), (3, 0.03, 1.2), (5, 0.015, 0.3)), craters=10),
    dict(seed=41, color=(140, 144, 156), amps=((2, 0.015, 0.9), (4, 0.012, 2.0)), craters=9),
    dict(seed=51, color=(152, 158, 172), amps=((2, 0.075, 0.2), (3, 0.04, 2.4), (5, 0.02, 1.0)), craters=11),
    dict(seed=61, color=(178, 164, 146), amps=((2, 0.045, 0.0), (3, 0.02, 0.5)), flat_bottom=0.08, craters=8,
         crater_list=[(0.05, 0.62, 0.55)]),
    dict(seed=71, color=(150, 150, 154), amps=((3, 0.008, 0.0),), craters=12, spots=[(0.18, -0.12, 0.07), (0.27, -0.05, 0.035)],
         tex_amp=0.12),
]
BODIES = [make_body(RAD[j], **BODY_SPEC[j]) for j in range(N)]

def paste_scaled(img, spr, cx, cy, sc, alpha=1.0):
    if sc <= 0.01 or alpha <= 0: return
    w = max(2, int(spr.width * sc)); h = max(2, int(spr.height * sc))
    s = spr.resize((w, h), Image.LANCZOS) if sc != 1 else spr
    if alpha < 1:
        s = s.copy(); s.putalpha(s.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(s, (int(cx - w / 2), int(cy - h / 2)))

# belt rocks: three parallax layers of small sprites
ROCK_SPR = []
for k in range(24):
    rr = float(rng.uniform(3, 15))
    ROCK_SPR.append(make_body(rr, 200 + k, (150 + rng.integers(-20, 20), 140 + rng.integers(-20, 20), 130),
                              amps=((2, rng.uniform(.1, .3), rng.uniform(0, 6)), (3, rng.uniform(.05, .15), rng.uniform(0, 6))),
                              craters=0, tex_amp=0.3))
ROCKS = []
for layer, cnt in ((0.25, 70), (0.55, 40), (1.0, 16)):
    for _ in range(cnt):
        ROCKS.append((rng.uniform(0, W + 300), rng.uniform(0, H), layer, int(rng.integers(0, 24)), rng.uniform(0.4, 1.0) if layer < 1 else rng.uniform(1.2, 2.4)))

def cam_x(t):
    x = 45 * t
    for k, a, b in scenes[1:1 + N]:
        x += 1500 * ease_io(prog(t, a - 0.35, a + ARR))
    x += 900 * ease_io(prog(t, scenes[-1][1] - 0.3, scenes[-1][1] + 1.0))
    return x

def draw_rocks(img, t, front):
    cx = cam_x(t)
    for x0, y0, layer, si, sc in ROCKS:
        if (layer == 1.0) != front: continue
        x = (x0 - cx * layer) % (W + 300) - 150
        y = y0 + 20 * math.sin(t * 0.3 + x0)
        spr = ROCK_SPR[si]; s = sc * (0.5 + layer * 0.8)
        paste_scaled(img, spr, x, y, s, alpha=0.35 + 0.65 * layer)

# ---------------------------------------------------------------- HUD pieces
def reticle(d, cx, cy, R, p, t, col, al):
    if al <= 0: return
    g = R + 30 + 60 * (1 - p); L = max(26, R * 0.32)
    c = col + (int(255 * al),)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, y0 = cx + sx * g, cy + sy * g
            d.line([(x0, y0), (x0 - sx * L, y0)], fill=c, width=6)
            d.line([(x0, y0), (x0, y0 - sy * L)], fill=c, width=6)
    # rotating dashed ring
    rr = R + 14
    for k in range(36):
        a0 = k * 10 + t * 25
        if k % 2: continue
        d.arc([cx - rr, cy - rr, cx + rr, cy + rr], a0, a0 + 6, fill=col + (int(150 * al * p),), width=3)

def scan_line(img, cx, cy, R, p):
    if p <= 0 or p >= 1: return
    y = cy - R - 20 + (2 * R + 40) * p
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rectangle([cx - R - 50, y - 40, cx + R + 50, y], fill=HUD + (40,))
    d.line([(cx - R - 50, y), (cx + R + 50, y)], fill=HUD + (230,), width=4)
    img.alpha_composite(lay)

def measure(d, cx, cy, R, km, p, col, al):
    if al <= 0 or p <= 0: return
    y = cy + R + 40
    x0, x1 = cx - R, cx - R + 2 * R * p
    c = col + (int(255 * al),)
    d.line([(cx - R, y - 16), (cx - R, y + 16)], fill=c, width=4)
    d.line([(x0, y), (x1, y)], fill=c, width=5)
    if p >= 1: d.line([(cx + R, y - 16), (cx + R, y + 16)], fill=c, width=4)
    v = int(round(km * ease_out(p)))
    text(d, (cx, y + 52), f"{num(v)} km", F("black", 58), WHITE + (int(255 * al),), stroke=5, stroke_fill=(0, 0, 0, 200))

def scale_bar(d, al):
    if al <= 0: return
    y = 1190; L = IA_KM * S
    c = (255, 255, 255, int(210 * al))
    d.line([(CX - L / 2, y), (CX + L / 2, y)], fill=c, width=5)
    for xx in (CX - L / 2, CX + L / 2):
        d.ellipse([xx - 8, y - 8, xx + 8, y + 8], fill=CORAL + (int(255 * al),))
    text(d, (CX, y + 34), "İstanbul–Ankara kuş uçuşu · 350 km", F("semi", 34), DIM + (int(240 * al),))

SLOT_X = [CX + (i - 2) * 160 for i in range(N)]
SLOT_Y = 395
def catalog(img, d, t, found, al, landing=None):
    if al <= 0: return d
    for j in range(N):
        x = SLOT_X[j]
        if j in found:
            paste_scaled(img, BODIES[j], x, SLOT_Y, 0.16, alpha=al)
            d = ImageDraw.Draw(img)
            text(d, (x, SLOT_Y + 58), f"#{N - j}", F("bold", 34), (CORAL if j < N - 1 else GOLD) + (int(255 * al),))
        else:
            r = 32
            for k in range(16):
                a0 = k * 22.5
                d.arc([x - r, SLOT_Y - r, x + r, SLOT_Y + r], a0, a0 + 12, fill=DIM + (int(170 * al),), width=3)
            text(d, (x, SLOT_Y), "?", F("black", 40), DIM + (int(200 * al),))
            text(d, (x, SLOT_Y + 58), f"#{N - j}", F("bold", 34), DIM + (int(200 * al),))
    return ImageDraw.Draw(img)

def header(d, al):
    if al <= 0: return
    s = "ASTEROİT KUŞAĞI'NIN EN BÜYÜK 5 CİSMİ"
    text(d, (CX, 262), s, fit_font("black", s, 800, 44), WHITE + (int(240 * al),), stroke=4, stroke_fill=(0, 0, 0, 200))

def draw_card(d, t, j, a, b):
    m = items[j]
    ap = ease_out(prog(t, a + CARD0, a + CARD0 + 0.45)); out = prog(t, b - 0.4, b)
    al = ap * (1 - out)
    if al <= 0: return
    top = 1262 + 50 * (1 - ap)
    acc = GOLD if j == N - 1 else CORAL
    d.rounded_rectangle([110, top, 970, top + 270], 32, fill=(6, 12, 26, int(225 * al)), outline=acc + (int(230 * al),), width=4)
    text(d, (196, top + 74), f"#{N - j}", F("black", 84), acc + (int(255 * al),))
    d.text((286, top + 52), m["ad"], font=fit_font("black", m["ad"], 420, 56), fill=WHITE + (int(255 * al),), anchor="lm")
    ratio = m["deger"] / IA_KM
    d.text((940, top + 52), f"≈ {num(round(ratio, 1))} × İst–Ank", font=F("bold", 34), fill=CORAL + (int(240 * al),) if j < N - 1 else GOLD + (int(240 * al),), anchor="rm")
    d.text((286, top + 104), f"{m['yer']} · {num(m['deger'])} km", font=F("semi", 34), fill=DIM + (int(240 * al),), anchor="lm")
    for k, line in enumerate(m["bilgi"]):
        text(d, (CX, top + 170 + k * 50), line, F("bold", 40), WHITE + (int(245 * al),))

# ---------------------------------------------------------------- object motion inside an item scene
def obj_state(t, j, a, b):
    """(x, y, scale, alpha) of item j during its scene."""
    p = ease_out(prog(t, a, a + ARR))
    if j == 2:                                   # Pallas: steep, inclined path
        x = lerp(CX + 760, CX, p); y = lerp(CY - 560, CY, p)
    else:
        x = lerp(CX + 820, CX, p); y = CY + 30 * (1 - p)
    sc = lerp(0.45, 1.0, p)
    if j < N - 1:                                # fly to the catalog slot at scene end
        q = ease_io(prog(t, b - 0.5, b))
        x = lerp(x, SLOT_X[j], q); y = lerp(y, SLOT_Y, q); sc = lerp(sc, 0.16, q)
    y += 5 * math.sin(t * 1.3)
    return x, y, sc, 1.0

# ---------------------------------------------------------------- frame
def frame(t):
    i, k, a, b = tl.at(t)
    img = BG.crop((int(cam_x(t) * 0.04) % W, 0, int(cam_x(t) * 0.04) % W + W, H)).copy()
    img.alpha_composite(SUN)
    draw_rocks(img, t, False)
    d = ImageDraw.Draw(img)

    draw_rocks(img, t, True); d = ImageDraw.Draw(img)
    if k == "hook":
        out = prog(t, b - 0.5, b)
        # scanner sweeping empty space
        r = 260 + 20 * math.sin(t * 2)
        reticle(d, CX, CY + 20, r - 40, ease_out(prog(t, 0.3, 1.0)), t, HUD, 0.8 * (1 - out))
        sw = (t * 0.8) % 1.0
        scan_line(img, CX, CY + 20, r - 40, sw); d = ImageDraw.Draw(img)
        text(d, (CX, CY + 20), "?", F("black", 200 + 8 * math.sin(t * 3)), HUD + (int(200 * (1 - out)),), stroke=6, stroke_fill=(0, 0, 0, 200))
        bl = (int(t * 2) % 2 == 0)
        text(d, (CX, CY + 340), "TARAMA BAŞLIYOR" + (" ●" if bl else "  "), F("bold", 40), HUD + (int(220 * (1 - out)),))
        for n_, (s, f, col, y) in enumerate([("ASTEROİT KUŞAĞI'NIN", F("black", 76), WHITE, 300),
                                              ("EN BÜYÜK", F("black", 112), CORAL, 410),
                                              ("5 CİSMİ", F("black", 136), WHITE, 535)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 60 * out + 30 * (1 - ap)), s, fit_font("black", s, 860, f.size), col + (int(255 * clamp(ap) * (1 - out)),),
                 stroke=6, stroke_fill=(0, 0, 0, 210))
        hp = ease_out(prog(t, 1.0, 1.5)) * (1 - out)
        d.rounded_rectangle([120, 1270, 960, 1480], 34, fill=(6, 12, 26, int(225 * hp)), outline=HUD + (int(220 * hp),), width=4)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1333 + n_ * 84), s, fit_font("bold", s, 780, 52), WHITE + (int(255 * hp),))
        return img.convert("RGB")

    if k == "outro":
        ap = ease_out(prog(t, a + 0.3, a + 1.2))
        S2 = 0.19; gap = 40
        ws = [d_ * S2 for d_ in DIA]; total = sum(ws) + gap * (N - 1)
        x = CX - total / 2; base = 1000
        d.line([(170, base + 4), (910, base + 4)], fill=DIM + (int(120 * ap),), width=2)
        for j in range(N):
            cx = x + ws[j] / 2; p = ease_back(prog(t, a + 0.3 + j * 0.15, a + 0.9 + j * 0.15))
            paste_scaled(img, BODIES[j], cx, base - ws[j] / 2, S2 / S * clamp(p) if p > 0 else 0, alpha=clamp(p))
            d = ImageDraw.Draw(img)
            ly = base + 50 + (50 if j % 2 else 0)
            if j % 2: d.line([(cx, base + 10), (cx, ly - 22)], fill=DIM + (int(140 * ap),), width=2)
            text(d, (cx, ly), items[j]["ad"], F("bold", 34), (GOLD if j == N - 1 else WHITE) + (int(255 * ap),), stroke=3, stroke_fill=(0, 0, 0, 200))
            x += ws[j] + gap
        text(d, (CX, 1180), "Aynı ölçekte", F("semi", 34), DIM + (int(230 * ap),))
        bp = ease_back(prog(t, a + 0.1, a + 0.6)); bal = clamp(bp)
        d.rounded_rectangle([130, 300, 950, 540], 40, fill=(6, 12, 26, int(230 * bal)), outline=HUD + (int(220 * bal),), width=4)
        text(d, (CX, 375 + 30 * (1 - bp)), topic["kapanis_ust"], F("black", 76), WHITE + (int(255 * bal),))
        text(d, (CX, 475 + 30 * (1 - bp)), topic["kapanis_vurgu"], F("black", 80), GOLD + (int(255 * bal),))
        d.rounded_rectangle([170, 1370, 910, 1470], 30, fill=HUD + (int(230 * bal),))
        text(d, (CX, 1420), "Yorumlara yaz  ·  Takip et", F("bold", 44), (6, 12, 26, int(255 * bal)))
        return img.convert("RGB")

    j = int(k[1:])
    gold = j == N - 1
    col = GOLD if gold else HUD
    hal = ease_out(prog(t, scenes[1][1] - 0.1, scenes[1][1] + 0.4))
    found = [q for q in range(j)] + ([j] if (not gold and t > b - 0.12) else [])
    banner = ease_back(prog(t, a + 2.9, a + 3.4)) if gold else 0
    if gold:
        hal = 1 - ease_out(prog(t, a + 2.5, a + 2.9))
    header(d, hal)
    d = catalog(img, d, t, found, hal)
    scale_bar(d, ease_out(prog(t, scenes[1][1] + 1.0, scenes[1][1] + 1.6)))

    if j == 2:                                    # Pallas: belt plane vs. its inclined orbit
        ip = ease_out(prog(t, a + 1.8, a + 2.6)) * (1 - prog(t, b - 0.5, b - 0.2))
        if ip > 0:
            ang = math.radians(34.8)
            for s0 in range(-26, 26):
                if s0 % 2: continue
                L0, L1 = s0 * 22, s0 * 22 + 22
                d.line([(CX + L0, CY), (CX + L1, CY)], fill=DIM + (int(110 * ip),), width=3)
                d.line([(CX + L0 * math.cos(ang), CY - L0 * math.sin(ang)), (CX + L1 * math.cos(ang), CY - L1 * math.sin(ang))],
                       fill=CORAL + (int(200 * ip),), width=4)
            text(d, (790, 480), "eğim ≈ 35°", F("bold", 38), CORAL + (int(255 * ip),), stroke=4, stroke_fill=(0, 0, 0, 200))
            text(d, (240, CY - 40), "kuşak düzlemi", F("semi", 34), DIM + (int(240 * ip),), stroke=3, stroke_fill=(0, 0, 0, 200))

    x, y, sc, _ = obj_state(t, j, a, b)
    R = RAD[j]
    if gold:                                      # warm glow behind #1
        gp = ease_out(prog(t, a + 2.4, a + 3.4))
        if gp > 0:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(lay)
            gd.ellipse([x - R - 70, y - R - 70, x + R + 70, y + R + 70], fill=GOLD + (int(60 * gp),))
            img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(40))); d = ImageDraw.Draw(img)
    paste_scaled(img, BODIES[j], x, y, sc); d = ImageDraw.Draw(img)

    vis = 1 - prog(t, b - 0.55, b - 0.3) if not gold else 1.0
    lp = ease_out(prog(t, a + LOCK, a + LOCK + 0.4))
    if lp > 0:
        reticle(d, x, y, R * sc, lp, t, col, lp * vis * (1 if not gold else 1 - 0.0))
    scan_line(img, x, y, R, prog(t, a + SCAN0, a + SCAN0 + 1.0)); d = ImageDraw.Draw(img)
    measure(d, x, y, R, DIA[j], prog(t, a + MEAS0, a + MEAS0 + 1.0), col, vis)

    if gold:
        mp = ease_io(prog(t, a + 3.0, a + 4.4))
        if mp > 0:
            rr = R + 40
            d.arc([x - rr, y - rr, x + rr, y + rr], 0, 360, fill=DIM + (90,), width=10)
            d.arc([x - rr, y - rr, x + rr, y + rr], -90, -90 + 120 * mp, fill=GOLD + (255,), width=12)
        if banner > 0:
            bal = clamp(banner)
            d.rounded_rectangle([130, 232, 950, 412], 34, fill=(6, 12, 26, int(230 * bal)), outline=GOLD + (int(230 * bal),), width=4)
            text(d, (CX, 290 + 20 * (1 - banner)), "KUŞAĞIN EN BÜYÜK CİSMİ", F("black", 52), GOLD + (int(255 * bal),))
            text(d, (CX, 360 + 20 * (1 - banner)), "Kuşak kütlesinin 3'te 1'i", F("bold", 42), WHITE + (int(255 * bal),))
        # sparkles
        sp = prog(t, a + 2.5, a + 4.5)
        if 0 < sp < 1:
            rr_ = np.random.default_rng(9)
            for q in range(24):
                ang = rr_.uniform(0, 2 * math.pi); dd = rr_.uniform(1.05, 1.5) * R
                ph = clamp(sp * 2.2 - q / 24)
                if 0 < ph < 1:
                    s_ = 12 * math.sin(math.pi * ph); px, py = x + dd * math.cos(ang), y + dd * math.sin(ang)
                    d.polygon([(px, py - s_), (px + s_ * .3, py), (px, py + s_), (px - s_ * .3, py)], fill=(255, 245, 210, 230))
                    d.polygon([(px - s_, py), (px, py - s_ * .3), (px + s_, py), (px, py + s_ * .3)], fill=(255, 245, 210, 230))

    draw_card(d, t, j, a, b)
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def blip(sr=44100, f=1600):
    x = np.arange(int(0.12 * sr)) / sr
    return 0.16 * np.sin(2 * np.pi * f * x) * np.exp(-x / 0.03)

def build_audio():
    bed = soft_music(TOTAL, bpm=82)
    amb = ambient_bed(TOTAL, root=41.2, chord=(164.8, 207.7, 246.9)); n = min(len(bed), len(amb))
    bed[:n] += 0.3 * amb[:n]
    for tt in (0.4, 0.65):
        add_sound(bed, tt, blip(f=1400 + 300 * tt))
    for j in range(N):
        _, a, b = scenes[j + 1]
        add_sound(bed, max(0, a - 0.3), whoosh())
        add_sound(bed, a + LOCK, pop())
        add_sound(bed, a + LOCK + 0.15, blip()); add_sound(bed, a + LOCK + 0.3, blip(f=2000))
        add_sound(bed, a + MEAS0 + 1.0, ping(f=1180 if j < N - 1 else 1480))
    add_sound(bed, scenes[N][1] + 3.0, ping(f=1760) * 0.7)
    add_sound(bed, scenes[-1][1] - 0.3, whoosh(seed=8))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        sc_ = scenes
        print(stills(frame, [1.8, sc_[1][1] + 2.8, sc_[2][2] - 0.3, sc_[3][1] + 3.0, sc_[4][1] + 2.8,
                             sc_[5][1] + 4.6, sc_[6][1] + 1.6], OUT))
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
