"""Özel video: 'Güneş Sistemi'nin en büyük 5 cüce gezegeni' — Güneş'ten uzaklaşan bir uçuş.
Yıldızlar kameraya doğru akar; her cüce gezegen derinlikten gerçek ölçekte uçup gelir, arkasında
kesik çizgili Ay halkası (3.474 km) kıyas ölçeği olarak durur. Sahne bitince cisim alttaki ölçekli
diziye küçülerek yerleşir. Renk dünyası: zümrüt/deniz yeşili bulutsu + kehribar.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("en-buyuk-5-cuce-gezegen")
items = topic["maddeler"]
DIA = [m["deger"] for m in items]                  # 1230 1430 1560 2326 2377
MOON = 3474                                        # km, comparison ring
S = 0.19                                           # px per km on the main stage
CX, CY = 470, 760                                  # stage centre (left of centre: right safe margin)
LS = 0.045                                         # px per km in the bottom line-up
LY = 1172                                          # line-up centre line
TEAL = (90, 230, 200)
AMBER = (255, 190, 90)
CARD_BG = (6, 20, 26)

tl = Timeline(topic, OUT, extra={"hook": 0.5, "m4": 1.4})
scenes, TOTAL = tl.scenes, tl.total
ARRIVE = 0.9                                       # seconds a body needs to fly in

# line-up slot positions (x centres), true scale, left to right smallest -> largest
_gap = 30
_ws = [d * LS for d in DIA]
_x = (940 - (sum(_ws) + _gap * 4)) / 2 + 20
SLOT = []
for w in _ws:
    SLOT.append(_x + w / 2); _x += w + _gap

# ------------------------------------------------------------------ background
def make_bg():
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.zeros((H, W, 3), np.float32)
    base[..., 0] = 3 + 4 * ys / H; base[..., 1] = 8 + 6 * ys / H; base[..., 2] = 14 + 10 * ys / H
    r = np.random.default_rng(9)
    # soft nebula: a few gaussian blobs in teal / deep green / a little amber
    for cx, cy, sx, sy, col, k in [(250, 420, 420, 260, (20, 120, 110), 0.55), (820, 980, 380, 520, (10, 80, 90), 0.6),
                                    (150, 1500, 500, 300, (30, 90, 60), 0.45), (900, 300, 300, 200, (110, 70, 20), 0.35),
                                    (560, 700, 600, 300, (15, 60, 70), 0.35)]:
        g = np.exp(-(((xs - cx) / sx) ** 2 + ((ys - cy) / sy) ** 2))
        for c in range(3): base[..., c] += col[c] * k * g
    small = r.standard_normal((H // 40 + 2, W // 40 + 2)).astype(np.float32)
    noise = np.asarray(Image.fromarray(((small + 3) * 40).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    base *= (0.7 + 0.6 * noise[..., None])
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(img)
    for _ in range(420):                              # faint fixed far stars
        x, y, s = r.uniform(0, W), r.uniform(0, H), r.uniform(0.5, 1.4)
        d.ellipse([x - s, y - s, x + s, y + s], fill=(220, 240, 255, int(r.uniform(60, 200))))
    # the distant Sun: a bright point with halo, top-left
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
    g.ellipse([20, 70, 180, 230], fill=(255, 220, 150, 110))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(img)
    d.ellipse([90, 140, 110, 160], fill=(255, 250, 230, 255))
    return img

BG = make_bg()
_rng = np.random.default_rng(4)
STARS = [(_rng.uniform(0, 2 * math.pi), _rng.uniform(0.02, 1.0), _rng.uniform(0.6, 1.6)) for _ in range(160)]
SUN_LBL_POS = (110, 270)

def warp(t):
    """Accumulated forward travel: faster during fly-ins."""
    v = 0.05 * t
    for k, a, b in scenes[1:6]:
        v += 0.45 * clamp((t - a) / ARRIVE) if t > a else 0
    return v

def draw_stars(d, t):
    z0 = warp(t)
    speed = 1.0
    for k, a, b in scenes[1:6]:
        if a <= t < a + ARRIVE: speed = 1 + 5 * math.sin(math.pi * (t - a) / ARRIVE)
    for ang, z, s in STARS:
        q = (z + z0) % 1.0                            # depth progress 0 (far) -> 1 (near)
        r = 40 + 900 * q ** 2.2
        x, y = CX + r * math.cos(ang), CY + r * math.sin(ang) * 1.3
        a = int(255 * min(1, q * 2.5))
        size = s * (0.5 + 1.8 * q)
        if speed > 1.3:                               # streaks
            r2 = 40 + 900 * max(0, q - 0.012 * speed) ** 2.2
            x2, y2 = CX + r2 * math.cos(ang), CY + r2 * math.sin(ang) * 1.3
            d.line([(x2, y2), (x, y)], fill=(210, 255, 245, a), width=max(1, int(size)))
        else:
            d.ellipse([x - size, y - size, x + size, y + size], fill=(230, 250, 255, a))

# ------------------------------------------------------------------ bodies
def body_sprite(m, R, seed, heart=False, hidden=False):
    """Shaded sphere sprite of radius R (RGBA), light from the upper-left (the Sun)."""
    n = int(R * 2 + 4)
    ys, xs = np.mgrid[0:n, 0:n].astype(np.float32)
    x = (xs - n / 2) / R; y = (ys - n / 2) / R
    rr = x * x + y * y
    inside = rr <= 1
    z = np.sqrt(np.clip(1 - rr, 0, 1))
    L = np.array([-0.55, -0.5, 0.67]); L /= np.linalg.norm(L)
    lam = np.clip(x * L[0] + y * L[1] + z * L[2], 0, 1)
    shade = 0.10 + 0.95 * lam ** 0.9
    col = np.array(m["renk"], np.float32) if not hidden else np.array((40, 60, 66), np.float32)
    r = np.random.default_rng(seed)
    # mottled surface: low-frequency noise
    small = r.standard_normal((9, 9)).astype(np.float32)
    nz = np.asarray(Image.fromarray(((small + 3) * 40).clip(0, 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), np.float32) / 255
    tex = 0.82 + 0.3 * (nz - 0.5)
    rgb = col[None, None, :] * tex[..., None]
    if m.get("doku") == "krater" and not hidden:
        for _ in range(26):
            cx, cy, cr = r.uniform(-0.8, 0.8), r.uniform(-0.8, 0.8), r.uniform(0.04, 0.16)
            dd = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / cr
            rgb *= (1 - 0.18 * np.exp(-(dd ** 2) * 2))[..., None]
            rgb *= (1 + 0.10 * np.exp(-((dd - 1) ** 2) * 18))[..., None]
    if heart and not hidden:                          # the bright heart-shaped plain
        hx, hy = (x - 0.22) / 0.42, -(y - 0.25) / 0.42
        hv = (hx ** 2 + hy ** 2 - 1) ** 3 - hx ** 2 * hy ** 3
        mask = (hv < 0).astype(np.float32)
        mask = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(R * 0.03)), np.float32) / 255
        rgb = rgb * (1 - mask[..., None]) + np.array([250, 238, 222], np.float32) * mask[..., None]
    rgb = rgb * shade[..., None]
    rim = np.exp(-((1 - np.sqrt(np.clip(rr, 0, 1))) * 14) ** 2) * (1 - lam) * 0.5     # cold rim light
    rgb += np.array(TEAL, np.float32) * rim[..., None] * 0.6
    edge = np.clip((1 - np.sqrt(rr)) * R, 0, 1)
    a = (edge * 255 * inside).astype(np.uint8)
    out = np.dstack([rgb.clip(0, 255).astype(np.uint8), a])
    return Image.fromarray(out, "RGBA")

SPR_R = 260
SPRITES = [body_sprite(m, SPR_R, 30 + j, heart=(j == 4)) for j, m in enumerate(items)]
MYSTERY = body_sprite(items[4], SPR_R, 99, hidden=True)

def paste_body(img, spr, cx, cy, rx, ry=None, angle=0):
    ry = rx if ry is None else ry
    if rx < 1 or ry < 1: return
    s = spr.resize((max(2, int(2 * rx * (SPR_R * 2 + 4) / (SPR_R * 2))), max(2, int(2 * ry * (SPR_R * 2 + 4) / (SPR_R * 2)))), Image.LANCZOS)
    if angle:
        s = s.rotate(angle, resample=Image.BICUBIC, expand=True)
    img.alpha_composite(s, (int(cx - s.width / 2), int(cy - s.height / 2)))

def haumea_axes(t, R):
    """Haumea spins fast: the long axis turns towards and away from us."""
    ph = 0.5 + 0.5 * math.cos(t * 2.4)
    rx = R * lerp(0.80, 1.35, ph)
    return rx, R * 0.69

def draw_body(img, j, cx, cy, R, t):
    if j == 2:
        rx, ry = haumea_axes(t, R)
        paste_body(img, SPRITES[j], cx, cy, rx, ry, angle=-12)
    else:
        paste_body(img, SPRITES[j], cx, cy, R)

# ------------------------------------------------------------------ scale ring, dimension, line-up
def dashed_circle(d, cx, cy, r, col, width=3, n=72):
    for k in range(n):
        if k % 2: continue
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        d.arc([cx - r, cy - r, cx + r, cy + r], math.degrees(a0), math.degrees(a1), fill=col, width=width)

def draw_moon_ring(d, al, t):
    if al <= 0: return
    r = MOON * S / 2
    dashed_circle(d, CX, CY, r, (200, 230, 230, int(130 * al)), 3)
    lbl = f"Ay · {num(MOON)} km"
    ang = math.radians(-38)
    x, y = CX + r * math.cos(ang) - 10, CY + r * math.sin(ang) - 34
    f = F("bold", 34); w = f.getlength(lbl)
    x = min(x, SAFE_RIGHT - w / 2 - 14)
    d.rounded_rectangle([x - w / 2 - 14, y - 26, x + w / 2 + 14, y + 26], 14, fill=(5, 18, 22, int(200 * al)))
    text(d, (x, y), lbl, f, (210, 240, 235, int(240 * al)))

def draw_dimension(d, R, value, al):
    if al <= 0: return
    y = CY + R + 44; xl, xr = CX - R, CX + R
    c = (255, 255, 255, int(220 * al))
    d.line([(xl, y), (xr, y)], fill=c, width=3)
    for x, s in ((xl, 1), (xr, -1)):
        d.line([(x, y - 14), (x, y + 14)], fill=c, width=3)
        d.polygon([(x, y), (x + 16 * s, y - 8), (x + 16 * s, y + 8)], fill=c)
    lbl = f"{num(int(round(value)))} km"
    f = F("black", 52); w = f.getlength(lbl)
    d.rounded_rectangle([CX - w / 2 - 22, y - 36, CX + w / 2 + 22, y + 36], 18, fill=CARD_BG + (int(235 * al),), outline=AMBER + (int(160 * al),), width=2)
    text(d, (CX, y), lbl, f, AMBER + (int(255 * al),))

def draw_lineup(img, d, upto, t, al=1.0, scale=1.0, cy=LY, labels=True):
    """Bodies 0..upto-1 sitting in their slots at true (small) scale."""
    if upto <= 0 or al <= 0: return
    d.line([(SLOT[0] - 60, cy), (SLOT[-1] + 60, cy)], fill=(120, 200, 190, int(60 * al)), width=2)
    for j in range(upto):
        R = DIA[j] * LS / 2 * scale
        draw_body(img, j, SLOT[j], cy, R, t)
    if labels:
        for j in range(upto):
            text(d, (SLOT[j], cy - 54 * scale - 24), f"#{items[j]['sira']}", F("black", 34), (255, 255, 255, int(220 * al)),
                 stroke=3, stroke_fill=(0, 10, 12, 220))

# ------------------------------------------------------------------ cards / text
def card_alpha(t, j):
    k, a, b = scenes[j + 1]
    ap = ease_out(prog(t, a + ARRIVE - 0.1, a + ARRIVE + 0.4)); out = prog(t, b - 0.4, b - 0.05)
    return ap, ap * (1 - out)

def draw_card(d, t, j):
    ap, al = card_alpha(t, j); m = items[j]
    if al <= 0: return
    top = 1236 + 40 * (1 - ap)
    d.rounded_rectangle([50, top, 930, top + 296], 34, fill=CARD_BG + (int(228 * al),), outline=TEAL + (int(200 * al),), width=4)
    text(d, (140, top + 78), f"#{m['sira']}", F("black", 88), AMBER + (int(255 * al),))
    d.text((232, top + 52), m["ad"], font=fit_font("black", m["ad"], 670, 58), fill=(255, 255, 255, int(255 * al)), anchor="lm")
    sub = f"{num(DIA[j])} km çap · {m['yer']}"
    d.text((232, top + 108), sub, font=fit_font("semi", sub, 670, 36), fill=(170, 240, 225, int(240 * al)), anchor="lm")
    for n_, line in enumerate(m["bilgi"]):
        d.text((100, top + 184 + n_ * 52), line, font=F("bold", 40), fill=(255, 255, 255, int(240 * al)), anchor="lm")

def draw_header(d, t, j):
    k, a, b = scenes[j + 1]
    ap = ease_back(prog(t, a + 0.1, a + 0.6)); out = prog(t, b - 0.35, b - 0.05); al = clamp(ap) * (1 - out)
    if al <= 0: return
    if j == 4:
        text(d, (CX, 285), "EN BÜYÜK CÜCE GEZEGEN", fit_font("black", "EN BÜYÜK CÜCE GEZEGEN", 820, 54), AMBER + (int(255 * al),),
             stroke=5, stroke_fill=(30, 15, 0, 220))
    else:
        text(d, (CX, 285), "ORTALAMA ÇAP", F("bold", 40), (180, 240, 230, int(235 * al)), stroke=4, stroke_fill=(0, 12, 14, 210))
    text(d, (CX, 362 + 20 * (1 - ap)), f"{items[j]['sira']}. SIRA", F("black", 76), (255, 255, 255, int(255 * al)),
         stroke=5, stroke_fill=(0, 12, 14, 220))

def stage_pos(t, j):
    """(cx, cy, R, alpha) of the body featured in item scene j."""
    k, a, b = scenes[j + 1]
    R_full = DIA[j] * S / 2
    p_in = ease_out(prog(t, a, a + ARRIVE))
    p_out = ease_io(prog(t, b - 0.45, b))
    cx = lerp(CX + 260, CX, p_in); cy = lerp(CY - 260, CY, p_in)
    R = R_full * lerp(0.04, 1.0, p_in)
    if p_out > 0:
        cx = lerp(cx, SLOT[j], p_out); cy = lerp(cy, LY, p_out)
        R = lerp(R, DIA[j] * LS / 2, p_out)
    return cx, cy, R, p_in

def frame(t):
    i, k, a, b = tl.at(t)
    img = BG.copy(); d = ImageDraw.Draw(img)
    draw_stars(d, t)
    if k == "hook":
        out = prog(t, b - 0.5, b)
        ring_al = ease_io(prog(t, 0.6, 1.4)) * (1 - out)
        draw_moon_ring(d, ring_al, t)
        # a dark, unknown world drifting in the distance (no answer yet)
        p = ease_out(prog(t, 0.3, 2.0))
        Rm = 70 + 60 * p
        paste_body(img, MYSTERY, CX, CY, Rm * (1 - out * 0.6))
        d = ImageDraw.Draw(img)
        text(d, (CX, CY), "?", F("black", int(110 + 40 * p)), (180, 240, 230, int(220 * p * (1 - out))))
        for n_, (s, f, col, y) in enumerate([("GÜNEŞ SİSTEMİ'NİN", fit_font("black", "GÜNEŞ SİSTEMİ'NİN", 820, 66), (255, 255, 255), 290),
                                              ("EN BÜYÜK 5", F("black", 116), AMBER, 400),
                                              ("CÜCE GEZEGENİ", fit_font("black", "CÜCE GEZEGENİ", 820, 96), (255, 255, 255), 515)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 60 * out + 30 * (1 - ap)), s, f, col + (int(255 * clamp(ap) * (1 - out)),), stroke=6, stroke_fill=(0, 14, 16, 220))
        hp = ease_out(prog(t, 1.2, 1.7)) * (1 - out)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1290 + n_ * 82), s, fit_font("bold", s, 840, 58), (255, 255, 255, int(255 * hp)), stroke=5, stroke_fill=(0, 14, 16, 230))
    elif k == "outro":
        ap = ease_back(prog(t, a + 0.1, a + 0.7)); al = clamp(ap)
        # the whole family at a larger true scale, next to the Moon ring
        sc = 0.085
        xs, cur = [], 60
        for dd in DIA:
            xs.append(cur + dd * sc / 2); cur += dd * sc + 18
        shift = (940 - cur + 18) / 2
        for j in range(5):
            R = DIA[j] * sc / 2 * lerp(0.6, 1.0, al)
            draw_body(img, j, xs[j] + shift, 900, R, t)
        d = ImageDraw.Draw(img)
        for j in range(5):
            text(d, (xs[j] + shift, 900 + DIA[j] * sc / 2 + 40), f"#{items[j]['sira']}", F("black", 38), (255, 255, 255, int(230 * al)),
                 stroke=3, stroke_fill=(0, 10, 12, 220))
        d.rounded_rectangle([90, 300, 850, 560], 40, fill=CARD_BG + (int(225 * al),), outline=AMBER + (int(200 * al),), width=4)
        text(d, (CX, 382 + 30 * (1 - ap)), topic["kapanis_ust"], fit_font("black", topic["kapanis_ust"], 700, 76), (255, 255, 255, int(255 * al)))
        text(d, (CX, 485 + 30 * (1 - ap)), topic["kapanis_vurgu"], fit_font("black", topic["kapanis_vurgu"], 700, 92), AMBER + (int(255 * al),))
        text(d, (CX, 1300), "Yorumlara yaz  ·  Takip et", F("bold", 46), (255, 255, 255, int(235 * al)), stroke=4, stroke_fill=(0, 10, 12, 220))
    else:
        j = int(k[1:])
        cx, cy, R, p_in = stage_pos(t, j)
        ring_al = prog(t, a, a + 0.4) * (1 - prog(t, b - 0.45, b - 0.1))
        draw_moon_ring(d, ring_al, t)
        if j == 4:                                    # golden halo for #1
            hal = ease_io(prog(t, a + ARRIVE - 0.2, a + ARRIVE + 0.6)) * (1 - prog(t, b - 0.45, b))
            if hal > 0:
                glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
                rr = R * 1.25
                g.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=AMBER + (int(120 * hal),))
                img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(40)))
        draw_lineup(img, d, j, t)
        draw_body(img, j, cx, cy, R, t)
        d = ImageDraw.Draw(img)
        dim_al = card_alpha(t, j)[1]
        draw_dimension(d, DIA[j] * S / 2, DIA[j], dim_al)
        draw_header(d, t, j)
        draw_card(d, t, j)
    return img.convert("RGB")

# ------------------------------------------------------------------ audio
def build_audio():
    sr = 44100
    bed = ambient_bed(TOTAL, root=41.2, chord=(164.8, 196.0, 246.9), seed=29) * 0.95     # E minor, cold and wide
    for j in range(5):
        k, a, b = scenes[j + 1]
        add_sound(bed, a, whoosh(dur=ARRIVE + 0.2, seed=40 + j) * 0.8)
        add_sound(bed, a + ARRIVE - 0.05, ping(f=1046 if j < 4 else 784))
        add_sound(bed, a + ARRIVE + 0.1, pop() * 0.6)
        add_sound(bed, b - 0.45, whoosh(dur=0.45, seed=60 + j) * 0.4)
    k, a, b = scenes[-1]
    add_sound(bed, a + 0.1, ping(f=1318) * 0.7)
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        ts = [1.9, scenes[0][2] - 0.7]
        for j in (0, 2, 3, 4):
            k, a, b = scenes[j + 1]; ts.append(a + ARRIVE + 1.0)
        ts += [scenes[1][1] + 0.4, scenes[5][2] - 0.25, scenes[6][1] + 1.5]
        print(stills(frame, ts, OUT)); sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, round(TOTAL, 1), check(out, topic))
