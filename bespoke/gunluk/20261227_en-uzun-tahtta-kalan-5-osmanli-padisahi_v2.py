"""Özel video (v2): 'En uzun tahtta kalan 5 Osmanlı padişahı' — saray kemeri, padişah siluetleri ve altın tuğralar.
Gece mavisi bir saray salonunda, çini desenli sivri bir kemerin içinde her padişah kendi silueti ile belirir
(başlığı dönemine göre: fes, kavuk, yüksek kavuk, sorguçlu büyük kallavi). Siluetin arkasında altın bir tuğra
kalemle çiziliyormuş gibi satır satır belirir ve parlar. İki yanda asılı kandiller sallanır, altın tozları
süzülür. Altta 1299–1922 zaman şeridinde saltanat dolar, kartta yıl sayacı. #1'de ışık huzmeleri.
Kapanışta beş siluet yan yana. Siluetler kodla çizilmiş temsili figürlerdir (portre değildir).
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("en-uzun-tahtta-kalan-5-osmanli-padisahi")
items = topic["maddeler"]                     # smallest -> #1
N = len(items)
SPANS = [[(1808.6, 1839.5)], [(1444.6, 1446.7), (1451.1, 1481.3)], [(1876.7, 1909.3)],
         [(1648.6, 1687.9)], [(1520.7, 1566.7)]]
HATS = ["fes", "kavuk", "fes2", "yuksek", "kallavi"]

BG0, BG1 = (16, 26, 58), (5, 8, 22)
NICHE = (12, 22, 52)
PANEL = (8, 14, 36)
CREAM = (250, 242, 226)
DIM = (190, 200, 226)
GOLDC = (232, 186, 92)
GOLD_D = (150, 108, 40)
TURQ = (64, 200, 196)
SIL = (6, 9, 22)
COLS = [(64, 200, 196), (118, 156, 255), (240, 112, 96), (100, 204, 130), (255, 206, 72)]

tl = Timeline(topic, OUT, extra={"hook": 0.4, "m0": 0.8, "m1": 0.8, "m2": 0.8, "m3": 0.9, "m4": 1.8, "outro": 0.8})
scenes, TOTAL = tl.scenes, tl.total

def count_win(j):
    _, a, b = scenes[j + 1]
    return (a + 0.9, a + 0.9 + (3.2 if j == N - 1 else 2.2))

# ---------------------------------------------------------------- layout
AX0, AX1, AAPEX, ASPRING, ABASE = 170, 910, 380, 640, 990    # the arch niche
SIL_BASE = 985                                                 # silhouettes are cut by the dais here
TUG_C = (CX, 548)                                               # tuğra centre

def arch_pts(x0, x1, apex, spring, base, n=40):
    """Pointed (sivri) arch outline: two arcs meeting at the apex; vertical sides down to base."""
    cxm = (x0 + x1) / 2; half = (x1 - x0) / 2
    r = half * 1.6
    cl = x0 + r                                      # centre of the left arc (right of the middle)
    a_end = math.acos((cxm - cl) / r)                 # angle where the left arc reaches the middle
    k = (spring - apex) / (r * math.sin(a_end))
    left = [(cl + r * math.cos(a), spring - k * r * math.sin(a)) for a in np.linspace(math.pi, a_end, n)]
    right = [(2 * cxm - x, y) for x, y in reversed(left)]
    return [(x0, base)] + left + right[1:] + [(x1, base)]

# ---------------------------------------------------------------- static background (drawn once at 2x, downscaled)
def _bg():
    S = 2
    yy = np.linspace(0, 1, H)[:, None, None]
    xx = np.linspace(-1, 1, W)[None, :, None]
    vign = np.clip(np.abs(xx) * 0.55 + np.abs(yy - 0.38) * 0.9, 0, 1)
    arr = np.array(BG0, float) * (1 - vign) + np.array(BG1, float) * vign
    base = Image.fromarray(np.broadcast_to(arr, (H, W, 3)).astype(np.uint8)).convert("RGBA")
    lay = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    # faint wall tiles outside the arch
    s = 108
    for gy in range(0, H // s + 2):
        for gx in range(0, W // s + 2):
            cx, cy = (gx * s + (s // 2 if gy % 2 else 0)) * S, gy * s * S
            r = 22 * S
            pts = []
            for k in range(16):
                rr = r if k % 2 == 0 else r * 0.45
                a = math.pi / 8 * k
                pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
            d.polygon(pts, outline=(120, 150, 220, 30), width=S)
    # niche
    ap = [(x * S, y * S) for x, y in arch_pts(AX0, AX1, AAPEX, ASPRING, ABASE)]
    d.polygon(ap, fill=NICHE + (255,))
    # çini pattern inside the niche (masked)
    pat = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); pd = ImageDraw.Draw(pat)
    s2 = 96
    for gy in range(AAPEX // s2 - 1, ABASE // s2 + 2):
        for gx in range(AX0 // s2 - 1, AX1 // s2 + 2):
            cx, cy = (gx * s2 + (s2 // 2 if gy % 2 else 0)) * S, gy * s2 * S
            r = 30 * S
            pd.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(64, 200, 196, 30), width=S)
            for k in range(4):
                a = math.pi / 2 * k + math.pi / 4
                pd.ellipse([cx + r * 0.7 * math.cos(a) - 6 * S, cy + r * 0.7 * math.sin(a) - 6 * S,
                            cx + r * 0.7 * math.cos(a) + 6 * S, cy + r * 0.7 * math.sin(a) + 6 * S], fill=(120, 150, 240, 26))
    mask = Image.new("L", (W * S, H * S), 0); ImageDraw.Draw(mask).polygon(ap, fill=255)
    lay.alpha_composite(Image.composite(pat, Image.new("RGBA", pat.size, (0, 0, 0, 0)), mask))
    # gold double outline + band of small diamonds
    for off, w_, a_ in ((0, 7, 255), (-22, 3, 200)):
        pts = [(x * S, y * S) for x, y in arch_pts(AX0 - off, AX1 + off, AAPEX - off * 1.3, ASPRING, ABASE)]
        d.line(pts, fill=GOLDC + (a_,), width=w_ * S, joint="curve")
    pts = arch_pts(AX0 - 11, AX1 + 11, AAPEX - 14, ASPRING, ABASE)
    acc = 0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0); acc += seg
        if acc > 34:
            acc = 0
            d.regular_polygon((x1 * S, y1 * S, 5 * S), 4, rotation=45, fill=(255, 220, 140, 210))
    # columns
    for x in (AX0 - 11, AX1 + 11):
        d.rounded_rectangle([(x - 16) * S, (ASPRING - 10) * S, (x + 16) * S, (ASPRING + 18) * S], 6 * S, fill=GOLDC + (255,))
        d.rounded_rectangle([(x - 16) * S, (ABASE - 24) * S, (x + 16) * S, (ABASE + 4) * S], 6 * S, fill=GOLDC + (255,))
    # dais / balustrade
    d.rounded_rectangle([(AX0 - 40) * S, (ABASE - 8) * S, (AX1 + 40) * S, (ABASE + 16) * S], 10 * S, fill=GOLDC + (255,), outline=GOLD_D + (255,), width=3 * S)
    lay = lay.resize((W, H), Image.LANCZOS)
    base.alpha_composite(lay)
    return base
BG = _bg()

# ---------------------------------------------------------------- hanging lamps (kandil)
def _lamp():
    S = 2; w, h = 120, 220
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = w * S // 2
    d.polygon([(c - 34 * S, 120 * S), (c + 34 * S, 120 * S), (c + 22 * S, 175 * S), (c - 22 * S, 175 * S)], fill=(255, 196, 96, 255))
    d.ellipse([c - 40 * S, 90 * S, c + 40 * S, 140 * S], fill=(255, 214, 120, 255), outline=GOLD_D + (255,), width=3 * S)
    d.rectangle([c - 14 * S, 175 * S, c + 14 * S, 190 * S], fill=GOLDC + (255,))
    d.regular_polygon((c, 200 * S, 8 * S), 4, rotation=45, fill=GOLDC + (255,))
    for k in (-1, 0, 1):
        d.line([(c, 0), (c + k * 34 * S, 100 * S)], fill=GOLDC + (220,), width=2 * S)
    im = im.resize((w, h), Image.LANCZOS)
    glow = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([60, 60, 240, 240], fill=(255, 190, 90, 90))
    return im, glow.filter(ImageFilter.GaussianBlur(40))
LAMP, LAMP_GLOW = _lamp()

def draw_lamps(img, t):
    for k, x in enumerate((92, 988)):
        ang = 4.0 * math.sin(t * 1.3 + k * 1.7)
        flick = 0.85 + 0.15 * math.sin(t * 9 + k) * math.sin(t * 5.3 + 2 * k)
        lamp = LAMP.rotate(ang, resample=Image.BICUBIC, center=(60, 0))
        g = LAMP_GLOW.copy(); g.putalpha(g.getchannel("A").point(lambda v: int(v * flick)))
        dx = math.sin(math.radians(ang)) * 150
        img.alpha_composite(g, (int(x - dx - 150), int(330 - 150)))
        img.alpha_composite(lamp, (int(x - 60), 160))

# ---------------------------------------------------------------- gold dust
RNG = np.random.default_rng(11)
DUST = [(RNG.uniform(140, 940), RNG.uniform(380, 1000), RNG.uniform(0.3, 1.0), RNG.uniform(0, 6.28)) for _ in range(46)]
def draw_dust(d, t, boost=1.0):
    for x, y, s, ph in DUST:
        yy = AAPEX + (y - AAPEX - t * 14 * s) % (ABASE - AAPEX)
        xx = x + 10 * math.sin(t * 0.7 + ph)
        a = int((90 + 80 * math.sin(t * 2 + ph)) * boost)
        r = 1.5 + 2 * s
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=(255, 220, 140, max(0, min(255, a))))

# ---------------------------------------------------------------- tuğra (stylised, generic; drawn as strokes)
def _bez(p0, p1, p2, p3, n=40):
    u = np.linspace(0, 1, n)[:, None]
    p0, p1, p2, p3 = map(np.array, (p0, p1, p2, p3))
    return ((1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * p1 + 3 * (1 - u) * u ** 2 * p2 + u ** 3 * p3)

def _loop(cx, cy, rx, ry, a0, a1, n=80):
    a = np.linspace(a0, a1, n)
    return np.stack([cx + rx * np.cos(a), cy + ry * np.sin(a)], 1)

def tugra_strokes(seed):
    """Strokes in a 600x400 box: three tall shafts with flags, two loops (beyze), two arms (hançer), base script."""
    r = np.random.default_rng(seed)
    j = lambda v, s=8: v + r.uniform(-s, s)
    st = []
    base_y = j(318, 6)
    for k, x in enumerate((262, 300, 338)):                           # shafts
        top = j(36 + k * 6, 10)
        st.append((np.stack([np.full(30, x + np.linspace(0, j(6, 4), 30)), np.linspace(base_y, top, 30)], 1), 11))
        st.append((_bez((x, top + 40), (x + 40, top + 20), (x + 52, top + 70), (x + 92, j(top + 50)), 30), 6))   # flag
    ox, oy = j(200), j(250, 6)
    st.append((_loop(ox, oy, j(150), j(92, 6), -0.15, 2 * math.pi - 0.5), 10))     # outer loop
    st.append((_loop(ox + 18, oy + 4, j(96), j(56, 4), -0.2, 2 * math.pi - 0.7), 8))  # inner loop
    st.append((_bez((ox + 150, oy - 26), (420, oy - 60), (500, oy - 40), (j(588, 6), j(oy - 70)), 40), 9))  # upper arm
    st.append((_bez((ox + 100, oy + 30), (390, oy + 24), (480, oy + 10), (j(584, 6), j(oy - 18)), 40), 7))  # lower arm
    for k in range(3):                                                   # base script (sere)
        x0 = 236 + k * 46
        st.append((_bez((x0, base_y + 4), (x0 + 30, base_y + 40), (x0 + 60, base_y - 10), (x0 + 74, base_y + 30), 26), 7))
    st.append((_bez((180, base_y + 36), (300, base_y + 70), (430, base_y + 50), (500, base_y + 20), 40), 6))
    return st, (ox, oy)

TUG_SCALE = 0.95
def tugra_layer(seed, p, inner_fill=1.0):
    """RGBA 600x420 layer with the first `p` (0..1) of the strokes drawn."""
    S = 2
    st, (ox, oy) = tugra_strokes(seed)
    lens = [np.sum(np.hypot(*np.diff(pts, axis=0).T)) for pts, _ in st]
    total = sum(lens); budget = p * total
    im = Image.new("RGBA", (600 * S, 420 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if inner_fill > 0:
        d.ellipse([(ox - 120) * S, (oy - 70) * S, (ox + 120) * S, (oy + 70) * S], fill=(40, 90, 190, int(90 * inner_fill)))
    for (pts, w_), L in zip(st, lens):
        if budget <= 0: break
        if budget < L:
            seg = np.hypot(*np.diff(pts, axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
            k = int(np.searchsorted(cum, budget))
            pts = pts[:max(2, k)]
        budget -= L
        q = [(x * S, y * S) for x, y in pts]
        d.line(q, fill=(110, 70, 20, 255), width=int((w_ + 4) * S), joint="curve")
        d.line(q, fill=GOLDC + (255,), width=int(w_ * S), joint="curve")
        d.line(q, fill=(255, 236, 170, 200), width=max(2, int(w_ * 0.35 * S)), joint="curve")
    return im.resize((int(600 * TUG_SCALE), int(420 * TUG_SCALE)), Image.LANCZOS)

TUG_DONE = {}
def tugra(j, p, fill):
    if p >= 1 and fill >= 1:
        if j not in TUG_DONE:
            lay = tugra_layer(100 + j, 1, 1)
            g = lay.resize((lay.width // 4, lay.height // 4)).filter(ImageFilter.GaussianBlur(6)).resize(lay.size)
            TUG_DONE[j] = (lay, g)
        return TUG_DONE[j]
    return tugra_layer(100 + j, p, fill), None

def draw_tugra(img, j, p, fill, alpha, t, glow=1.0):
    if alpha <= 0 or p <= 0: return
    lay, g = tugra(j, p, fill)
    x, y = int(TUG_C[0] - lay.width / 2), int(TUG_C[1] - lay.height / 2)
    if g is not None and glow > 0:
        ga = g.copy(); ga.putalpha(ga.getchannel("A").point(lambda v: int(v * alpha * glow * (0.7 + 0.3 * math.sin(t * 2.2)))))
        img.alpha_composite(ga, (x, y))
    if alpha < 1:
        lay = lay.copy(); lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(lay, (x, y))

# ---------------------------------------------------------------- silhouettes (representative figures, no portraits)
SW, SH = 560, 540           # layer size; figure stands on the bottom edge
def silhouette(hat, rim=True):
    S = 2
    im = Image.new("RGBA", (SW * S, SH * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = SW // 2
    P = lambda pts: [(x * S, y * S) for x, y in pts]
    hy = 262                      # head centre y
    def body(dd, fill, grow=0):
        g = grow
        # kaftan: broad sloping shoulders -> wide hem (cut at the bottom)
        sh_ = [(44, 78), (96, 96), (140, 110), (172, 128), (192, 154), (202, 190), (208, None)]
        L_ = [(c - x - g, hy + y - g if y is not None else SH + 5) for x, y in sh_]
        R_ = [(c + x + g, hy + y - g if y is not None else SH + 5) for x, y in reversed(sh_)]
        dd.polygon(P(L_ + R_), fill=fill)
        dd.rectangle(P([(c - 24 - g, hy + 30), (c + 24 + g, hy + 84)]), fill=fill)       # neck
        dd.ellipse(P([(c - 40 - g, hy - 50 - g), (c + 40 + g, hy + 50 + g)]), fill=fill)  # head
        dd.ellipse(P([(c - 50 - g, hy - 6 - g), (c - 30 + g, hy + 22 + g)]), fill=fill)   # ears
        dd.ellipse(P([(c + 30 - g, hy - 6 - g), (c + 50 + g, hy + 22 + g)]), fill=fill)
        # beard (pointed; full for the later sultans, shorter for the fez wearers)
        long_ = hat in ("kavuk", "yuksek", "kallavi")
        bl = 150 if long_ else 108
        dd.polygon(P([(c - 40 - g, hy + 14), (c + 40 + g, hy + 14), (c + 34 + g, hy + bl * 0.6), (c + 6, hy + bl + g), (c - 6, hy + bl + g), (c - 34 - g, hy + bl * 0.6)]), fill=fill)
        # headwear
        if hat in ("fes", "fes2"):
            dd.polygon(P([(c - 42 - g, hy - 30), (c + 42 + g, hy - 30), (c + 34 + g, hy - 104 - g), (c - 34 - g, hy - 104 - g)]), fill=fill)
            dd.line(P([(c, hy - 102), (c + 30, hy - 96), (c + 40, hy - 60)]), fill=fill, width=(7 + 2 * g) * S)  # tassel
        elif hat == "kavuk":
            dd.ellipse(P([(c - 82 - g, hy - 136 - g), (c + 82 + g, hy - 8 + g)]), fill=fill)
            dd.polygon(P([(c - 22 - g, hy - 120), (c + 22 + g, hy - 120), (c + 14 + g, hy - 158 - g), (c - 14 - g, hy - 158 - g)]), fill=fill)
        elif hat == "yuksek":
            dd.rounded_rectangle(P([(c - 60 - g, hy - 176 - g), (c + 60 + g, hy - 20)]), 26 * S, fill=fill)
            dd.ellipse(P([(c - 74 - g, hy - 70 - g), (c + 74 + g, hy - 8 + g)]), fill=fill)
            dd.line(P([(c + 30, hy - 160), (c + 46, hy - 210), (c + 40, hy - 228)]), fill=fill, width=(6 + 2 * g) * S)
        elif hat == "kallavi":
            dd.ellipse(P([(c - 110 - g, hy - 190 - g), (c + 110 + g, hy - 30 + g)]), fill=fill)
            dd.ellipse(P([(c - 80 - g, hy - 60 - g), (c + 80 + g, hy - 4 + g)]), fill=fill)
            dd.polygon(P([(c - 8 - g, hy - 170), (c + 8 + g, hy - 170), (c + 30 + g, hy - 236 - g), (c + 12, hy - 250 - g), (c - 6 - g, hy - 200)]), fill=fill)
    if rim:
        rimL = Image.new("RGBA", im.size, (0, 0, 0, 0))
        body(ImageDraw.Draw(rimL), GOLDC + (255,), grow=5)
        glowL = rimL.resize((SW // 4, SH // 4)).filter(ImageFilter.GaussianBlur(5)).resize(im.size)
        glowL.putalpha(glowL.getchannel("A").point(lambda v: int(v * 0.8)))
        im.alpha_composite(glowL)
        im.alpha_composite(rimL)
    body(d, SIL + (255,))
    if rim:     # inner detail lines: collar, sash, buttons / jewel; faint brocade on the kaftan
        bro = Image.new("RGBA", im.size, (0, 0, 0, 0)); bd = ImageDraw.Draw(bro)
        for yy in range(hy + 150, SH, 34):
            for xx in range(c - 200, c + 201, 34):
                ox_ = 17 if ((yy - hy) // 34) % 2 else 0
                bd.regular_polygon(((xx + ox_) * S, yy * S, 5 * S), 4, rotation=45, fill=GOLDC + (40,))
        msk = Image.new("L", im.size, 0); body(ImageDraw.Draw(msk), 255)
        msk = msk.point(lambda v: v)
        im.alpha_composite(Image.composite(bro, Image.new("RGBA", im.size, (0, 0, 0, 0)), msk))
        gl = GOLDC + (150,)
        d.line(P([(c - 50, hy + 86), (c, hy + 220), (c + 50, hy + 86)]), fill=gl, width=4 * S)
        d.line(P([(c, hy + 220), (c, SH)]), fill=gl, width=3 * S)
        d.line(P([(c - 200, hy + 252), (c + 200, hy + 252)]), fill=gl, width=5 * S)
        if hat == "fes2":
            for k in range(4):
                y = hy + 140 + k * 34
                d.ellipse(P([(c + 14, y - 4), (c + 22, y + 4)]), fill=gl)
        if hat == "kallavi":
            d.ellipse(P([(c - 10, hy - 168), (c + 10, hy - 148)]), fill=(120, 220, 210, 255))
            d.line(P([(c - 98, hy - 110), (c + 98, hy - 110)]), fill=GOLDC + (90,), width=2 * S)
            d.line(P([(c - 88, hy - 76), (c + 88, hy - 76)]), fill=GOLDC + (90,), width=2 * S)
        if hat in ("kavuk", "yuksek"):
            d.line(P([(c - 60, hy - 60), (c + 60, hy - 60)]), fill=GOLDC + (90,), width=2 * S)
    return im.resize((SW, SH), Image.LANCZOS)
SILS = [silhouette(h) for h in HATS]
SIL_HOOK = silhouette("kavuk", rim=False)
SILS_SMALL = [s.resize((int(SW * 0.42), int(SH * 0.42)), Image.LANCZOS) for s in SILS]

def draw_sil(img, lay, alpha, dy=0, scale=1.0):
    if alpha <= 0: return
    if scale != 1.0:
        lay = lay.resize((int(lay.width * scale), int(lay.height * scale)), Image.BICUBIC)
    if alpha < 1:
        lay = lay.copy(); lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(lay, (int(CX - lay.width / 2), int(SIL_BASE - lay.height + dy)))

# ---------------------------------------------------------------- light rays for #1
def rays(t, a):
    lay = Image.new("RGBA", (W // 2, H // 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    cx, cy = TUG_C[0] / 2, TUG_C[1] / 2
    for k in range(14):
        ang = t * 0.15 + k * math.pi / 7
        d.polygon([(cx, cy), (cx + 700 * math.cos(ang - 0.06), cy + 700 * math.sin(ang - 0.06)),
                   (cx + 700 * math.cos(ang + 0.06), cy + 700 * math.sin(ang + 0.06))], fill=(255, 210, 110, int(40 * a)))
    return lay.filter(ImageFilter.GaussianBlur(10)).resize((W, H))

# ---------------------------------------------------------------- timeline strip 1299–1922
TY, TX0, TX1, Y0, Y1 = 1084, 150, 930, 1299, 1922
def yx(y): return TX0 + (y - Y0) / (Y1 - Y0) * (TX1 - TX0)

def draw_timeline(d, t, upto, cur_p):
    al = int(255 * ease_out(prog(t, scenes[0][2] - 0.6, scenes[0][2] + 0.2)))
    if al <= 0: return
    d.rounded_rectangle([TX0, TY - 9, TX1, TY + 9], 9, fill=(4, 8, 20, int(al * 0.85)), outline=GOLDC + (int(al * 0.7),), width=2)
    for yr in (1300, 1400, 1500, 1600, 1700, 1800, 1900):
        x = yx(yr)
        d.line([(x, TY + 12), (x, TY + 22)], fill=DIM + (al,), width=2)
        text(d, (x, TY + 40), str(yr), F("semi", 28), DIM + (al,))
    for j in range(upto + 1):
        p = 1.0 if j < upto else cur_p
        if p <= 0: continue
        for (s, e) in SPANS[j]:
            x0, x1 = yx(s), yx(e)
            d.rounded_rectangle([x0, TY - 13, max(x0 + 4, lerp(x0, x1, p)), TY + 13], 6, fill=COLS[j] + (al,))

# ---------------------------------------------------------------- card
CARD = (130, 1180, 950, 1536)
def draw_card(d, t, j, a, b):
    m = items[j]
    ap = ease_back(prog(t, a + 0.3, a + 0.8)); al = clamp(ap)
    al *= 1 - prog(t, b - 0.3, b)
    if al <= 0: return
    A = lambda c, f=1.0: tuple(c) + (int(255 * al * f),)
    dy = 30 * (1 - ap)
    x0, y0, x1, y1 = CARD
    col = COLS[j]
    d.rounded_rectangle([x0, y0 + dy, x1, y1 + dy], 34, fill=A(PANEL, 0.92), outline=A(GOLDC if j == N - 1 else col, 0.95), width=4)
    d.ellipse([CX - 44, y0 - 44 + dy, CX + 44, y0 + 44 + dy], fill=A(col), outline=A(PANEL), width=5)
    text(d, (CX, y0 + dy), f"#{m['sira']}", F("black", 44), A(PANEL))
    text(d, (CX, y0 + 80 + dy), m["ad"], fit_font("black", m["ad"], 740, 64, 40), A(CREAM), stroke=3, stroke_fill=A(PANEL))
    s, e = count_win(j)
    v = m["deger"] * ease_out(prog(t, s, e))
    text(d, (CX, y0 + 162 + dy), f"{num(round(v, 1))} {topic['birim']}", F("black", 88), A(GOLD if j == N - 1 else col), stroke=3, stroke_fill=A(PANEL))
    text(d, (CX, y0 + 228 + dy), m["yer"], F("semi", 38), A(DIM))
    for n_, s_ in enumerate(m["bilgi"]):
        text(d, (CX, y0 + 282 + n_ * 46 + dy), s_, F("bold", 38), A(CREAM))

def draw_header(d, t):
    al = ease_out(prog(t, scenes[0][2] - 0.4, scenes[0][2] + 0.3))
    if al <= 0: return
    text(d, (CX, 252), "EN UZUN TAHTTA KALAN", F("black", 56), GOLDC + (int(255 * al),), stroke=3, stroke_fill=PANEL + (200,))
    text(d, (CX, 314), "5 OSMANLI PADİŞAHI", F("bold", 40), CREAM + (int(235 * al),))

# ---------------------------------------------------------------- frame
TUG_DRAW = 1.5
def frame(t):
    img = BG.copy()
    i, k, a, b = tl.at(t)
    d = ImageDraw.Draw(img)
    if k == "hook":
        hook_out = 1 - prog(t, b - 0.4, b)
        # a generic tuğra draws itself, a dark unknown figure in front, a "?" on him
        draw_tugra(img, 99, ease_io(prog(t, 0.3, 2.2)), prog(t, 2.0, 2.6), hook_out, t, glow=0.6)
        draw_sil(img, SIL_HOOK, ease_out(prog(t, 0.2, 0.9)) * hook_out, dy=30 * (1 - ease_out(prog(t, 0.2, 0.9))))
        d = ImageDraw.Draw(img)
        qa = ease_back(prog(t, 0.9, 1.4))
        text(d, (CX, SIL_BASE - SH + 268), "?", F("black", int(150 * max(0.2, qa))), GOLD + (int(255 * clamp(qa) * hook_out),))
        draw_dust(d, t, 0.7)
        draw_lamps(img, t); d = ImageDraw.Draw(img)
        for n_, (s, sz, col, y) in enumerate([(topic["baslik"][0], 96, CREAM, 1170), (topic["baslik"][1], 84, GOLD, 1270),
                                              (topic["baslik"][2], 70, CREAM, 1360)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15)); al = clamp(ap) * hook_out
            text(d, (CX, y + 30 * (1 - ap)), s, fit_font("black", s, 800, sz), col + (int(255 * al),), stroke=5, stroke_fill=PANEL + (int(220 * al),))
        hp = ease_out(prog(t, 1.2, 1.7)) * hook_out
        d.rounded_rectangle([150, 1418, 930, 1536], 26, fill=PANEL + (int(210 * hp),), outline=GOLDC + (int(160 * hp),), width=2)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1450 + n_ * 54), s, F("bold" if n_ == 0 else "black", 42 if n_ == 0 else 46), (GOLD if n_ else CREAM) + (int(255 * hp),))
        return img.convert("RGB")
    draw_header(d, t)
    if k == "outro":
        draw_lamps(img, t)
        # all five tuğras faded behind, the five figures in a row, #1 in the middle
        draw_tugra(img, N - 1, 1, 1, 0.35, t, glow=0.5)
        order = [0, 1, 4, 3, 2] if False else [0, 2, 4, 3, 1]
        xs = [250, 395, 540, 685, 830]
        for slot, j in enumerate(order):
            ap = ease_out(prog(t, a + 0.1 + slot * 0.08, a + 0.6 + slot * 0.08))
            lay = SILS_SMALL[j] if j != N - 1 else SILS[j].resize((int(SW * 0.6), int(SH * 0.6)), Image.LANCZOS)
            if ap < 1:
                lay = lay.copy(); lay.putalpha(lay.getchannel("A").point(lambda v: int(v * ap)))
            img.alpha_composite(lay, (int(xs[slot] - lay.width / 2), int(SIL_BASE - lay.height + 20 * (1 - ap))))
        d = ImageDraw.Draw(img)
        draw_dust(d, t)
        draw_timeline(d, t, N - 1, 1)
        ap = ease_back(prog(t, a + 0.1, a + 0.6)); al = clamp(ap)
        x0, y0, x1, y1 = CARD
        d.rounded_rectangle([x0, y0 - 30, x1, y1], 34, fill=PANEL + (int(235 * al),), outline=GOLD + (int(230 * al),), width=4)
        text(d, (CX, y0 + 20 + 20 * (1 - ap)), topic["kapanis_ust"], F("bold", 46), CREAM + (int(255 * al),))
        text(d, (CX, y0 + 84 + 20 * (1 - ap)), topic["kapanis_vurgu"], F("black", 70), GOLD + (int(255 * al),))
        for r, j in enumerate(range(N - 1, -1, -1)):
            m = items[j]; y = y0 + 158 + r * 44
            ra = int(255 * clamp(prog(t, a + 0.5 + r * 0.12, a + 0.8 + r * 0.12)))
            d.ellipse([200, y - 15, 230, y + 15], fill=COLS[j] + (ra,))
            text(d, (250, y), f"{m['sira']}. {m['ad']}", F("bold", 34), CREAM + (ra,), anchor="lm")
            text(d, (880, y), f"{num(m['deger'])} yıl", F("black", 34), COLS[j] + (ra,), anchor="rm")
        return img.convert("RGB")
    j = int(k[1:])
    last = j == N - 1
    if last:
        img.alpha_composite(rays(t, ease_out(prog(t, a + 0.8, a + 2.2))))
    # previous sultan fades away during the first 0.5 s
    if j > 0:
        po = 1 - ease_io(prog(t, a, a + 0.5))
        if po > 0:
            draw_tugra(img, j - 1, 1, 1, po, t)
            draw_sil(img, SILS[j - 1], po, dy=0, scale=1 + 0.04 * (1 - po))
    tp = ease_io(prog(t, a + 0.35, a + 0.35 + TUG_DRAW * (1.3 if last else 1)))
    fill = prog(t, a + 0.35 + TUG_DRAW, a + 0.9 + TUG_DRAW)
    draw_tugra(img, j, tp, fill, 1, t, glow=1.4 if last else 1.0)
    sp = ease_out(prog(t, a + 0.4, a + 1.1))
    breath = 1 + 0.006 * math.sin((t - a) * 2.4)
    draw_sil(img, SILS[j], sp, dy=40 * (1 - sp), scale=breath)
    draw_lamps(img, t)
    d = ImageDraw.Draw(img)
    draw_dust(d, t, 1.6 if last else 1.0)
    s, e = count_win(j)
    draw_timeline(d, t, j, ease_io(prog(t, s, e)))
    draw_card(d, t, j, a, b)
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def ney(dur, f, sr=44100, amp=0.05):
    x = np.arange(int(dur * sr)) / sr
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.2 * x) * np.minimum(1, x / 0.4)
    ph = 2 * np.pi * f * np.cumsum(vib) / sr
    breath = np.convolve(np.random.default_rng(int(f)).standard_normal(len(x)), np.ones(8) / 8, mode="same") * 0.25
    env = np.minimum(1, x / 0.25) * np.minimum(1, (dur - x) / 0.35)
    return amp * env * (np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.1 * np.sin(3 * ph) + breath)

def pen(dur, sr=44100, seed=0):
    n = int(dur * sr); x = np.arange(n) / sr
    nz = np.random.default_rng(seed).standard_normal(n)
    nz = nz - np.convolve(nz, np.ones(4) / 4, mode="same")
    return 0.035 * nz * (0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 3.1 * x))) * np.minimum(1, x / 0.1) * np.minimum(1, (dur - x) / 0.2)

def gong(sr=44100, f=98.0):
    x = np.arange(int(3.5 * sr)) / sr
    return 0.22 * (np.sin(2 * np.pi * f * x) + 0.5 * np.sin(2 * np.pi * f * 2.76 * x) * np.exp(-x / 0.6)) * np.exp(-x / 1.4) * np.minimum(1, x / 0.01)

def build_audio():
    bed = soft_music(TOTAL, bpm=70) * 0.85
    amb = ambient_bed(TOTAL, root=36.7, chord=(146.8, 185.0, 220.0)); n = min(len(bed), len(amb))
    bed[:n] += 0.3 * amb[:n]
    # a quiet ney phrase in Hicaz colour every few seconds
    scale = [293.7, 311.1, 370.0, 392.0, 440.0, 466.2, 523.3, 587.3]
    rng = np.random.default_rng(7); t0, idx = 1.0, 4
    while t0 < TOTAL - 3:
        for _ in range(3):
            idx = int(np.clip(idx + rng.choice([-2, -1, 1, 2]), 0, 7))
            dd = rng.choice([0.9, 1.3, 1.8])
            add_sound(bed, t0, ney(dd, scale[idx] / 2 if idx > 5 else scale[idx], amp=0.03)); t0 += dd * 0.85
        t0 += 2.5
    add_sound(bed, 0.3, pen(1.9, seed=1))
    for j in range(N):
        _, a, b = scenes[j + 1]
        s, e = count_win(j)
        add_sound(bed, max(0, a - 0.1), whoosh(seed=5 + j))
        add_sound(bed, a + 0.35, pen(TUG_DRAW * (1.3 if j == N - 1 else 1), seed=10 + j))
        add_sound(bed, e, ping(f=1180 if j < N - 1 else 1480))
    add_sound(bed, scenes[N][1] + 0.6, gong())
    add_sound(bed, scenes[-1][1] - 0.3, whoosh(seed=8))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        sc_ = scenes
        print(TOTAL)
        print(stills(frame, [1.2, 2.6, sc_[1][1] + 1.0, sc_[1][1] + 3.0, sc_[2][1] + 2.5, sc_[3][1] + 2.5, sc_[4][1] + 2.5,
                             sc_[5][1] + 0.3, sc_[5][1] + 3.0, sc_[6][1] + 1.8], OUT))
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
