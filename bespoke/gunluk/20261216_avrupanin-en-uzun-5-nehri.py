"""Özel video: 'Avrupa'nın en uzun 5 nehri' — eski bir atlas sayfasında mürekkeple çizilen nehirler.
Her nehir, kaynağından (soldaki nokta) denize (sağdaki dalga) ölçekli, kıvrımlı bir mürekkep çizgisi olarak
akar; ucunda küçük bir kâğıt kayık yüzer, üstte kilometre sayacı döner. Çizilen nehirler satır satır sayfada
kalır, altta km cetveli ve tanıdık ölçek: Türkiye'nin doğu-batı boyu (≈ 1.600 km). Tuna'nın üstünde geçtiği
10 ülke için 10 nokta belirir. Renk dünyası: parşömen + lacivert mürekkep + akarsu mavisi + kiremit kırmızısı,
#1 koyu altın. Kamera: kâğıt hafifçe nefes alır (yavaş yakınlaşma/kayma).
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("avrupanin-en-uzun-5-nehri")
items = topic["maddeler"]
N = len(items)
VAL = [m["deger"] for m in items]                  # 1870 2201 2428 2850 3530

PAPER = (240, 228, 200)
INK = (30, 44, 72)
RIVER = (40, 112, 182)
RIVER_LT = (120, 170, 215)
TERRA = (182, 78, 46)
DGOLD = (176, 118, 10)
CARD = (250, 243, 226)

tl = Timeline(topic, OUT, extra={"hook": 0.4, "m0": 0.5, "m1": 0.5, "m2": 0.5, "m3": 0.5, f"m{N-1}": 1.4})
scenes, TOTAL = tl.scenes, tl.total

# ------------------------------------------------------------------ map geometry
X0, X1 = 150, 930                                   # 0 .. 3600 km
KM_MAX = 3600.0
def kx(km): return X0 + (X1 - X0) * km / KM_MAX
ROW_Y = [650, 745, 840, 935, 1030]
RULER_Y = 1092
TR_Y = 1168
TR_KM = 1600

def draw_window(j, a):
    dur = 1.3 + 1.7 * VAL[j] / VAL[-1]
    return a + 0.45, a + 0.45 + dur

def wiggle(x, j, amp=11):
    ph = j * 1.7
    env = clamp((x - X0) / 40) * 1.0
    return amp * env * math.sin((x - X0) / 34 + ph) * (0.55 + 0.45 * math.sin((x - X0) / 91 + ph * 2.3))

def river_pts(j, x_end, y0=None, amp=11):
    y0 = ROW_Y[j] if y0 is None else y0
    xs = np.arange(X0, x_end + 0.1, 4.0)
    if len(xs) == 0 or xs[-1] < x_end: xs = np.append(xs, x_end)
    return [(float(x), y0 + wiggle(x, j, amp)) for x in xs]

# ------------------------------------------------------------------ background parchment
def make_bg():
    r = np.random.default_rng(7)
    Wb, Hb = W + 80, H + 80
    yy, xx = np.mgrid[0:Hb, 0:Wb].astype(np.float32)
    base = np.array(PAPER, np.float32)[None, None, :] * np.ones((Hb, Wb, 1), np.float32)
    nz = r.standard_normal((Hb // 8 + 1, Wb // 8 + 1)).astype(np.float32)
    nz = np.array(Image.fromarray(((nz + 3) * 40).clip(0, 255).astype(np.uint8)).resize((Wb, Hb), Image.BICUBIC), np.float32) / 255 - 0.47
    fine = r.standard_normal((Hb, Wb)).astype(np.float32) * 3
    base += (nz * 22 + fine)[..., None]
    rr = np.hypot((xx - Wb / 2) / (Wb * 0.62), (yy - Hb / 2) / (Hb * 0.6))
    vig = np.clip(rr - 0.55, 0, 1) ** 1.4
    base -= (vig * 120)[..., None] * np.array([0.8, 1.0, 1.3], np.float32)
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    deco = Image.new("RGBA", (Wb, Hb), (0, 0, 0, 0))
    d = ImageDraw.Draw(deco)
    # faint graticule (curved meridians / parallels)
    for k in range(-2, 12):
        y = 120 + k * 170
        d.line([(x, y + 30 * math.sin(x / 700 + 0.4)) for x in range(0, Wb, 20)], fill=INK + (26,), width=2)
    for k in range(-1, 9):
        x = 40 + k * 150
        d.line([(x + 40 * math.sin(y / 900 + k), y) for y in range(0, Hb, 20)], fill=INK + (22,), width=2)
    # compass rose, bottom right (decorative, outside text)
    cx, cy, R = Wb - 170, Hb - 300, 90
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=INK + (70,), width=3)
    d.ellipse([cx - R * 0.8, cy - R * 0.8, cx + R * 0.8, cy + R * 0.8], outline=INK + (45,), width=2)
    for k in range(8):
        ang = k * math.pi / 4; L = R * (1.15 if k % 2 == 0 else 0.7)
        p1 = (cx + L * math.cos(ang), cy + L * math.sin(ang))
        pa = (cx + 12 * math.cos(ang + math.pi / 2), cy + 12 * math.sin(ang + math.pi / 2))
        pb = (cx + 12 * math.cos(ang - math.pi / 2), cy + 12 * math.sin(ang - math.pi / 2))
        d.polygon([p1, pa, (cx, cy), pb], fill=(TERRA if k == 6 else INK) + (80,))
    img.alpha_composite(deco)
    return img

BG = make_bg()

def paper(t):
    """Slow 'breathing' camera over the paper."""
    s = 1.0 + 0.02 * (0.5 + 0.5 * math.sin(t * 0.21))
    ox = 40 + 22 * math.sin(t * 0.13); oy = 40 + 26 * math.sin(t * 0.17 + 1)
    w, h = W / s, H / s
    return BG.crop((int(ox), int(oy), int(ox + w), int(oy + h))).resize((W, H), Image.BILINEAR)

# ------------------------------------------------------------------ drawing helpers
def poly(d, pts, col, width):
    if len(pts) >= 2:
        d.line(pts, fill=col, width=width, joint="curve")

def draw_boat(d, x, y, al):
    a = int(255 * al)
    d.polygon([(x - 26, y - 6), (x + 26, y - 6), (x + 16, y + 8), (x - 16, y + 8)], fill=(255, 252, 244, a), outline=INK + (a,))
    d.polygon([(x - 4, y - 6), (x - 4, y - 38), (x + 18, y - 8)], fill=(255, 252, 244, a), outline=INK + (a,))
    d.line([(x - 4, y - 6), (x - 4, y - 40)], fill=INK + (a,), width=3)

def draw_mouth(d, x, y, al, col=RIVER):
    a = int(230 * al)
    for k in range(3):
        yy = y - 16 + k * 16
        d.arc([x + 6, yy - 8, x + 22, yy + 8], 180, 360, fill=col + (a,), width=3)
        d.arc([x + 22, yy - 8, x + 38, yy + 8], 0, 180, fill=col + (a,), width=3)

def km_state(t, j):
    k, a, b = scenes[j + 1]
    r0, r1 = draw_window(j, a)
    p = prog(t, r0, r1)
    q = p * p * (3 - 2 * p) * 0.3 + p * 0.7
    return VAL[j] * q, p

def draw_row(d, t, j, current, al, gold=False):
    """River j at its row. current -> animated thick line with boat; else finished thin line + label."""
    if al <= 0: return
    if current:
        km, p = km_state(t, j)
    else:
        km, p = VAL[j], 1.0
    xe = kx(km)
    pts = river_pts(j, xe)
    col = DGOLD if gold else RIVER
    if current:
        poly(d, pts, RIVER_LT + (int(110 * al),), 22)
        poly(d, pts, col + (int(255 * al),), 10)
    else:
        poly(d, pts, col + (int(200 * al),), 7)
    # source dot
    d.ellipse([X0 - 9, ROW_Y[j] - 9, X0 + 9, ROW_Y[j] + 9], fill=INK + (int(255 * al),))
    if p >= 1:
        draw_mouth(d, xe, ROW_Y[j] + wiggle(xe, j), al * prog(t, 0, 1) if current else al, col)
    if current and 0 < p < 1:
        draw_boat(d, xe, ROW_Y[j] + wiggle(xe, j) - 4, al)
    # label above the line, once drawn
    if current:
        r1 = draw_window(j, scenes[j + 1][1])[1]
        la = al * ease_out(prog(t, r1, r1 + 0.4))
    else:
        la = al
    if la > 0:
        m = items[j]
        s = f"#{m['sira']}  {m['ad']}"
        lc = DGOLD if gold else INK
        fn = F("black", 36)
        d.text((X0 + 22, ROW_Y[j] - 22), s, font=fn, fill=lc + (int(255 * la),), anchor="ls",
               stroke_width=4, stroke_fill=PAPER + (int(230 * la),))
        v = f"·  {num(m['deger'])} km"
        d.text((X0 + 22 + fn.getlength(s) + 14, ROW_Y[j] - 22), v, font=F("bold", 34), fill=(DGOLD if gold else TERRA) + (int(255 * la),),
               anchor="ls", stroke_width=4, stroke_fill=PAPER + (int(230 * la),))
    # Tuna: 10 countries as 10 dots along the line
    if items[j]["ad"] == "Tuna" and p >= 1:
        k, a, b = scenes[j + 1]
        r1 = draw_window(j, a)[1]
        for c in range(10):
            ca = al * (ease_out(prog(t, r1 + 0.6 + c * 0.12, r1 + 0.9 + c * 0.12)) if current else 1)
            if ca <= 0: continue
            x = lerp(X0 + 40, kx(VAL[j]) - 30, c / 9)
            y = ROW_Y[j] + wiggle(x, j)
            d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=TERRA + (int(255 * ca),), outline=(255, 250, 240, int(255 * ca)), width=2)

def draw_ruler(d, al):
    if al <= 0: return
    a = int(255 * al)
    d.line([(X0, RULER_Y), (kx(3600), RULER_Y)], fill=INK + (a,), width=3)
    for km in range(0, 3601, 500):
        h = 16 if km % 1000 == 0 else 8
        d.line([(kx(km), RULER_Y - h), (kx(km), RULER_Y)], fill=INK + (a,), width=3)
    for km in (0, 1000, 2000, 3000):
        text(d, (kx(km), RULER_Y + 26), num(km), F("bold", 34), INK + (a,))
    d.text((X1, RULER_Y + 26), "km", font=F("bold", 34), fill=INK + (a,), anchor="rm")
    # familiar scale: Türkiye east-west
    x2 = kx(TR_KM)
    for xx in range(X0, int(x2), 22):
        d.line([(xx, TR_Y), (min(xx + 13, x2), TR_Y)], fill=TERRA + (a,), width=8)
    d.line([(X0, TR_Y - 14), (X0, TR_Y + 14)], fill=TERRA + (a,), width=4)
    d.line([(x2, TR_Y - 14), (x2, TR_Y + 14)], fill=TERRA + (a,), width=4)
    d.text((x2 + 18, TR_Y), "Türkiye boyu ≈ 1.600 km", font=F("bold", 34), fill=TERRA + (a,), anchor="lm")

def draw_counter(d, t, j, al):
    if al <= 0: return
    km, p = km_state(t, j)
    s = f"{num(int(round(km)))} km"
    f = F("black", 88)
    w = max(f.getlength("3.530 km"), f.getlength(s))
    y = 500
    d.rounded_rectangle([CX - w / 2 - 36, y - 60, CX + w / 2 + 36, y + 60], 30, fill=CARD + (int(235 * al),),
                        outline=INK + (int(220 * al),), width=4)
    done = p >= 1
    text(d, (CX, y), s, f, ((DGOLD if j == N - 1 else TERRA) if done else INK) + (int(255 * al),))

def draw_header(d, t, j):
    k, a, b = scenes[j + 1]
    ap = ease_back(prog(t, a, a + 0.5)); out = prog(t, b - 0.3, b); al = clamp(ap) * (1 - out)
    if al <= 0: return
    if j == N - 1:
        r1 = draw_window(j, a)[1]
        rp = clamp(ease_back(prog(t, r1, r1 + 0.5))) * (1 - out)
        if rp > 0:
            text(d, (CX, 285), "AVRUPA REKORU", F("black", 56), DGOLD + (int(255 * rp),), stroke=4, stroke_fill=PAPER + (int(230 * rp),))
    else:
        text(d, (CX, 285), "NEHİR UZUNLUĞU", F("bold", 44), TERRA + (int(255 * al),), stroke=4, stroke_fill=PAPER + (int(220 * al),))
    text(d, (CX, 365 + 20 * (1 - ap)), f"{items[j]['sira']}. SIRA", F("black", 78), INK + (int(255 * al),),
         stroke=5, stroke_fill=PAPER + (int(230 * al),))

def draw_card(d, t, j):
    k, a, b = scenes[j + 1]; m = items[j]
    r1 = draw_window(j, a)[1]
    ap = ease_out(prog(t, r1 - 0.05, r1 + 0.4)); out = prog(t, b - 0.35, b)
    al = ap * (1 - out)
    if al <= 0: return
    top = 1225 + 50 * (1 - ap)
    acc = DGOLD if j == N - 1 else TERRA
    d.rounded_rectangle([118, top + 8, 978, top + 308], 34, fill=(60, 40, 20, int(60 * al)))
    d.rounded_rectangle([110, top, 970, top + 300], 34, fill=CARD + (int(245 * al),), outline=INK + (int(230 * al),), width=4)
    text(d, (205, top + 80), f"#{m['sira']}", F("black", 88), acc + (int(255 * al),))
    d.text((295, top + 58), m["ad"], font=fit_font("black", m["ad"], 640, 60), fill=INK + (int(255 * al),), anchor="lm")
    sub = f"{num(m['deger'])} km · {m['yer']}"
    d.text((295, top + 114), sub, font=fit_font("semi", sub, 640, 38), fill=acc + (int(255 * al),), anchor="lm")
    for n_, line in enumerate(m["bilgi"]):
        d.text((160, top + 192 + n_ * 54), line, font=F("bold", 42), fill=INK + (int(240 * al),), anchor="lm")

def draw_hook_river(d, t, a, b, al):
    """Decorative (not to scale) river winding across the page under the title."""
    p = ease_io(prog(t, a + 0.3, a + 3.0))
    xe = lerp(X0, X1, p)
    pts = [(x, 880 + 70 * math.sin((x - X0) / 95) + 18 * math.sin((x - X0) / 31)) for x in np.arange(X0, xe + 0.1, 4.0)]
    poly(d, pts, RIVER_LT + (int(110 * al),), 30)
    poly(d, pts, RIVER + (int(255 * al),), 13)
    d.ellipse([X0 - 11, 869, X0 + 11, 891], fill=INK + (int(255 * al),))
    if len(pts) > 1 and p < 1:
        draw_boat(d, pts[-1][0], pts[-1][1] - 4, al)
    if p >= 1:
        draw_mouth(d, X1, pts[-1][1], al)
    text(d, (X0 + 10, 960), "kaynak", F("bold", 34), INK + (int(220 * al * prog(t, a + 0.5, a + 1.0)),))
    text(d, (X1 - 20, 960 if pts[-1][1] < 900 else 800), "deniz", F("bold", 34), INK + (int(220 * al * prog(t, a + 2.8, a + 3.3)),))

def frame(t):
    i, k, a, b = tl.at(t)
    img = paper(t)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if k == "hook":
        out = prog(t, b - 0.5, b)
        for n_, (s, f, col, y) in enumerate([("AVRUPA'NIN", F("black", 76), INK, 330), ("EN UZUN", F("black", 128), RIVER, 450),
                                              ("5 NEHRİ", F("black", 128), INK, 580)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 60 * out + 30 * (1 - ap)), s, f, col + (int(255 * clamp(ap) * (1 - out)),), stroke=5, stroke_fill=PAPER + (int(240 * clamp(ap) * (1 - out)),))
        draw_hook_river(d, t, a, b, 1 - out)
        hp = ease_out(prog(t, 1.4, 1.9)) * (1 - out)
        if hp > 0:
            d.rounded_rectangle([130, 1160, 950, 1370], 34, fill=CARD + (int(235 * hp),), outline=TERRA + (int(230 * hp),), width=4)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1220 + n_ * 88), s, fit_font("black" if n_ else "bold", s, 760, 58),
                 (TERRA if n_ else INK) + (int(255 * hp),))
    elif k == "outro":
        ap = ease_back(prog(t, a + 0.1, a + 0.6)); al = clamp(ap)
        for j in range(N):
            draw_row(d, t, j, False, 1.0, gold=(j == N - 1))
        draw_ruler(d, 1.0)
        d.rounded_rectangle([110, 250, 970, 545], 40, fill=CARD + (int(240 * al),), outline=INK + (int(220 * al),), width=4)
        text(d, (CX, 340 + 30 * (1 - ap)), topic["kapanis_ust"], fit_font("black", topic["kapanis_ust"], 760, 76), INK + (int(255 * al),))
        text(d, (CX, 455 + 30 * (1 - ap)), topic["kapanis_vurgu"], fit_font("black", topic["kapanis_vurgu"], 760, 100), RIVER + (int(255 * al),))
        cp = ease_out(prog(t, a + 0.6, a + 1.1))
        if cp > 0:
            d.rounded_rectangle([170, 1260, 910, 1380], 30, fill=RIVER + (int(240 * cp),))
            text(d, (CX, 1320), "Yorumlara yaz  ·  Takip et", F("bold", 46), (255, 255, 255, int(255 * cp)))
    else:
        j = int(k[1:])
        al = prog(t, a, a + 0.35) * (1 - prog(t, b - 0.3, b))
        rows_al = ease_out(prog(t, a, a + 0.4)) if j == 0 else 1.0
        for jj in range(j):
            draw_row(d, t, jj, False, rows_al * 0.85)
        draw_row(d, t, j, True, rows_al, gold=(j == N - 1))
        draw_ruler(d, rows_al)
        draw_header(d, t, j)
        draw_counter(d, t, j, al)
        draw_card(d, t, j)
    img.alpha_composite(lay)
    return img.convert("RGB")

# ------------------------------------------------------------------ audio
def water(total, sr=44100):
    """Soft flowing-water texture while a river is being drawn."""
    n = int((total + 1) * sr); r = np.random.default_rng(21)
    nz = r.standard_normal(n)
    hp = nz - np.convolve(nz, np.ones(30) / 30, mode="same")
    lp = np.convolve(hp, np.ones(6) / 6, mode="same")
    t = np.arange(n) / sr
    mod = 0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t) * np.sin(2 * np.pi * 0.23 * t + 1)
    env = np.zeros(n)
    for j in range(N):
        r0, r1 = draw_window(j, scenes[j + 1][1])
        s, e = int(r0 * sr), int((r1 + 0.3) * sr)
        ramp = np.ones(e - s); m = int(0.3 * sr)
        ramp[:m] = np.linspace(0, 1, m); ramp[-m:] = np.linspace(1, 0, m)
        env[s:e] = ramp
    a0, a1 = scenes[0][1] + 0.3, scenes[0][1] + 3.2
    s, e = int(a0 * sr), int(a1 * sr); env[s:e] = np.maximum(env[s:e], np.sin(np.linspace(0, np.pi, e - s)))
    return lp * mod * env * 0.09

def build_audio():
    bed = soft_music(TOTAL, bpm=78) * 0.95 + ambient_bed(TOTAL, root=49.0, chord=(196, 246.9, 293.7), seed=22) * 0.25
    wt = water(TOTAL); bed[:len(wt)] += wt[:len(bed)]
    for j in range(N):
        k, a, b = scenes[j + 1]
        r0, r1 = draw_window(j, a)
        add_sound(bed, a + 0.05, whoosh(dur=0.6, seed=60 + j) * 0.5)
        add_sound(bed, r1, ping(f=1046 if j < N - 1 else 784))
        add_sound(bed, r1 + 0.05, pop() * 0.6)
    add_sound(bed, scenes[-1][1] + 0.1, whoosh(dur=1.0, seed=70) * 0.6)
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        ts = [1.6, scenes[0][2] - 0.8]
        for j in (0, 3, 4):
            k, a, b = scenes[j + 1]; ts.append(draw_window(j, a)[1] + (2.0 if j == 3 else 1.0))
        k, a, b = scenes[5]; ts.insert(4, draw_window(4, a)[0] + 1.0)
        ts.append(scenes[-1][1] + 2.0)
        print([round(x, 1) for x in ts], round(TOTAL, 1))
        print(stills(frame, ts, OUT)); sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, round(TOTAL, 1), check(out, topic))
