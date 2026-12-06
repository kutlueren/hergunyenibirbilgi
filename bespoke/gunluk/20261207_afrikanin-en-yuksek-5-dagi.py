"""Özel video: 'Afrika'nın en yüksek 5 dağı' — savanadan kalkan bir sıcak hava balonu,
bulut denizini geçip zirvelere yükseliyor. Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("afrikanin-en-yuksek-5-dagi")
items = topic["maddeler"]
ALT = [m["deger"] for m in items]                  # 4844 4890 5109 5199 5895
BREAK, LOW_S, HIGH_S = 4500, 0.244, 1.6            # broken axis: 0-4500 m compressed, above it 1.6 px/m
ANCHOR = 980                                       # screen y of the balloon envelope centre
CLOUD_LO, CLOUD_HI = 3000, 4400

def Y(alt):                                        # altitude -> world pixels (up)
    return alt * LOW_S if alt <= BREAK else BREAK * LOW_S + (alt - BREAK) * HIGH_S

def sy(alt, cam):
    return ANCHOR - (Y(alt) - Y(cam))

tl = Timeline(topic, OUT, extra={"hook": 0.7, "m4": 1.1})
scenes, TOTAL = tl.scenes, tl.total
CLIMB = [0.60, 0.55, 0.55, 0.55, 0.48]             # share of each item scene spent climbing

def arrive(j):
    k, a, b = scenes[j + 1]
    return a + (b - a) * CLIMB[j]

def cam_alt(t):
    i, k, a, b = tl.at(t)
    if k == "hook":
        p = prog(t, a, b)
        return lerp(880, 3300, ease_io(prog(p, 0.3, 1.0)) ** 1.6)
    if k == "outro":
        return ALT[-1] + 60 + 8 * math.sin(t * 1.2)
    j = int(k[1:]); prev = 3300 if j == 0 else ALT[j - 1]
    p = ease_io(prog(t, a, arrive(j)))
    return lerp(prev, ALT[j] + (60 if j == 4 else 0), p) + 6 * math.sin(t * 1.1) * prog(t, arrive(j), arrive(j) + 0.6)

def climb_rate(t):
    return (Y(cam_alt(t + 1 / FPS)) - Y(cam_alt(t))) * FPS        # px/s

# ------------------------------------------------------------------ sky
STOPS = [(-800, (255, 170, 110)), (0, (255, 160, 105)), (1500, (250, 185, 150)), (3000, (175, 190, 225)),
         (4500, (95, 145, 215)), (5200, (45, 85, 170)), (6200, (14, 26, 70))]
_sd = np.array([Y(s[0]) for s in STOPS]); _sc = np.array([s[1] for s in STOPS], float)

def sky(cam):
    ys = np.arange(H)
    wy = Y(cam) + (ANCHOR - ys)                     # world px of each screen row
    col = np.stack([np.interp(wy, _sd, _sc[:, c]) for c in range(3)], 1)
    return Image.fromarray(np.repeat(col[:, None, :], W, 1).astype(np.uint8), "RGB").convert("RGBA")

rng = np.random.default_rng(11)
STARS = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1, 2.6), rng.uniform(0, 6)) for _ in range(140)]

def draw_stars(d, cam, t):
    a = clamp((cam - 5000) / 700)
    if a <= 0: return
    for x, y, r, ph in STARS:
        tw = 0.6 + 0.4 * math.sin(t * 2 + ph)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, int(200 * a * tw)))

def draw_sun(d, cam):
    cy = sy(-200, cam) - 260 + (Y(cam) * 0.85)      # rises slowly with us (parallax)
    cy = max(cy, 380)
    for r, al in ((240, 30), (170, 55), (115, 255)):
        d.ellipse([200 - r, cy - r, 200 + r, cy + r], fill=(255, 225, 150, al))

# ------------------------------------------------------------------ savanna
def acacia(d, x, base, s, col):
    d.line([(x, base), (x + 6 * s, base - 70 * s)], fill=col, width=int(9 * s))
    d.line([(x + 6 * s, base - 60 * s), (x - 40 * s, base - 95 * s)], fill=col, width=int(6 * s))
    d.line([(x + 6 * s, base - 62 * s), (x + 48 * s, base - 92 * s)], fill=col, width=int(6 * s))
    d.ellipse([x - 110 * s, base - 125 * s, x + 120 * s, base - 82 * s], fill=col)

def giraffe(d, x, base, s, col, ph):
    step = 6 * s * math.sin(ph)
    for lx, o in ((x - 18 * s, step), (x - 6 * s, -step), (x + 22 * s, -step), (x + 34 * s, step)):
        d.line([(lx, base), (lx + o, base - 50 * s)], fill=col, width=int(6 * s))
    d.ellipse([x - 26 * s, base - 78 * s, x + 44 * s, base - 44 * s], fill=col)
    d.line([(x + 34 * s, base - 70 * s), (x + 62 * s, base - 150 * s)], fill=col, width=int(10 * s))
    d.ellipse([x + 52 * s, base - 164 * s, x + 84 * s, base - 146 * s], fill=col)

def draw_savanna(d, cam, t):
    g = sy(0, cam)
    if g >= H - 1: return
    d.rectangle([0, g, W, H], fill=(196, 140, 62, 255))
    for k in range(40):                              # grass strokes
        x = (k * 61) % W; h = 18 + (k * 37) % 22
        d.line([(x, g + 4), (x + 5, g - h)], fill=(150, 100, 40, 255), width=4)
    sil = (70, 40, 30, 255)
    acacia(d, 170, g + 2, 1.25, sil); acacia(d, 900, g + 2, 0.9, sil)
    gx = 560 + (t * 22) % 500 - 250
    giraffe(d, gx, g + 2, 1.0, sil, t * 5); giraffe(d, gx + 120, g + 2, 0.75, sil, t * 5 + 1.3)

# ------------------------------------------------------------------ clouds
CLOUDS = [(rng.uniform(-150, W + 150), rng.uniform(CLOUD_LO, CLOUD_HI), rng.uniform(90, 190), rng.uniform(0.5, 1.2)) for _ in range(46)]

def draw_cloudsea(img, cam, t):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for x, alt, r, sp in CLOUDS:
        y = sy(alt, cam)
        if y < -r or y > H + r: continue
        xx = (x + t * 14 * sp) % (W + 400) - 200
        d.ellipse([xx - r * 1.6, y - r * 0.7, xx + r * 1.6, y + r * 0.7], fill=(255, 250, 248, 225))
    # flat top of the cloud sea seen from above
    top = sy(CLOUD_HI, cam)
    if top < H:
        pts = [(x, top + 16 * math.sin(x / 80 + t * 0.6) + 10 * math.sin(x / 37)) for x in range(-20, W + 40, 30)]
        bot = min(H + 10, sy(CLOUD_LO, cam))
        if bot > top:
            d.polygon(pts + [(W + 40, bot), (-20, bot)], fill=(255, 248, 244, 235))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(6)))

def mist(img, cam):
    a = math.sin(math.pi * clamp((cam - CLOUD_LO) / (CLOUD_HI + 150 - CLOUD_LO))) * 0.75
    if a > 0.02:
        img.alpha_composite(Image.new("RGBA", (W, H), (255, 250, 248, int(255 * a))))

# ------------------------------------------------------------------ mountains
PEAK_X = [250, 830, 420, 800, 540]
SHADE = [(92, 82, 104), (80, 72, 98), (70, 64, 92), (60, 56, 86), (52, 48, 78)]
def ridge(seed, n=40):
    r = np.random.default_rng(seed)
    return [(r.uniform(-1, 1), r.uniform(-1, 1)) for _ in range(n)]
RIDGES = [ridge(100 + j) for j in range(5)]

def draw_mountain(d, j, cam, t, alpha=1.0):
    px, top = PEAK_X[j], sy(ALT[j], cam)
    if top > H + 20: return
    kili = j == 4
    slope, plateau = (1.75, 150) if kili else (0.95 if j != 3 else 0.7, 0)
    left, right = [], []
    for k, (n1, n2) in enumerate(RIDGES[j]):
        dy = (k + 1) * 60
        w = dy * slope + plateau
        left.append((px - w + n1 * 26, top + dy)); right.append((px + w + n2 * 26, top + dy))
        if top + dy > H + 60: break
    summit = [(px - plateau, top + (10 if kili else 0)), (px - plateau * 0.4, top - 4), (px + plateau * 0.5, top), (px + plateau, top + 12)] if kili else [(px, top)]
    base = sh = SHADE[j]
    a = int(255 * alpha)
    d.polygon(summit + right + left[::-1], fill=base + (a,))
    # shaded right half for depth
    d.polygon([summit[-1]] + right + [(px + (plateau * 0.5 if kili else 0), right[-1][1])], fill=tuple(int(c * 0.78) for c in sh) + (a,))
    if j >= 2:                                    # snow / glaciers
        cap = 150 if kili else (95 if j == 2 else 70)
        sl = [(x, y) for x, y in left if y < top + cap]
        sr = [(x, y) for x, y in right if y < top + cap]
        jag = [(lerp(sl[-1][0], sr[-1][0], q), top + cap * (0.75 + 0.25 * math.sin(q * 17 + j))) for q in np.linspace(0, 1, 9)]
        d.polygon(summit + sr + jag[::-1] + sl[::-1], fill=(245, 248, 255, a))

def draw_flag(d, j, cam, t, al):
    px, top = PEAK_X[j], sy(ALT[j], cam)
    if top < -80 or top > H + 80 or al <= 0: return
    d.line([(px, top), (px, top - 64)], fill=(250, 250, 250, int(255 * al)), width=5)
    wave_ = [(px, top - 64), (px + 46, top - 58 + 6 * math.sin(t * 6)), (px, top - 42)]
    d.polygon(wave_, fill=GOLD + (int(255 * al),))
    # small rank badge next to the flag (the card carries name + altitude)
    f = F("black", 34); txt = f"#{5 - j}"
    d.rounded_rectangle([px + 52, top - 84, px + 122, top - 40], 12, fill=GOLD + (int(240 * al),))
    d.text((px + 87, top - 62), txt, font=f, fill=(20, 20, 30, int(255 * al)), anchor="mm")


def draw_ref(d, cam, t):
    # Türkiye's highest summit as a reference line
    y = sy(5137, cam)
    if -40 < y < H + 40 and cam > 4500:
        for x in range(140, 960, 40):
            d.line([(x, y), (x + 20, y)], fill=(255, 120, 120, 200), width=3)
        if balloon_x(t) > W / 2:      # keep the label on the side away from the balloon
            d.text((140, y - 10), "Ağrı Dağı · 5.137 m", font=F("bold", 28), fill=(255, 170, 170, 230), anchor="lb")
        else:
            d.text((950, y - 10), "Ağrı Dağı · 5.137 m", font=F("bold", 28), fill=(255, 170, 170, 230), anchor="rb")

def draw_ruler(d, cam):
    d.line([(70, 0), (70, H)], fill=(255, 255, 255, 70), width=2)
    marks = [(m, m % 1000 == 0) for m in range(0, BREAK, 500)] + [(m, m % 200 == 0) for m in range(BREAK, 6400, 100)]
    for m, big in marks:
        y = sy(m, cam)
        if not -20 < y < H + 20: continue
        d.line([(70, y), (70 + (34 if big else 16), y)], fill=(255, 255, 255, 180 if big else 90), width=3 if big else 2)
        if big and m > 0:
            d.text((112, y), num(m), font=F("semi", 30), fill=(255, 255, 255, 170), anchor="lm")
    yb = sy(BREAK - 60, cam)                       # broken-axis zigzag (scale changes here)
    if -20 < yb < H + 20:
        d.line([(56, yb + 10), (84, yb - 2), (56, yb - 14), (84, yb - 26)], fill=(255, 255, 255, 200), width=4)

def draw_readout(d, cam, a):
    if a <= 0: return
    d.rounded_rectangle([690, 150, 1010, 262], 26, fill=(10, 14, 40, int(140 * a)))
    text(d, (850, 186), "YÜKSEKLİK", F("bold", 26), (255, 255, 255, int(180 * a)))
    text(d, (850, 228), f"{num(int(round(max(0, cam))))} m", F("black", 50), GOLD + (int(255 * a),))

# ------------------------------------------------------------------ balloon
def balloon_x(t):
    i, k, a, b = tl.at(t)
    if k in ("hook", "outro"): return 560 if k == "hook" else 780
    j = int(k[1:]); target = 790 if PEAK_X[j] < W / 2 else 290
    if j == 4: target = 820
    prev = 560 if j == 0 else (790 if PEAK_X[j - 1] < W / 2 else 290)
    return lerp(prev, target, ease_io(prog(t, a, a + 1.4)))

def draw_balloon(img, t, cam):
    x = balloon_x(t); y = ANCHOR + 8 * math.sin(t * 1.6)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    R = 112
    cols = [(232, 72, 52), (255, 196, 60), (232, 72, 52), (40, 120, 200), (255, 196, 60), (232, 72, 52)]
    for k, c in enumerate(cols):                   # vertical gores
        x0 = x - R + k * (2 * R / len(cols)); x1 = x0 + 2 * R / len(cols)
        d.pieslice([x - R, y - R * 1.15, x + R, y + R * 1.05], 0, 360, fill=None)
        d.polygon([(x, y - R * 1.15)] + [(x + (xx - x) * math.sin(math.pi * q) * 1.0, y - R * 1.15 + q * R * 2.2)
                                        for xx in (x0,) for q in np.linspace(0, 1, 12)] +
                  [(x + (x1 - x) * math.sin(math.pi * q), y - R * 1.15 + q * R * 2.2) for q in np.linspace(1, 0, 12)], fill=c + (255,))
    d.ellipse([x - R * 0.55, y - R * 0.95, x - R * 0.2, y - R * 0.4], fill=(255, 255, 255, 60))   # highlight
    by = y + R * 1.05 + 46                          # basket
    for sx in (-32, 32):
        d.line([(x + sx * 1.6, y + R * 0.95), (x + sx, by)], fill=(90, 60, 40, 255), width=4)
    d.rounded_rectangle([x - 36, by, x + 36, by + 44], 8, fill=(150, 100, 55, 255), outline=(90, 60, 40, 255), width=4)
    fl = clamp(climb_rate(t) / 120)                 # burner flame while climbing
    if fl > 0.05:
        fh = 30 + 40 * fl * (0.8 + 0.2 * math.sin(t * 30))
        d.polygon([(x - 12, by - 4), (x, by - 4 - fh), (x + 12, by - 4)], fill=(255, 170, 40, 235))
        d.polygon([(x - 6, by - 4), (x, by - 4 - fh * 0.55), (x + 6, by - 4)], fill=(255, 245, 180, 255))
    img.alpha_composite(lay)

# ------------------------------------------------------------------ cards / text
def draw_card(d, t, j):
    k, a, b = scenes[j + 1]; m = items[j]
    ap = ease_out(prog(t, arrive(j) - 0.15, arrive(j) + 0.35)); out = prog(t, b - 0.35, b)
    al = ap * (1 - out)
    if al <= 0: return
    top = 1250 + 60 * (1 - ap) - 40 * out
    d.rounded_rectangle([90, top, 990, top + 300], 36, fill=(10, 14, 40, int(205 * al)), outline=GOLD + (int(220 * al),), width=4)
    text(d, (180, top + 86), f"#{5 - j}", F("black", 92), GOLD + (int(255 * al),))
    d.text((272, top + 58), m["ad"], font=fit_font("black", m["ad"], 680, 56), fill=(255, 255, 255, int(255 * al)), anchor="lm")
    d.text((272, top + 114), f"{num(ALT[j])} m · {m['yer']}", font=F("semi", 34), fill=(255, 220, 160, int(235 * al)), anchor="lm")
    for n_, line in enumerate(m["bilgi"]):
        d.text((140, top + 184 + n_ * 50), line, font=F("bold", 38), fill=(255, 255, 255, int(235 * al)), anchor="lm")

def frame(t):
    cam = cam_alt(t)
    i, k, a, b = tl.at(t)
    img = sky(cam); d = ImageDraw.Draw(img)
    draw_stars(d, cam, t); draw_sun(d, cam)
    stage = -1 if k == "hook" else (5 if k == "outro" else int(k[1:]))
    for j in range(4):                              # the four Rwenzori / Kenya peaks
        if stage >= j or (stage == -1 and False):
            draw_mountain(d, j, cam, t)
    if stage >= 4:                                  # the #1 only appears in its own scene
        a4 = 1.0 if k == "outro" else ease_out(prog(t, scenes[5][1], scenes[5][1] + 1.6))
        draw_mountain(d, 4, cam, t, a4)
    draw_savanna(d, cam, t)
    draw_cloudsea(img, cam, t); d = ImageDraw.Draw(img)
    draw_ruler(d, cam); draw_ref(d, cam, t)
    for j in range(5):
        if stage > j or (stage == j and t >= arrive(j)) or k == "outro":
            if j == 4 and k != "outro" and stage < 4: continue
            draw_flag(d, j, cam, t, 1.0 if stage > j or k == "outro" else ease_out(prog(t, arrive(j), arrive(j) + 0.4)))
    draw_balloon(img, t, cam)
    mist(img, cam); d = ImageDraw.Draw(img)
    draw_readout(d, cam, prog(t, scenes[0][2] - 0.6, scenes[0][2]))
    if k == "hook":
        out = prog(t, b - 0.5, b)
        for n_, (s, f, col, y) in enumerate([("AFRİKA'NIN", F("black", 66), (255, 255, 255), 300), ("EN YÜKSEK", F("black", 112), GOLD, 410),
                                              ("5 DAĞI", F("black", 150), (255, 255, 255), 550)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (W / 2, y - 80 * out + 30 * (1 - ap)), s, f, col + (int(255 * clamp(ap) * (1 - out)),), stroke=6, stroke_fill=(90, 40, 20, 200))
        hp = ease_out(prog(t, 1.0, 1.5)) * (1 - out)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (W / 2, 1330 + n_ * 76), s, F("bold", 54), (255, 255, 255, int(255 * hp)), stroke=5, stroke_fill=(70, 35, 15, 220))
    elif k == "outro":
        ap = ease_back(prog(t, a + 0.1, a + 0.6)); al = clamp(ap)
        d.rounded_rectangle([130, 320, 950, 580], 40, fill=(10, 14, 40, int(215 * al)))
        text(d, (W / 2, 400 + 30 * (1 - ap)), topic["kapanis_ust"], F("black", 80), (255, 255, 255, int(255 * al)), stroke=4)
        text(d, (W / 2, 505 + 30 * (1 - ap)), topic["kapanis_vurgu"], fit_font("black", topic["kapanis_vurgu"], 780, 88), GOLD + (int(255 * al),), stroke=4)
        text(d, (W / 2, 1420), "Yorumlara yaz  ·  Takip et", F("bold", 44), (255, 255, 255, int(230 * al)), stroke=4)
    else:
        j = int(k[1:]); draw_card(d, t, j)
        if j == 4:
            rp = ease_back(prog(t, arrive(4), arrive(4) + 0.5)); out = prog(t, b - 0.35, b); al = clamp(rp) * (1 - out)
            d.rounded_rectangle([130, 300, 950, 535], 36, fill=(10, 14, 40, int(220 * al)), outline=GOLD + (int(220 * al),), width=4)
            text(d, (W / 2, 368), "AFRİKA'NIN ÇATISI", F("black", 52), GOLD + (int(255 * al),))
            text(d, (W / 2, 460 + 16 * (1 - rp)), f"{num(ALT[4])} metre", F("black", 92), (255, 255, 255, int(255 * al)))
    return img.convert("RGB")

# ------------------------------------------------------------------ audio
def build_audio():
    sr = 44100
    bed = ambient_bed(TOTAL, root=55.0, chord=(220, 277.2, 329.6), seed=8)          # A major, warm
    n = len(bed); tt = np.arange(n) / sr
    wind = np.convolve(np.random.default_rng(9).standard_normal(n), np.ones(60) / 60, mode="same")
    alts = np.interp(tt, np.arange(0, TOTAL, 0.1), [cam_alt(x) for x in np.arange(0, TOTAL, 0.1)])
    bed += wind * (0.15 + 0.5 * np.clip(alts / 6000, 0, 1))                           # wind grows with altitude
    rates = np.interp(tt, np.arange(0, TOTAL, 0.05), [climb_rate(x) for x in np.arange(0, TOTAL, 0.05)])
    burner = np.convolve(np.random.default_rng(4).standard_normal(n), np.ones(25) / 25, mode="same")
    bed += burner * 0.5 * np.clip(rates / 160, 0, 1)                                  # burner roar while climbing
    for j in range(5):
        add_sound(bed, arrive(j), ping(f=880 if j < 4 else 660))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        ts = [1.6, scenes[0][2] - 1.0, arrive(0) + 0.8, arrive(2) + 0.8, arrive(3) + 0.8, arrive(4) + 0.9, scenes[6][1] + 1.5]
        print(stills(frame, ts, OUT)); sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, round(TOTAL, 1), check(out, topic))
