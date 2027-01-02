"""Özel video: 'Sesin en hızlı ilerlediği 5 madde' — 1 km'lik ses yarışı.
Karanlık bir ses stüdyosu / osiloskop ekranı: beş yatay yarış şeridi, her şeridin solunda küçük bir hoparlör,
sağında 1 km bitiş bayrağı. Her maddede o maddenin ses darbesi (parlayan ")))" dalga cephesi, arkasında
titreşen sinüs izi) 1 km'yi koşar; üstte kronometre GERÇEK süreyi sayar (2,915 s ... ), hızlılar için
"AĞIR ÇEKİM ×N" yazar. Her sahnede daha önce açılmış maddeler de AYNI ağır çekimde yeniden koşar: yeni madde
bitişe vardığında yavaşlar yolda kalır ve nerede kaldıkları ("232 m") yazılır — gerçek bir yarış kıyası.
#1 şeridi sona kadar "?" olarak bekler. Tanıdık ölçek: hava şeridi 343 m ≈ Eyfel Kulesi notu.
Renk dünyası: sıcak kömür/grafit zemin, alt kenarda nabız atan ekolayzır çubukları, hoparlörden yayılan soluk
halkalar; lila (hava), camgöbeği (su), buz beyazı-mavi (buz), neon pembe (çelik), #1 altın.
Kamera: bitiş anında kısa sarsıntı + flaş, sahne boyunca çok hafif yakınlaşma.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("sesin-en-hizli-ilerledigi-5-madde")
items = topic["maddeler"]                     # smallest -> #1
N = len(items)
VAL = [m["deger"] for m in items]
UNIT = topic["birim"]

BG = (20, 17, 24)
INK = (238, 232, 244)
DIM = (150, 140, 165)
PANEL = (34, 29, 42)
COLS = [(196, 170, 255), (70, 220, 225), (190, 236, 255), (255, 92, 172), GOLD]

tl = Timeline(topic, OUT, extra={"hook": 0.4, "m0": 1.2, "m1": 0.8, "m2": 0.8, "m3": 0.9, "m4": 1.6, "outro": 1.0})
scenes, TOTAL = tl.scenes, tl.total

def sc(j):                       # (start, end) of item j's scene
    k, a, b = scenes[1 + j]; return a, b

REAL = [1000.0 / v for v in VAL]                    # real seconds to cover 1 km
RACE0 = 0.7                                          # race starts this long after scene start
DUR = [REAL[0]] + [1.7] * (N - 1)                    # on-screen race duration (air in real time)
SLOW = [DUR[j] / REAL[j] for j in range(N)]

def real_elapsed(t, j):
    a, _ = sc(j)
    return clamp((t - a - RACE0) / DUR[j]) * REAL[j]

def finish_t(j): return sc(j)[0] + RACE0 + DUR[j]

def fmt_s(x, dec=3):
    return f"{x:.{dec}f}".replace(".", ",")

# lanes
X0, X1 = 200, 900
LANE_Y = [560 + 122 * i for i in range(N)]            # top of each lane block
TRACK_DY = 66

def lane_state(t):
    """returns current scene index j (item) or None, plus per-lane progress (0..1) and whether racing."""
    i, k, a, b = tl.at(t)
    prog_ = [0.0] * N
    if k.startswith("m"):
        j = int(k[1:])
        el = real_elapsed(t, j)
        for q in range(j + 1):
            prog_[q] = min(1.0, el * VAL[q] / 1000.0 + 1e-9)
        return j, prog_
    if k == "outro":
        return N, [1.0] * N
    return -1, prog_

def revealed(q, j): return q <= j

# ---------------------------------------------------------------- drawing helpers
def background(t):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img, "RGBA")
    # vertical soft gradient
    for y in range(0, H, 8):
        s = y / H
        c = (int(20 + 10 * math.sin(s * 3)), int(17 + 4 * s), int(24 + 14 * (1 - s)))
        d.rectangle([0, y, W, y + 8], fill=c)
    # rings from the speaker column
    for r0 in range(6):
        r = ((t * 120 + r0 * 180) % 1080)
        al = int(26 * (1 - r / 1080))
        d.ellipse([X0 - 30 - r, 800 - r, X0 - 30 + r, 800 + r], outline=(200, 160, 255, al), width=3)
    # faint oscilloscope grid
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=(255, 255, 255, 9))
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=(255, 255, 255, 9))
    # equalizer at bottom (decor, below safe area)
    nb = 24; bw = W / nb
    for k in range(nb):
        h = 40 + 110 * (0.5 + 0.5 * math.sin(t * (3.1 + k * 0.37) + k * 1.3)) * (0.6 + 0.4 * math.sin(t * 1.7 + k))
        c = COLS[k % 4]
        d.rounded_rectangle([k * bw + 6, H - 60 - h, (k + 1) * bw - 6, H - 60], radius=6, fill=c + (60,))
    return img, d

def speaker(d, x, y, col, pulse=0.0):
    d.rectangle([x - 18, y - 9, x - 8, y + 9], fill=col)
    d.polygon([(x - 8, y - 9), (x + 6, y - 20), (x + 6, y + 20), (x - 8, y + 9)], fill=col)
    if pulse > 0:
        for k in range(2):
            r = 14 + 10 * k + 6 * pulse
            d.arc([x + 4 - r, y - r, x + 4 + r, y + r], -45, 45, fill=col + (int(200 * pulse),), width=3)

def flag(d, x, y):
    d.line([(x, y - 30), (x, y + 18)], fill=(230, 230, 230), width=3)
    s = 8
    for r in range(2):
        for c in range(3):
            fill = (240, 240, 240) if (r + c) % 2 == 0 else (30, 30, 30)
            d.rectangle([x + c * s, y - 30 + r * s, x + (c + 1) * s, y - 30 + (r + 1) * s], fill=fill)

def wave_trail(d, x_end, y, col, t, amp=14, alpha=230):
    if x_end <= X0 + 2: return
    pts = []
    for x in range(X0, int(x_end) + 1, 4):
        k = (x - X0) / 26.0
        fade = clamp((x_end - x) / 260.0) * 0.6 + 0.4 if x_end < X1 else 1.0
        pts.append((x, y + amp * fade * math.sin(k * 2 * math.pi / 2.2 - t * 14) * (0.35 if x_end >= X1 else 1)))
    d.line(pts, fill=col + (alpha,), width=4)

def pulse_front(d, x, y, col, t):
    for k in range(3):
        r = 18 + 14 * k
        d.arc([x - r - 20, y - r, x + r - 20, y + r], -55, 55, fill=col + (255 - 60 * k,), width=5)
    d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(255, 255, 255))

def draw_lanes(img, d, t, j, prog_):
    text(d, (X0 - 30, 520), "0", F("semi", 34), DIM)
    text(d, (X1, 520), "1 km", F("bold", 34), INK)
    i_, k_, a_, b_ = tl.at(t)
    for q in range(N):
        y0 = LANE_Y[q]; ty = y0 + TRACK_DY
        col = COLS[q]
        active = (q == j)
        is_rev = revealed(q, j)
        base_al = 255 if (is_rev or j < 0) else 150
        # lane panel
        d.rounded_rectangle([150, y0, 930, y0 + 112], radius=18,
                            fill=(PANEL[0], PANEL[1], PANEL[2], 235 if active else 170),
                            outline=col + (200,) if active else (255, 255, 255, 25), width=3 if active else 2)
        # label
        name = f"{items[q]['sira']}. {items[q]['ad']}" if is_rev else f"{items[q]['sira']}. ?"
        text(d, (172, y0 + 26), name, F("bold", 36), col if is_rev else DIM, anchor="lm")
        # track
        d.line([(X0, ty), (X1, ty)], fill=(255, 255, 255, 50), width=3)
        for km in range(1, 10):
            x = X0 + (X1 - X0) * km / 10
            d.line([(x, ty - 5), (x, ty + 5)], fill=(255, 255, 255, 45), width=2)
        flag(d, X1 + 6, ty)
        p = prog_[q]
        racing = j >= 0 and j < N and q <= j
        sp = 0.0
        if racing:
            a, _ = sc(j)
            sp = clamp(1 - abs(t - a - RACE0) / 0.5)
        speaker(d, X0 - 30, ty, col if is_rev else DIM, sp)
        if is_rev and p > 0:
            x = X0 + (X1 - X0) * p
            wave_trail(d, x, ty, col, t)
            if p < 1:
                pulse_front(d, x, ty, col, t)
            # right label: time when finished (in its own scene or later), or reached distance
            if p >= 1:
                text(d, (872, y0 + 26), fmt_s(REAL[q]) + " s", F("black", 36), col, anchor="rm")
            elif j < N and q < j and t > finish_t(j) - 0.02:
                m = VAL[q] * REAL[j]
                lx = clamp(x, 240, 860)
                text(d, (lx, y0 + 96), f"{num(round(m))} m", F("bold", 30), col, anchor="mm")

def draw_top(d, t, j):
    i, k, a, b = tl.at(t)
    if k == "hook":
        al = int(255 * prog(t, 0.1, 0.5))
        ys = [300, 385, 470]
        fonts = [F("black", 84), fit_font("black", topic["baslik"][1], 800, 84), F("black", 84)]
        for s, y, fnt, c in zip(topic["baslik"], ys, fonts, [INK, COLS[3], INK]):
            d.text((CX, y), s, font=fnt, fill=c + (al,), anchor="mm")
        return
    if k == "outro":
        text(d, (CX, 280), "1 KM'LİK SES YARIŞI", F("black", 60), INK)
        text(d, (CX, 370), f"{fmt_s(REAL[0])} s  →  {fmt_s(REAL[-1])} s", F("black", 66), GOLD)
        text(d, (CX, 448), "aynı yol, 35 kat daha kısa sürede", F("semi", 36), DIM)
        return
    jj = int(k[1:])
    col = COLS[jj]
    text(d, (CX, 262), "1 KM'LİK SES YARIŞI", F("black", 56), INK)
    el = real_elapsed(t, jj)
    done = t >= finish_t(jj)
    box_c = col if done else INK
    d.rounded_rectangle([CX - 250, 310, CX + 250, 420], radius=24, fill=(10, 8, 14, 230), outline=col + (220,), width=4)
    text(d, (CX, 366), fmt_s(el) + " s", F("black", 88), box_c)
    lab = "GERÇEK ZAMAN" if SLOW[jj] < 1.2 else f"AĞIR ÇEKİM ×{round(SLOW[jj])}"
    if jj == 0 and t > finish_t(0) + 0.3:
        lab = "1 sn'de 343 m ≈ bir Eyfel Kulesi boyu"      # familiar scale
    text(d, (CX, 462), lab, fit_font("bold", lab, 780, 38), col)

def draw_card(d, t, j):
    i, k, a, b = tl.at(t)
    y0, y1 = 1190, 1530
    if k == "hook":
        al = int(255 * prog(t, 0.6, 1.0))
        d.rounded_rectangle([150, y0 + 30, 930, y1 - 40], radius=28, fill=PANEL + (int(230 * al / 255),))
        l1, l2 = topic["kanca"]
        d.text((CX, y0 + 130), l1, font=fit_font("bold", l1, 720, 48), fill=INK + (al,), anchor="mm")
        d.text((CX, y0 + 215), l2, font=fit_font("black", l2, 720, 64), fill=GOLD + (al,), anchor="mm")
        return
    if k == "outro":
        al = int(255 * prog(t, a + 0.2, a + 0.6))
        d.rounded_rectangle([150, y0 + 30, 930, y1 - 40], radius=28, fill=PANEL + (int(230 * al / 255),))
        d.text((CX, y0 + 125), topic["kapanis_ust"], font=F("bold", 60), fill=INK + (al,), anchor="mm")
        d.text((CX, y0 + 215), topic["kapanis_vurgu"], font=F("black", 76), fill=GOLD + (al,), anchor="mm")
        return
    m = items[j]; col = COLS[j]
    x = ease_back(prog(t, a + 0.05, a + 0.45))
    if x <= 0: return
    sh = int(40 * (1 - x))
    d.rounded_rectangle([150, y0 + sh, 930, y1 + sh], radius=28, fill=PANEL + (240,), outline=col + (230,), width=4)
    title = f"#{m['sira']}  {m['ad']}"
    text(d, (CX, y0 + 58 + sh), title, fit_font("black", title, 720, 76), col)
    text(d, (CX, y0 + 136 + sh), f"{num(m['deger'])} {UNIT}", F("black", 62), INK)
    text(d, (CX, y0 + 196 + sh), m["yer"], F("semi", 36), DIM)
    lines = [s for s in m["bilgi"] if s]
    for li, s in enumerate(lines):
        text(d, (CX, y0 + 256 + 44 * li + sh), s, fit_font("bold", s, 720, 38), INK)

def frame(t):
    img, d = background(t)
    j, prog_ = lane_state(t)
    draw_top(d, t, j)
    draw_lanes(img, d, t, j, prog_)
    draw_card(d, t, j if 0 <= j < N else 0)
    # finish flash + shake
    if 0 <= j < N:
        ft = finish_t(j)
        fl = clamp(1 - abs(t - ft) / 0.18) if t >= ft - 0.02 else 0
        if fl > 0:
            ty = LANE_Y[j] + TRACK_DY
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            od.ellipse([X1 - 90, ty - 90, X1 + 90, ty + 90], fill=COLS[j] + (int(150 * fl),))
            ov = ov.filter(ImageFilter.GaussianBlur(30))
            img.paste(ov, (0, 0), ov)
            dx = int(6 * fl * math.sin(t * 90))
            img = img.transform(img.size, Image.AFFINE, (1, 0, dx, 0, 1, 0), fillcolor=BG)
    # gentle zoom over each scene
    i, k, a, b = tl.at(t)
    z = 1 + 0.02 * prog(t, a, b)
    if z > 1.001:
        w2, h2 = int(W / z), int(H / z)
        img = img.crop(((W - w2) // 2, (H - h2) // 2, (W - w2) // 2 + w2, (H - h2) // 2 + h2)).resize((W, H), Image.BILINEAR)
    return img

# ---------------------------------------------------------------- audio
def chirp(dur, f0, f1, sr=44100):
    x = np.arange(int(dur * sr)) / sr
    f = f0 + (f1 - f0) * x / dur
    return 0.08 * np.sin(2 * np.pi * np.cumsum(f) / sr) * np.minimum(1, x / 0.02) * np.minimum(1, (dur - x) / 0.05)

def build_audio():
    bed = soft_music(TOTAL, bpm=92)
    amb = ambient_bed(TOTAL, root=46.2, chord=(185.0, 233.1, 277.2), seed=21); n = min(len(bed), len(amb))
    bed[:n] += 0.25 * amb[:n]
    for j in range(N):
        a, _ = sc(j)
        add_sound(bed, max(0, a - 0.25), whoosh(seed=5 + j) * 0.5)
        add_sound(bed, a + 0.1, pop())
        add_sound(bed, a + RACE0, chirp(DUR[j], 500 + 120 * j, 900 + 200 * j))
        add_sound(bed, finish_t(j), ping(f=1100 if j < N - 1 else 1480))
    add_sound(bed, scenes[-1][1] - 0.3, whoosh(seed=9))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        ts = [2.5, finish_t(0) + 0.8, finish_t(1) + 0.6, finish_t(2) - 0.6, finish_t(3) + 0.8,
              finish_t(4) + 0.8, scenes[-1][1] + 1.5]
        print(stills(frame, ts, OUT))
        print("toplam", TOTAL, [(k, round(a, 1), round(b, 1)) for k, a, b in scenes])
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
