"""Özel video: 'Güneş ışığının en geç ulaştığı 5 gezegen' — ışık yarışı ve kronometre.
Solda Güneş, sağda karanlıkta bekleyen gezegen; aralarında bir 'ışık dakikası' rayı. Her maddede Güneş'ten
bir foton fırlar, rayda iz bırakarak koşar; aşağıdaki büyük kronometrenin ibresi fotonla eşzamanlı döner
(60 dakikalık kadran, her tam tur dış halkada bir saat noktasını yakar). Foton varınca gezegen aydınlanır.
Ray her sahnede geri çekilir (ölçek küçülür): önceki gezegenler ve tanıdık ölçek Dünya (8,3 dk) Güneş'e
doğru sıkışır. Kartta "≈ X × Dünya'ya geliş süresi".
Renk dünyası: koyu petrol/deniz mavisi uzay, kehribar ışık, nane yeşili vurgu, #1 altın.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("gunes-isiginin-gezegenlere-ulasma-suresi")
items = topic["maddeler"]                     # smallest -> #1
N = len(items)
VAL = [m["deger"] for m in items]             # minutes
EARTH_MIN = 8.3

AMBER = (255, 184, 72)
LIGHT = (255, 236, 190)
MINT = (110, 240, 200)
WHITE = (255, 255, 255)
DIM = (160, 200, 205)
PANEL = (4, 22, 28)

RAIL_Y = 610
SUN_X, SUN_R = -70, 200
RAIL_X0 = SUN_X + SUN_R + 10                  # rail starts at the Sun's edge
PL_X = 852                                    # featured planet centre
DIAL_C, DIAL_R = (CX, 1015), 190

PCOL = [(205, 92, 58), (214, 176, 132), (226, 202, 146), (140, 222, 228), (64, 110, 235)]
PRAD = [44, 78, 60, 56, 56]

tl = Timeline(topic, OUT, extra={"hook": 0.5, "m0": 0.7, "m1": 0.6, "m2": 0.6, "m3": 0.7, "m4": 1.6})
scenes, TOTAL = tl.scenes, tl.total

LAUNCH = 0.55
TRAVEL = [1.6, 1.9, 2.1, 2.4, 3.0]

# ---------------------------------------------------------------- background
rng = np.random.default_rng(28)
def _bg():
    ys, xs = np.mgrid[0:H, 0:W * 2].astype(float)
    base = np.zeros((H, W * 2, 3), float)
    base[:] = (3, 14, 20)
    base += np.exp(-((ys - 600) / 700.0) ** 2)[..., None] * np.array([4, 22, 26])
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    for _ in range(1100):
        x, y = rng.uniform(0, W * 2), rng.uniform(0, H); r = rng.choice([0.8, 1.1, 1.5, 2.1], p=[.5, .3, .15, .05])
        a = int(rng.uniform(60, 220)); c = (210, 240, 240) if rng.uniform() < .85 else (255, 225, 180)
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (a,))
    return img
BG = _bg()

def _sun():
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for r, a in ((520, 16), (400, 26), (300, 42), (240, 70)):
        d.ellipse([SUN_X - r, RAIL_Y - r, SUN_X + r, RAIL_Y + r], fill=(255, 170, 60, a))
    lay = lay.filter(ImageFilter.GaussianBlur(45))
    d = ImageDraw.Draw(lay)
    d.ellipse([SUN_X - SUN_R, RAIL_Y - SUN_R, SUN_X + SUN_R, RAIL_Y + SUN_R], fill=(255, 196, 90, 255))
    core = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(core)
    cd.ellipse([SUN_X - SUN_R + 40, RAIL_Y - SUN_R + 40, SUN_X + SUN_R - 40, RAIL_Y + SUN_R - 40], fill=(255, 238, 190, 255))
    lay.alpha_composite(core.filter(ImageFilter.GaussianBlur(30)))
    return lay
SUN = _sun()

# ---------------------------------------------------------------- planets (shaded sprites, light from the left)
def make_planet(j, R):
    pad = int(R * 2.3) + 4; n = 2 * pad
    ys, xs = np.mgrid[0:n, 0:n].astype(float)
    x, y = (xs - pad) / R, (ys - pad) / R
    rho = np.sqrt(x * x + y * y)
    inside = np.clip((1 - rho) * R + 0.5, 0, 1)
    nz = np.sqrt(np.clip(1 - rho * rho, 0, 1))
    lam = np.clip(-0.85 * x - 0.2 * y + 0.5 * nz, 0, 1)
    r = np.random.default_rng(60 + j)
    col = np.zeros((n, n, 3)) + np.array(PCOL[j], float)
    if j == 0:      # Mars: dark patches + polar cap
        for _ in range(9):
            cx_, cy_, cr = r.uniform(-.7, .7), r.uniform(-.5, .6), r.uniform(.12, .3)
            col *= (1 - 0.3 * np.exp(-(((x - cx_) ** 2 + (y - cy_) ** 2) / cr ** 2)))[..., None]
        col = np.where((y < -0.82)[..., None], np.array([245, 235, 230.0]), col)
    elif j in (1, 2):   # bands
        amp = 0.22 if j == 1 else 0.10
        band = np.sin(y * (11 if j == 1 else 9) + 0.6 * np.sin(x * 3)) * amp
        col *= (1 + band)[..., None]
        if j == 1:
            col = np.where(((x - 0.3) ** 2 / .05 + (y - 0.35) ** 2 / .012 < 1)[..., None], np.array([200, 110, 80.0]), col)
    elif j == 4:
        col *= (1 + 0.08 * np.sin(y * 8))[..., None]
        col = np.where(((x + 0.15) ** 2 / .04 + (y + 0.2) ** 2 / .012 < 1)[..., None], np.array([30, 50, 140.0]), col)
    shade = 0.12 + 0.95 * lam
    rgb = np.clip(col * shade[..., None], 0, 255)
    a = (inside * 255).astype(np.uint8)
    spr = Image.fromarray(np.dstack([rgb.astype(np.uint8), a]), "RGBA")
    if j == 2:      # Saturn rings: back half behind, front half in front
        back = Image.new("RGBA", (n, n), (0, 0, 0, 0)); bd = ImageDraw.Draw(back)
        front = Image.new("RGBA", (n, n), (0, 0, 0, 0)); fd = ImageDraw.Draw(front)
        for k, (rr, w, c) in enumerate(((2.15, 10, (200, 180, 140)), (1.85, 12, (230, 210, 165)), (1.5, 9, (190, 170, 130)))):
            box = [pad - rr * R, pad - rr * R * 0.28, pad + rr * R, pad + rr * R * 0.28]
            bd.arc(box, 180, 360, fill=c + (230,), width=w)
            fd.arc(box, 0, 180, fill=c + (240,), width=w)
        out = back; out.alpha_composite(spr); out.alpha_composite(front)
        spr = out
    return spr

PLANETS = [make_planet(j, PRAD[j]) for j in range(N)]

def paste_scaled(img, spr, cx, cy, sc, alpha=1.0, bright=1.0):
    if sc <= 0.01 or alpha <= 0: return
    w = max(2, int(spr.width * sc)); h = max(2, int(spr.height * sc))
    s = spr.resize((w, h), Image.LANCZOS) if abs(sc - 1) > 1e-3 else spr.copy()
    if bright < 1:
        rgb = s.convert("RGB").point(lambda v: int(v * bright)); s2 = rgb.convert("RGBA"); s2.putalpha(s.getchannel("A")); s = s2
    if alpha < 1:
        s.putalpha(s.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(s, (int(cx - w / 2), int(cy - h / 2)))

# ---------------------------------------------------------------- helpers
def fmt_time(m, digits=1):
    if m < 59.95:
        return f"{num(round(m, digits))} dk" if digits else f"{int(m)} dk"
    h = int(m // 60); mm = int(round(m - 60 * h))
    if mm == 60: h, mm = h + 1, 0
    return f"{h} sa {mm} dk"

def scale_at(t):
    """minutes -> px along the rail; changes at the start of each item scene."""
    span = PL_X - RAIL_X0
    cur = VAL[0]
    for j in range(N):
        a = scenes[j + 1][1]
        if t >= a - 0.2:
            prev = VAL[j - 1] if j else 18.0
            cur = lerp(prev, VAL[j], ease_io(prog(t, a - 0.2, a + 0.5)))
    if t < scenes[1][1] - 0.2: cur = 18.0
    return span / cur

def rail_x(minutes, t):
    return RAIL_X0 + minutes * scale_at(t)

def photon_p(t, j):
    a = scenes[j + 1][1]
    return ease_io(prog(t, a + LAUNCH, a + LAUNCH + TRAVEL[j]))

def draw_rail(img, d, t, j_now, al):
    if al <= 0: return d
    s = scale_at(t)
    d.line([(RAIL_X0, RAIL_Y), (PL_X, RAIL_Y)], fill=DIM + (int(70 * al),), width=3)
    # minute ticks: choose a step so ticks are >= 40 px apart
    for step in (1, 5, 10, 30, 60):
        if step * s >= 40: break
    m = step
    while RAIL_X0 + m * s < PL_X - 20:
        x = RAIL_X0 + m * s
        big = (m % (step * 5) == 0)
        d.line([(x, RAIL_Y - (10 if big else 6)), (x, RAIL_Y + (10 if big else 6))], fill=DIM + (int((110 if big else 70) * al),), width=2)
        m += step
    # Earth marker (familiar scale)
    ex = RAIL_X0 + EARTH_MIN * s
    d.ellipse([ex - 9, RAIL_Y - 9, ex + 9, RAIL_Y + 9], fill=(80, 160, 255, int(255 * al)))
    lx = max(ex, 205)
    text(d, (lx, RAIL_Y + 52), "Dünya", F("bold", 34), (140, 200, 255, int(245 * al)), stroke=3, stroke_fill=(0, 0, 0, 200))
    text(d, (lx, RAIL_Y + 90), "8,3 dk", F("semi", 34), DIM + (int(230 * al),), stroke=3, stroke_fill=(0, 0, 0, 200))
    # earlier planets as small dots with labels above (skip a label if crowded)
    last_lab = ex - 999
    labs = []
    for q in range(j_now):
        x = RAIL_X0 + VAL[q] * s
        if x > PL_X - 60: continue
        sc = 0.32 if q != 2 else 0.22
        paste_scaled(img, PLANETS[q], x, RAIL_Y, sc, alpha=al)
        labs.append((x, q))
    d = ImageDraw.Draw(img)
    for x, q in reversed(labs):
        if abs(x - last_lab) < 150 or x < RAIL_X0 + 70: continue
        text(d, (x, RAIL_Y - 66), items[q]["ad"], F("bold", 34), WHITE + (int(235 * al),), stroke=3, stroke_fill=(0, 0, 0, 200))
        last_lab = x
    return d

def draw_photon(img, t, j, gold):
    p = photon_p(t, j)
    a = scenes[j + 1][1]
    if t < a + LAUNCH or p <= 0: return
    x = rail_x(VAL[j] * p, t)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    # trail
    x0 = RAIL_X0
    steps = 40
    for k in range(steps):
        xa = lerp(x0, x, k / steps); xb = lerp(x0, x, (k + 1) / steps)
        al = int(40 + 170 * (k / steps) ** 2)
        d.line([(xa, RAIL_Y), (xb, RAIL_Y)], fill=(GOLD if gold else AMBER) + (al,), width=8)
    glow = lay.copy()
    gd = ImageDraw.Draw(glow)
    if p < 1:
        gd.ellipse([x - 34, RAIL_Y - 34, x + 34, RAIL_Y + 34], fill=(255, 210, 120, 200))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(10)))
    img.alpha_composite(lay)
    if p < 1:
        d2 = ImageDraw.Draw(img)
        d2.ellipse([x - 12, RAIL_Y - 12, x + 12, RAIL_Y + 12], fill=LIGHT + (255,))

def dial(img, d, t, minutes, col, al, label=None, qmark=False):
    if al <= 0: return d
    cx, cy = DIAL_C; R = DIAL_R
    d.ellipse([cx - R - 18, cy - R - 18, cx + R + 18, cy + R + 18], fill=PANEL + (int(235 * al),), outline=DIM + (int(120 * al),), width=4)
    for k in range(60):
        ang = math.radians(k * 6 - 90); big = k % 5 == 0
        r0 = R - (26 if big else 14)
        d.line([(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)), (cx + (R - 4) * math.cos(ang), cy + (R - 4) * math.sin(ang))],
               fill=DIM + (int((220 if big else 110) * al),), width=4 if big else 2)
    for k, s in ((0, "60"), (15, "15"), (30, "30"), (45, "45")):
        ang = math.radians(k * 6 - 90); r0 = R - 54
        text(d, (cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)), s, F("semi", 28), DIM + (int(200 * al),))
    # hour dots around the dial (one per full turn)
    full = int(minutes // 60)
    for h in range(5):
        ang = math.radians(-90 + (h - 2) * 14)
        px, py = cx + (R + 44) * math.cos(ang), cy + (R + 44) * math.sin(ang)
        on = h < full
        d.ellipse([px - 11, py - 11, px + 11, py + 11], fill=(col if on else (40, 70, 76)) + (int(255 * al),))
    if full:
        text(d, (cx, cy - R - 96), f"{full} saat", F("bold", 34), col + (int(240 * al),), stroke=3, stroke_fill=(0, 0, 0, 200))
    # swept arc of the current turn
    frac = (minutes % 60) / 60
    if minutes > 0:
        if full: d.arc([cx - R + 8, cy - R + 8, cx + R - 8, cy + R - 8], 0, 360, fill=col + (int(60 * al),), width=10)
        d.arc([cx - R + 8, cy - R + 8, cx + R - 8, cy + R - 8], -90, -90 + 360 * frac, fill=col + (int(230 * al),), width=10)
    ang = math.radians(-90 + 360 * frac)
    d.line([(cx, cy), (cx + (R - 34) * math.cos(ang), cy + (R - 34) * math.sin(ang))], fill=WHITE + (int(255 * al),), width=7)
    d.ellipse([cx - 13, cy - 13, cx + 13, cy + 13], fill=col + (int(255 * al),))
    if qmark:
        text(d, (cx, cy + 70), "?", F("black", 76), col + (int(255 * al),), stroke=4, stroke_fill=(0, 0, 0, 200))
    else:
        s = fmt_time(minutes)
        d.rounded_rectangle([cx - 165, cy + 36, cx + 165, cy + 112], 22, fill=PANEL + (int(235 * al),))
        text(d, (cx, cy + 74), s, fit_font("black", s, 300, 58), WHITE + (int(255 * al),), stroke=4, stroke_fill=(0, 0, 0, 210))
    if label:
        text(d, (cx, cy + R + 52), label, F("semi", 34), DIM + (int(230 * al),))
    return d

def header(d, al):
    if al <= 0: return
    s = "GÜNEŞ IŞIĞI KAÇ DAKİKADA VARIYOR?"
    text(d, (CX, 262), s, fit_font("black", s, 800, 46), WHITE + (int(240 * al),), stroke=4, stroke_fill=(0, 0, 0, 200))

def draw_card(d, t, j, a, b):
    m = items[j]
    ap = ease_out(prog(t, a + 0.7, a + 1.15)); out = prog(t, b - 0.4, b)
    al = ap * (1 - out)
    if al <= 0: return
    top = 1262 + 50 * (1 - ap)
    acc = GOLD if j == N - 1 else MINT
    d.rounded_rectangle([110, top, 970, top + 270], 32, fill=PANEL + (int(232 * al),), outline=acc + (int(230 * al),), width=4)
    text(d, (196, top + 74), f"#{N - j}", F("black", 84), acc + (int(255 * al),))
    d.text((286, top + 52), m["ad"], font=fit_font("black", m["ad"], 360, 56), fill=WHITE + (int(255 * al),), anchor="lm")
    ratio = m["deger"] / EARTH_MIN
    d.text((940, top + 52), f"≈ {num(round(ratio, 1))} × Dünya", font=F("bold", 36), fill=acc + (int(240 * al),), anchor="rm")
    d.text((286, top + 106), f"{m['yer']} · {num(m['deger'])} dakika", font=F("semi", 36), fill=DIM + (int(240 * al),), anchor="lm")
    for k, line in enumerate(m["bilgi"]):
        text(d, (CX, top + 172 + k * 50), line, F("bold", 40), WHITE + (int(245 * al),))

def bg_at(t):
    # stars drift left, faster while a photon is travelling
    x = 12 * t
    for j in range(N):
        a = scenes[j + 1][1]
        x += 160 * ease_io(prog(t, a + LAUNCH, a + LAUNCH + TRAVEL[j]))
    off = int(x) % W
    return BG.crop((off, 0, off + W, H)).copy()

# ---------------------------------------------------------------- frame
def frame(t):
    i, k, a, b = tl.at(t)
    img = bg_at(t)
    pulse = 1 + 0.015 * math.sin(t * 2.2)
    img.alpha_composite(SUN)
    d = ImageDraw.Draw(img)

    if k == "hook":
        out = prog(t, b - 0.5, b)
        # photons streaming out of the Sun along the rail
        for q in range(4):
            ph = ((t * 0.55) + q / 4) % 1.0
            x = lerp(RAIL_X0, 1100, ph)
            al = (1 - out) * math.sin(math.pi * ph)
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            ld.line([(x - 160, RAIL_Y), (x, RAIL_Y)], fill=AMBER + (int(170 * al),), width=8)
            ld.ellipse([x - 26, RAIL_Y - 26, x + 26, RAIL_Y + 26], fill=(255, 210, 120, int(200 * al)))
            img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(5)))
        d = ImageDraw.Draw(img)
        spin = 60 * ((t * 0.9) % 1.0) + 240 * 0  # free-running hand
        d = dial(img, d, t, spin, AMBER, ease_out(prog(t, 0.6, 1.1)) * (1 - out), qmark=True)
        for n_, (s, sz, col, y) in enumerate([(topic["baslik"][0], 80, WHITE, 300),
                                               (topic["baslik"][1], 100, AMBER, 405),
                                               (topic["baslik"][2], 108, WHITE, 515)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 60 * out + 30 * (1 - ap)), s, fit_font("black", s, 860, sz), col + (int(255 * clamp(ap) * (1 - out)),),
                 stroke=7, stroke_fill=(0, 0, 0, 215))
        hp = ease_out(prog(t, 1.0, 1.5)) * (1 - out)
        d.rounded_rectangle([120, 1290, 960, 1500], 34, fill=PANEL + (int(232 * hp),), outline=AMBER + (int(220 * hp),), width=4)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1353 + n_ * 84), s, fit_font("bold", s, 780, 50), WHITE + (int(255 * hp),))
        return img.convert("RGB")

    if k == "outro":
        ap = ease_out(prog(t, a + 0.3, a + 1.2))
        # final rail: every planet at its true light-time position
        span = PL_X - RAIL_X0; s = span / VAL[-1]
        d.line([(RAIL_X0, RAIL_Y), (PL_X, RAIL_Y)], fill=AMBER + (int(150 * ap),), width=5)
        ex = RAIL_X0 + EARTH_MIN * s
        d.ellipse([ex - 8, RAIL_Y - 8, ex + 8, RAIL_Y + 8], fill=(80, 160, 255, int(255 * ap)))
        for j in range(N):
            x = RAIL_X0 + VAL[j] * s
            p = ease_back(prog(t, a + 0.3 + j * 0.15, a + 0.9 + j * 0.15))
            sc = (0.42 if j != 2 else 0.3) * clamp(p)
            paste_scaled(img, PLANETS[j], x, RAIL_Y, sc, alpha=clamp(p))
        d = ImageDraw.Draw(img)
        # legend list under the rail
        for j in range(N):
            y = 760 + j * 62
            p = clamp(ease_out(prog(t, a + 0.5 + j * 0.12, a + 1.0 + j * 0.12)))
            c = GOLD if j == N - 1 else WHITE
            d.text((300, y), items[j]["ad"], font=F("bold", 40), fill=c + (int(255 * p),), anchor="lm")
            d.text((780, y), fmt_time(VAL[j]), font=F("black", 40), fill=c + (int(255 * p),), anchor="rm")
        bp = ease_back(prog(t, a + 0.1, a + 0.6)); bal = clamp(bp)
        d.rounded_rectangle([130, 260, 950, 490], 40, fill=PANEL + (int(232 * bal),), outline=MINT + (int(220 * bal),), width=4)
        text(d, (CX, 330 + 30 * (1 - bp)), topic["kapanis_ust"], F("black", 74), WHITE + (int(255 * bal),))
        text(d, (CX, 425 + 30 * (1 - bp)), topic["kapanis_vurgu"], F("black", 78), GOLD + (int(255 * bal),))
        d.rounded_rectangle([170, 1370, 910, 1470], 30, fill=MINT + (int(230 * bal),))
        text(d, (CX, 1420), "Yorumlara yaz  ·  Takip et", F("bold", 44), PANEL + (int(255 * bal),))
        return img.convert("RGB")

    j = int(k[1:])
    gold = j == N - 1
    col = GOLD if gold else AMBER
    first = scenes[1][1]
    hal = ease_out(prog(t, first - 0.1, first + 0.4))
    if gold: hal *= 1 - ease_out(prog(t, a + LAUNCH + TRAVEL[j] + 0.2, a + LAUNCH + TRAVEL[j] + 0.6))
    header(d, hal)
    d = draw_rail(img, d, t, j, ease_out(prog(t, first, first + 0.5)))

    # featured planet: slides in dark, lights up when the photon arrives
    ip = ease_out(prog(t, a - 0.1, a + 0.6)); outp = ease_io(prog(t, b - 0.35, b))
    p = photon_p(t, j)
    arrive = a + LAUNCH + TRAVEL[j]
    lit = 0.22 + 0.78 * ease_out(prog(t, arrive - 0.1, arrive + 0.4))
    px = lerp(PL_X + 240, PL_X, ip); py = RAIL_Y + 4 * math.sin(t * 1.4)
    sc = 1.0
    if not gold and outp > 0:   # shrink onto its place on the next (zoomed-out) rail
        nxt = RAIL_X0 + VAL[j] * (PL_X - RAIL_X0) / VAL[j + 1]
        px = lerp(px, nxt, outp); sc = lerp(1.0, 0.32 if j != 2 else 0.22, outp)
    if lit > 0.5:
        gl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
        R = PRAD[j] * sc + 40
        gd.ellipse([px - R, py - R, px + R, py + R], fill=(GOLD if gold else LIGHT) + (int(70 * (lit - 0.5) * 2),))
        img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(30)))
    draw_photon(img, t, j, gold)
    paste_scaled(img, PLANETS[j], px, py, sc * ip if ip < 1 else sc, alpha=ip, bright=lit)
    d = ImageDraw.Draw(img)

    # time readout on the dial follows the photon
    mins = VAL[j] * p
    lab = None
    d = dial(img, d, t, mins, col, ease_out(prog(t, first, first + 0.5)) * (1 - 0.0), label=lab)

    if gold:
        ban = ease_back(prog(t, arrive + 0.3, arrive + 0.8)); bal = clamp(ban)
        if bal > 0:
            d.rounded_rectangle([130, 232, 950, 412], 34, fill=PANEL + (int(232 * bal),), outline=GOLD + (int(230 * bal),), width=4)
            text(d, (CX, 290 + 20 * (1 - ban)), "GÜNEŞ'TEN EN UZAK GEZEGEN", F("black", 50), GOLD + (int(255 * bal),))
            text(d, (CX, 360 + 20 * (1 - ban)), "Işık 4,5 milyar km yol alıyor", F("bold", 40), WHITE + (int(255 * bal),))
        sp = prog(t, arrive, arrive + 2.0)
        if 0 < sp < 1:
            rr_ = np.random.default_rng(9)
            for q in range(22):
                ang = rr_.uniform(0, 2 * math.pi); dd = rr_.uniform(1.3, 2.1) * PRAD[j]
                ph = clamp(sp * 2.2 - q / 22)
                if 0 < ph < 1:
                    s_ = 12 * math.sin(math.pi * ph); qx, qy = px + dd * math.cos(ang), py + dd * math.sin(ang)
                    d.polygon([(qx, qy - s_), (qx + s_ * .3, qy), (qx, qy + s_), (qx - s_ * .3, qy)], fill=(255, 245, 210, 230))
                    d.polygon([(qx - s_, qy), (qx, qy - s_ * .3), (qx + s_, qy), (qx, qy + s_ * .3)], fill=(255, 245, 210, 230))

    draw_card(d, t, j, a, b)
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def tick(sr=44100, f=2400):
    x = np.arange(int(0.03 * sr)) / sr
    return 0.07 * np.sin(2 * np.pi * f * x) * np.exp(-x / 0.006)

def build_audio():
    bed = soft_music(TOTAL, bpm=78)
    amb = ambient_bed(TOTAL, root=49.0, chord=(196.0, 246.9, 293.7)); n = min(len(bed), len(amb))
    bed[:n] += 0.3 * amb[:n]
    for j in range(N):
        _, a, b = scenes[j + 1]
        add_sound(bed, max(0, a - 0.2), pop())
        add_sound(bed, a + LAUNCH - 0.1, whoosh(dur=TRAVEL[j] * 0.8, seed=5 + j) * 0.8)
        tt = a + LAUNCH
        while tt < a + LAUNCH + TRAVEL[j]:
            add_sound(bed, tt, tick()); tt += 0.125
        add_sound(bed, a + LAUNCH + TRAVEL[j], ping(f=1180 if j < N - 1 else 1480))
    add_sound(bed, scenes[-1][1] - 0.3, whoosh(seed=9))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        sc_ = scenes
        print(stills(frame, [1.8, sc_[1][1] + 1.4, sc_[2][1] + 3.0, sc_[3][2] - 0.2, sc_[4][1] + 3.6,
                             sc_[5][1] + 4.6, sc_[6][1] + 1.6], OUT))
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
