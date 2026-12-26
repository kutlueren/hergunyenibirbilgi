"""Özel video: 'Soluduğumuz havadaki en bol 4 gaz' — gökyüzünde süzülen tek bir nefes baloncuğu, 10.000 molekül.
Şafak gökyüzünde (lacivertten şeftaliye geçen gradyan, yavaşça kayan bulutlar) yanardöner kenarlı büyük bir
baloncuk süzülür: içinde tam 10.000 sönük nokta var, "1 nokta = 1 hava molekülü". Baloncuk bir mercek gibidir:
Karbondioksit sahnesinde kamera baloncuğun İÇİNDE 7 kat yakınlaşır, 10.000 molekülün yalnızca 4'ü turuncu
yanar (halkalarla işaretli), sonra geri çekilir. Argon'da 93 menekşe nokta serpilir, Oksijen'de 2.095 nane
yeşili nokta merkezden dalga hâlinde yayılır, #1'de kalan 7.808 nokta buz mavisiyle yanar ve baloncuk tamamen
dolar. Altta rozet satırı (formül + %) birikir; kartta molekül rozeti ve tanıdık ölçek: "Yarım litrelik bir
nefeste ≈ X ml". Baloncuk her nefeste hafifçe şişip iner. Renk dünyası: şafak gökyüzü (son günlerin koyu
mürekkep / kahve zeminlerinden farklı), lacivert paneller; is turuncusu (CO₂), neon menekşe (Ar),
nane yeşili (O₂), #1 buz mavisi. Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("atmosferdeki-4-gaz")
items = topic["maddeler"]                     # smallest -> #1
N = len(items)
VAL = [m["deger"] for m in items]
FORM = ["CO₂", "Ar", "O₂", "N₂"]
CNT = [int(round(v * 100)) for v in VAL]      # molecules out of 10.000 -> 4, 93, 2095, 7808
TOTAL_M = 10000
ML = [500 * v / 100 for v in VAL]             # ml in half a litre of breath

NAVY = (14, 22, 48)
PANEL = (16, 24, 54)
CREAM = (246, 244, 238)
DIM = (176, 190, 222)
COLS = [(255, 122, 64), (214, 120, 255), (96, 232, 170), (150, 206, 255)]
OFF = (92, 110, 150)
INSIDE = (22, 32, 66)

tl = Timeline(topic, OUT, extra={"hook": 0.5, "m0": 1.4, "m1": 0.8, "m2": 0.9, "m3": 2.2, "outro": 0.4})
scenes, TOTAL = tl.scenes, tl.total

def fill_win(j):
    _, a, b = scenes[j + 1]
    if j == 0: return (a + 1.7, a + 2.5)
    return (a + 0.45, a + (3.2 if j == N - 1 else 2.2))

# ---------------------------------------------------------------- bubble + 10.000 molecule grid
BCX, BCY, BR = CX, 735, 352
def _grid():
    best = None
    for p in np.arange(7.5, 5.0, -0.02):
        m = int(BR / p) + 2
        ii = np.arange(-m, m)
        cx = (ii + 0.5) * p
        X, Y = np.meshgrid(cx, cx)
        inside = X ** 2 + Y ** 2 <= (BR - p * 0.7) ** 2
        if inside.sum() >= TOTAL_M:
            best = (p, m, inside); break
    p, m, inside = best
    flat = np.flatnonzero(inside.ravel())
    extra = len(flat) - TOTAL_M
    if extra > 0:          # drop the outermost cells (keeps the disk round, no holes inside)
        rr = (X ** 2 + Y ** 2).ravel()[flat]
        drop = np.argsort(-rr + np.arange(len(flat)) * 1e-6)[:extra]
        inside.ravel()[flat[drop]] = False
    idx = np.full(inside.shape, -1, np.int32)
    idx[inside] = np.arange(TOTAL_M)
    return p, m, idx
PITCH, GM, IDX = _grid()
GN = IDX.shape[0]
iy_, ix_ = np.nonzero(IDX >= 0)
CELLX = np.zeros(TOTAL_M); CELLY = np.zeros(TOTAL_M)
CELLX[IDX[iy_, ix_]] = (ix_ - GM + 0.5) * PITCH
CELLY[IDX[iy_, ix_]] = (iy_ - GM + 0.5) * PITCH

# pixel coordinates of the bubble disk (rendered with numpy every frame)
_y0, _y1, _x0, _x1 = BCY - BR - 4, BCY + BR + 4, BCX - BR - 4, BCX + BR + 4
_YY, _XX = np.mgrid[_y0:_y1, _x0:_x1].astype(np.float32)
_DX, _DY = _XX - BCX, _YY - BCY
_RR = np.sqrt(_DX ** 2 + _DY ** 2)
DISK_A = np.clip(BR - _RR + 0.5, 0, 1).astype(np.float32)

# who lights when
rng = np.random.default_rng(1226)
FOCUS = np.array([-70.0, -40.0])               # where the camera zooms in for CO2 (bubble coords)
OWNER = np.full(TOTAL_M, -1); LIT_T = np.full(TOTAL_M, 1e9)
d2f = (CELLX - FOCUS[0]) ** 2 + (CELLY - FOCUS[1]) ** 2
co2 = []
for ang, rad in ((0.4, 22), (2.1, 34), (3.6, 18), (5.0, 28)):
    tx, ty = FOCUS[0] + rad * math.cos(ang), FOCUS[1] + rad * math.sin(ang)
    co2.append(int(np.argmin((CELLX - tx) ** 2 + (CELLY - ty) ** 2)))
co2 = np.array(co2)
rest = np.setdiff1d(np.arange(TOTAL_M), co2)
rest = rng.permutation(rest)
groups = [co2, rest[:CNT[1]], rest[CNT[1]:CNT[1] + CNT[2]], rest[CNT[1] + CNT[2]:]]
assert [len(g) for g in groups] == CNT
for j, g in enumerate(groups):
    s, e = fill_win(j)
    if j <= 1:
        rank = rng.permutation(len(g))
    else:      # radial wave from the centre, with jitter
        rr = np.sqrt(CELLX[g] ** 2 + CELLY[g] ** 2) + rng.normal(0, 40, len(g))
        rank = np.argsort(np.argsort(rr))
    OWNER[g] = j
    LIT_T[g] = s + (e - s) * rank / max(1, len(g) - 1)
COLARR = np.array(COLS + [OFF], np.float32)

def zoom_at(t):
    _, a, b = scenes[1]
    zin = ease_io(prog(t, a + 0.3, a + 1.6))
    zout = ease_io(prog(t, b - 0.9, b + 0.5))
    k = zin * (1 - zout)
    z = 1 + 6.0 * k
    # focus moves from bubble centre to the CO2 cluster as we zoom in
    return z, FOCUS * min(1.0, k * 1.15) if k > 0 else np.zeros(2)

def breath(t):
    return 1 + 0.012 * math.sin(t * 2 * math.pi / 4.2)

def render_bubble(t, body_al=1.0):
    """Returns RGBA patch of the bubble interior + molecules."""
    z, foc = zoom_at(t)
    zb = z * breath(t)
    u = foc[0] + _DX / zb; v = foc[1] + _DY / zb
    gx = np.floor(u / PITCH).astype(np.int32) + GM
    gy = np.floor(v / PITCH).astype(np.int32) + GM
    ok = (gx >= 0) & (gx < GN) & (gy >= 0) & (gy < GN)
    cell = np.full(u.shape, -1, np.int32)
    cell[ok] = IDX[gy[ok], gx[ok]]
    fx = u / PITCH - np.floor(u / PITCH) - 0.5
    fy = v / PITCH - np.floor(v / PITCH) - 0.5
    dist = np.sqrt(fx ** 2 + fy ** 2) * PITCH * zb          # distance in screen px from cell centre
    # per-cell state
    age = t - LIT_T
    lit = age >= 0
    owner = np.where(lit, OWNER, 4)
    radf = np.where(lit, 0.40 * (1 + 0.8 * np.exp(-np.clip(age, 0, None) / 0.12)), 0.30)
    radf = np.minimum(radf, 0.5)
    rad_px = np.append(radf, 0)[cell] * PITCH * zb
    a = np.clip(rad_px - dist + 0.6, 0, 1) * (cell >= 0)
    col = COLARR[np.append(owner, 4)[cell]]
    inside = np.array(INSIDE, np.float32)
    # inner glow toward the rim
    shade = (0.75 + 0.25 * np.clip(1 - _RR / BR, 0, 1))[..., None]
    rgb = inside * shade * (1 - a[..., None]) + col * a[..., None]
    alpha = DISK_A * (0.93 * body_al)
    out = np.dstack([np.clip(rgb, 0, 255), alpha[..., None] * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA"), z, foc, zb

def _rim():
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for k in range(36):
        ang0 = k * 10
        hue = k / 36
        c = (int(180 + 70 * math.sin(2 * math.pi * hue)), int(180 + 70 * math.sin(2 * math.pi * (hue + 0.33))),
             int(200 + 55 * math.sin(2 * math.pi * (hue + 0.66))), 210)
        d.arc([BCX - BR - 4, BCY - BR - 4, BCX + BR + 4, BCY + BR + 4], ang0, ang0 + 11, fill=c, width=8)
    d.arc([BCX - BR + 40, BCY - BR + 40, BCX + BR - 40, BCY + BR - 40], 200, 250, fill=(255, 255, 255, 150), width=10)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse([BCX - BR - 30, BCY - BR - 30, BCX + BR + 30, BCY + BR + 30], outline=(255, 236, 210, 120), width=24)
    glow = glow.filter(ImageFilter.GaussianBlur(18))
    glow.alpha_composite(lay)
    return glow
RIM = _rim()

# ---------------------------------------------------------------- sky
def _sky():
    ys = np.linspace(0, 1, H)[:, None, None]
    top = np.array([18, 28, 72], float); mid = np.array([86, 92, 160], float); low = np.array([250, 170, 140], float)
    c = np.where(ys < 0.55, top + (mid - top) * (ys / 0.55), mid + (low - mid) * ((ys - 0.55) / 0.45))
    c = np.broadcast_to(c, (H, W, 3)).copy()
    xs = np.linspace(0, 1, W)[None, :]
    sun = np.exp(-(((xs - 0.5) / 0.35) ** 2 + ((ys[..., 0] - 1.0) / 0.22) ** 2))
    c += sun[..., None] * np.array([60, 40, 10])
    c += np.random.default_rng(3).standard_normal((H, W, 1)) * 1.6
    return Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).convert("RGBA")
SKY = _sky()

def _cloud(w, h, seed, a=60):
    r = np.random.default_rng(seed)
    im = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for _ in range(9):
        cw = r.uniform(0.3, 0.6) * w; ch = r.uniform(0.5, 0.85) * h
        x = r.uniform(40, 40 + w - cw); y = r.uniform(40 + h * 0.1, 40 + h - ch)
        d.ellipse([x, y, x + cw, y + ch], fill=(255, 226, 214, a))
    return im.filter(ImageFilter.GaussianBlur(22))
CLOUDS = [(_cloud(int(rng.uniform(260, 460)), int(rng.uniform(70, 120)), s, int(rng.uniform(40, 80))),
           rng.uniform(-300, W), rng.uniform(150, 1750), rng.uniform(6, 16)) for s in range(9)]
STARS = [(rng.uniform(0, W), rng.uniform(0, 700), rng.uniform(1, 2.4), rng.uniform(0, 6)) for _ in range(60)]

def sky_at(t):
    img = SKY.copy(); d = ImageDraw.Draw(img)
    for x, y, r, ph in STARS:
        a = int(80 + 60 * math.sin(t * 1.5 + ph)) * (1 - y / 900)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(max(0, a))))
    for im, x0, y, sp in CLOUDS:
        x = (x0 + sp * t) % (W + 600) - 500
        img.alpha_composite(im, (int(x), int(y)))
    return img

def draw_bubble(img, t, body_al=1.0):
    patch, z, foc, zb = render_bubble(t, body_al)
    yo = int(6 * math.sin(t * 0.8))
    img.alpha_composite(patch, (_x0, _y0 + yo))
    d = ImageDraw.Draw(img)
    # rings around the CO2 molecules (always findable)
    _, a0, _ = scenes[1]
    for k in co2:
        lt = LIT_T[k]
        if t < lt: continue
        x = BCX + (CELLX[k] - foc[0]) * zb; y = BCY + (CELLY[k] - foc[1]) * zb + yo
        if (x - BCX) ** 2 + (y - BCY - yo) ** 2 > (BR - 10) ** 2: continue
        rr = max(14, PITCH * zb * 0.9) + 6 * math.sin(t * 4)
        al = int(230 * clamp((t - lt) / 0.3))
        d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=COLS[0] + (al,), width=4 if zb > 3 else 3)
        if zb > 3:
            text(d, (x, y - rr - 24), "CO₂", F("black", 34), COLS[0] + (al,), stroke=3, stroke_fill=NAVY + (220,))
    if body_al >= 1:
        img.alpha_composite(RIM, (0, yo))
    else:
        r_ = RIM.copy(); r_.putalpha(r_.getchannel("A").point(lambda v: int(v * body_al))); img.alpha_composite(r_, (0, yo))
    # zoom indicator
    if z > 1.05:
        al = clamp((z - 1.05) / 2)
        s_ = f"{z:.0f}× yakınlaştırma" if z >= 2 else "yakınlaştırma"
        d.rounded_rectangle([140, 1034, 440, 1090], 28, fill=PANEL + (int(225 * al),))
        text(d, (290, 1062), s_, F("bold", 32), DIM + (int(255 * al),))

def lit_total(t):
    return int(np.sum(LIT_T <= t))

# ---------------------------------------------------------------- chips row
CHIP_Y = 1128
def draw_chips(d, t, upto, al=1.0):
    cw, gap = 190, 14
    x0 = CX - (N * cw + (N - 1) * gap) / 2
    for j in range(upto + 1):
        s, e = fill_win(j)
        ca = ease_back(prog(t, e - 0.1, e + 0.35)) * al
        if ca <= 0: continue
        x = x0 + j * (cw + gap); col = COLS[j]; a_ = clamp(ca)
        yy = CHIP_Y + 16 * (1 - ca)
        d.rounded_rectangle([x, yy, x + cw, yy + 60], 30, fill=PANEL + (int(235 * a_),), outline=col + (int(230 * a_),), width=3)
        s_ = f"{FORM[j]} %{num(VAL[j])}"
        text(d, (x + cw / 2, yy + 30), s_, fit_font("black", s_, cw - 24, 36, 26), col + (int(255 * a_),))

def header(d, al):
    if al <= 0: return
    d.rounded_rectangle([120, 226, 960, 346], 30, fill=PANEL + (int(215 * al),))
    s = "HAVADAKİ EN BOL 4 GAZ"
    text(d, (CX, 264), s, fit_font("black", s, 780, 52), CREAM + (int(250 * al),))
    s2 = "1 nokta = 1 molekül  ·  toplam 10.000"
    text(d, (CX, 316), s2, F("semi", 34), DIM + (int(240 * al),))

# ---------------------------------------------------------------- card
def molecule_badge(d, cx, cy, j, al, t):
    col = COLS[j]
    d.ellipse([cx - 72, cy - 72, cx + 72, cy + 72], fill=(30, 42, 84, int(240 * al)), outline=col + (int(230 * al),), width=4)
    wob = 3 * math.sin(t * 3)
    if j == 0:      # O=C=O
        for dx in (-38, 38):
            d.line([(cx, cy), (cx + dx, cy + wob)], fill=CREAM + (int(220 * al),), width=6)
        for dx, r, c in ((-40, 20, (240, 80, 80)), (40, 20, (240, 80, 80)), (0, 24, (60, 60, 70))):
            d.ellipse([cx + dx - r, cy + (wob if dx else 0) - r, cx + dx + r, cy + (wob if dx else 0) + r], fill=c + (int(255 * al),),
                      outline=CREAM + (int(200 * al),), width=2)
    elif j == 1:    # single atom with a glow
        d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=col + (int(255 * al),))
    else:           # diatomic
        a_ = t * 0.8
        dx, dy = 24 * math.cos(a_), 24 * math.sin(a_) * 0.4
        d.line([(cx - dx, cy - dy), (cx + dx, cy + dy)], fill=CREAM + (int(220 * al),), width=6)
        for s in (-1, 1):
            d.ellipse([cx + s * dx - 26, cy + s * dy - 26, cx + s * dx + 26, cy + s * dy + 26], fill=col + (int(255 * al),),
                      outline=CREAM + (int(200 * al),), width=2)
    text(d, (cx, cy + 100), FORM[j], F("black", 44), col + (int(255 * al),))

def ml_txt(v):
    if v < 1: return f"{num(round(v, 1))} ml"
    if v < 10: return f"{num(round(v, 1))} ml"
    return f"{num(int(round(v)))} ml"

def draw_card(d, t, j, a, b):
    m = items[j]
    ap = ease_out(prog(t, a + 0.7, a + 1.15)); out = prog(t, b - 0.4, b)
    al = ap * (1 - out)
    if al <= 0: return
    top = 1212 + 50 * (1 - ap)
    acc = COLS[j]
    d.rounded_rectangle([110, top, 970, top + 318], 32, fill=PANEL + (int(238 * al),), outline=acc + (int(230 * al),), width=4)
    molecule_badge(d, 222, top + 104, j, al, t)
    text(d, (222, top + 270), f"#{N - j}", F("black", 52), CREAM + (int(255 * al),))
    x0 = 340
    vs = f"%{num(m['deger'])}"
    vw = F("black", 60).getlength(vs)
    d.text((x0, top + 58), m["ad"], font=fit_font("black", m["ad"], 940 - x0 - vw - 24, 60), fill=CREAM + (int(255 * al),), anchor="lm")
    d.text((940, top + 58), vs, font=F("black", 60), fill=acc + (int(255 * al),), anchor="rm")
    d.text((x0, top + 116), m["yer"], font=fit_font("semi", m["yer"], 600, 36), fill=DIM + (int(245 * al),), anchor="lm")
    s_ = f"Yarım litrelik nefeste ≈ {ml_txt(ML[j])}"
    d.text((x0, top + 164), s_, font=fit_font("bold", s_, 600, 36), fill=acc + (int(245 * al),), anchor="lm")
    lines = [s for s in m["bilgi"] if s.strip()]
    for k, line in enumerate(lines):
        d.text((x0, top + 224 + k * 46), line, font=fit_font("bold", line, 600, 38), fill=CREAM + (int(250 * al),), anchor="lm")

# ---------------------------------------------------------------- frame
def frame(t):
    i, k, a, b = tl.at(t)
    img = sky_at(t)

    if k == "hook":
        out = prog(t, b - 0.5, b)
        bp = ease_out(prog(t, 0.4, 1.6))
        draw_bubble(img, t, body_al=0.45 + 0.4 * bp + 0.15 * out)
        d = ImageDraw.Draw(img)
        lines = [(topic["baslik"][0], 84, CREAM, 300), (topic["baslik"][1], 104, COLS[3], 410), ("4 GAZ", 132, CREAM, 535)]
        for n_, (s, sz, col, y) in enumerate(lines):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 60 * out + 30 * (1 - ap)), s, fit_font("black", s, 860, sz), col + (int(255 * clamp(ap) * (1 - out)),),
                 stroke=8, stroke_fill=NAVY + (235,))
        hp = ease_out(prog(t, 1.1, 1.6)) * (1 - out)
        d.rounded_rectangle([120, 1250, 960, 1470], 34, fill=PANEL + (int(238 * hp),), outline=COLS[2] + (int(220 * hp),), width=4)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1318 + n_ * 84), s, fit_font("bold", s, 780, 52), CREAM + (int(255 * hp),))
        return img.convert("RGB")

    if k == "outro":
        draw_bubble(img, t)
        d = ImageDraw.Draw(img)
        draw_chips(d, t, N - 1)
        bp = ease_back(prog(t, a + 0.1, a + 0.6)); bal = clamp(bp)
        d.rounded_rectangle([150, 228, 930, 352], 36, fill=PANEL + (int(238 * bal),), outline=COLS[3] + (int(220 * bal),), width=4)
        text(d, (CX, 266 + 20 * (1 - bp)), topic["kapanis_ust"], F("black", 50), CREAM + (int(255 * bal),))
        text(d, (CX, 318 + 20 * (1 - bp)), topic["kapanis_vurgu"], F("black", 58), COLS[3] + (int(255 * bal),))
        cp = ease_back(prog(t, a + 0.4, a + 0.9)); cal = clamp(cp)
        d.rounded_rectangle([170, 1300 + 30 * (1 - cp), 910, 1400 + 30 * (1 - cp)], 30, fill=COLS[3] + (int(240 * cal),))
        text(d, (CX, 1350 + 30 * (1 - cp)), "Yorumlara yaz  ·  Takip et", F("bold", 44), NAVY + (int(255 * cal),))
        return img.convert("RGB")

    j = int(k[1:])
    last = j == N - 1
    draw_bubble(img, t)
    d = ImageDraw.Draw(img)
    hal = 1.0 if not last else 1 - ease_out(prog(t, a + 3.2, a + 3.6))
    header(d, ease_out(prog(t, a - 0.4, a + 0.3)) if j == 0 else hal)
    s, e = fill_win(j)
    cp_ = prog(t, s - 0.1, s + 0.2) * (1 - prog(t, e + 0.8, e + 1.2))
    if cp_ > 0 and not (last and t > a + 3.2):
        n_ = int(np.sum((OWNER == j) & (LIT_T <= t)))
        s_ = f"{num(n_)} / 10.000"
        x, y = 790, 1062
        d.rounded_rectangle([x - 150, y - 28, x + 150, y + 28], 28, fill=PANEL + (int(225 * cp_),), outline=COLS[j] + (int(210 * cp_),), width=3)
        text(d, (x, y), s_, F("black", 36), COLS[j] + (int(255 * cp_),))
    draw_chips(d, t, j)
    if last:
        banner = ease_back(prog(t, a + 3.5, a + 4.0)); bal = clamp(banner)
        if bal > 0:
            d.rounded_rectangle([130, 226, 950, 360], 34, fill=PANEL + (int(240 * bal),), outline=COLS[3] + (int(230 * bal),), width=4)
            text(d, (CX, 266 + 20 * (1 - banner)), "HAVANIN BEŞTE DÖRDÜ", F("black", 56), COLS[3] + (int(255 * bal),))
            text(d, (CX, 324 + 20 * (1 - banner)), "10.000 molekülün 7.808'i", F("bold", 38), CREAM + (int(255 * bal),))
    draw_card(d, t, j, a, b)
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def sparkle_run(dur, n, sr=44100, seed=21, base=1300, amp=0.05):
    out = np.zeros(int((dur + 0.4) * sr))
    r = np.random.default_rng(seed)
    for q in range(n):
        st = dur * q / max(1, n - 1) + r.uniform(0, 0.02)
        f = base * (1 + 0.5 * q / max(1, n - 1)) * r.choice([1, 1.25, 1.5])
        x = np.arange(int(0.18 * sr)) / sr
        add_sound(out, st, amp * np.sin(2 * np.pi * f * x) * np.exp(-x / 0.04))
    return out

def build_audio():
    bed = soft_music(TOTAL, bpm=80)
    amb = ambient_bed(TOTAL, root=49.0, chord=(196.0, 246.9, 293.7)); n = min(len(bed), len(amb))
    bed[:n] += 0.3 * amb[:n]
    for j in range(N):
        _, a, b = scenes[j + 1]
        s, e = fill_win(j)
        add_sound(bed, max(0, a - 0.3), whoosh(seed=5 + j))
        add_sound(bed, s, sparkle_run(e - s, [4, 12, 20, 24][j], seed=21 + j, amp=0.04 if j else 0.06))
        add_sound(bed, a + 0.75, pop())
        add_sound(bed, e, ping(f=1180 if j < N - 1 else 1480))
    _, a0, b0 = scenes[1]
    add_sound(bed, a0 + 0.3, whoosh(seed=11, dur=1.2) * 0.8)
    _, a3, _ = scenes[N]
    add_sound(bed, a3 + 3.55, ping(f=1760) * 0.7)
    add_sound(bed, scenes[-1][1] - 0.3, whoosh(seed=8))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        sc_ = scenes
        print(PITCH, TOTAL, [len(g) for g in groups])
        print(stills(frame, [1.8, sc_[1][1] + 2.8, sc_[2][2] - 0.6, sc_[3][2] - 0.5, sc_[4][1] + 2.0,
                             sc_[4][1] + 4.6, sc_[5][1] + 1.2], OUT))
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
