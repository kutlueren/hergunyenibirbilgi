"""Özel video: 'Dünyanın en uzun 5 asma köprüsü' — gece, ışıklı tek bir asma köprü denizin üstünde.
Her maddede kuleler gerçek ölçekte birbirinden uzaklaşır, orta açıklık büyür; önceki açıklıklar
hayalet çizgi olarak kalır, altta futbol sahası ölçeği dolar. Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("dunyanin-en-uzun-5-asma-koprusu")
items = topic["maddeler"]
SPAN = [m["deger"] for m in items]                 # 1688 1700 1760 1991 2023
HOOK_SPAN = 1350                                   # neutral span shown during the hook
S = 0.38                                           # px per metre (horizontal, true scale)
CX = 500                                           # bridge centre (left of centre: right safe margin)
DY, WY = 960, 1000                                 # deck and water line
TOWER_H = 235                                      # tower height above deck (stylised)
TY = DY - TOWER_H
PITCH = 105                                        # football pitch length (m)

CYAN = (110, 225, 255)
CARD_BG = (8, 14, 38)

tl = Timeline(topic, OUT, extra={"hook": 0.6, "m4": 1.2})
scenes, TOTAL = tl.scenes, tl.total
GROW = 0.42                                        # share of an item scene spent stretching

def grow_end(j):
    k, a, b = scenes[j + 1]
    return a + 0.35 + (b - a) * GROW

def span_m(t):
    i, k, a, b = tl.at(t)
    if k == "hook":
        return HOOK_SPAN
    if k == "outro":
        return SPAN[-1]
    j = int(k[1:]); prev = HOOK_SPAN if j == 0 else SPAN[j - 1]
    return lerp(prev, SPAN[j], ease_io(prog(t, a + 0.35, grow_end(j))))

# ------------------------------------------------------------------ static background
def make_bg():
    ys = np.arange(H)[:, None]
    stops_y = np.array([0, 500, 900, WY])
    cols = np.array([(6, 8, 30), (18, 20, 70), (70, 40, 110), (150, 70, 120)], float)
    sky = np.stack([np.interp(ys[:, 0], stops_y, cols[:, c]) for c in range(3)], 1)
    wy = np.array([WY, 1200, H]); wc = np.array([(40, 30, 80), (12, 18, 50), (4, 8, 26)], float)
    water = np.stack([np.interp(ys[:, 0], wy, wc[:, c]) for c in range(3)], 1)
    col = np.where(ys < WY, sky, water)
    img = Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(img)
    r = np.random.default_rng(21)
    for _ in range(170):
        x, y, s = r.uniform(0, W), r.uniform(0, 820) ** 1.0, r.uniform(0.8, 2.4)
        a = int(255 * r.uniform(0.35, 1.0) * (1 - y / 900))
        d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 255, 255, a))
    # moon with halo
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
    g.ellipse([760, 470, 960, 670], fill=(255, 230, 200, 70))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(img)
    d.ellipse([820, 530, 900, 610], fill=(255, 240, 215, 255))
    d.ellipse([840, 545, 905, 600], fill=(240, 220, 200, 255))
    # distant hills on both shores
    hills = [(-50, WY), (60, WY - 70), (150, WY - 45), (260, WY - 90), (340, WY - 30), (420, WY)]
    d.polygon(hills, fill=(28, 18, 52, 255))
    hills2 = [(620, WY), (720, WY - 55), (830, WY - 100), (930, WY - 60), (1010, WY - 85), (1130, WY - 20), (1130, WY)]
    d.polygon(hills2, fill=(28, 18, 52, 255))
    for k in range(26):                              # tiny shore lights
        x = (k * 97 + 13) % W; y = WY - 4 - (k * 7) % 14
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 210, 140, 200))
    return img

BG = make_bg()
_rows = np.arange(H - WY)

# ------------------------------------------------------------------ bridge
def cable_y(x, L):
    q = (x - CX) / L
    return (DY - 14) + (TY + 6 - (DY - 14)) * q * q

def draw_bridge(d, L, t, glow=0.0, ghosts=()):
    xl, xr = CX - L, CX + L
    # ghosts of earlier spans
    for gL in ghosts:
        pts = [(x, cable_y(x, gL)) for x in np.linspace(CX - gL, CX + gL, 60)]
        d.line(pts, fill=CYAN + (70,), width=2)
        for gx in (CX - gL, CX + gL):
            for yy in range(int(TY), DY, 16):
                d.line([(gx, yy), (gx, yy + 8)], fill=CYAN + (90,), width=2)
    tc = (lerp(60, 230, glow), lerp(60, 60, glow), lerp(90, 50, glow))
    tower_col = tuple(int(c) for c in tc) + (255,)
    # side cables to anchorages
    for tx, ax in ((xl, xl - 230), (xr, xr + 230)):
        pts = [(lerp(tx, ax, q), lerp(TY + 6, DY - 6, q) + 40 * math.sin(math.pi * q) * 0.6) for q in np.linspace(0, 1, 20)]
        d.line(pts, fill=(200, 220, 240, 255), width=4)
        d.rectangle([ax - 16, DY - 18, ax + 16, DY + 6], fill=(40, 40, 70, 255))
    # main cable + hangers
    xs = np.linspace(xl, xr, 90)
    d.line([(x, cable_y(x, L)) for x in xs], fill=(220, 235, 250, 255), width=5)
    step = max(14, L / 30)
    x = xl + step
    while x < xr - 2:
        d.line([(x, cable_y(x, L)), (x, DY - 4)], fill=(170, 190, 220, 150), width=2)
        x += step
    # deck
    d.rectangle([-20, DY - 6, W + 20, DY + 10], fill=(30, 30, 55, 255))
    d.line([(-20, DY - 6), (W + 20, DY - 6)], fill=(255, 200, 120, 255), width=2)
    for k in range(0, W + 40, 34):                  # deck lamps
        d.ellipse([k - 3, DY - 12, k + 3, DY - 6], fill=(255, 215, 150, 255))
    # towers (in front of deck)
    for tx in (xl, xr):
        d.rectangle([tx - 10, TY, tx + 10, WY + 6], fill=tower_col)
        d.rectangle([tx - 14, TY - 6, tx + 14, TY + 8], fill=tower_col)
        for cy in (TY + 70, TY + 150):
            d.rectangle([tx - 14, cy, tx + 14, cy + 8], fill=tower_col)
        d.ellipse([tx - 5, TY - 18, tx + 5, TY - 8], fill=(255, 70, 70, 255) if int(t * 2) % 2 == 0 else (120, 30, 30, 255))
    # lights along the main cable (pulse running)
    for n_, q in enumerate(np.linspace(0, 1, 32)):
        x = lerp(xl, xr, q); y = cable_y(x, L)
        b = 0.55 + 0.45 * math.sin(t * 4 - n_ * 0.5)
        c = GOLD if glow > 0.5 else CYAN
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=c + (int(255 * b),))
    # cars
    for n_ in range(7):
        x = (t * 90 + n_ * 170) % (W + 200) - 100
        d.ellipse([x - 4, DY - 3, x + 4, DY + 3], fill=(255, 255, 230, 255))
        x2 = W + 100 - ((t * 75 + n_ * 190) % (W + 200))
        d.ellipse([x2 - 4, DY + 1, x2 + 4, DY + 7], fill=(255, 60, 60, 255))

def reflect(img, t):
    """Mirror the strip above the water into it, squashed, with rippling rows."""
    top = WY - 330
    strip = img.crop((0, top, W, WY)).transpose(Image.FLIP_TOP_BOTTOM)
    strip = strip.resize((W, 230)).filter(ImageFilter.GaussianBlur(2))
    a = np.asarray(strip).copy()
    n = a.shape[0]
    shift = (np.sin(np.arange(n) * 0.45 + t * 3) * (2 + np.arange(n) * 0.05)).astype(int)
    idx = (np.arange(W)[None, :] - shift[:, None]) % W
    a = a[np.arange(n)[:, None], idx]
    a[..., 3] = (a[..., 3] * np.linspace(0.45, 0.0, n)[:, None]).astype(np.uint8)
    img.alpha_composite(Image.fromarray(a, "RGBA"), (0, WY))

def draw_shimmer(d, t):
    for k in range(18):
        y = WY + 20 + k * 13 + 4 * math.sin(t * 1.3 + k)
        x = 850 + 40 * math.sin(k * 1.7 + t * 0.8)
        w = 30 + 50 * (1 - k / 18)
        d.line([(x - w, y), (x + w, y)], fill=(255, 230, 200, int(120 * (1 - k / 18))), width=3)

# ------------------------------------------------------------------ measurement + scale
def draw_dimension(d, L, value, al):
    if al <= 0: return
    y = TY - 60; xl, xr = CX - L, CX + L
    c = (255, 255, 255, int(220 * al))
    d.line([(xl, y), (xr, y)], fill=c, width=3)
    for x, s in ((xl, 1), (xr, -1)):
        d.line([(x, y - 18), (x, y + 18)], fill=c, width=3)
        d.polygon([(x, y), (x + 18 * s, y - 9), (x + 18 * s, y + 9)], fill=c)
    lbl = f"{num(int(round(value)))} m"
    f = F("black", 50); w = f.getlength(lbl)
    d.rounded_rectangle([CX - w / 2 - 22, y - 36, CX + w / 2 + 22, y + 36], 18, fill=CARD_BG + (int(235 * al),))
    text(d, (CX, y), lbl, f, GOLD + (int(255 * al),))

def draw_pitches(d, L, value, al):
    """A strip of football pitches at true scale under the bridge."""
    if al <= 0: return
    y0, h = 1100, 34
    pw = PITCH * S
    nfull = value / PITCH
    x = CX - L
    k = 0
    while k < nfull:
        w = pw * min(1, nfull - k)
        if w > 3:
            d.rectangle([x + 1, y0, x + w - 1, y0 + h], fill=(40, 150, 70, int(230 * al)))
        if w > pw * 0.6:
            d.rectangle([x + 3, y0 + 3, x + pw - 3, y0 + h - 3], outline=(240, 255, 240, int(200 * al)), width=1)
            d.line([(x + pw / 2, y0 + 3), (x + pw / 2, y0 + h - 3)], fill=(240, 255, 240, int(200 * al)), width=1)
        x += pw; k += 1
    text(d, (CX, y0 + h + 34), f"≈ {num(int(round(nfull)))} futbol sahası", F("bold", 38), (255, 255, 255, int(235 * al)),
         stroke=4, stroke_fill=(5, 8, 25, 220))

# ------------------------------------------------------------------ cards / text
def draw_card(d, t, j):
    k, a, b = scenes[j + 1]; m = items[j]
    ap = ease_out(prog(t, grow_end(j) - 0.2, grow_end(j) + 0.3)); out = prog(t, b - 0.35, b)
    al = ap * (1 - out)
    if al <= 0: return
    top = 1215 + 50 * (1 - ap)
    d.rounded_rectangle([60, top, 940, top + 310], 34, fill=CARD_BG + (int(225 * al),), outline=GOLD + (int(220 * al),), width=4)
    text(d, (150, top + 82), f"#{m['sira']}", F("black", 90), GOLD + (int(255 * al),))
    d.text((240, top + 56), m["ad"], font=fit_font("black", m["ad"], 670, 56), fill=(255, 255, 255, int(255 * al)), anchor="lm")
    d.text((240, top + 112), f"{num(SPAN[j])} m · {m['yer']}", font=fit_font("semi", f"{num(SPAN[j])} m · {m['yer']}", 670, 36),
           fill=(255, 220, 160, int(235 * al)), anchor="lm")
    for n_, line in enumerate(m["bilgi"]):
        d.text((110, top + 190 + n_ * 52), line, font=F("bold", 40), fill=(255, 255, 255, int(235 * al)), anchor="lm")

def draw_header(d, t, j):
    k, a, b = scenes[j + 1]
    ap = ease_back(prog(t, a, a + 0.5)); out = prog(t, b - 0.3, b); al = clamp(ap) * (1 - out)
    if al <= 0: return
    text(d, (CX, 300), "ORTA AÇIKLIK", F("bold", 40), (200, 225, 255, int(230 * al)), stroke=4, stroke_fill=(5, 8, 25, 200))
    text(d, (CX, 380 + 20 * (1 - ap)), f"{m_rank(j)}. SIRA", F("black", 76), (255, 255, 255, int(255 * al)), stroke=5, stroke_fill=(5, 8, 25, 210))

def m_rank(j): return items[j]["sira"]

FIREWORKS = [(260, 470, 0.0, (255, 70, 70)), (720, 440, 0.35, (255, 255, 255)), (480, 560, 0.7, GOLD),
             (850, 380, 1.15, (255, 70, 70)), (180, 380, 1.5, (255, 255, 255)), (600, 470, 1.9, GOLD)]

def draw_fireworks(d, t, t0, al):
    for x, y, dt, c in FIREWORKS:
        for rep in range(3):
            p = (t - t0 - dt - rep * 2.2) / 1.4
            if not 0 < p < 1: continue
            r = 30 + 150 * ease_out(p); fade = (1 - p) ** 1.5 * al
            for n_ in range(16):
                ang = n_ / 16 * 2 * math.pi
                x1, y1 = x + r * 0.7 * math.cos(ang), y + r * 0.7 * math.sin(ang) + 30 * p * p
                x2, y2 = x + r * math.cos(ang), y + r * math.sin(ang) + 40 * p * p
                d.line([(x1, y1), (x2, y2)], fill=c + (int(255 * fade),), width=4)

def frame(t):
    i, k, a, b = tl.at(t)
    img = BG.copy(); d = ImageDraw.Draw(img)
    if k == "outro": draw_fireworks(d, t, a - 4.0, 0.6)          # behind the bridge and all text
    elif k == "m4": draw_fireworks(d, t, grow_end(4), 1.0)
    L = span_m(t) * S / 2
    stage = -1 if k == "hook" else (5 if k == "outro" else int(k[1:]))
    ghosts = [SPAN[g] * S / 2 for g in range(min(stage, 5))] if stage >= 1 else []
    if stage == 4 or k == "outro":
        glow = 1.0 if k == "outro" else ease_io(prog(t, grow_end(4) - 0.3, grow_end(4) + 0.5))
    else:
        glow = 0.0
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    if k == "hook":   # the bridge draws itself in
        p = ease_io(prog(t, 0.2, 2.2))
        draw_bridge(ld, L, t)
        if p < 1:
            mask = Image.new("L", (W, H), 0)
            ImageDraw.Draw(mask).rectangle([0, 0, int(W * p), H], fill=255)
            lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), np.asarray(mask))))
    else:
        draw_bridge(ld, L, t, glow, ghosts)
    img.alpha_composite(lay)
    reflect(img, t)
    d = ImageDraw.Draw(img)
    draw_shimmer(d, t)
    if stage >= 0 and k != "outro":
        da = prog(t, a, a + 0.4) * (1 - prog(t, b - 0.3, b))
        draw_dimension(d, L, span_m(t), da)
        draw_pitches(d, L, span_m(t), da)
    if k == "hook":
        out = prog(t, b - 0.5, b)
        for n_, (s, f, col, y) in enumerate([("DÜNYANIN", F("black", 70), (255, 255, 255), 290), ("EN UZUN", F("black", 120), GOLD, 400),
                                              ("5 ASMA KÖPRÜSÜ", fit_font("black", "5 ASMA KÖPRÜSÜ", 800, 100), (255, 255, 255), 520)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX + 40, y - 60 * out + 30 * (1 - ap)), s, f, col + (int(255 * clamp(ap) * (1 - out)),), stroke=6, stroke_fill=(10, 8, 40, 220))
        hp = ease_out(prog(t, 1.2, 1.7)) * (1 - out)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX + 40, 1260 + n_ * 80), s, fit_font("bold", s, 820, 56), (255, 255, 255, int(255 * hp)), stroke=5, stroke_fill=(10, 8, 40, 230))
    elif k == "outro":
        ap = ease_back(prog(t, a + 0.1, a + 0.6)); al = clamp(ap)
        d.rounded_rectangle([90, 290, 910, 560], 40, fill=CARD_BG + (int(220 * al),), outline=GOLD + (int(200 * al),), width=4)
        text(d, (CX, 375 + 30 * (1 - ap)), topic["kapanis_ust"], fit_font("black", topic["kapanis_ust"], 760, 76), (255, 255, 255, int(255 * al)))
        text(d, (CX, 480 + 30 * (1 - ap)), topic["kapanis_vurgu"], fit_font("black", topic["kapanis_vurgu"], 760, 96), GOLD + (int(255 * al),))
        text(d, (CX, 1300), "Yorumlara yaz  ·  Takip et", F("bold", 46), (255, 255, 255, int(235 * al)), stroke=4, stroke_fill=(5, 8, 25, 220))
    else:
        j = int(k[1:])
        if j == 4:
            rp = ease_back(prog(t, grow_end(4), grow_end(4) + 0.5)); out = prog(t, b - 0.35, b); al = clamp(rp) * (1 - out)
            text(d, (CX, 300), "DÜNYA REKORU", F("black", 62), GOLD + (int(255 * al),), stroke=5, stroke_fill=(40, 10, 10, 220))
            text(d, (CX, 380), "1. SIRA", F("black", 76), (255, 255, 255, int(255 * al)), stroke=5, stroke_fill=(40, 10, 10, 220))
        else:
            draw_header(d, t, j)
        draw_card(d, t, j)
    return img.convert("RGB")

# ------------------------------------------------------------------ audio
def build_audio():
    sr = 44100
    bed = ambient_bed(TOTAL, root=49.0, chord=(196, 246.9, 293.7), seed=12) * 0.9   # G major, night calm
    n = len(bed)
    waves = np.convolve(np.random.default_rng(13).standard_normal(n), np.ones(200) / 200, mode="same")
    tt = np.arange(n) / sr
    bed += waves * 2.2 * (0.6 + 0.4 * np.sin(tt * 0.5))                              # soft sea
    for j in range(5):
        k, a, b = scenes[j + 1]
        add_sound(bed, a + 0.3, whoosh(dur=0.9, seed=20 + j) * 0.7)
        add_sound(bed, grow_end(j), ping(f=990 if j < 4 else 740))
        add_sound(bed, grow_end(j) - 0.1, pop() * 0.7)
    for x, y, dt, c in FIREWORKS:
        for rep in range(3):
            st = grow_end(4) + dt + rep * 2.2
            if st < scenes[5][2]:
                add_sound(bed, st, pop() * 0.5)
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        ts = [1.8, scenes[0][2] - 0.8, grow_end(0) + 0.8, grow_end(2) + 0.8, grow_end(3) + 0.8, grow_end(4) + 1.0, scenes[6][1] + 1.5]
        print(stills(frame, ts, OUT)); sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, round(TOTAL, 1), check(out, topic))
