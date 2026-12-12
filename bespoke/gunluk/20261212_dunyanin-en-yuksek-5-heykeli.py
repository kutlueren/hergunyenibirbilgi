"""Özel video: 'Dünyanın en yüksek 5 heykeli' — şafakta sisli bir vadi. Her heykel yerden yükselen,
arkadan aydınlanmış bronz bir siluet; kamera her maddede geri çekilir, önceki heykel arkada soluk hayalet
olarak kalır. Sağda kesik çizgili Özgürlük Heykeli (46 m) tanıdık ölçek olarak durur ve kamera
uzaklaştıkça küçülür. Solda metre cetveli. Renk dünyası: buz mavisi şafak gökyüzü + şeftali ufuk,
koyu bronz siluetler, bakır ışık. Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("dunyanin-en-yuksek-5-heykeli")
items = topic["maddeler"]
N = len(items)
VAL = [m["deger"] for m in items]                  # 100 106 116 128 182
LIB = 46                                            # Özgürlük Heykeli, kaidesiz (m)
G = 1150                                            # ground line
TOPPX = 560                                         # each statue fills this many px when it is the current one
SC = [TOPPX / v for v in VAL]                       # px per metre per scene
RISE = 2.4                                          # seconds a statue needs to rise out of the ground
CREAM = (255, 246, 232)
COPPER = (240, 150, 80)
PEACH = (255, 196, 150)
INK = (14, 22, 40)
CARD_BG = (18, 28, 50)
BRONZE = (52, 36, 34)
LIB_X = CX + 300

tl = Timeline(topic, OUT, extra={"hook": 0.4, f"m{N-1}": 1.4})
scenes, TOTAL = tl.scenes, tl.total

# ------------------------------------------------------------------ shapes (unit height, x relative to centre)
def mirror(half):
    return half + [(-x, y) for x, y in reversed(half)]

def standing(slim=1.0, lotus=False, hand=True):
    b = 0.07 if lotus else 0.0
    k = 1 - b
    half = [(0.17, 0), (0.17, 0.035), (0.15, 0.045), (0.165, 0.30), (0.17, 0.55), (0.165, 0.72),
            (0.15, 0.80), (0.12, 0.835), (0.06, 0.85), (0.04, 0.875), (0.0, 0.875)]
    polys = [[(x * slim, b + y * k) for x, y in mirror(half)]]
    ells = [((0, b + 0.925 * k), 0.044 * slim, 0.052 * k), ((0, b + 0.978 * k), 0.022 * slim, 0.022 * k)]
    if hand:
        polys.append([(x * slim, b + y * k) for x, y in
                      [(0.15, 0.60), (0.21, 0.66), (0.225, 0.745), (0.19, 0.755), (0.175, 0.69), (0.14, 0.645)]])
    if lotus:
        pts = [(-0.26, 0.0), (0.26, 0.0)]
        n = 9
        top = []
        for i in range(n + 1):
            x = 0.26 - 0.52 * i / n
            top.append((x, 0.075 if i % 2 else 0.035))
        polys.append(pts + top)
    return polys, ells, []

def seated():
    half = [(0.36, 0), (0.34, 0.10), (0.33, 0.19), (0.27, 0.26), (0.17, 0.30), (0.17, 0.45), (0.21, 0.56),
            (0.19, 0.62), (0.07, 0.66), (0.045, 0.69), (0.0, 0.69)]
    polys = [mirror(half)]
    ells = [((0, 0.735), 0.05, 0.06), ((0, 0.81), 0.032, 0.042)]
    lines = [((-0.29, 0.10), (-0.29, 0.95), 0.016), ((-0.335, 0.90), (-0.245, 0.90), 0.014),
             ((-0.245, 0.90), (-0.245, 0.955), 0.012), ((-0.335, 0.90), (-0.335, 0.955), 0.012),
             ((-0.29, 0.95), (-0.29, 1.0), 0.012)]
    return polys, ells, lines

def striding():
    p = [(-0.14, 0), (-0.05, 0), (-0.02, 0.20), (0.02, 0.20), (0.05, 0), (0.14, 0), (0.10, 0.30), (0.12, 0.48),
         (0.15, 0.62), (0.16, 0.76), (0.12, 0.81), (0.05, 0.83), (0.035, 0.86), (-0.035, 0.86), (-0.05, 0.83),
         (-0.13, 0.81), (-0.17, 0.76), (-0.17, 0.60), (-0.19, 0.45), (-0.15, 0.44), (-0.12, 0.30)]
    return [p], [((0, 0.915), 0.042, 0.056)], []

def liberty():
    p = [(-0.11, 0), (0.11, 0), (0.10, 0.25), (0.11, 0.50), (0.13, 0.58), (0.12, 0.70), (0.06, 0.73),
         (0.03, 0.75), (-0.03, 0.75), (-0.06, 0.73), (-0.085, 0.76), (-0.095, 0.86), (-0.085, 0.935),
         (-0.11, 0.935), (-0.125, 0.86), (-0.115, 0.75), (-0.12, 0.60), (-0.11, 0.45)]
    tab = [(0.08, 0.55), (0.16, 0.55), (0.16, 0.68), (0.08, 0.68)]
    return [p, tab], [((0, 0.79), 0.042, 0.045), ((-0.098, 0.97), 0.022, 0.032)], []

SHAPES = [standing(1.0), seated(), standing(0.86, hand=False), standing(1.0, lotus=True), striding()]
LIBERTY = liberty()

def shape_px(shape, cx, base, h):
    polys, ells, lines = shape
    P = [[(cx + x * h, base - y * h) for x, y in p] for p in polys]
    E = [((cx + x * h, base - y * h), rx * h, ry * h) for (x, y), rx, ry in ells]
    L = [((cx + a[0] * h, base - a[1] * h), (cx + b[0] * h, base - b[1] * h), max(2, w * h)) for a, b, w in lines]
    return P, E, L

def draw_shape(d, shape, cx, base, h, fill, outline=None, ow=3, grow=0):
    P, E, L = shape_px(shape, cx, base, h)
    for p in P:
        if grow:
            d.polygon(p, fill=fill, outline=fill, width=int(grow))
        else:
            d.polygon(p, fill=fill, outline=outline, width=ow if outline else 0)
    for (x, y), rx, ry in E:
        rx += grow / 2; ry += grow / 2
        d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=fill, outline=outline, width=ow if outline else 0)
    for a, b, w in L:
        d.line([a, b], fill=fill, width=int(w + grow))

# ------------------------------------------------------------------ background (static parts precomputed)
def make_sky():
    v = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    stops = [(0.0, (22, 40, 78)), (0.35, (70, 110, 158)), (0.52, (150, 176, 204)), (0.60, (255, 206, 168)),
             (0.64, (255, 186, 140)), (1.0, (255, 186, 140))]
    img = np.zeros((H, 1, 3), np.float32)
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        m = (v >= a) & (v <= b)
        f = np.clip((v - a) / (b - a), 0, 1)
        img = np.where(m, np.array(ca) + (np.array(cb) - np.array(ca)) * f, img)
    img = np.repeat(img, W, axis=1)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    sun = np.exp(-(((xx - CX) / 260) ** 2 + ((yy - 1110) / 200) ** 2))
    img += sun[..., None] * np.array([60, 40, 10])
    out = Image.fromarray(img.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(out)
    r = np.random.default_rng(2)
    for _ in range(70):
        x, y = r.uniform(0, W), r.uniform(0, 520)
        s = r.uniform(1, 2.4)
        d.ellipse([x - s, y - s, x + s, y + s], fill=(235, 242, 255, int(r.uniform(40, 150) * (1 - y / 560))))
    d.ellipse([CX - 70, 1060 - 70, CX + 70, 1060 + 70], fill=(255, 236, 200, 255))
    return out

SKY = make_sky()

def ridge(seed, base, amp, col, rough):
    im = Image.new("RGBA", (W + 200, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    r = np.random.default_rng(seed)
    xs = np.linspace(0, W + 200, 60)
    ph = r.uniform(0, 6, 3)
    ys = base - amp * (0.55 * np.sin(xs / 210 + ph[0]) + 0.3 * np.sin(xs / 90 + ph[1]) + rough * np.sin(xs / 37 + ph[2]))
    d.polygon([(0, H)] + list(zip(xs, ys)) + [(W + 200, H)], fill=col)
    return im

RIDGES = [ridge(4, 980, 110, (120, 140, 176, 255), 0.15), ridge(8, 1060, 80, (86, 98, 134, 255), 0.2),
          ridge(13, 1120, 50, (54, 60, 92, 255), 0.25)]

def make_mist(seed, alpha):
    im = Image.new("RGBA", (W * 2, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    r = np.random.default_rng(seed)
    for _ in range(26):
        x, y = r.uniform(0, W * 2), r.uniform(120, 280)
        w, h = r.uniform(180, 420), r.uniform(30, 70)
        d.ellipse([x - w, y - h, x + w, y + h], fill=(255, 238, 228, int(alpha * r.uniform(0.5, 1))))
    im = im.filter(ImageFilter.GaussianBlur(28))
    return im

MIST_BACK, MIST_FRONT = make_mist(3, 70), make_mist(9, 28)

def make_ground():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    v = np.linspace(0, 1, H - G)[:, None]
    col = np.array([40, 36, 52]) * (1 - v) + np.array([16, 18, 30]) * v
    arr = np.zeros((H - G, W, 4), np.uint8)
    arr[..., :3] = np.repeat(col[:, None, :], W, axis=1).astype(np.uint8)
    arr[..., 3] = 255
    im.paste(Image.fromarray(arr, "RGBA"), (0, G))
    d.line([(0, G), (W, G)], fill=(255, 190, 140, 220), width=3)
    return im

GROUND = make_ground()

def scale_at(t):
    i, k, a, b = tl.at(t)
    if k == "hook": return SC[0]
    if k == "outro": return SC[-1]
    j = int(k[1:])
    prev = SC[j - 1] if j > 0 else SC[0]
    return lerp(prev, SC[j], ease_io(prog(t, a, a + 0.9)))

def background(t, s):
    img = SKY.copy()
    z = (s - SC[-1]) / (SC[0] - SC[-1])             # 1 close .. 0 far
    for n, rd in enumerate(RIDGES):
        dy = int(z * (14 + 26 * n)); dx = int(100 - (n + 1) * 18 * (t / TOTAL))
        img.alpha_composite(rd.crop((dx, -dy, dx + W, H - dy)) if dy else rd.crop((dx, 0, dx + W, H)))
    off = int((t * 18) % W)
    img.alpha_composite(MIST_BACK.crop((off, 0, off + W, 400)), (0, G - 330))
    return img

# ------------------------------------------------------------------ statues
def statue_layer(shape, h, base, alpha=1.0, glow=True):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    draw_shape(d, shape, CX, base, h, COPPER + (int(255 * alpha),), grow=max(4, h * 0.012))
    if glow:
        gl = lay.filter(ImageFilter.GaussianBlur(14))
    draw_shape(d, shape, CX, base, h, BRONZE + (int(255 * alpha),))
    return (gl, lay) if glow else (None, lay)

def rise_px(t, j):
    k, a, b = scenes[j + 1]
    return ease_out(prog(t, a + 0.4, a + 0.4 + RISE))

def draw_ruler(d, s, al):
    if al <= 0: return
    x = 168
    top_m = (G - 520) / s
    d.line([(x, G), (x, G - top_m * s)], fill=CREAM + (int(170 * al),), width=3)
    for m in range(0, int(top_m) + 1, 10):
        y = G - m * s
        big = m % 50 == 0
        d.line([(x, y), (x + (22 if big else 10), y)], fill=CREAM + (int((220 if big else 130) * al),), width=3 if big else 2)
        if big and m > 0:
            d.text((x + 30, y), f"{m} m", font=F("bold", 34), fill=CREAM + (int(235 * al),), anchor="lm",
                   stroke_width=4, stroke_fill=INK + (int(200 * al),))

def draw_liberty(img, s, al, label=True):
    if al <= 0: return
    h = LIB * s
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    draw_shape(d, LIBERTY, LIB_X, G, h, (255, 246, 232, int(55 * al)), outline=(255, 246, 232, int(215 * al)), ow=3)
    img.alpha_composite(lay)
    if label:
        d = ImageDraw.Draw(img)
        y = G - h - 24
        for n, (s_, f) in enumerate([("Özgürlük", F("bold", 34)), ("Heykeli · 46 m", F("bold", 34))]):
            text(d, (LIB_X - 20, y - 44 + n * 40), s_, f, CREAM + (int(240 * al),), stroke=4, stroke_fill=INK + (int(210 * al),))

def draw_dust(img, t, j):
    k, a, b = scenes[j + 1]
    p = prog(t, a + 0.4, a + 0.4 + RISE + 0.6)
    if p <= 0 or p >= 1: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    r = np.random.default_rng(j * 31 + 1)
    w = 0.38 * TOPPX
    for _ in range(70):
        x0 = CX + r.uniform(-w, w); vx = r.uniform(-90, 90); vy = r.uniform(30, 120)
        tt = (p * (RISE + 0.6)) - r.uniform(0, 1.2)
        if tt <= 0: continue
        x = x0 + vx * tt; y = G - vy * tt + 40 * tt * tt
        if y > G + 4: continue
        rr = r.uniform(3, 9) * (1 + tt)
        a_ = int(150 * max(0, 1 - tt / 2.2))
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 220, 190, a_))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(4)))

def times_lib(j):
    x = VAL[j] / LIB
    return "neredeyse 4 katı" if j == N - 1 else f"{x:.1f}".replace(".", ",") + " katı"

# ------------------------------------------------------------------ text pieces
def draw_header(d, t, j):
    k, a, b = scenes[j + 1]
    ap = ease_back(prog(t, a + 0.05, a + 0.55)); out = prog(t, b - 0.35, b - 0.05); al = clamp(ap) * (1 - out)
    if al <= 0: return
    hl = GOLD if j == N - 1 else PEACH
    text(d, (CX, 268 + 20 * (1 - ap)), f"{items[j]['sira']}. SIRA", F("black", 76), CREAM + (int(255 * al),),
         stroke=5, stroke_fill=INK + (220,))
    v = VAL[j] * rise_px(t, j)
    text(d, (CX, 365), f"{num(int(round(v)))} metre", F("black", 96), hl + (int(255 * al),), stroke=6, stroke_fill=INK + (230,))
    cp = ease_out(prog(t, a + 0.5 + RISE, a + 0.9 + RISE)) * al
    if cp > 0:
        s = f"Özgürlük Heykeli'nin {times_lib(j)}"
        text(d, (CX, 450), s, fit_font("bold", s, 800, 44), (235, 242, 255, int(245 * cp)), stroke=4, stroke_fill=INK + (210,))

def card_alpha(t, j):
    k, a, b = scenes[j + 1]
    ap = ease_out(prog(t, a + 0.5, a + 0.95)); out = prog(t, b - 0.35, b - 0.05)
    return ap, ap * (1 - out)

def draw_card(d, t, j):
    ap, al = card_alpha(t, j); m = items[j]
    if al <= 0: return
    top = 1186 + 40 * (1 - ap)
    hl = GOLD if j == N - 1 else COPPER
    d.rounded_rectangle([110, top, 970, top + 300], 34, fill=CARD_BG + (int(235 * al),), outline=hl + (int(220 * al),), width=4)
    text(d, (212, top + 80), f"#{m['sira']}", F("black", 84), hl + (int(255 * al),))
    d.text((300, top + 56), m["ad"], font=fit_font("black", m["ad"], 620, 62), fill=CREAM + (int(255 * al),), anchor="lm")
    sub = f"{num(VAL[j])} m · {m['yer']}"
    d.text((300, top + 114), sub, font=fit_font("semi", sub, 620, 40), fill=PEACH + (int(240 * al),), anchor="lm")
    for n_, line in enumerate(m["bilgi"]):
        d.text((160, top + 192 + n_ * 52), line, font=F("bold", 42), fill=(255, 255, 255, int(245 * al)), anchor="lm")

def draw_prev_mark(d, j, s, al):
    if j == 0 or al <= 0: return
    y = G - VAL[j - 1] * s
    x = CX - 210
    while x < CX + 200:
        d.line([(x, y), (min(x + 18, CX + 200), y)], fill=PEACH + (int(220 * al),), width=4)
        x += 30
    d.text((CX + 214, y), f"#{items[j-1]['sira']} · {VAL[j-1]} m", font=F("black", 34), fill=PEACH + (int(240 * al),),
           anchor="lm", stroke_width=4, stroke_fill=INK + (int(220 * al),))

def front(img, t):
    img.alpha_composite(GROUND)
    off = int((t * 34 + 300) % W)
    img.alpha_composite(MIST_FRONT.crop((off, 0, off + W, 400)), (0, G - 250))

# ------------------------------------------------------------------ frame
def frame(t):
    i, k, a, b = tl.at(t)
    s = scale_at(t)
    img = background(t, s)

    if k == "hook":
        lp = ease_out(prog(t, 0.6, 1.6))
        draw_liberty(img, s, lp, label=False)
        front(img, t)
        d = ImageDraw.Draw(img)
        out = prog(t, b - 0.5, b - 0.05)
        for n_, (s_, size, col, y) in enumerate([(topic["baslik"][0], 90, CREAM, 300), (topic["baslik"][1], 106, PEACH, 410),
                                                  ("5 HEYKELİ", 96, CREAM, 520)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 50 * out + 30 * (1 - ap)), s_, fit_font("black", s_, 800, size), col + (int(255 * clamp(ap) * (1 - out)),),
                 stroke=6, stroke_fill=INK + (230,))
        if lp > 0:
            text(d, (LIB_X - 20, G - LIB * s - 40), "46 m", F("black", 40), CREAM + (int(240 * lp * (1 - out)),), stroke=4,
                 stroke_fill=INK + (210,))
        hp = ease_out(prog(t, 1.3, 1.8)) * (1 - out)
        if hp > 0:
            d.rounded_rectangle([130, 1215, 950, 1405], 32, fill=CARD_BG + (int(220 * hp),))
            for n_, s_ in enumerate(topic["kanca"]):
                text(d, (CX, 1268 + n_ * 84), s_, fit_font("black" if n_ else "bold", s_, 760, 58),
                     (GOLD if n_ else (255, 255, 255)) + (int(255 * hp),))
        return img.convert("RGB")

    if k == "outro":
        ap = ease_back(prog(t, a + 0.1, a + 0.7)); al = clamp(ap)
        def ext(sh):
            P, E, L = shape_px(sh, 0, 0, 1)
            xs_ = [x for p in P for x, _ in p] + [x - rx for (x, _), rx, _ in E] + [x + rx for (x, _), rx, _ in E]
            xs_ += [q[0] for a_, b_, _ in L for q in (a_, b_)]
            return min(xs_), max(xs_)
        allsh = [(LIBERTY, LIB)] + [(SHAPES[j], VAL[j]) for j in range(N)]
        ex = [ext(sh) for sh, _ in allsh]
        gap = 22
        unit = sum((x1 - x0) * v for (x0, x1), (_, v) in zip(ex, allsh))
        ss = min(3.0, (800 - gap * N) / unit)
        tot = unit * ss + gap * N
        x = CX - tot / 2
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        xs = []
        for n, ((sh, v), (x0, x1)) in enumerate(zip(allsh, ex)):
            cxj = x - x0 * v * ss
            if n == 0:
                draw_shape(d, sh, cxj, G, v * ss, (255, 246, 232, 70), outline=(255, 246, 232, 220), ow=3)
            else:
                draw_shape(d, sh, cxj, G, v * ss, COPPER + (255,), grow=4)
                draw_shape(d, sh, cxj, G, v * ss, BRONZE + (255,))
                xs.append(x + (x1 - x0) * v * ss / 2)
            x += (x1 - x0) * v * ss + gap
        img.alpha_composite(lay)
        front(img, t)
        d = ImageDraw.Draw(img)
        for j, cxj in enumerate(xs):
            text(d, (cxj, G + 34), f"#{items[j]['sira']}", F("black", 36), (GOLD if j == N - 1 else PEACH) + (255,),
                 stroke=4, stroke_fill=INK + (220,))
        d.rounded_rectangle([130, 270, 950, 540], 40, fill=CARD_BG + (int(230 * al),), outline=GOLD + (int(210 * al),), width=4)
        text(d, (CX, 355 + 30 * (1 - ap)), topic["kapanis_ust"], fit_font("black", topic["kapanis_ust"], 720, 78), CREAM + (int(255 * al),))
        text(d, (CX, 460 + 30 * (1 - ap)), topic["kapanis_vurgu"], fit_font("black", topic["kapanis_vurgu"], 720, 92), GOLD + (int(255 * al),))
        d.rounded_rectangle([170, 1240, 910, 1340], 30, fill=CARD_BG + (int(220 * al),))
        text(d, (CX, 1290), "Yorumlara yaz  ·  Takip et", F("bold", 46), (255, 255, 255, int(240 * al)))
        return img.convert("RGB")

    j = int(k[1:])
    fade = prog(t, b - 0.35, b - 0.05)
    d = ImageDraw.Draw(img)
    draw_ruler(d, s, prog(t, scenes[1][1], scenes[1][1] + 0.5))
    draw_liberty(img, s, 1.0)
    if j > 0:                                       # previous statue: solid -> ghost
        ga = lerp(1.0, 0.30, ease_io(prog(t, a, a + 0.6)))
        gl, lay = statue_layer(SHAPES[j - 1], VAL[j - 1] * s, G, alpha=ga, glow=False)
        img.alpha_composite(lay)
    rp = rise_px(t, j)
    h = VAL[j] * s
    if rp > 0:
        base = G + h * (1 - rp)
        gl, lay = statue_layer(SHAPES[j], h, base)
        if j == N - 1:
            hot = ease_out(prog(t, a + 0.4 + RISE, a + 1.0 + RISE))
            if hot > 0:
                glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
                g.ellipse([CX - 260, G - h - 120, CX + 260, G + 40], fill=(255, 200, 90, int(90 * hot)))
                img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(60)))
        img.alpha_composite(gl); img.alpha_composite(lay)
    draw_dust(img, t, j)
    front(img, t)
    d = ImageDraw.Draw(img)
    draw_prev_mark(d, j, s, ease_out(prog(t, a + 0.5, a + 0.9)) * (1 - fade))
    draw_header(d, t, j)
    draw_card(d, t, j)
    return img.convert("RGB")

# ------------------------------------------------------------------ audio
def rumble(dur, sr=44100, seed=0):
    n = int(dur * sr); x = np.arange(n) / sr
    nz = np.convolve(np.random.default_rng(seed).standard_normal(n), np.ones(300) / 300, mode="same") * 6
    return 0.18 * (nz + 0.4 * np.sin(2 * np.pi * 48 * x)) * np.sin(np.pi * x / dur) ** 1.5

def build_audio():
    bed = ambient_bed(TOTAL, root=49.0, chord=(196.0, 246.9, 293.7), seed=12) * 0.3      # cool morning air
    mus = soft_music(TOTAL, bpm=80); L = min(len(bed), len(mus)); bed[:L] += mus[:L] * 0.95
    add_sound(bed, 0.2, whoosh(dur=1.4, seed=9) * 0.5)
    for j in range(N):
        k, a, b = scenes[j + 1]
        add_sound(bed, a + 0.05, whoosh(dur=0.7, seed=j + 2) * 0.35)
        add_sound(bed, a + 0.4, rumble(RISE, seed=j) * 0.8)
        add_sound(bed, a + 0.5, pop() * 0.45)
        add_sound(bed, a + 0.4 + RISE, ping(f=1046 if j < N - 1 else 784) * 0.8)
    k, a, b = scenes[-1]
    add_sound(bed, a + 0.1, ping(f=1318) * 0.7)
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        ts = [1.0, scenes[0][2] - 0.7]
        for j in (0, 1, 3, 4):
            k, a, b = scenes[j + 1]; ts.append(a + 0.9 + RISE)
        ts.append(scenes[2][1] + 1.2)
        ts.append(scenes[-1][1] + 1.5)
        print(stills(frame, ts, OUT)); sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, round(TOTAL, 1), check(out, topic))
