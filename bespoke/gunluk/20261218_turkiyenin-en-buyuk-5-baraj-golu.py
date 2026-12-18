"""Özel video: 'Türkiye'nin en büyük 5 baraj gölü' — kuşbakışı Anadolu vadilerinin suyla dolması.
Her maddede kamera kumtaşı renkli, eş yükselti çizgili bir araziye kayar: kuru bir vadi ve içinden geçen ince
bir nehir görünür. Baraj duvarı kapanır ve su, barajdan başlayıp vadinin kollarına doğru yayılarak göle
dönüşür; üstte km² sayacı dolar. Bütün göller AYNI ölçekte çizilir; bir önceki gölün kıyı çizgisi soluk hayalet
olarak kalır. Altta tanıdık ölçek: Gökçeada simgesi (Türkiye'nin en büyük adası, ≈ 280 km²) ve
"≈ kaç Gökçeada" oranı. Kapanışta beş göl yan yana. Renk dünyası: güneşli kumtaşı/okr arazi + koyu kobalt su,
lacivert paneller, #1'de altın. Kamera: aşağıdan yukarı kayış + dolarken çok yavaş yakınlaşma.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("turkiyenin-en-buyuk-5-baraj-golu")
items = topic["maddeler"]                           # smallest -> #1
N = len(items)
VAL = [m["deger"] for m in items]                   # 263 298 313 675 817
GOKCE = 280                                         # Gökçeada, km² (≈ 279)

NAVY = (10, 22, 44)
CREAM = (255, 246, 230)
SKY = (150, 205, 255)
WATER_DEEP = np.array([22, 62, 150], float)
WATER_SH = np.array([70, 150, 225], float)
SAND_LO = np.array([186, 136, 92], float)
SAND_HI = np.array([240, 214, 168], float)

MAP_CY = 660                                        # centre of the lake on screen
BOX_W, BOX_H = 760, 560                             # #1 must fit in this box
SPAN = 1900                                         # world distance between valleys

tl = Timeline(topic, OUT, extra={"hook": 0.4, "m0": 0.6, "m1": 0.5, "m2": 0.5, "m3": 0.6, "m4": 1.2, "outro": 0.4})
scenes, TOTAL = tl.scenes, tl.total

# ---------------------------------------------------------------- reservoir shapes
def skeleton(seed):
    """Dendritic valley: list of branches, each a list of (x, y, width, s) in normalised units (dam at 0,0)."""
    r = np.random.default_rng(seed)
    br = []
    # main channel going up
    pts, x, y, s, ang = [], 0.0, 0.0, 0.0, -math.pi / 2 + r.uniform(-0.25, 0.25)
    L, step = 1.0, 0.012
    ph = r.uniform(0, 6)
    for k in range(int(L / step)):
        f = k * step / L
        w = 0.17 * (1 - f) ** 0.7 + 0.03
        w *= 1 + 0.22 * math.sin(k * 0.21 + ph) + 0.12 * math.sin(k * 0.53 + 2 * ph)
        pts.append((x, y, w, s))
        ang += 0.11 * math.sin(k * 0.09 + ph) + r.normal(0, 0.03)
        ang = clamp(ang, -math.pi / 2 - 0.7, -math.pi / 2 + 0.7)
        x += step * math.cos(ang); y += step * math.sin(ang); s += step
    br.append(pts)
    nb = r.integers(3, 6)
    for b in range(nb):
        f0 = r.uniform(0.15, 0.8)
        i0 = int(f0 * len(pts)); x, y, w0, s = pts[i0]
        side = 1 if b % 2 == 0 else -1
        ang = -math.pi / 2 + side * r.uniform(0.7, 1.3)
        Lb = r.uniform(0.35, 0.65) * (1.1 - f0 * 0.6)
        bp = []
        for k in range(int(Lb / step)):
            f = k * step / Lb
            w = (0.6 * w0) * (1 - f) ** 0.9 + 0.018
            w *= 1 + 0.2 * math.sin(k * 0.3 + b)
            bp.append((x, y, w, s))
            ang += r.normal(0, 0.06) - 0.012 * side
            x += step * math.cos(ang); y += step * math.sin(ang); s += step
        br.append(bp)
        # a small twig
        if r.uniform() < 0.6 and len(bp) > 10:
            j0 = int(len(bp) * r.uniform(0.3, 0.6)); x, y, w1, s = bp[j0]
            ang2 = ang + side * r.uniform(-1.2, -0.6) if r.uniform() < 0.5 else -math.pi / 2
            tp = []
            for k in range(int(0.18 / step)):
                f = k * step / 0.18
                tp.append((x, y, 0.7 * w1 * (1 - f) + 0.012, s))
                ang2 += r.normal(0, 0.07)
                x += step * math.cos(ang2); y += step * math.sin(ang2); s += step
            br.append(tp)
    return br


def rasterise(br, U, pad=30):
    xs = [p[0] for b in br for p in b]; ys = [p[1] for b in br for p in b]; ws = max(p[2] for b in br for p in b)
    x0, x1 = (min(xs) - ws) * U - pad, (max(xs) + ws) * U + pad
    y0, y1 = (min(ys) - ws) * U - pad, (max(ys) + ws) * U + pad
    w, h = int(x1 - x0) + 1, int(y1 - y0) + 1
    img = Image.new("L", (w, h), 0); d = ImageDraw.Draw(img)
    dist = np.full((h, w), np.inf)
    yy, xx = np.mgrid[0:h, 0:w]
    for b in br:
        for (x, y, wd, s) in b:
            cx, cy, rr = x * U - x0, y * U - y0, wd * U
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=255)
            R = rr * 1.4 + 6
            a0, a1 = int(max(0, cy - R)), int(min(h, cy + R + 1))
            b0, b1 = int(max(0, cx - R)), int(min(w, cx + R + 1))
            sub = (xx[a0:a1, b0:b1] - cx) ** 2 + (yy[a0:a1, b0:b1] - cy) ** 2 <= R * R
            blk = dist[a0:a1, b0:b1]
            blk[sub] = np.minimum(blk[sub], s * U)
    img = img.filter(ImageFilter.GaussianBlur(float(max(2, U * 0.012))))
    mask = np.array(img) > 128
    # nothing below the dam: cut the shape with the dam line (perpendicular to the main channel)
    (dx0, dy0), (dx1, dy1) = br[0][0][:2], br[0][4][:2]
    ux, uy = dx1 - dx0, dy1 - dy0; nn = math.hypot(ux, uy); ux, uy = ux / nn, uy / nn
    mask &= ((xx - (-x0)) * ux + (yy - (-y0)) * uy) >= 0
    dist[~np.isfinite(dist)] = np.nanmax(dist[np.isfinite(dist)])
    return mask, dist, (-x0, -y0), (w, h)


SEEDS = [11, 24, 7, 42, 5]
SK = [skeleton(s) for s in SEEDS]
# fix the scale from #1: it must fit the box
U1 = 400.0
for _ in range(4):
    m, _, _, _ = rasterise(SK[-1], U1)
    ys_, xs_ = np.nonzero(m)
    U1 *= min(BOX_W / (xs_.max() - xs_.min()), BOX_H / (ys_.max() - ys_.min()))
m1, _, _, _ = rasterise(SK[-1], U1)
K = m1.sum() / VAL[-1]                              # pixels per km²
print("px per km²:", round(K, 1))


class Lake:
    def __init__(self, j):
        U = U1
        for _ in range(3):                         # area scales with U²: iterate to the exact target
            mask, dist, dam, (w, h) = rasterise(SK[j], U)
            U *= math.sqrt(K * VAL[j] / mask.sum())
        mask, dist, dam, (w, h) = rasterise(SK[j], U)
        self.U = U
        ys, xs = np.nonzero(mask)
        bx0, bx1, by0, by1 = xs.min(), xs.max(), ys.min(), ys.max()
        # place so the shape's box is centred on (CX, MAP_CY)
        self.off = (CX - (bx0 + bx1) / 2, MAP_CY - (by0 + by1) / 2)
        self.mask, self.size = mask, (w, h)
        self.dam = (dam[0] + self.off[0], dam[1] + self.off[1])
        dm = dist.copy(); self.smax = dist[mask].max(); self.dist = dm
        self.npx = mask.sum()
        # water colour: deep in the middle, light at the shore
        inner = np.array(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)), float) / 255
        q = np.clip((inner - 0.5) * 2, 0, 1)[..., None]
        col = WATER_SH * (1 - q) + WATER_DEEP * q
        er = np.array(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5))) > 128
        shore = mask & ~er
        col[shore] = (215, 240, 255)
        self.rgb = col.astype(np.uint8)
        dl = np.array(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 128
        self.edge = dl & ~mask
        self.valley = np.array(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9))) > 128
        r = np.random.default_rng(j)
        self.spark = [(xs[i] + self.off[0], ys[i] + self.off[1], dist[ys[i], xs[i]], r.uniform(0, 6)) for i in r.choice(len(xs), 28)]
        self.river = [[(x * U + dam[0] + self.off[0], y * U + dam[1] + self.off[1]) for (x, y, _, _) in b] for b in SK[j]]
        self.wdam = SK[j][0][0][2]
        self.dir = math.atan2(SK[j][0][5][1], SK[j][0][5][0])     # main channel direction at the dam

    def layer(self, alpha, rgb=None, edge_only=False, col=(255, 255, 255)):
        w, h = self.size
        if edge_only:
            arr = np.zeros((h, w, 4), np.uint8); arr[self.edge] = col + (int(alpha),)
        else:
            arr = np.zeros((h, w, 4), np.uint8); arr[..., :3] = self.rgb if rgb is None else rgb
            arr[..., 3] = alpha
        return Image.fromarray(arr, "RGBA")


LAKES = [Lake(j) for j in range(N)]

def gokce_shape(K):
    """Gökçeada-like island blob at the same scale."""
    target = K * GOKCE
    ang = np.linspace(0, 2 * math.pi, 120, endpoint=False)
    rad = 1 + 0.18 * np.sin(3 * ang + 0.5) + 0.1 * np.sin(5 * ang + 1.3) + 0.06 * np.sin(9 * ang)
    pts = np.stack([2.3 * np.cos(ang) * rad, 0.72 * np.sin(ang) * rad], 1)
    area = 0.5 * abs(np.dot(pts[:, 0], np.roll(pts[:, 1], 1)) - np.dot(pts[:, 1], np.roll(pts[:, 0], 1)))
    return pts * math.sqrt(target / area)
GOKCE_PTS = gokce_shape(K)

# ---------------------------------------------------------------- terrain (precomputed tall strip)
WORLD_TOP = -2 * SPAN
WORLD_H = (N + 3) * SPAN + H
def build_terrain():
    yy = np.arange(WORLD_H, dtype=np.float32)[:, None] + WORLD_TOP
    xx = np.arange(W, dtype=np.float32)[None, :]
    h = (np.sin(xx / 170 + yy / 260) + 0.7 * np.sin(xx / 97 - yy / 143 + 1.3) + 0.5 * np.sin((xx + yy) / 61 + 0.7)
         + 0.35 * np.sin(xx / 37 + np.sin(yy / 90) * 2) + 0.6 * np.sin(yy / 410 + xx / 520))
    h = (h - h.min()) / (h.max() - h.min())
    band = np.floor(h * 9) / 9
    col = SAND_LO[None, None, :] * (1 - band[..., None]) + SAND_HI[None, None, :] * band[..., None]
    frac = h * 9 - np.floor(h * 9)
    line = (frac < 0.06)[..., None]
    col = np.where(line, col * 0.84, col)
    # light from top-left: subtle hillshade
    gy, gx = np.gradient(h)
    shade = np.clip(1 + (-gx - gy) * 14, 0.85, 1.12)[..., None]
    return np.clip(col * shade, 0, 255).astype(np.uint8)
TERRAIN = build_terrain()

def world_y(j):                 # world y of valley j's screen origin (hook = -1, outro = N)
    return j * SPAN

def cam_y(t):
    i, k, a, b = tl.at(t)
    if k == "hook": return world_y(-1)
    j = N if k == "outro" else int(k[1:])
    p = ease_io(prog(t, a, a + 0.75))
    return lerp(world_y(j - 1), world_y(j), p)

def fill_window(j, a, b):
    st = a + 0.8
    return st, st + max(2.2, (b - a) * (0.42 if j < N - 1 else 0.38))

# ---------------------------------------------------------------- drawing helpers
def panel(d, box, al, outline=None, r=30, fill=NAVY, op=210):
    d.rounded_rectangle(box, r, fill=fill + (int(op * al),), outline=None if outline is None else outline + (int(230 * al),), width=4)

def draw_river(d, pts, dy, width, al):
    p = [(x, y + dy) for x, y in pts]
    if len(p) > 1:
        d.line(p, fill=(52, 112, 196, int(255 * al)), width=width, joint="curve")

def draw_dam(d, lk, dy, al, closed):
    x, y = lk.dam[0], lk.dam[1] + dy
    a = lk.dir + math.pi / 2
    half = lk.wdam * lk.U * 1.45
    p1 = (x + half * math.cos(a), y + half * math.sin(a)); p2 = (x - half * math.cos(a), y - half * math.sin(a))
    # arch bulging downstream
    mid = (x - 0.03 * lk.U * math.cos(lk.dir), y - 0.03 * lk.U * math.sin(lk.dir))
    arc = [(lerp(lerp(p1[0], mid[0], s), lerp(mid[0], p2[0], s), s), lerp(lerp(p1[1], mid[1], s), lerp(mid[1], p2[1], s), s)) for s in np.linspace(0, 1, 16)]
    d.line(arc, fill=(60, 56, 52, int(255 * al)), width=22, joint="curve")
    d.line(arc, fill=(232, 230, 222, int(255 * al)), width=14, joint="curve")
    if closed > 0:   # spillway spray below the dam
        for k in range(5):
            q = (closed * 3 + k * 0.2) % 1
            sx = mid[0] - q * 40 * math.cos(lk.dir) + (k - 2) * 7
            sy = mid[1] - q * 40 * math.sin(lk.dir)
            d.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=(240, 250, 255, int(200 * al * (1 - q))))

def draw_lake(img, lk, dy, fill_p, t, ghost=None):
    """fill_p: 0..1 of the flood. Returns the filled fraction (for the counter)."""
    ox, oy = int(round(lk.off[0])), int(round(lk.off[1] + dy))
    w, h = lk.size
    # dry valley floor (slightly darker earth)
    va = np.zeros((h, w, 4), np.uint8); va[lk.valley] = (150, 104, 66, 120)
    img.alpha_composite(Image.fromarray(va, "RGBA"), (ox, oy))
    d = ImageDraw.Draw(img)
    for br in lk.river:
        draw_river(d, br, dy, 5, 1.0)
    # downstream river below the dam
    x, y = lk.dam; dx_, dy_ = math.cos(lk.dir), math.sin(lk.dir)
    down = [(x - s * dx_ + 22 * math.sin(s / 45), y + dy - s * dy_) for s in range(0, 700, 20)]
    d.line(down, fill=(52, 112, 196, 255), width=7, joint="curve")
    if ghost is not None:
        g = ghost
        gx, gy = int(round(g.off[0])), int(round(g.off[1] + dy))
        img.alpha_composite(g.layer(150, edge_only=True, col=(255, 255, 255)), (gx, gy))
    frac = 0
    if fill_p > 0:
        r = lk.smax * 1.03 * ease_io(fill_p) if fill_p < 1 else lk.smax * 2
        a = np.clip((r - lk.dist) / 14, 0, 1) * lk.mask
        frac = 1.0 if fill_p >= 1 else float((a > 0.5).sum()) / lk.npx
        img.alpha_composite(lk.layer((a * 255).astype(np.uint8)), (ox, oy))
        d = ImageDraw.Draw(img)
        for sx, sy, sd, ph in lk.spark:              # sun glints on the water
            if sd < r - 20:
                g = 0.5 + 0.5 * math.sin(t * 3 + ph)
                d.line([(sx - 10 * g, sy + dy), (sx + 10 * g, sy + dy)], fill=(255, 255, 255, int(170 * g)), width=3)
    draw_dam(ImageDraw.Draw(img), lk, dy, 1.0, fill_p)
    return frac

def draw_gokce(d, al, ratio_txt=None, ratio_al=0.0):
    if al <= 0: return
    panel(d, (120, 990, 960, 1172), al, op=190)
    cx, cy = 225, 1081                      # small island icon (not to scale)
    sc = 62 / max(abs(GOKCE_PTS[:, 0]).max(), 1)
    d.polygon([(cx + x * sc, cy + y * sc) for x, y in GOKCE_PTS], fill=(226, 200, 150, int(255 * al)), outline=(255, 255, 255, int(230 * al)))
    d.text((320, 1030), "Gökçeada ≈ 280 km²", font=F("bold", 40), fill=CREAM + (int(255 * al),), anchor="lm")
    d.text((320, 1078), "Türkiye'nin en büyük adası", font=F("semi", 34), fill=SKY + (int(230 * al),), anchor="lm")
    if ratio_txt and ratio_al > 0:
        d.text((320, 1132), ratio_txt, font=F("black", 42), fill=GOLD + (int(255 * ratio_al * al),), anchor="lm")

def draw_counter(d, j, val, al, gold=False):
    if al <= 0: return
    panel(d, (190, 232, 890, 352), al, outline=GOLD if gold else None)
    lab = "TÜRKİYE'NİN EN BÜYÜK BARAJ GÖLÜ" if gold else "GÖL ALANI"
    text(d, (CX, 262), lab, F("bold", 34), (GOLD if gold else SKY) + (int(255 * al),))
    text(d, (CX, 312), f"{num(int(round(val)))} km²", F("black", 62), (GOLD if gold else CREAM) + (int(255 * al),))

def draw_card(d, t, j, a, b):
    m = items[j]
    ap = ease_out(prog(t, a + 0.55, a + 1.05)); out = prog(t, b - 0.35, b)
    al = ap * (1 - out)
    if al <= 0: return
    top = 1190 + 50 * (1 - ap) - 30 * out
    gold = j == N - 1
    panel(d, (120, top, 960, top + 340), al, outline=GOLD if gold else (120, 170, 230), op=225)
    rank = N - j
    d.rounded_rectangle([150, top + 34, 262, top + 132], 22, fill=GOLD + (int(255 * al),))
    text(d, (206, top + 84), f"#{rank}", F("black", 60), NAVY + (int(255 * al),))
    nf = fit_font("black", m["ad"], 640, 60, 40)
    d.text((290, top + 62), m["ad"], font=nf, fill=CREAM + (int(255 * al),), anchor="lm")
    d.text((290, top + 116), m["yer"], font=fit_font("semi", m["yer"], 650, 34, 32), fill=SKY + (int(235 * al),), anchor="lm")
    for k, line in enumerate(m["bilgi"]):
        d.text((160, top + 200 + k * 52), line, font=F("bold", 40), fill=(255, 255, 255, int(240 * al)), anchor="lm")
    d.text((930, top + 200), f"{num(m['deger'])} km²", font=F("black", 44), fill=GOLD + (int(255 * al),), anchor="rm")

def terrain_at(cy):
    r0 = int(round(cy - WORLD_TOP))
    return Image.fromarray(TERRAIN[r0:r0 + H], "RGB").convert("RGBA")

# ---------------------------------------------------------------- outro layout
OUT_SC = 0.42
OUT_POS = [(320, 1035), (760, 1035), (320, 810), (760, 790), (CX, 520)]   # j -> centre
def outro_layers():
    res = []
    for j, lk in enumerate(LAKES):
        w, h = lk.size
        im = lk.layer((lk.mask * 255).astype(np.uint8))
        im = im.resize((max(1, int(w * OUT_SC)), max(1, int(h * OUT_SC))), Image.LANCZOS)
        ys, xs = np.nonzero(lk.mask)
        bx = ((xs.min() + xs.max()) / 2 * OUT_SC, (ys.min() + ys.max()) / 2 * OUT_SC, (ys.max() - ys.min()) / 2 * OUT_SC)
        res.append((im, bx))
    return res
OUTRO = outro_layers()

# ---------------------------------------------------------------- frame
def frame(t):
    i, k, a, b = tl.at(t)
    cy = cam_y(t)
    img = terrain_at(cy); d = ImageDraw.Draw(img)
    # valleys visible on screen (sliding in / out)
    for j in range(-1, N):
        dy = world_y(j) - cy
        if abs(dy) > H: continue
        if j == -1:
            # hook valley: just a winding river
            pts = [(CX + 120 * math.sin(y / 180) + 50 * math.sin(y / 63), y + dy) for y in range(-60, H + 60, 20)]
            d.line(pts, fill=(52, 112, 196, 255), width=9, joint="curve")
            continue
        sk = int(k[1:]) if k.startswith("m") else (N if k == "outro" else -1)
        if j < sk or k == "outro":
            fp = 1.0
        elif j == sk:
            fa, fb = fill_window(j, a, b); fp = prog(t, fa, fb)
        else:
            fp = 0.0
        ghost = LAKES[j - 1] if (j >= 1 and j == sk) else None
        draw_lake(img, LAKES[j], dy, fp, t, ghost)
        d = ImageDraw.Draw(img)

    if k == "hook":
        out = prog(t, b - 0.5, b)
        for n_, (s, f, col, y) in enumerate([("TÜRKİYE'NİN", F("black", 70), CREAM, 320), ("EN BÜYÜK 5", F("black", 116), GOLD, 440),
                                              ("BARAJ GÖLÜ", F("black", 116), CREAM, 570)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 80 * out + 30 * (1 - ap)), s, f, col + (int(255 * clamp(ap) * (1 - out)),), stroke=7, stroke_fill=NAVY + (230,))
        hp = ease_out(prog(t, 1.2, 1.7)) * (1 - out)
        if hp > 0:
            panel(d, (130, 1170, 950, 1360), hp)
            for n_, s in enumerate(topic["kanca"]):
                text(d, (CX, 1225 + n_ * 76), s, F("bold", 54), (255, 255, 255, int(255 * hp)))
    elif k == "outro":
        ap = ease_out(prog(t, a + 0.3, a + 1.0))
        if ap > 0:
            # dim the map, show all five at the same (smaller) scale
            img.alpha_composite(Image.new("RGBA", (W, H), NAVY + (int(170 * ap),)))
            d = ImageDraw.Draw(img)
            for j in range(N):
                im, (bx, by, hh) = OUTRO[j]
                cx_, cy_ = OUT_POS[j]
                q = ease_back(prog(t, a + 0.3 + 0.12 * j, a + 0.8 + 0.12 * j))
                if q <= 0: continue
                im2 = im.copy(); im2.putalpha(im2.getchannel("A").point(lambda v: int(v * clamp(q))))
                img.alpha_composite(im2, (int(cx_ - bx), int(cy_ - by)))
                d = ImageDraw.Draw(img)
                lab = f"#{N - j} {items[j]['ad'] if j < N - 1 else 'Atatürk'}"
                text(d, (cx_, cy_ + hh + 30), lab, F("black", 36), (GOLD if j == N - 1 else CREAM) + (int(255 * clamp(q)),), stroke=4, stroke_fill=NAVY + (255,))
            bp = ease_back(prog(t, a + 1.0, a + 1.5)); al = clamp(bp)
            panel(d, (150, 1190, 930, 1440), al, outline=GOLD, op=235)
            text(d, (CX, 1265 + 20 * (1 - bp)), topic["kapanis_ust"], F("black", 70), CREAM + (int(255 * al),))
            text(d, (CX, 1360 + 20 * (1 - bp)), topic["kapanis_vurgu"], F("black", 84), GOLD + (int(255 * al),))
            text(d, (CX, 1490), "Yorumlara yaz  ·  Takip et", F("bold", 42), (255, 255, 255, int(230 * al)), stroke=4, stroke_fill=NAVY + (255,))
    else:
        j = int(k[1:])
        fa, fb = fill_window(j, a, b); fp = prog(t, fa, fb)
        out = prog(t, b - 0.35, b)
        ca = ease_out(prog(t, a + 0.4, a + 0.9)) * (1 - out)
        gold = j == N - 1 and t >= fb
        draw_counter(d, j, VAL[j] * ease_io(fp), ca, gold)
        rt = VAL[j] / GOKCE
        ratio = f"Bu göl ≈ {num(round(rt, 1))} Gökçeada"
        draw_gokce(d, ca, ratio, ease_out(prog(t, fb, fb + 0.5)))
        draw_card(d, t, j, a, b)
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def build_audio():
    bed = soft_music(TOTAL, bpm=78) + 0.3 * ambient_bed(TOTAL, root=49.0, chord=(196, 246.9, 293.7))[:int((TOTAL + 1) * 44100)]
    sr = 44100
    for kk, a, b in scenes:
        if kk.startswith("m"):
            j = int(kk[1:])
            add_sound(bed, a, whoosh() * 0.8)
            fa, fb = fill_window(j, a, b)
            # rushing water: filtered noise swell during the flood
            n = int((fb - fa) * sr); x = np.arange(n) / sr
            nz = np.convolve(np.random.default_rng(j).standard_normal(n), np.ones(60) / 60, mode="same")
            add_sound(bed, fa, 0.9 * nz * np.sin(np.pi * x / (fb - fa)) ** 2)
            add_sound(bed, a + 0.6, pop())
            add_sound(bed, fb, ping(f=1320 if j == N - 1 else 1180))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        ts = [1.9]
        for kk, a, b in scenes:
            if kk in ("m0", "m3"): ts.append(fill_window(int(kk[1:]), a, b)[0] + 1.0)
            if kk in ("m2", "m4"): ts.append(b - 0.6)
            if kk == "outro": ts.append(b - 0.5)
        print(stills(frame, ts, OUT))
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, round(TOTAL, 1), check(out, topic))
