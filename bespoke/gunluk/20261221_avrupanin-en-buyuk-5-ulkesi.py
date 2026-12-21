"""Özel video: 'Tamamı Avrupa'da olan en büyük 5 ülke' — kare kare dolan bir yüzölçümü mozaiği.
Ortada 10x8'lik bir karo tahtası durur: 1 karo = 10.000 km². Her maddede ülkenin karoları yukarıdan tek tek
düşüp tahtaya (alttan yukarı, soldan sağa) oturur, üstte bin km² sayacı karolarla birlikte dolar; son karo
kesirli kısım kadar kesilir. Her ülkenin karolarında konuya bağlı küçük bir işaret var (Norveç: fiyort dalgası,
İsveç: göl, İspanya: dağ, Fransa: elmas, #1: başak). Yeni ülkeye geçerken eski karolar erir, seviyesi renkli
kesik bir basamak çizgisi olarak kalır. Tanıdık ölçek: beyaz kesik basamak çizgisi Türkiye'nin yüzölçümü
(≈ 78 karo) ve kartta "Türkiye'nin %X'i". Renk dünyası: espresso-siyah zemin, krem yazılar, bakır vurgu;
buz turkuazı, çam yeşili, kiremit, lavanta; #1'de altın başak. Kamera: tahta her sahnede çok yavaş yakınlaşır,
karolar oturdukça hafif titrer. Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("avrupanin-en-buyuk-5-ulkesi")
items = topic["maddeler"]                           # smallest -> #1
N = len(items)
VAL = [m["deger"] for m in items]                   # bin km²
TR = 783.6                                          # Türkiye yüzölçümü, bin km²
COLS, ROWS = 10, 8
BCY = 790                                           # board centre y
P0 = 70                                             # cell pitch (px) at scale 1
INK = (16, 11, 9)
CREAM = (246, 236, 218)
COPPER = (214, 132, 74)
PANEL = (34, 25, 21)
COL = [(96, 196, 214), (118, 196, 124), (234, 112, 72), (156, 146, 236), GOLD]
DROP0, DROP = 0.45, 1.75                            # tiles start falling at a+DROP0, take DROP seconds

def pct_text(v):
    p = int(round(100 * v / TR))
    suf = {1: "'i", 2: "'si", 3: "'ü", 4: "'ü", 5: "'i", 6: "'sı", 7: "'si", 8: "'i", 9: "'u"}
    if p % 10: s = suf[p % 10]
    else: s = {10: "'u", 20: "'si", 30: "'u", 40: "'ı", 50: "'si", 60: "'ı", 70: "'i", 80: "'i", 90: "'ı"}[p % 100]
    return f"Türkiye'nin %{p}{s}"

# ---------------------------------------------------------------- timeline
tl = Timeline(topic, OUT, extra={"hook": 0.4, "m0": 0.8, "m1": 0.8, "m2": 0.8, "m3": 0.8, "m4": 1.6})
scenes, TOTAL = tl.scenes, tl.total

def board_geo(t):
    i, k, a, b = tl.at(t)
    s = 0.97 + 0.05 * ease_io(prog(t, a, b))
    if k == "outro": s = 1.0
    P = P0 * s
    x0 = CX - COLS * P / 2
    yb = BCY + ROWS * P / 2
    # tiny shake while tiles land
    if k.startswith("m"):
        sh = 2.2 * math.sin(t * 47) * (prog(t, a + DROP0, a + DROP0 + 0.2) - prog(t, a + DROP0 + DROP, a + DROP0 + DROP + 0.3))
        x0 += sh
    return P, x0, yb

def cell_xy(idx, P, x0, yb):
    r, c = divmod(idx, COLS)
    return x0 + c * P, yb - (r + 1) * P

# ---------------------------------------------------------------- background
def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    top, bot = np.array([40, 30, 25], np.float32), np.array([13, 9, 8], np.float32)
    img = top + (bot - top) * (yy / H)[..., None] ** 0.8
    r = np.hypot(xx - CX, yy - BCY) / 1150
    img *= (1.1 - 0.45 * np.clip(r, 0, 1) ** 1.5)[..., None]
    rng = np.random.default_rng(11)
    img += rng.normal(0, 3.0, (H, W, 1)).astype(np.float32)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(im, "RGBA")
    for y in range(30, H, 60):                       # faint dot grid
        for x in range(30, W, 60):
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(246, 236, 218, 14))
    return im

BG = make_bg()

def dashed(d, pts, col, width=3, dash=14, gap=10):
    acc, on = 0.0, True
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = math.hypot(x1 - x0, y1 - y0); s = 0.0
        while s < L:
            seg = min((dash if on else gap) - acc, L - s)
            if on:
                f0, f1 = s / L, (s + seg) / L
                d.line([(x0 + (x1 - x0) * f0, y0 + (y1 - y0) * f0), (x0 + (x1 - x0) * f1, y0 + (y1 - y0) * f1)], fill=col, width=width)
            s += seg; acc += seg
            if acc >= (dash if on else gap): acc, on = 0.0, not on

def stair(k, P, x0, yb):
    """boundary between the first k cells (fractional) and the rest."""
    r = int(k // COLS); rem = k - r * COLS
    if rem < 1e-6:
        return [(x0 - 10, yb - r * P), (x0 + COLS * P + 10, yb - r * P)]
    return [(x0 - 10, yb - (r + 1) * P), (x0 + rem * P, yb - (r + 1) * P), (x0 + rem * P, yb - r * P), (x0 + COLS * P + 10, yb - r * P)]

def glyph(d, j, x, y, s, col):
    """small mark in the middle of a tile (x,y centre, s tile size)."""
    u = s / 2
    if j == 0:                                       # fjord wave
        pts = [(x - u * 0.5 + u * q / 6, y + u * 0.14 * math.sin(q * 1.6)) for q in range(7)]
        d.line(pts, fill=col, width=max(2, int(s / 18)))
    elif j == 1:                                     # lake
        d.ellipse([x - u * 0.3, y - u * 0.18, x + u * 0.3, y + u * 0.18], outline=col, width=max(2, int(s / 20)))
    elif j == 2:                                     # mountain
        d.polygon([(x - u * 0.38, y + u * 0.25), (x, y - u * 0.3), (x + u * 0.38, y + u * 0.25)], fill=col)
    elif j == 3:                                     # diamond
        d.polygon([(x, y - u * 0.3), (x + u * 0.22, y), (x, y + u * 0.3), (x - u * 0.22, y)], fill=col)
    else:                                            # wheat ear
        w = max(2, int(s / 22))
        d.line([(x, y + u * 0.4), (x, y - u * 0.4)], fill=col, width=w)
        for q in range(3):
            yy = y - u * 0.25 + q * u * 0.22
            d.line([(x, yy + u * 0.08), (x - u * 0.2, yy - u * 0.08)], fill=col, width=w)
            d.line([(x, yy + u * 0.08), (x + u * 0.2, yy - u * 0.08)], fill=col, width=w)

def draw_tile(d, j, x, y, P, al, frac=1.0, glow=0.0):
    if al <= 0: return
    g = P * 0.09; s = P - g
    c = COL[j]
    if glow > 0:
        d.rounded_rectangle([x - 4, y - 4, x + s * frac + 4, y + s + 4], int(P * 0.2), fill=c + (int(70 * glow * al),))
    w = max(4.0, s * frac)
    d.rounded_rectangle([x, y, x + w, y + s], int(min(P * 0.16, w / 2)), fill=c + (int(255 * al),))
    hi = tuple(min(255, v + 45) for v in c)
    if w > P * 0.5: d.rounded_rectangle([x + 4, y + 4, x + s * frac - 4, y + s * 0.34], int(P * 0.12), fill=hi + (int(90 * al),))
    if frac > 0.7:
        dk = tuple(int(v * 0.45) for v in c) if j < N - 1 else (70, 45, 20)
        glyph(d, j, x + s / 2, y + s / 2 + 2, s, dk + (int(220 * al),))

def draw_board(d, t, P, x0, yb, slot_al=1.0):
    g = P * 0.09; s = P - g
    for idx in range(COLS * ROWS):
        x, y = cell_xy(idx, P, x0, yb)
        d.rounded_rectangle([x, y, x + s, y + s], int(P * 0.16), outline=(246, 236, 218, int(34 * slot_al)), width=2,
                            fill=(246, 236, 218, int(8 * slot_al)))

def draw_turkey(d, P, x0, yb, al):
    if al <= 0: return
    dashed(d, stair(TR / 10, P, x0, yb), (255, 255, 255, int(230 * al)), width=4, dash=16, gap=10)

def tiles_landed(j, t, a):
    """number of tiles (fractional) of country j already landed."""
    return VAL[j] / 10 * prog(t, a + DROP0, a + DROP0 + DROP)

def draw_country(d, j, t, a, P, x0, yb, al=1.0):
    k = VAL[j] / 10
    n = int(math.ceil(k))
    for idx in range(n):
        frac = min(1.0, k - idx)
        ts = a + DROP0 + DROP * idx / k              # this tile lands at ts + 0.3
        p = prog(t, ts - 0.3, ts)
        if p <= 0: continue
        x, y = cell_xy(idx, P, x0, yb)
        y -= (1 - ease_out(p)) * 260
        glow = 1 - prog(t, ts, ts + 0.5) if p >= 1 else 0
        draw_tile(d, j, x, y, P, al * clamp(p * 2), frac, glow)

# ---------------------------------------------------------------- texts
def header(d, t, j, a, al):
    if al <= 0: return
    A = int(255 * al)
    f = fit_font("black", "TAMAMI AVRUPA'DA EN BÜYÜK ÜLKELER", 800, 44)
    text(d, (CX, 262), "TAMAMI AVRUPA'DA EN BÜYÜK ÜLKELER", f, (CREAM[0], CREAM[1], CREAM[2], A), stroke=4, stroke_fill=INK + (A,))
    v = VAL[j] * ease_io(prog(t, a + DROP0, a + DROP0 + DROP))
    s = num(round(v, 1)) if v < VAL[j] else num(VAL[j])
    if "," not in s: s += ",0"
    col = GOLD if j == N - 1 else (255, 255, 255)
    f1, f2 = F("black", 104), F("bold", 50)
    w1, w2 = f1.getlength(s), f2.getlength(" bin km²")
    x0 = CX - (w1 + w2) / 2
    d.text((x0, 398), s, font=f1, fill=col + (A,), anchor="ls", stroke_width=6, stroke_fill=INK + (A,))
    d.text((x0 + w1, 398), " bin km²", font=f2, fill=(255, 255, 255, A), anchor="ls", stroke_width=4, stroke_fill=INK + (A,))
    text(d, (CX, 454), "1 kare = 10.000 km²", F("semi", 34), (COPPER[0], COPPER[1], COPPER[2], int(235 * al)))

def legend(d, t, j, al):
    if al <= 0: return
    f = F("bold", 32)
    labs = [("Türkiye", (255, 255, 255))] + [(items[q]["ad"], COL[q]) for q in range(j)]
    widths = [f.getlength(s) + 46 for s, _ in labs]
    x = CX - (sum(widths) + 20 * (len(labs) - 1)) / 2
    y = 1125
    for (s, c), w in zip(labs, widths):
        dashed(d, [(x, y), (x + 28, y)], c + (int(255 * al),), width=5, dash=9, gap=5)
        d.text((x + 38, y), s, font=f, fill=(255, 255, 255, int(235 * al)), anchor="lm", stroke_width=3, stroke_fill=INK + (int(200 * al),))
        x += w + 20

def draw_card(d, t, j, a, b):
    m = items[j]
    ap = ease_out(prog(t, a + DROP0 + DROP * 0.6, a + DROP0 + DROP * 0.6 + 0.45)); out = prog(t, b - 0.3, b)
    al = ap * (1 - out)
    if al <= 0: return
    A = lambda x: int(x * al)
    top = 1175 + 50 * (1 - ap)
    col = GOLD if j == N - 1 else COL[j]
    d.rounded_rectangle([110, top, 970, top + 345], 34, fill=PANEL + (A(235),), outline=col + (A(235),), width=4)
    text(d, (200, top + 80), f"#{m['sira']}", F("black", 92), col + (A(255),))
    nf = fit_font("black", m["ad"], 600, 66)
    d.text((295, top + 60), m["ad"], font=nf, fill=(255, 255, 255, A(255)), anchor="lm")
    d.text((295, top + 118), m["yer"], font=F("semi", 36), fill=(COPPER[0], COPPER[1], COPPER[2], A(250)), anchor="lm")
    for k, line in enumerate(m["bilgi"]):
        lf = fit_font("bold", line, 760, 38)
        d.text((160, top + 196 + k * 50), line, font=lf, fill=(255, 255, 255, A(245)), anchor="lm")
    d.text((160, top + 302), "≈ " + pct_text(VAL[j]), font=F("bold", 34), fill=col + (A(255),), anchor="lm")

def frame(t):
    i, k, a, b = tl.at(t)
    img = BG.copy(); d = ImageDraw.Draw(img, "RGBA")
    P, x0, yb = board_geo(t)

    if k == "outro":
        ap = ease_out(prog(t, a, a + 0.9))
        # five mini mosaics side by side, 4 tiles wide, same scale
        p_ = 25; cw = 4 * p_; gap = 50
        X0 = CX - (5 * cw + 4 * gap) / 2; YB = 1250
        for j in range(N):
            kk = VAL[j] / 10
            n = int(math.ceil(kk))
            for idx in range(n):
                q = prog(t, a + 0.2 + j * 0.12 + idx * 0.012, a + 0.5 + j * 0.12 + idx * 0.012)
                if q <= 0: continue
                r, c = divmod(idx, 4)
                x = X0 + j * (cw + gap) + c * p_; y = YB - (r + 1) * p_ - (1 - ease_out(q)) * 120
                fr = min(1.0, kk - idx) if idx == n - 1 else 1.0
                d.rounded_rectangle([x, y, x + (p_ - 3) * fr, y + p_ - 3], 5, fill=COL[j] + (int(255 * clamp(q * 2)),))
            text(d, (X0 + j * (cw + gap) + cw / 2, YB + 36), items[j]["ad"], fit_font("bold", items[j]["ad"], cw + gap - 8, 34),
                 (255, 255, 255, int(255 * ap)), stroke=3, stroke_fill=INK + (220,))
        dashed(d, [(X0 - 20, YB - 20 * p_ * TR / 784), (X0 + 5 * cw + 4 * gap + 20, YB - 20 * p_ * TR / 784)], (255, 255, 255, int(210 * ap)), width=3)
        text(d, (CX, YB - 20 * p_ * TR / 784 - 30), "Türkiye", F("bold", 32), (255, 255, 255, int(230 * ap)), stroke=3, stroke_fill=INK + (220,))
        bp = ease_back(prog(t, a + 0.3, a + 0.8)); bal = clamp(bp)
        d.rounded_rectangle([120, 230, 960, 470], 40, fill=PANEL + (int(230 * bal),), outline=GOLD + (int(210 * bal),), width=4)
        text(d, (CX, 305 + 30 * (1 - bp)), topic["kapanis_ust"], F("black", 76), (255, 255, 255, int(255 * bal)), stroke=5, stroke_fill=INK + (200,))
        text(d, (CX, 405 + 30 * (1 - bp)), topic["kapanis_vurgu"], F("black", 80), GOLD + (int(255 * bal),), stroke=5, stroke_fill=INK + (200,))
        d.rounded_rectangle([170, 1350, 910, 1450], 30, fill=PANEL + (int(220 * bal),))
        text(d, (CX, 1400), "Yorumlara yaz  ·  Takip et", F("bold", 44), (255, 255, 255, int(235 * bal)))
        return img.convert("RGB")

    if k == "hook":
        out = prog(t, b - 0.45, b)
        yb += 90
        draw_board(d, t, P, x0, yb, 1 - 0.5 * out)
        # shimmering slots: a few random tiles flicker in copper
        rr = np.random.default_rng(int(t * 6))
        for idx in rr.choice(COLS * ROWS, 6, replace=False):
            x, y = cell_xy(int(idx), P, x0, yb)
            d.rounded_rectangle([x, y, x + P * 0.91, y + P * 0.91], int(P * 0.16), fill=COPPER + (int(60 * (1 - out)),))
        pul = 0.5 + 0.5 * math.sin(t * 3)
        text(d, (CX, BCY + 90), "?", F("black", 200 + 10 * pul), (255, 255, 255, int(215 * (1 - out))), stroke=7, stroke_fill=INK + (200,))
        for n_, (s, f, col, y) in enumerate([("TAMAMI AVRUPA'DA", F("black", 80), (255, 255, 255), 300),
                                              ("EN BÜYÜK", F("black", 112), GOLD, 410),
                                              ("5 ÜLKE", F("black", 132), (255, 255, 255), 535)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 60 * out + 30 * (1 - ap)), s, f, col + (int(255 * clamp(ap) * (1 - out)),), stroke=7, stroke_fill=INK + (220,))
        hp = ease_out(prog(t, 1.0, 1.5)) * (1 - out)
        d.rounded_rectangle([120, 1205, 960, 1415], 34, fill=PANEL + (int(225 * hp),), outline=COPPER + (int(230 * hp),), width=4)
        for n_, s in enumerate(topic["kanca"]):
            f = fit_font("bold", s, 780, 50)
            text(d, (CX, 1267 + n_ * 82), s, f, (255, 255, 255, int(255 * hp)), stroke=3, stroke_fill=INK + (200,))
        return img.convert("RGB")

    j = int(k[1:])
    draw_board(d, t, P, x0, yb)
    if j > 0:                                        # previous country dissolves
        fo = 1 - ease_io(prog(t, a, a + 0.45))
        if fo > 0:
            kk = VAL[j - 1] / 10
            for idx in range(int(math.ceil(kk))):
                x, y = cell_xy(idx, P, x0, yb)
                draw_tile(d, j - 1, x, y + (1 - fo) * 20, P, fo, min(1.0, kk - idx))
    draw_country(d, j, t, a, P, x0, yb)
    draw_turkey(d, P, x0, yb, 0.95)
    for q in range(j):                               # ghost levels of the previous countries
        gal = ease_out(prog(t, a + 0.2, a + 0.6)) if q == j - 1 else 1.0
        dashed(d, stair(VAL[q] / 10, P, x0, yb), COL[q] + (int(235 * gal),), width=4, dash=12, gap=8)
    if j == N - 1:                                   # #1: golden shine sweeping the wheat field
        sp = prog(t, a + DROP0 + DROP + 0.1, a + DROP0 + DROP + 1.3)
        if 0 < sp < 1:
            sx = x0 - 120 + (COLS * P + 240) * sp
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
            ld.polygon([(sx - 40, yb + 10), (sx + 40, yb + 10), (sx + 140, yb - ROWS * P - 10), (sx + 60, yb - ROWS * P - 10)],
                       fill=(255, 255, 230, 90))
            img = img.convert("RGBA"); img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(10)))
            img = img.convert("RGB"); d = ImageDraw.Draw(img, "RGBA")
    hal = ease_out(prog(t, scenes[1][1] - 0.1, scenes[1][1] + 0.4))
    header(d, t, j, a, hal)
    legend(d, t, j, ease_out(prog(t, scenes[1][1] + 0.2, scenes[1][1] + 0.6)))
    draw_card(d, t, j, a, b)
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def tick(sr=44100, f=1600):
    x = np.arange(int(0.08 * sr)) / sr
    return 0.07 * np.sin(2 * np.pi * f * x) * np.exp(-x / 0.015)

def build_audio():
    bed = soft_music(TOTAL, bpm=88)
    amb = ambient_bed(TOTAL, root=41.2, chord=(164.8, 207.7, 246.9)); n = min(len(bed), len(amb))
    bed[:n] += 0.3 * amb[:n]
    for j in range(N):
        _, a, b = scenes[j + 1]
        add_sound(bed, a, whoosh())
        k = VAL[j] / 10
        for idx in range(0, int(math.ceil(k)), 3):
            add_sound(bed, a + DROP0 + DROP * idx / k, tick(f=1400 + 30 * (idx % 9)))
        add_sound(bed, a + DROP0 + DROP * 0.6, pop())
        add_sound(bed, a + DROP0 + DROP + 0.05, ping(f=1100 if j < N - 1 else 1480))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        sc_ = scenes
        print(stills(frame, [1.8, sc_[1][1] + 1.2, sc_[1][2] - 0.5, sc_[2][2] - 0.5, sc_[3][2] - 0.5, sc_[4][1] + 0.3,
                             sc_[5][2] - 0.6, sc_[6][1] + 1.5], OUT))
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
