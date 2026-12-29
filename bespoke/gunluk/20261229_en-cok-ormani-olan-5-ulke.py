"""Özel video: 'En çok ormanı olan 5 ülke' — ağaç ağaç büyüyen orman.
Her ağaç simgesi 20 milyon hektar orman. Her maddede ülkenin ormanı zeminden başlayarak sıra sıra filizlenir
(arka sıralar küçük ve koyu: derinlik), yukarıdaki sayaç ağaçlarla birlikte milyon hektarı sayar. Önceki ülkenin
ormanı soluk bir hayalet olarak kalır, yeni orman onu geçer. Ağaç türü biyoma göre: geniş yapraklı (Çin),
dev kozalaklı (ABD), boreal çam (Kanada), tropik taç (Brezilya), karlı ladin (#1, kar yağar).
Kartta tanıdık ölçek: "≈ X Türkiye büyüklüğünde" (Türkiye yüzölçümü 78,4 milyon hektar).
Renk dünyası: alacakaranlık lacivert-mor gökyüzü, solgun ay, ateş böcekleri; limon yeşili vurgu, #1 altın.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("en-cok-ormani-olan-5-ulke")
items = topic["maddeler"]                     # smallest -> #1
N = len(items)
VAL = [m["deger"] for m in items]             # million hectares
PER_TREE = 20.0
TR_AREA = 78.36                               # Türkiye, million hectares

LIME = (176, 232, 96)
WHITE = (255, 255, 255)
DIM = (190, 196, 225)
PANEL = (14, 18, 38)
MOON = (238, 232, 205)

GROUND = 1195
COLS = 7
DX, DY = 110, 98
TW, TH = 124, 168

tl = Timeline(topic, OUT, extra={"hook": 0.4, "m0": 0.8, "m1": 0.8, "m2": 0.8, "m3": 0.9, "m4": 1.8})
scenes, TOTAL = tl.scenes, tl.total
G0 = 0.55                                     # growth starts G0 s into the scene
GROW = [1.9, 2.2, 2.4, 2.7, 3.4]
SPROUT = 0.38

# ---------------------------------------------------------------- background
rng = np.random.default_rng(29)
def _bg():
    ys = np.linspace(0, 1, H)[:, None, None]
    top = np.array([10, 12, 34.0]); mid = np.array([40, 34, 82.0]); hor = np.array([92, 62, 112.0])
    c = np.where(ys < 0.45, top + (mid - top) * (ys / 0.45), mid + (hor - mid) * np.clip((ys - 0.45) / 0.18, 0, 1))
    base = np.broadcast_to(c, (H, W * 2, 3)).copy()
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    for _ in range(500):
        x, y = rng.uniform(0, W * 2), rng.uniform(0, 900); r = rng.choice([0.8, 1.2, 1.7], p=[.6, .3, .1])
        d.ellipse([x - r, y - r, x + r, y + r], fill=(230, 230, 255, int(rng.uniform(50, 200) * (1 - y / 1100))))
    return img
BG = _bg()

def _moon():
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    mx, my = 850, 790
    for r, a in ((240, 18), (170, 30), (120, 50)):
        d.ellipse([mx - r, my - r, mx + r, my + r], fill=(220, 210, 255, a))
    lay = lay.filter(ImageFilter.GaussianBlur(40)); d = ImageDraw.Draw(lay)
    d.ellipse([mx - 78, my - 78, mx + 78, my + 78], fill=MOON + (255,))
    for cx_, cy_, r in ((-24, -18, 16), (20, 22, 11), (30, -30, 8)):
        d.ellipse([mx + cx_ - r, my + cy_ - r, mx + cx_ + r, my + cy_ + r], fill=(214, 208, 184, 255))
    return lay
MOONL = _moon()

def _hills(seed, base_y, amp, col, w=W * 2):
    r = np.random.default_rng(seed)
    lay = Image.new("RGBA", (w, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    ph = r.uniform(0, 6, 3)
    pts = [(x, base_y - amp * (0.5 * math.sin(x / 260 * (2 * math.pi) / 2 + ph[0]) + 0.3 * math.sin(x / 140 + ph[1])
                                + 0.2 * math.sin(x / 70 + ph[2]))) for x in range(0, w + 1, 8)]
    # little conifer bumps on the ridge
    poly = []
    for x, y in pts:
        bump = 18 * max(0, math.sin(x / 9.0 + ph[0])) ** 6
        poly.append((x, y - bump))
    d.polygon(poly + [(w, H), (0, H)], fill=col)
    return lay
HILL_FAR = _hills(3, 1000, 70, (52, 40, 92, 255))
HILL_MID = _hills(7, 1110, 55, (30, 30, 62, 255))

def _ground():
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rectangle([0, GROUND - 6, W, H], fill=(14, 22, 26, 255))
    d.line([(0, GROUND - 6), (W, GROUND - 6)], fill=(60, 80, 70, 255), width=3)
    return lay
GROUNDL = _ground()

# ---------------------------------------------------------------- tree sprites (drawn at 2x, bottom-centre anchor)
def _tree(kind):
    s = 2; w, h = 104 * s, 140 * s
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx = w // 2
    trunk = (92, 62, 44, 255)
    if kind == "broad":          # China: round broadleaf
        d.rectangle([cx - 9, h - 70, cx + 9, h], fill=trunk)
        for (ox, oy, r, c) in ((-34, -120, 46, (58, 130, 70)), (34, -120, 46, (58, 130, 70)), (0, -160, 56, (74, 150, 80)),
                               (0, -105, 50, (66, 142, 74))):
            d.ellipse([cx + ox - r, h + oy - r, cx + ox + r, h + oy + r], fill=c + (255,))
        d.ellipse([cx - 30, h - 200, cx + 6, h - 170], fill=(120, 190, 110, 255))
    elif kind == "sequoia":      # USA: tall narrow giant
        d.rectangle([cx - 12, h - 80, cx + 12, h], fill=(150, 72, 48, 255))
        for k in range(6):
            y = h - 60 - k * 36; hw = 44 - k * 6
            d.polygon([(cx - hw, y), (cx + hw, y), (cx, y - 70)], fill=(40 + k * 6, 104 + k * 6, 72, 255))
    elif kind == "pine":         # Canada: boreal pine
        d.rectangle([cx - 8, h - 40, cx + 8, h], fill=trunk)
        for k in range(4):
            y = h - 30 - k * 52; hw = 62 - k * 12
            d.polygon([(cx - hw, y), (cx + hw, y), (cx, y - 92)], fill=(34 + k * 8, 96 + k * 10, 86, 255))
    elif kind == "tropic":       # Brazil: wide layered rainforest canopy
        d.rectangle([cx - 10, h - 110, cx + 10, h], fill=(110, 80, 56, 255))
        d.line([(cx, h - 90), (cx - 40, h - 140)], fill=(110, 80, 56, 255), width=10)
        d.line([(cx, h - 100), (cx + 42, h - 150)], fill=(110, 80, 56, 255), width=10)
        for (ox, oy, rx, ry, c) in ((-52, -150, 50, 36, (40, 150, 60)), (52, -155, 50, 36, (40, 150, 60)),
                                    (0, -190, 70, 48, (56, 176, 68)), (-24, -205, 34, 22, (110, 210, 90)),
                                    (28, -178, 30, 18, (90, 196, 80))):
            d.ellipse([cx + ox - rx, h + oy - ry, cx + ox + rx, h + oy + ry], fill=c + (255,))
    elif kind == "spruce":       # #1: snowy spruce
        d.rectangle([cx - 8, h - 36, cx + 8, h], fill=trunk)
        for k in range(5):
            y = h - 26 - k * 46; hw = 60 - k * 10
            d.polygon([(cx - hw, y), (cx + hw, y), (cx, y - 82)], fill=(24 + k * 6, 82 + k * 8, 78, 255))
            d.polygon([(cx - hw * 0.55, y - 34), (cx, y - 82), (cx + hw * 0.55, y - 34), (cx + hw * 0.2, y - 44),
                       (cx, y - 38), (cx - hw * 0.2, y - 44)], fill=(236, 242, 250, 255))
    return im.resize((TW, TH), Image.LANCZOS)

KINDS = ["broad", "sequoia", "pine", "tropic", "spruce"]
TREES = [_tree(k) for k in KINDS]

def _silhouette(spr, col, a):
    s = Image.new("RGBA", spr.size, col + (0,))
    s.putalpha(spr.getchannel("A").point(lambda v: int(v * a / 255)))
    return s

GHOSTS = [_silhouette(t, (150, 160, 210), 70) for t in TREES]
HOOKSIL = [_silhouette(t, (16, 22, 40), 255) for t in TREES]

_cache = {}
def sprite(j, sc, bright, ghost=False, crop=1.0):
    key = (j, round(sc, 2), round(bright, 2), ghost, round(crop, 2))
    if key not in _cache:
        base = GHOSTS[j] if ghost else TREES[j]
        w = max(2, int(TW * sc)); h = max(2, int(TH * sc))
        s = base.resize((w, h), Image.LANCZOS)
        if bright < 0.999 and not ghost:
            rgb = s.convert("RGB").point(lambda v: int(v * bright)); s2 = rgb.convert("RGBA"); s2.putalpha(s.getchannel("A")); s = s2
        if crop < 0.999:
            s = s.crop((0, 0, max(1, int(w * crop)), h))
        _cache[key] = s
    return _cache[key]

def cell(i):
    """Grid cell i (filled bottom row first, left to right) -> (x, base_y, scale, brightness, row)."""
    r, c = divmod(i, COLS)
    s = 1 - 0.045 * r
    off = -27 if r % 2 == 0 else 27
    x = CX + ((c - 3) * DX + off) * s
    y = GROUND - r * DY * (1 - 0.02 * r)
    return x, y, s, 1 - 0.08 * r, r

def n_trees(v): return v / PER_TREE

def grow_t(j, i):
    a = scenes[j + 1][1]
    n = math.ceil(n_trees(VAL[j]))
    return a + G0 + GROW[j] * i / max(1, n - 1)

def forest(img, t, j, ghost_j=None, ghost_al=0.0, pop_al=1.0):
    """Draw country j's forest (growing) and optionally the previous country's ghost."""
    nt = n_trees(VAL[j]); n = math.ceil(nt)
    ng = math.ceil(n_trees(VAL[ghost_j])) if ghost_j is not None else 0
    rows = (max(n, ng) - 1) // COLS
    for r in range(rows, -1, -1):
        for c in range(COLS):
            i = r * COLS + c
            x, y, s, br, _ = cell(i)
            g = 0.0
            if i < n:
                g = ease_back(prog(t, grow_t(j, i), grow_t(j, i) + SPROUT))
            if i < ng and ghost_al > 0 and g < 0.6:
                gn = n_trees(VAL[ghost_j])
                crop = clamp(gn - i) if i == ng - 1 else 1.0
                sp = sprite(ghost_j, s, 1, ghost=True, crop=crop)
                if ghost_al < 0.99:
                    sp = sp.copy(); sp.putalpha(sp.getchannel("A").point(lambda v: int(v * ghost_al)))
                img.alpha_composite(sp, (int(x - TW * s / 2), int(y - TH * s)))
            if i < n and g > 0.01:
                crop = clamp(nt - i) if i == n - 1 else 1.0
                sc = s * max(0.05, g)
                sp = sprite(j, sc, br, crop=crop)
                if pop_al < 0.99:
                    sp = sp.copy(); sp.putalpha(sp.getchannel("A").point(lambda v: int(v * pop_al)))
                img.alpha_composite(sp, (int(x - TW * sc / 2), int(y - TH * sc)))

# ---------------------------------------------------------------- particles
FF = np.random.default_rng(5).uniform(0, 1, (26, 4))
def fireflies(img, t, al=1.0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for (u, v, ph, sp) in FF:
        x = 80 + 920 * ((u + 0.01 * t * (0.5 + sp)) % 1) + 30 * math.sin(t * (0.6 + sp) + ph * 6)
        y = 640 + 560 * v + 24 * math.sin(t * (0.8 + sp) + ph * 9)
        b = 0.5 + 0.5 * math.sin(t * (2 + 2 * sp) + ph * 20)
        r = 9
        d.ellipse([x - r, y - r, x + r, y + r], fill=(210, 255, 120, int(70 * b * al)))
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(240, 255, 190, int(230 * b * al)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2)))

SN = np.random.default_rng(11).uniform(0, 1, (110, 3))
def snow(img, t, al):
    if al <= 0: return
    d = ImageDraw.Draw(img)
    for (u, v, sp) in SN:
        y = (v * H + t * (60 + 60 * sp)) % H
        x = (u * W + 30 * math.sin(t * 0.8 + v * 20)) % W
        r = 2 + 3 * sp
        d.ellipse([x - r, y - r, x + r, y + r], fill=(240, 246, 255, int(200 * al)))

def scenery(t):
    img = BG.crop((int(4 * t) % W, 0, int(4 * t) % W + W, H)).copy()
    img.alpha_composite(MOONL)
    o1 = int(10 * t) % W; o2 = int(18 * t) % W
    img.alpha_composite(HILL_FAR.crop((o1, 0, o1 + W, H)))
    img.alpha_composite(HILL_MID.crop((o2, 0, o2 + W, H)))
    img.alpha_composite(GROUNDL)
    return img

# ---------------------------------------------------------------- overlays
def legend(img, d, al):
    if al <= 0: return
    s = "= 20 milyon hektar orman"
    f = F("semi", 36); wtxt = f.getlength(s)
    x0 = CX - (wtxt + 56) / 2
    sp = sprite(2, 0.30, 1)
    sp = sp.copy(); sp.putalpha(sp.getchannel("A").point(lambda v: int(v * al)))
    img.alpha_composite(sp, (int(x0), int(282 - TH * 0.30 / 2 - 4)))
    d.text((x0 + 56, 282), s, font=f, fill=DIM + (int(240 * al),), anchor="lm", stroke_width=3, stroke_fill=(0, 0, 0, 180))

def counter(d, value, col, al):
    if al <= 0: return
    s = num(round(value, 1))
    text(d, (CX, 395), s, F("black", 124), col + (int(255 * al),), stroke=6, stroke_fill=(0, 0, 0, 200))
    text(d, (CX, 488), "milyon hektar", F("bold", 44), WHITE + (int(235 * al),), stroke=4, stroke_fill=(0, 0, 0, 200))

def draw_card(d, t, j, a, b):
    m = items[j]
    ap = ease_out(prog(t, a + 0.7, a + 1.15)); out = prog(t, b - 0.4, b)
    al = ap * (1 - out)
    if al <= 0: return
    top = 1262 + 50 * (1 - ap)
    acc = GOLD if j == N - 1 else LIME
    d.rounded_rectangle([110, top, 970, top + 272], 32, fill=PANEL + (int(236 * al),), outline=acc + (int(230 * al),), width=4)
    text(d, (196, top + 66), f"#{N - j}", F("black", 84), acc + (int(255 * al),))
    d.text((286, top + 60), m["ad"], font=fit_font("black", m["ad"], 340, 60), fill=WHITE + (int(255 * al),), anchor="lm")
    d.text((940, top + 62), m["yer"], font=fit_font("semi", m["yer"], 300, 36), fill=DIM + (int(240 * al),), anchor="rm")
    ratio = m["deger"] / TR_AREA
    d.text((286, top + 118), f"≈ {num(round(ratio, 1))} Türkiye büyüklüğünde", font=F("bold", 36), fill=acc + (int(240 * al),), anchor="lm")
    for k, line in enumerate(m["bilgi"]):
        text(d, (CX, top + 180 + k * 50), line, F("bold", 40), WHITE + (int(245 * al),))

# ---------------------------------------------------------------- frame
def frame(t):
    i, k, a, b = tl.at(t)
    img = scenery(t)

    if k == "hook":
        out = prog(t, b - 0.5, b)
        # a mixed silhouette forest rises along the ground
        r_ = np.random.default_rng(2)
        for q in range(16):
            x = 40 + q * 67 + r_.uniform(-15, 15); kind = int(r_.integers(0, 5)); sc = r_.uniform(0.9, 1.5)
            g = ease_back(prog(t, 0.3 + q * 0.07, 0.75 + q * 0.07)) * (1 - out)
            if g > 0.02:
                s = HOOKSIL[kind].resize((max(2, int(TW * sc * g)), max(2, int(TH * sc * g))), Image.LANCZOS)
                img.alpha_composite(s, (int(x - s.width / 2), GROUND - s.height + 4))
        fireflies(img, t, 1 - out)
        d = ImageDraw.Draw(img)
        for n_, (s, sz, col, y) in enumerate([(topic["baslik"][0], 92, WHITE, 330),
                                               (topic["baslik"][1], 112, LIME, 450),
                                               (topic["baslik"][2], 112, WHITE, 575)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 60 * out + 30 * (1 - ap)), s, fit_font("black", s, 860, sz), col + (int(255 * clamp(ap) * (1 - out)),),
                 stroke=7, stroke_fill=(0, 0, 0, 215))
        hp = ease_out(prog(t, 1.0, 1.5)) * (1 - out)
        d.rounded_rectangle([120, 1290, 960, 1500], 34, fill=PANEL + (int(236 * hp),), outline=LIME + (int(220 * hp),), width=4)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1353 + n_ * 84), s, fit_font("bold", s, 780, 50), WHITE + (int(255 * hp),))
        return img.convert("RGB")

    if k == "outro":
        fireflies(img, t)
        d = ImageDraw.Draw(img)
        bp = ease_back(prog(t, a + 0.1, a + 0.6)); bal = clamp(bp)
        d.rounded_rectangle([130, 250, 950, 480], 40, fill=PANEL + (int(236 * bal),), outline=LIME + (int(220 * bal),), width=4)
        text(d, (CX, 320 + 30 * (1 - bp)), topic["kapanis_ust"], F("black", 74), WHITE + (int(255 * bal),))
        text(d, (CX, 415 + 30 * (1 - bp)), topic["kapanis_vurgu"], F("black", 78), GOLD + (int(255 * bal),))
        # ranking with tree-bars
        lp = ease_out(prog(t, a + 0.3, a + 0.8))
        d.rounded_rectangle([130, 545, 950, 1215], 36, fill=PANEL + (int(215 * lp),))
        text(d, (CX, 600), "milyon hektar orman", F("semi", 36), DIM + (int(230 * lp),))
        for jj in range(N):
            j = N - 1 - jj
            y = 690 + jj * 112
            p = ease_out(prog(t, a + 0.5 + jj * 0.12, a + 1.2 + jj * 0.12))
            c = GOLD if j == N - 1 else WHITE
            d.text((175, y), items[j]["ad"], font=F("bold", 42), fill=c + (int(255 * p),), anchor="lm")
            x0, x1 = 400, 400 + 360 * VAL[j] / VAL[-1] * p
            d.rounded_rectangle([x0, y - 18, max(x0 + 4, x1), y + 18], 18, fill=(GOLD if j == N - 1 else LIME) + (int(230 * p),))
            d.text((910, y), num(VAL[j]), font=F("black", 42), fill=c + (int(255 * p),), anchor="rm")
        d.rounded_rectangle([170, 1370, 910, 1470], 30, fill=LIME + (int(230 * bal),))
        text(d, (CX, 1420), "Yorumlara yaz  ·  Takip et", F("bold", 44), PANEL + (int(255 * bal),))
        return img.convert("RGB")

    j = int(k[1:])
    gold = j == N - 1
    col = GOLD if gold else LIME
    first = scenes[1][1]
    hal = ease_out(prog(t, first - 0.1, first + 0.4))
    # ghost of the previous country fades in as the new scene begins
    gj = j - 1 if j > 0 else None
    gal = ease_out(prog(t, a - 0.1, a + 0.4)) if gj is not None else 0
    # current forest; it fades out at the scene end (becomes next scene's ghost)
    pal = 1 - ease_io(prog(t, b - 0.35, b)) if not gold else 1.0
    if gj is not None:
        # trees of previous scene that are still visible as ghosts
        forest(img, t, j, ghost_j=gj, ghost_al=gal, pop_al=pal)
    else:
        forest(img, t, j, pop_al=pal)
    fireflies(img, t, 0.8)
    snow(img, t, ease_out(prog(t, a + 0.3, a + 1.5)) if gold else 0)
    d = ImageDraw.Draw(img)
    legend(img, d, hal * (1 - (ease_out(prog(t, b - 2.0, b - 1.5)) if gold else 0)))
    d = ImageDraw.Draw(img)
    gp = clamp((t - (a + G0)) / (GROW[j] + SPROUT * 0.6))
    val = VAL[j] * ease_io(gp) if t >= a + G0 else (VAL[j - 1] if j else 0) * 0
    if t < a + G0 and j > 0:
        val = 0.0
    cal = hal * (1 - prog(t, b - 0.35, b)) if not gold else hal
    counter(d, val, col, cal)
    done = a + G0 + GROW[j] + SPROUT
    if gold:
        sp = prog(t, done, done + 2.0)
        if 0 < sp < 1:
            rr_ = np.random.default_rng(9)
            for q in range(26):
                ang = rr_.uniform(0, 2 * math.pi); dd = rr_.uniform(250, 380)
                ph = clamp(sp * 2.2 - q / 26)
                if 0 < ph < 1:
                    s_ = 14 * math.sin(math.pi * ph); qx, qy = CX + dd * math.cos(ang), 420 + 0.45 * dd * math.sin(ang)
                    d.polygon([(qx, qy - s_), (qx + s_ * .3, qy), (qx, qy + s_), (qx - s_ * .3, qy)], fill=(255, 240, 190, 230))
                    d.polygon([(qx - s_, qy), (qx, qy - s_ * .3), (qx + s_, qy), (qx, qy + s_ * .3)], fill=(255, 240, 190, 230))
    draw_card(d, t, j, a, b)
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def knock(sr=44100, f=520):
    x = np.arange(int(0.08 * sr)) / sr
    return 0.06 * np.sin(2 * np.pi * f * x) * np.exp(-x / 0.02)

def chirp(sr=44100, f0=2600, f1=4200, dur=0.12):
    x = np.arange(int(dur * sr)) / sr
    f = f0 + (f1 - f0) * (x / dur)
    return 0.05 * np.sin(2 * np.pi * np.cumsum(f) / sr) * np.sin(np.pi * x / dur)

def build_audio():
    bed = soft_music(TOTAL, bpm=74)
    amb = ambient_bed(TOTAL, root=46.25, chord=(185.0, 233.1, 277.2), seed=8); n = min(len(bed), len(amb))
    bed[:n] += 0.3 * amb[:n]
    for tt in (0.8, 0.95, 2.4, 2.55, 2.7):
        add_sound(bed, tt, chirp(f0=2400 + 300 * (tt % 1), f1=3900))
    for j in range(N):
        _, a, b = scenes[j + 1]
        add_sound(bed, max(0, a - 0.25), whoosh(seed=5 + j) * 0.7)
        nt = math.ceil(n_trees(VAL[j]))
        for q in range(nt):
            add_sound(bed, grow_t(j, q) + 0.05, knock(f=440 + 60 * (q % 5)))
        add_sound(bed, a + 0.75, pop())
        add_sound(bed, a + G0 + GROW[j] + SPROUT, ping(f=1100 if j < N - 1 else 1480))
    add_sound(bed, scenes[-1][1] - 0.3, whoosh(seed=9))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        sc_ = scenes
        print(stills(frame, [1.8, sc_[1][1] + 3.6, sc_[2][1] + 1.4, sc_[4][1] + 4.5, sc_[5][1] + 5.0,
                             sc_[6][1] + 1.8], OUT))
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
