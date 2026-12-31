"""Özel video: 'Dünyanın en büyük 5 ekonomisi' — jeton kuleleri.
Koyu zümrüt yeşili bir masa üstünde, yan yana beş jeton kulesi: 1 jeton = 250 milyar $. Her maddede o ülkenin
jetonları yukarıdan tek tek düşüp şıngırdayarak üst üste dizilir; kulenin tepesinde değer sayacı akar.
Kamera: ilk üç kule yakın plandan (kalın jetonlar), Çin sahnesinde kamera geriye çekilir (ölçek ~3 kat küçülür),
#1 sahnesinde bir kez daha çekilir. En sağda #1'in yeri baştan beri kesik çizgili, "?" işaretli boş bir yuva olarak
bekler. #1 kulesi bitince içine Almanya kulesi yüksekliğinde 6 bant çizilir: "1×".."6×" (kancadaki 6 katı görünür olur).
Renk dünyası: koyu zümrüt / petrol yeşili zemin, krem yazılar; mercan, lavanta, gümüş, yakut ve #1 altın jetonlar.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("dunyanin-en-buyuk-5-ekonomisi")
items = topic["maddeler"]                     # smallest -> #1
N = len(items)
VAL = [m["deger"] for m in items]             # trillion $
COIN = 0.25                                   # trillion $ per coin
UNIT = topic["birim"]

CREAM = (250, 244, 228)
DIM = (200, 220, 208)
PANEL = (10, 34, 30)
COLS = [(255, 128, 100), (176, 150, 255), (205, 214, 224), (232, 76, 92), GOLD]

BASE = 1150                                   # table top (tower baseline)
XS = [CX + (i - 2) * 165 for i in range(N)]   # tower centres, symmetric around CX
CW = 128                                      # coin width
RY = 13                                       # coin ellipse half-height (perspective)

tl = Timeline(topic, OUT, extra={"hook": 0.4, "m0": 0.7, "m1": 0.7, "m2": 0.9, "m3": 1.0, "m4": 2.6, "outro": 1.0})
scenes, TOTAL = tl.scenes, tl.total
F0 = 0.55
FILL = [1.3, 1.3, 1.5, 2.4, 2.9]
GERMANY = 2

def sc_start(j): return scenes[j + 1][1]

S0, S1, S2 = 105.0, 36.0, 23.4               # px per trillion: close-up, Çin, #1

def scale_at(t):
    s = S0
    a3 = sc_start(3); s = lerp(s, S1, ease_io(prog(t, a3 - 0.1, a3 + 1.1)))
    a4 = sc_start(4); s = lerp(s, S2, ease_io(prog(t, a4 - 0.1, a4 + 1.0)))
    return s

def ncoins(j): return int(math.ceil(VAL[j] / COIN - 1e-9))

def land_time(j, k):
    a = sc_start(j); n = ncoins(j)
    return a + F0 + FILL[j] * ((k + 1) / n) ** 0.85

def shown(t, j):
    """Value (trillion) already stacked on tower j at time t."""
    if j < 0: return 0.0
    if t < sc_start(j) + F0: return 0.0
    n = ncoins(j); c = 0
    for k in range(n):
        if land_time(j, k) <= t: c = k + 1
        else: break
    return min(VAL[j], c * COIN)

# ---------------------------------------------------------------- background
def _bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - CX) / 1.1) ** 2 + ((yy - 820) * 0.85) ** 2) / 1150
    d = np.clip(d, 0, 1)[..., None]
    inner = np.array([18, 78, 66.0]); outer = np.array([3, 18, 18.0])
    c = inner + (outer - inner) * d ** 0.9
    img = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(img, "RGBA")
    for y in range(0, H, 64):                                          # faint ledger lines
        dr.line([(0, y), (W, y)], fill=(255, 255, 255, 10), width=1)
    r = np.random.default_rng(31)
    for _ in range(90):                                                # floating gold dust
        x, y = r.uniform(0, W), r.uniform(0, H); s = r.choice([1.0, 1.6, 2.4], p=[.6, .3, .1])
        dr.ellipse([x - s, y - s, x + s, y + s], fill=(255, 220, 140, int(r.uniform(30, 110))))
    # table
    dr.rectangle([0, BASE, W, H], fill=(6, 26, 24, 255))
    dr.line([(0, BASE), (W, BASE)], fill=(120, 190, 160, 200), width=3)
    return img
BG = _bg()

def shade(c, f): return tuple(int(clamp(v * f, 0, 255)) for v in c)

def coin(d, x, ybot, th, col, al=255):
    """One coin whose bottom face centre is at ybot, thickness th."""
    l, r = x - CW / 2, x + CW / 2
    yt = ybot - th
    side, rim = shade(col, 0.82), shade(col, 0.6)
    d.ellipse([l, ybot - RY, r, ybot + RY], fill=rim + (al,))
    d.rectangle([l, yt, r, ybot], fill=side + (al,))
    if th >= 7:
        for q in range(1, 4):
            yy = yt + th * q / 4
            d.line([(l + 3, yy), (r - 3, yy)], fill=rim + (int(al * 0.5),), width=1)
    d.ellipse([l, yt - RY, r, yt + RY], fill=col + (al,), outline=shade(col, 0.8) + (al,))
    d.ellipse([l + 16, yt - RY + 4, r - 16, yt + RY - 4], outline=shade(col, 1.25) + (int(al * 0.8),), width=2)

def tower(d, t, j, s, al=255):
    """Stacked coins of tower j + falling coins. Returns the top y of the stack."""
    n = ncoins(j); x = XS[j]
    y = BASE; top = BASE
    for k in range(n):
        lt = land_time(j, k)
        th_full = COIN * s
        th = min(COIN, VAL[j] - k * COIN) * s
        if t >= lt:
            coin(d, x, y, max(th, 1.5), COLS[j], al)
            y -= th; top = y
        elif t >= lt - 0.28:                                           # falling in
            f = ease_io(prog(t, lt - 0.28, lt))
            coin(d, x, y - 260 * (1 - f) ** 1.6, max(th, 1.5), COLS[j], int(al * (0.4 + 0.6 * f)))
            break
        else:
            break
    return top

def ghost(d, al):
    if al <= 0: return
    x = XS[4]; l, r = x - CW / 2, x + CW / 2; top = 430
    c = CREAM + (int(120 * al),)
    for y in range(top, BASE - 8, 26):
        d.line([(l, y), (l, y + 13)], fill=c, width=3); d.line([(r, y), (r, y + 13)], fill=c, width=3)
    for xx in range(int(l), int(r), 26):
        d.line([(xx, top), (xx + 13, top)], fill=c, width=3)
    text(d, (x, (top + BASE) / 2), "?", F("black", 110), CREAM + (int(170 * al),))

def value_label(d, j, v, top, al, big=False):
    if al <= 0: return
    s = num(round(v, 2)) if v < VAL[j] else num(VAL[j])
    text(d, (XS[j], top - RY - 30), s, F("black", 44 if not big else 50), COLS[j] + (int(255 * al),),
         stroke=4, stroke_fill=(0, 0, 0, 200))

def name_label(d, j, al):
    if al <= 0: return
    y = BASE + 40 if j % 2 == 0 else BASE + 86
    nm = items[j]["ad"]
    text(d, (XS[j], y), nm, fit_font("bold", nm, 300, 36), CREAM + (int(245 * al),), stroke=3, stroke_fill=(0, 0, 0, 200))

def header(d, al):
    if al <= 0: return
    text(d, (CX, 268), "EKONOMİ KULELERİ", F("black", 62), CREAM + (int(255 * al),), stroke=5, stroke_fill=(0, 0, 0, 200))
    text(d, (CX, 336), "1 jeton = 250 milyar $", F("semi", 38), DIM + (int(240 * al),), stroke=3, stroke_fill=(0, 0, 0, 180))

def draw_card(d, t, j, a, b):
    m = items[j]
    ap = ease_out(prog(t, a + 0.55, a + 1.0)); out = prog(t, b - 0.4, b)
    al = ap * (1 - out)
    if al <= 0: return
    top = 1292 + 40 * (1 - ap)
    acc = COLS[j]
    d.rounded_rectangle([110, top, 970, top + 238], 30, fill=PANEL + (int(240 * al),), outline=acc + (int(230 * al),), width=4)
    text(d, (190, top + 52), f"#{N - j}", F("black", 72), acc + (int(255 * al),))
    d.text((262, top + 52), m["ad"], font=fit_font("black", m["ad"], 330, 58), fill=CREAM + (int(255 * al),), anchor="lm")
    vs = f"{num(VAL[j])} {UNIT}"
    d.text((930, top + 52), vs, font=fit_font("black", vs, 300, 44), fill=acc + (int(255 * al),), anchor="rm")
    text(d, (CX, top + 110), m["yer"], F("bold", 36), DIM + (int(245 * al),))
    for k, line in enumerate(m["bilgi"]):
        text(d, (CX, top + 158 + k * 44), line, F("bold", 38), CREAM + (int(245 * al),))

def times_bands(d, t, s, a_from, al_mul=1.0):
    """Inside the #1 tower: bands as tall as the Almanya tower, numbered 1×..6×."""
    hg = VAL[GERMANY] * s
    nb = int(VAL[4] // VAL[GERMANY])
    x = XS[4]; l, r = x - CW / 2, x + CW / 2
    for q in range(nb):
        p = ease_out(prog(t, a_from + q * 0.22, a_from + q * 0.22 + 0.3)) * al_mul
        if p <= 0: continue
        y1 = BASE - (q + 1) * hg
        d.line([(l - 14, y1), (r + 14, y1)], fill=(20, 20, 20, int(230 * p)), width=4)
        d.line([(l - 14, y1), (r + 14, y1)], fill=CREAM + (int(255 * p),), width=2)
        text(d, (x, y1 + hg / 2), f"{q + 1}×", F("black", 40), (30, 22, 0, int(255 * p)))
    # Almanya reference line
    p = ease_out(prog(t, a_from - 0.4, a_from)) * al_mul
    if p > 0:
        y = BASE - hg
        for xx in range(int(XS[GERMANY] + CW / 2 + 6), int(l - 14), 22):
            d.line([(xx, y), (xx + 11, y)], fill=CREAM + (int(200 * p),), width=3)

# ---------------------------------------------------------------- frame
def frame(t):
    i, k, a, b = tl.at(t)
    img = BG.copy()
    d = ImageDraw.Draw(img, "RGBA")

    if k == "hook":
        out = prog(t, b - 0.4, b)
        # a big spinning coin
        sp = ease_back(prog(t, 0.3, 0.9)) * (1 - out)
        if sp > 0.02:
            wx = abs(math.cos(t * 2.2)) * 230 * sp + 14 * sp; ry = 230 * sp; cy = 860
            th = 26 * sp
            d.ellipse([CX - wx - 4, cy - ry + th, CX + wx + 4, cy + ry + th], fill=shade(GOLD, 0.5) + (255,))
            d.ellipse([CX - wx, cy - ry, CX + wx, cy + ry], fill=GOLD + (255,), outline=shade(GOLD, 0.7) + (255,), width=6)
            iw = max(1, wx - 26 * sp)
            d.ellipse([CX - iw, cy - ry + 26 * sp, CX + iw, cy + ry - 26 * sp], outline=shade(GOLD, 1.2) + (255,), width=5)
            if wx > 110:
                fz = int(260 * sp)
                lay = Image.new("RGBA", (fz, fz), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
                text(ld, (fz / 2, fz / 2), "$", F("black", int(fz * 0.8)), shade(GOLD, 0.55) + (255,))
                lay = lay.resize((max(2, int(fz * wx / 244)), fz), Image.LANCZOS)
                img.paste(lay, (int(CX - lay.width / 2), int(cy - fz / 2)), lay)
                d = ImageDraw.Draw(img, "RGBA")
        for n_, (s, sz, col, y) in enumerate([(topic["baslik"][0], 74, CREAM, 290),
                                               (topic["baslik"][1], 96, GOLD, 388),
                                               (topic["baslik"][2], 74, CREAM, 482)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y + 30 * (1 - ap)), s, fit_font("black", s, 800, sz), col + (int(255 * clamp(ap) * (1 - out)),),
                 stroke=7, stroke_fill=(0, 0, 0, 215))
        hp = ease_out(prog(t, 1.0, 1.5)) * (1 - out)
        d.rounded_rectangle([120, 1290, 960, 1500], 32, fill=PANEL + (int(240 * hp),), outline=GOLD + (int(220 * hp),), width=4)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1352 + n_ * 84), s, fit_font("black" if n_ else "bold", s, 780, 54 if n_ else 48),
                 (GOLD if n_ else CREAM) + (int(255 * hp),))
        return img

    s = scale_at(t)
    if k == "outro":
        for j in range(N):
            top = tower(d, t, j, s)
            value_label(d, j, VAL[j], top, 1.0, big=(j == 4))
            name_label(d, j, 1.0)
        times_bands(d, t, s, -10)
        bp = ease_back(prog(t, a + 0.1, a + 0.6)); bal = clamp(bp)
        text(d, (CX, 262 + 30 * (1 - bp)), topic["kapanis_ust"], F("black", 64), CREAM + (int(255 * bal),), stroke=6, stroke_fill=(0, 0, 0, 210))
        text(d, (CX, 340 + 30 * (1 - bp)), topic["kapanis_vurgu"], F("black", 72), GOLD + (int(255 * bal),), stroke=6, stroke_fill=(0, 0, 0, 210))
        lp = ease_out(prog(t, a + 0.3, a + 0.8))
        d.rounded_rectangle([110, 1292, 970, 1530], 30, fill=PANEL + (int(240 * lp),), outline=GOLD + (int(160 * lp),), width=3)
        for jj in range(N):
            j = N - 1 - jj
            col_, row = divmod(jj, 3)
            x = 150 + col_ * 420; y = 1340 + row * 74
            p = ease_out(prog(t, a + 0.5 + jj * 0.1, a + 1.0 + jj * 0.1))
            d.ellipse([x, y - 14, x + 28, y + 14], fill=COLS[j] + (int(255 * p),))
            d.text((x + 44, y), items[j]["ad"], font=fit_font("bold", items[j]["ad"], 220, 36), fill=CREAM + (int(255 * p),), anchor="lm")
            d.text((x + 390, y), num(VAL[j]), font=F("black", 36), fill=COLS[j] + (int(255 * p),), anchor="rm")
        return img

    j = int(k[1:])
    hal = ease_out(prog(t, scenes[1][1] - 0.1, scenes[1][1] + 0.4))
    header(d, hal)
    ghost(d, hal * (1 - prog(t, sc_start(4) + 0.2, sc_start(4) + 0.7)))
    for q in range(j + 1):
        top = tower(d, t, q, s)
        v = shown(t, q)
        val_al = 1.0 if q < j else ease_out(prog(t, a + F0, a + F0 + 0.3))
        value_label(d, q, v, top, val_al, big=(q == 4))
        name_label(d, q, 1.0 if q < j else ease_out(prog(t, a + 0.4, a + 0.8)))
    if j == 4:
        done = sc_start(4) + F0 + FILL[4]
        times_bands(d, t, s, done + 0.3)
        sp = prog(t, done, done + 2.2)                                 # sparkles around #1
        if 0 < sp < 1:
            rr_ = np.random.default_rng(9)
            topy = BASE - VAL[4] * s
            for q in range(26):
                qx = XS[4] + rr_.uniform(-110, 70); qy = rr_.uniform(topy - 60, BASE - 40)
                ph = clamp(sp * 2.2 - q / 26)
                if 0 < ph < 1:
                    s_ = 15 * math.sin(math.pi * ph)
                    d.polygon([(qx, qy - s_), (qx + s_ * .3, qy), (qx, qy + s_), (qx - s_ * .3, qy)], fill=(255, 246, 200, 235))
                    d.polygon([(qx - s_, qy), (qx, qy - s_ * .3), (qx + s_, qy), (qx, qy + s_ * .3)], fill=(255, 246, 200, 235))
    draw_card(d, t, j, a, b)
    return img

# ---------------------------------------------------------------- audio
def clink(seed, sr=44100):
    r = np.random.default_rng(seed)
    x = np.arange(int(0.18 * sr)) / sr
    f0 = r.uniform(2300, 3200)
    w = sum(a * np.sin(2 * np.pi * f0 * m * x + r.uniform(0, 6)) for a, m in [(1, 1), (0.6, 1.47), (0.4, 2.09), (0.25, 2.76)])
    return 0.045 * w * np.exp(-x / 0.035)

def build_audio():
    bed = soft_music(TOTAL, bpm=96)
    amb = ambient_bed(TOTAL, root=55.0, chord=(220.0, 277.2, 329.6), seed=21); n = min(len(bed), len(amb))
    bed[:n] += 0.25 * amb[:n]
    for j in range(N):
        a = sc_start(j)
        add_sound(bed, max(0, a - 0.25), whoosh(seed=5 + j) * 0.55)
        add_sound(bed, a + 0.6, pop())
        nc = ncoins(j); step = max(1, nc // 26)
        for q in range(0, nc, step):
            add_sound(bed, land_time(j, q), clink(100 * j + q))
        add_sound(bed, a + F0 + FILL[j] + 0.05, ping(f=1100 if j < N - 1 else 1480))
    done = sc_start(4) + F0 + FILL[4] + 0.3
    for q in range(6):
        add_sound(bed, done + q * 0.22, pop() * 0.6)
    add_sound(bed, scenes[-1][1] - 0.3, whoosh(seed=9))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        sc_ = scenes
        print(stills(frame, [2.4, sc_[1][1] + 2.4, sc_[3][1] + 2.4, sc_[4][1] + 3.2, sc_[5][1] + 4.6,
                             sc_[6][1] + 2.0], OUT))
        print("toplam", TOTAL)
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
