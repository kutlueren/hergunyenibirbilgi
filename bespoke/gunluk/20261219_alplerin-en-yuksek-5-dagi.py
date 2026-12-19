"""Özel video: 'Alplerin en yüksek 5 dağı' — gün doğarken Alp sırtları boyunca yatay bir yolculuk.
Uzun bir dağ panoraması (kodla üretilmiş yükseklik profili; her zirvenin kendine özgü silüeti: Weisshorn
keskin piramit, Lyskamm çift tepeli sırt, Dom omuzlu zirve, Monte Rosa çok tepeli masif, #1 yuvarlak buz
kubbesi) soldan sağa kayar; arkada iki soluk sıradağ paralaksla akar, altta pembe bir bulut denizi.
Her maddede altın bir "lazer seviye çizgisi" 4.100 m'den zirveye yükselir, üstte metre sayacı döner,
zirveye varınca bayrak dikilir ve "+21 m" gibi fark yazılır; önceki zirvenin seviyesi kesik çizgi olarak kalır.
Tanıdık ölçek: 4.500 m çizgisinin üstünde aynı ölçekte duran Eyfel Kulesi silüeti (330 m) — beş zirvenin
hepsi bu çizginin sadece bir Eyfel boyu kadar üstünde. Zaman ilerledikçe şafak çivit mavisinden pembe
alpenglow'a döner; #1'e ilk güneş vurur (altın). Renk dünyası: çivit/mor gece + gül pembesi şafak + buz beyazı.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("alplerin-en-yuksek-5-dagi")
items = topic["maddeler"]                           # smallest -> #1
N = len(items)
ALT = [m["deger"] for m in items]                   # 4506 4527 4545 4634 4806

INK = (16, 14, 42)
CREAM = (255, 244, 236)
ICE = (190, 220, 255)
ROSE = (255, 150, 170)

BASE_A, BASE_Y, S = 4100, 1160, 0.95                # altitude window: 4.100 m at y=1160, 0.95 px per m
def Y(alt): return BASE_Y - (alt - BASE_A) * S
EIFFEL, EIF_BASE = 330, 4500

SPAN = 1000                                         # world px between peaks
XW = [j * SPAN for j in range(N)]

tl = Timeline(topic, OUT, extra={"hook": 0.5, "m0": 0.6, "m1": 0.6, "m2": 0.6, "m3": 0.6, "m4": 1.2, "outro": 0.4})
scenes, TOTAL = tl.scenes, tl.total

# ---------------------------------------------------------------- the range (height profile per world column)
WX0, WX1 = -SPAN - 700, (N - 1) * SPAN + 700
WWID = WX1 - WX0
wx = np.arange(WX0, WX1, dtype=float)

def pyramid(dx, a, kl, kr):
    return a - np.where(dx < 0, -dx * kl, dx * kr)

def dome(dx, a):
    return a - (0.0026 * dx * dx + 0.38 * np.abs(dx))

def peak_profile(j, dx):
    if j == 0:      # Weisshorn: sharp, steep pyramid
        return pyramid(dx, ALT[0], 1.75, 1.6)
    if j == 1:      # Lyskamm: long ridge, two summits
        return np.maximum.reduce([pyramid(dx, ALT[1], 1.3, 0.55), pyramid(dx - 210, 4479, 0.7, 1.3),
                                  pyramid(dx - 105, 4440, 0.3, 0.3)])
    if j == 2:      # Dom: summit + shoulder, neighbour Täschhorn
        return np.maximum.reduce([pyramid(dx, ALT[2], 1.45, 0.9), pyramid(dx + 250, 4491, 1.2, 1.3),
                                  pyramid(dx - 130, 4420, 0.25, 1.4)])
    if j == 3:      # Monte Rosa: massif with several summits (all to the left of the highest)
        return np.maximum.reduce([pyramid(dx, ALT[3], 1.0, 1.35), pyramid(dx + 140, 4609, 1.1, 1.0),
                                  pyramid(dx + 260, 4563, 1.2, 1.1), pyramid(dx + 360, 4554, 1.4, 1.2)])
    # #1: big rounded ice dome with two shoulders
    return np.maximum.reduce([dome(dx, ALT[4]), pyramid(dx + 250, 4304, 0.9, 0.9), pyramid(dx - 270, 4248, 1.1, 1.2)])

def build_profile():
    base = 4030 + 70 * np.sin(wx / 173) + 45 * np.sin(wx / 61 + 1.1) + 30 * np.sin(wx / 23 + 0.4)
    h = base.copy()
    near = np.full_like(wx, 1e9)
    for j in range(N):
        dx = wx - XW[j]
        h = np.maximum(h, peak_profile(j, dx))
        near = np.minimum(near, np.abs(dx))
    jag = 9 * np.sin(wx / 7.1) + 7 * np.sin(wx / 3.3 + 2) + 6 * np.sin(wx / 13.7 + 1)
    h = h + jag * np.clip(near / 90, 0, 1)
    for j in range(N):                               # summits exact
        h[int(XW[j] - WX0)] = ALT[j]
    return h

HPROF = build_profile()

def range_strip(hprof, x0, lit, shade, rock, depth_col, snow_gain=1.0, seed=1):
    """RGBA strip (H x len(hprof)): sky transparent; faces lit from the left (east face of each slope)."""
    w = len(hprof)
    ytop = Y(hprof)[None, :]
    yy = np.arange(H, dtype=float)[:, None]
    inside = yy >= ytop
    sm = np.convolve(np.pad(hprof, 60, mode="edge"), np.ones(121) / 121, mode="same")[60:-60]
    slope = np.gradient(sm)                          # >0: rising to the right -> face looks left (lit)
    ys_ = Y(sm)[None, :]                             # smoothed skyline: shading must not follow the jagged edge
    depth = np.clip((yy - ys_) / 520, 0, 1)
    litf = 0.5 + (np.clip(0.5 + slope * 0.7, 0, 1)[None, :] - 0.5) * np.clip(1 - (yy - ys_) / 420, 0.25, 1)
    xs = (np.arange(w) + x0)[None, :]
    r = np.random.default_rng(seed)
    ph = r.uniform(0, 6, 4)
    sg = np.sign(np.gradient(sm))[None, :]
    dd = np.maximum(yy - ys_, 0)
    gully = (np.sin((xs + sg * dd * 0.8) / 13 + ph[0]) + 0.6 * np.sin((xs - sg * dd * 0.5) / 31 + ph[1])
             + 0.5 * np.sin(yy / 57 + xs / 83 + ph[2]))
    rockm = 0.55 * np.clip((gully - 1.0 - 0.5 * (1 - depth) * snow_gain) * 1.5, 0, 1) * np.clip(depth * 4, 0, 1)
    col = lit[None, None, :] * litf[..., None] + shade[None, None, :] * (1 - litf[..., None])
    col = col * (1 - rockm[..., None]) + rock[None, None, :] * rockm[..., None]
    col = col * (1 - 0.75 * depth[..., None]) + depth_col[None, None, :] * 0.75 * depth[..., None]
    rim = np.clip(1 - (yy - ytop) / 3, 0, 1)[..., None] * inside[..., None]
    col = col * (1 - 0.5 * rim) + 255 * 0.5 * rim
    a = np.clip(yy - ytop + 1, 0, 1) * 255
    out = np.zeros((H, w, 4), np.uint8)
    out[..., :3] = np.clip(col, 0, 255); out[..., 3] = a
    return out

def build_strips():
    cold = range_strip(HPROF, WX0, np.array([196, 206, 238.]), np.array([96, 104, 160.]),
                       np.array([56, 52, 92.]), np.array([70, 74, 128.]))
    warm = range_strip(HPROF, WX0, np.array([255, 196, 188.]), np.array([136, 112, 178.]),
                       np.array([86, 60, 96.]), np.array([126, 92, 150.]))
    return cold, warm
STRIP_C, STRIP_W = build_strips()

# background ranges (parallax)
def far_profile(n, seed, lo, amp):
    x = np.arange(n, dtype=float); r = np.random.default_rng(seed); p = r.uniform(0, 6, 5)
    v = lo + amp * (0.5 * np.sin(x / 210 + p[0]) + 0.35 * np.sin(x / 97 + p[1]) + 0.25 * np.sin(x / 41 + p[2]) + 0.1 * np.sin(x / 13 + p[3]))
    v += amp * 0.9 * np.maximum(0, np.sin(x / 330 + p[4])) ** 3
    return v
FAR = []
for (par, seed, lo, amp, c1, c2) in [(0.25, 5, 4000, 220, (120, 112, 176), (186, 140, 180)),
                                     (0.5, 9, 3920, 260, (88, 82, 146), (150, 104, 160))]:
    n = int(WWID * par) + W + 200
    prof = far_profile(n, seed, lo, amp)
    st = range_strip(prof, 0, np.array(c1, float) + 30, np.array(c1, float), np.array(c1, float) * 0.8, np.array(c1, float) * 0.9, 0.3, seed)
    st2 = range_strip(prof, 0, np.array(c2, float) + 40, np.array(c2, float), np.array(c2, float) * 0.85, np.array(c2, float) * 0.9, 0.3, seed)
    FAR.append((par, st, st2))

# cloud sea
def build_clouds():
    n = WWID + W + 400
    yy = np.arange(H, dtype=float)[:, None]; xx = np.arange(n, dtype=float)[None, :]
    top = 1150 + 22 * np.sin(xx / 90) + 14 * np.sin(xx / 37 + 1) + 10 * np.sin(xx / 17 + 2)
    a = np.clip((yy - top) / 70, 0, 1)
    r = np.random.default_rng(2)
    small = Image.fromarray((r.uniform(0, 255, (H // 24 + 2, n // 24 + 2))).astype(np.uint8)).resize((n, H), Image.BICUBIC)
    puff = np.array(small.filter(ImageFilter.GaussianBlur(14)), float)[:H, :n] / 255
    shade = np.clip((yy - top) / 260, 0, 1)
    out = np.zeros((H, n, 4), np.uint8)
    out[..., 0] = np.clip(250 - 60 * shade - 18 * puff, 0, 255)
    out[..., 1] = np.clip(226 - 80 * shade - 18 * puff, 0, 255)
    out[..., 2] = np.clip(240 - 40 * shade - 10 * puff, 0, 255)
    out[..., 3] = np.clip(a * (215 + 40 * shade), 0, 255)
    return out
CLOUDS = build_clouds()

rng = np.random.default_rng(7)
STARS = [(rng.uniform(0, W), rng.uniform(0, 900), rng.uniform(1, 2.6), rng.uniform(0, 6)) for _ in range(140)]

# ---------------------------------------------------------------- timing / camera
def cam_x(t):
    i, k, a, b = tl.at(t)
    if k == "hook": return -SPAN + 140 * prog(t, a, b)
    j = N - 1 if k == "outro" else int(k[1:])
    prev = -SPAN + 140 if j == 0 else XW[j - 1]
    if k == "outro": return XW[-1]
    return lerp(prev, XW[j], ease_io(prog(t, a, a + 0.95)))

def rise_window(j, a, b):
    st = a + 1.0
    return st, st + max(2.2, (b - a) * (0.40 if j < N - 1 else 0.36))

def dawn(t):                                       # 0 pre-dawn .. 1 sunrise
    return ease_io(clamp(t / TOTAL * 1.1))

# ---------------------------------------------------------------- drawing helpers
def mixc(c1, c2, s): return tuple(int(lerp(a, b, s)) for a, b in zip(c1, c2))

def sky(t):
    s = dawn(t)
    top = np.array(mixc((10, 10, 36), (40, 44, 110), s), float)
    mid = np.array(mixc((40, 30, 84), (150, 96, 170), s), float)
    hor = np.array(mixc((84, 60, 120), (255, 176, 150), s), float)
    y = np.arange(H, dtype=float)
    f1 = np.clip(y / 700, 0, 1)[:, None]; f2 = np.clip((y - 700) / 450, 0, 1)[:, None]
    g = top * (1 - f1) + mid * f1
    g = g * (1 - f2) + hor * f2
    arr = np.repeat(g[:, None, :], W, axis=1).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")

def crop(strip, x0):
    x0 = int(round(x0)); x0 = max(0, min(strip.shape[1] - W, x0))
    return strip[:, x0:x0 + W]

def blend_strip(c, w_, s):
    out = c.astype(np.float32) * (1 - s) + w_.astype(np.float32) * s
    return Image.fromarray(out.astype(np.uint8), "RGBA")

def panel(d, box, al, outline=None, r=30, fill=INK, op=210):
    d.rounded_rectangle(box, r, fill=fill + (int(op * al),), outline=None if outline is None else outline + (int(230 * al),), width=4)

def dashed(d, y, x0, x1, col, w=3, dash=18, gap=12):
    x = x0
    while x < x1:
        d.line([(x, y), (min(x1, x + dash), y)], fill=col, width=w); x += dash + gap

def draw_eiffel(d, cx, base_y, al):
    if al <= 0: return
    h = EIFFEL * S
    c = (255, 255, 255, int(235 * al)); c2 = (255, 255, 255, int(70 * al))
    top = base_y - h
    pts_l = [(cx - 58, base_y), (cx - 40, base_y - h * 0.28), (cx - 22, base_y - h * 0.55), (cx - 8, base_y - h * 0.85), (cx - 2, top + 6)]
    pts_r = [(2 * cx - x_, y_) for x_, y_ in pts_l]
    d.polygon(pts_l + [(cx, top)] + pts_r[::-1], fill=c2)
    d.line(pts_l + [(cx, top)], fill=c, width=4, joint="curve")
    d.line(pts_r + [(cx, top)], fill=c, width=4, joint="curve")
    for f in (0.28, 0.55):
        yl = base_y - h * f
        xl = abs(pts_l[1 if f == 0.28 else 2][0] - cx) + 6
        d.line([(cx - xl, yl), (cx + xl, yl)], fill=c, width=5)
    d.arc([cx - 40, base_y - h * 0.24, cx + 40, base_y + h * 0.06], 180, 360, fill=c, width=3)
    d.line([(cx, top), (cx, top - 16)], fill=c, width=3)

def draw_ruler(d, al):
    if al <= 0: return
    for a_ in range(4200, 4900, 100):
        y = Y(a_)
        d.line([(140, y), (162, y)], fill=(255, 255, 255, int(200 * al)), width=3)
        if a_ % 200 == 0:
            text(d, (172, y), f"{num(a_)}", F("bold", 34), (255, 255, 255, int(225 * al)), anchor="lm", stroke=4, stroke_fill=INK + (200,))
    d.line([(140, Y(4200)), (140, Y(4800))], fill=(255, 255, 255, int(150 * al)), width=2)

def draw_scale(d, al):
    """4.500 m line + Eiffel Tower standing on it (same scale)."""
    if al <= 0: return
    y = Y(EIF_BASE)
    dashed(d, y, 560, 940, (255, 255, 255, int(150 * al)), 3)
    draw_eiffel(d, 860, y, al)
    text(d, (940, y + 30), "Eyfel Kulesi 330 m", F("bold", 34), (255, 255, 255, int(235 * al)), anchor="rm", stroke=4, stroke_fill=INK + (210,))

def draw_flag(d, x, y, p, col):
    if p <= 0: return
    hgt = 70 * ease_back(clamp(p))
    d.line([(x, y), (x, y - hgt)], fill=(250, 250, 255, 255), width=5)
    fw = 46 * clamp(p * 1.4 - 0.3)
    if fw > 2:
        wav = 5 * math.sin(p * 20)
        d.polygon([(x + 2, y - hgt), (x + 2 + fw, y - hgt + 14 + wav), (x + 2, y - hgt + 30)], fill=col + (255,))

def draw_counter(d, val, al, gold=False):
    if al <= 0: return
    panel(d, (200, 232, 880, 352), al, outline=GOLD if gold else None)
    lab = "ALPLERİN EN YÜKSEĞİ" if gold else "ZİRVE YÜKSEKLİĞİ"
    text(d, (CX, 262), lab, F("bold", 34), (GOLD if gold else ICE) + (int(255 * al),))
    text(d, (CX, 312), f"{num(int(round(val)))} m", F("black", 62), (GOLD if gold else CREAM) + (int(255 * al),))

def draw_card(d, t, j, a, b):
    m = items[j]
    ap = ease_out(prog(t, a + 0.55, a + 1.05)); out = prog(t, b - 0.35, b)
    al = ap * (1 - out)
    if al <= 0: return
    top = 1200 + 50 * (1 - ap) - 30 * out
    gold = j == N - 1
    panel(d, (120, top, 960, top + 330), al, outline=GOLD if gold else ROSE, op=228)
    rank = N - j
    d.rounded_rectangle([150, top + 32, 262, top + 130], 22, fill=(GOLD if gold else ROSE) + (int(255 * al),))
    text(d, (206, top + 82), f"#{rank}", F("black", 60), INK + (int(255 * al),))
    d.text((290, top + 60), m["ad"], font=fit_font("black", m["ad"], 640, 62, 40), fill=CREAM + (int(255 * al),), anchor="lm")
    d.text((290, top + 114), m["yer"], font=fit_font("semi", m["yer"], 640, 36, 32), fill=ICE + (int(235 * al),), anchor="lm")
    for k_, line in enumerate(m["bilgi"]):
        d.text((160, top + 196 + k_ * 52), line, font=fit_font("bold", line, 520, 40, 34), fill=(255, 255, 255, int(240 * al)), anchor="lm")
    d.text((930, top + 196), f"{num(m['deger'])} m", font=F("black", 46), fill=GOLD + (int(255 * al),), anchor="rm")

# ---------------------------------------------------------------- frame
def frame(t):
    i, k, a, b = tl.at(t)
    cx = cam_x(t); s = dawn(t)
    img = sky(t); d = ImageDraw.Draw(img)
    for x, y, r_, ph in STARS:                        # stars fade at dawn
        al = (1 - s * 1.3) * (0.55 + 0.45 * math.sin(t * 2 + ph)) * clamp(1 - y / 900)
        if al > 0.02:
            d.ellipse([x - r_, y - r_, x + r_, y + r_], fill=(255, 255, 255, int(255 * al)))
    # sun glow behind the far ranges (rises toward the end)
    sg = clamp(s * 1.2 - 0.25)
    if sg > 0:
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
        gy = 1180 - 160 * sg
        for rr, aa in ((520, 40), (340, 60), (200, 90)):
            gd.ellipse([CX + 250 - rr, gy - rr, CX + 250 + rr, gy + rr], fill=(255, 214, 150, int(aa * sg)))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(60)))
    for par, st, st2 in FAR:
        img.alpha_composite(blend_strip(crop(st, (cx - WX0) * par), crop(st2, (cx - WX0) * par), s))
    x0 = cx - CX - WX0
    img.alpha_composite(blend_strip(crop(STRIP_C, x0), crop(STRIP_W, x0), s))
    d = ImageDraw.Draw(img)

    # current scene
    cur = N if k == "outro" else (int(k[1:]) if k.startswith("m") else -1)
    # golden first sunlight on #1's summit
    if cur >= N - 1:
        ra, rb = rise_window(N - 1, *scenes[N][1:])
        gp = ease_out(prog(t, rb - 0.2, rb + 1.2))
        if gp > 0:
            sx = XW[-1] - cx + CX
            gl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
            gd.ellipse([sx - 170, Y(ALT[-1]) - 90, sx + 170, Y(ALT[-1]) + 150], fill=(255, 205, 90, int(120 * gp)))
            img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(40)))
            d = ImageDraw.Draw(img)

    # flags on summits already reached
    for j in range(N):
        sx = XW[j] - cx + CX
        if not (-100 < sx < W + 100): continue
        if j < cur:
            draw_flag(d, sx, Y(ALT[j]), 1.0, GOLD if j == N - 1 else ROSE)
        elif j == cur and k.startswith("m"):
            ra, rb = rise_window(j, a, b)
            draw_flag(d, sx, Y(ALT[j]), prog(t, rb, rb + 0.6), GOLD if j == N - 1 else ROSE)

    # clouds over the lower slopes
    cl = crop(CLOUDS, x0 + 200 + t * 9)
    img.alpha_composite(Image.fromarray(cl, "RGBA"))
    hud = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(hud)

    if k == "hook":
        out = prog(t, b - 0.5, b)
        for n_, (s_, f, col, y) in enumerate([("ALPLERİN", F("black", 100), CREAM, 330), ("EN YÜKSEK 5", F("black", 112), GOLD, 455),
                                              ("DAĞI", F("black", 112), CREAM, 580)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 80 * out + 30 * (1 - ap)), s_, f, col + (int(255 * clamp(ap) * (1 - out)),), stroke=7, stroke_fill=INK + (230,))
        hp = ease_out(prog(t, 1.2, 1.7)) * (1 - out)
        if hp > 0:
            panel(d, (130, 1200, 950, 1390), hp)
            for n_, s_ in enumerate(topic["kanca"]):
                text(d, (CX, 1255 + n_ * 76), s_, F("bold", 54), (255, 255, 255, int(255 * hp)))
    elif k == "outro":
        ap = ease_out(prog(t, a + 0.3, a + 1.0))
        if ap > 0:
            img.alpha_composite(Image.new("RGBA", (W, H), INK + (int(165 * ap),)))
            # line-up: five summits side by side, same altitude scale (from 4.100 m)
            base = 1100; xs_ = [200, 370, 540, 710, 880]
            d.line([(130, base), (950, base)], fill=(255, 255, 255, int(160 * ap)), width=3)
            for j in range(N):
                q = ease_back(prog(t, a + 0.35 + 0.12 * j, a + 0.85 + 0.12 * j)); al = clamp(q)
                if al <= 0: continue
                hgt = (ALT[j] - BASE_A) * S * 0.85 * q
                x = xs_[j]; top = base - hgt
                gold = j == N - 1
                d.polygon([(x - 78, base), (x, top), (x + 78, base)], fill=(mixc((150, 120, 190), (255, 200, 110), 1.0 if gold else 0.0)) + (int(240 * al),))
                d.polygon([(x - 26, top + 52), (x, top), (x + 26, top + 52)], fill=(255, 255, 255, int(240 * al)))
                text(d, (x, top - 34), f"{num(ALT[j])}", F("black", 36), (GOLD if gold else CREAM) + (int(255 * al),), stroke=4, stroke_fill=INK + (255,))
                text(d, (x, base + 40), f"#{N - j}", F("black", 40), (GOLD if gold else ROSE) + (int(255 * al),), stroke=4, stroke_fill=INK + (255,))
            bp = ease_back(prog(t, a + 1.0, a + 1.5)); al = clamp(bp)
            panel(d, (150, 1200, 930, 1440), al, outline=GOLD, op=235)
            text(d, (CX, 1275 + 20 * (1 - bp)), topic["kapanis_ust"], F("black", 70), CREAM + (int(255 * al),))
            text(d, (CX, 1370 + 20 * (1 - bp)), topic["kapanis_vurgu"], F("black", 76), GOLD + (int(255 * al),))
            text(d, (CX, 1495), "Yorumlara yaz  ·  Takip et", F("bold", 42), (255, 255, 255, int(230 * al)), stroke=4, stroke_fill=INK + (255,))
    else:
        j = int(k[1:])
        ra, rb = rise_window(j, a, b); rp = ease_io(prog(t, ra, rb))
        out = prog(t, b - 0.35, b)
        ca = ease_out(prog(t, a + 0.4, a + 0.9)) * (1 - out)
        draw_ruler(d, ca)
        draw_scale(d, ca)
        if j > 0:                                     # previous summit level
            dashed(d, Y(ALT[j - 1]), 190, 940, ICE + (int(170 * ca),), 3, 12, 10)
        lvl = lerp(BASE_A, ALT[j], rp)
        if 0 < rp and t < rb + 0.6:                   # rising golden level line
            la = ca * (1 - prog(t, rb + 0.2, rb + 0.6))
            ly = Y(lvl)
            d.line([(190, ly), (940, ly)], fill=GOLD + (int(240 * la),), width=4)
            d.line([(190, ly + 3), (940, ly + 3)], fill=(255, 230, 150, int(80 * la)), width=8)
        if j > 0:
            dp = ease_back(prog(t, rb + 0.3, rb + 0.8)); dal = clamp(dp) * (1 - out)
            if dal > 0:
                sx = XW[j] - cx + CX
                text(d, (sx + 120, Y(ALT[j]) - 40), f"+{num(ALT[j] - ALT[j - 1])} m", F("black", 46), GOLD + (int(255 * dal),), stroke=5, stroke_fill=INK + (230,))
        gold = j == N - 1 and t >= rb
        draw_counter(d, BASE_A + (ALT[j] - BASE_A) * rp, ca, gold)
        draw_card(d, t, j, a, b)
    img.alpha_composite(hud)
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def build_audio():
    bed = soft_music(TOTAL, bpm=76)
    amb = ambient_bed(TOTAL, root=46.25, chord=(185, 233.1, 277.2))
    n_ = min(len(bed), len(amb)); bed = bed[:n_] + 0.3 * amb[:n_]
    sr = 44100
    for kk, a, b in scenes:
        if kk.startswith("m"):
            j = int(kk[1:])
            add_sound(bed, a, whoosh() * 0.9)
            ra, rb = rise_window(j, a, b)
            n = int((rb - ra) * sr); x = np.arange(n) / sr           # rising tone with the level line
            f = 300 + 500 * (x / (rb - ra)) ** 1.5
            add_sound(bed, ra, 0.05 * np.sin(2 * np.pi * np.cumsum(f) / sr) * np.sin(np.pi * x / (rb - ra)))
            add_sound(bed, a + 0.6, pop())
            add_sound(bed, rb, ping(f=1320 if j == N - 1 else 1180))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        ts = [1.9]
        for kk, a, b in scenes:
            if kk in ("m0", "m1", "m3"): ts.append(rise_window(int(kk[1:]), a, b)[0] + 1.0)
            if kk in ("m2", "m4"): ts.append(b - 0.6)
            if kk == "outro": ts.append(b - 0.5)
        print(stills(frame, ts, OUT))
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, round(TOTAL, 1), check(out, topic))
