"""Özel video: 'Tamamı Avrupa'da olan en büyük 5 ülke' — kâğıda yayılan suluboya lekeleri.
Krem renkli, dokulu bir suluboya kâğıdının ortasında kurşun kalemle çizilmiş kesik bir daire durur:
Türkiye'nin yüzölçümü (tanıdık ölçek). Her maddede tam ortaya bir damla düşer ve ülkenin alanı kadar
(alanla ölçekli) düzensiz kenarlı bir suluboya lekesi olarak yayılır; kenarlar suluboyadaki gibi koyulaşır,
çevresine minik boya sıçramaları dağılır, üstte bin km² sayacı leke büyüdükçe dolar. Yeni ülkeye geçerken
eski leke solar ve yalnızca kendi renginde ince bir kalem konturu olarak kalır; böylece halkalar dıştan
dışa büyür ve hepsinin Türkiye dairesinin içinde kaldığı görünür. Kartta "Türkiye'nin %X'i".
Renk dünyası: açık krem kâğıt + koyu mürekkep yazılar (son günlerin koyu zeminlerinin tersine);
ultramarin, viridyan, alizarin kırmızısı, menekşe; #1'de koyu altın sarısı. Kamera: kâğıt çok yavaş
çapraz kayar ve her damlada hafifçe yakınlaşır. Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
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
RT = 300                                            # Türkiye dairesinin yarıçapı (px)
CY0 = 850                                           # leke merkezi (y)
PAPER = (244, 237, 224)
INK = (38, 36, 52)
PENCIL = (96, 92, 104)
COL = [(52, 92, 196), (34, 140, 112), (200, 48, 74), (126, 82, 176), (226, 160, 20)]
TXT = [(40, 70, 160), (22, 110, 86), (170, 36, 60), (104, 64, 150), (170, 110, 0)]
GROW0, GROW = 0.40, 1.9                             # leke a+GROW0'da başlar, GROW sn'de yayılır

def pct_text(v):
    p = int(round(100 * v / TR))
    suf = {1: "'i", 2: "'si", 3: "'ü", 4: "'ü", 5: "'i", 6: "'sı", 7: "'si", 8: "'i", 9: "'u"}
    if p % 10: s = suf[p % 10]
    else: s = {10: "'u", 20: "'si", 30: "'u", 40: "'ı", 50: "'si", 60: "'ı", 70: "'i", 80: "'i", 90: "'ı"}[p % 100]
    return f"Türkiye'nin %{p}{s}"

# ---------------------------------------------------------------- timeline
tl = Timeline(topic, OUT, extra={"hook": 0.4, "m0": 0.8, "m1": 0.8, "m2": 0.8, "m3": 0.8, "m4": 1.6})
scenes, TOTAL = tl.scenes, tl.total

def camera(t):
    """(dx, dy, zoom) of the paper."""
    i, k, a, b = tl.at(t)
    dx = 10 * math.sin(t * 0.21); dy = 8 * math.cos(t * 0.17)
    z = 1.0
    if k.startswith("m"):
        z = 0.97 + 0.04 * ease_io(prog(t, a, b))
    return dx, dy, z

# ---------------------------------------------------------------- paper
def make_paper():
    rng = np.random.default_rng(7)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    img = np.ones((H, W, 3), np.float32) * np.array(PAPER, np.float32)
    low = np.array(Image.fromarray((rng.random((24, 14)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    img *= (0.975 + 0.035 * low)[..., None]
    fib = np.array(Image.fromarray((rng.random((H // 3, W // 3)) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 255
    img *= (0.985 + 0.02 * fib)[..., None]
    img += rng.normal(0, 2.2, (H, W, 1)).astype(np.float32)
    r = np.hypot(xx - CX, yy - CY0) / 1250
    img *= (1.02 - 0.12 * np.clip(r, 0, 1) ** 2)[..., None]
    return np.clip(img, 0, 255).astype(np.uint8)

PAPER_NP = make_paper()

# ---------------------------------------------------------------- watercolor stains
BOX = 2 * (RT + 70)                                 # local square the stains are painted in
_yy, _xx = np.mgrid[0:BOX, 0:BOX].astype(np.float32)
DIST = np.hypot(_xx - BOX / 2, _yy - BOX / 2)
ANG = np.arctan2(_yy - BOX / 2, _xx - BOX / 2)
NB = 720
AIDX = ((ANG + math.pi) / (2 * math.pi) * NB).astype(np.int32) % NB
def _noise(seed, n=26):
    r = np.random.default_rng(seed)
    a = Image.fromarray((r.random((n, n)) * 255).astype(np.uint8)).resize((BOX, BOX), Image.BICUBIC)
    return np.array(a, np.float32) / 255
def _edge(seed):
    r = np.random.default_rng(seed); th = np.linspace(-math.pi, math.pi, NB, endpoint=False)
    e = np.zeros(NB)
    for k_, amp in [(3, 0.022), (5, 0.016), (8, 0.012), (13, 0.008), (21, 0.006), (34, 0.004)]:
        e += amp * np.sin(k_ * th + r.uniform(0, 6.3))
    return e
EDGE = [_edge(100 + j) for j in range(N)] + [_edge(200 + j) for j in range(N)]
GRAN = [_noise(300 + j) for j in range(N)]
FINE = [_noise(400 + j, 90) for j in range(N)]
RAD = [RT * math.sqrt(v / TR) for v in VAL]

def stain_alpha(j, R, wob):
    """alpha field (BOX x BOX) of stain j with radius R; wob: 0..1 extra wobble while wet."""
    e = EDGE[j] + wob * 0.6 * EDGE[N + j]
    rho = DIST / (R * (1 + e[AIDX]) + 1e-3)
    inside = np.clip((1.0 - rho) / 0.025, 0, 1)
    body = 0.42 + 0.20 * GRAN[j] + 0.06 * FINE[j] + 0.38 * np.clip(rho, 0, 1) ** 7
    return inside * body, rho

def paint(arr, j, R, al, cx, cy, wob=0.0, z=1.0):
    """multiply-blend a watercolor stain onto arr (H,W,3 float) around (cx, cy)."""
    if al <= 0 or R < 2: return
    a, rho = stain_alpha(j, R / z, wob)
    a = a * al
    x0 = int(round(cx - BOX / 2)); y0 = int(round(cy - BOX / 2))
    c = np.array(COL[j], np.float32) / 255
    dark = 1 - 0.25 * np.clip(rho, 0, 1) ** 8
    tint = 1 - a[..., None] * (1 - c[None, None, :] * dark[..., None])
    sx0, sy0 = max(0, -x0), max(0, -y0)
    X0, Y0 = max(0, x0), max(0, y0)
    X1, Y1 = min(W, x0 + BOX), min(H, y0 + BOX)
    arr[Y0:Y1, X0:X1] *= tint[sy0:sy0 + (Y1 - Y0), sx0:sx0 + (X1 - X0)]

def outline_pts(j, R, cx, cy, n=240):
    th = np.linspace(-math.pi, math.pi, n, endpoint=False)
    e = 0.5 * EDGE[j][((th + math.pi) / (2 * math.pi) * NB).astype(int) % NB]
    return [(cx + R * (1 + ee) * math.cos(a), cy + R * (1 + ee) * math.sin(a)) for a, ee in zip(th, e)] + []

SPL = []                                             # paint splatters per country
for j in range(N):
    r = np.random.default_rng(500 + j); s = []
    for _ in range(14):
        ang = r.uniform(0, 2 * math.pi); dd = r.uniform(1.04, 1.22)
        s.append((ang, dd, r.uniform(3, 9)))
    SPL.append(s)

def dashed_circle(d, cx, cy, R, col, width=3, n=64, on=0.55):
    for q in range(n):
        a0 = 2 * math.pi * q / n; a1 = a0 + 2 * math.pi / n * on
        d.arc([cx - R, cy - R, cx + R, cy + R], math.degrees(a0), math.degrees(a1), fill=col, width=width)

# ---------------------------------------------------------------- texts
def header(d, t, j, a, al):
    if al <= 0: return
    A = int(255 * al)
    f = fit_font("black", "TAMAMI AVRUPA'DA EN BÜYÜK ÜLKELER", 800, 46)
    text(d, (CX, 262), "TAMAMI AVRUPA'DA EN BÜYÜK ÜLKELER", f, INK + (A,))
    p = ease_out(prog(t, a + GROW0, a + GROW0 + GROW))
    v = VAL[j] * p * p
    s = num(round(v, 1)) if p < 1 else num(VAL[j])
    if "," not in s: s += ",0"
    col = TXT[j]
    f1, f2 = F("black", 104), F("bold", 50)
    w1, w2 = f1.getlength(s), f2.getlength(" bin km²")
    x0 = CX - (w1 + w2) / 2
    d.text((x0, 398), s, font=f1, fill=col + (A,), anchor="ls")
    d.text((x0 + w1, 398), " bin km²", font=f2, fill=INK + (A,), anchor="ls")

def legend(d, t, j, al):
    if al <= 0: return
    f = F("bold", 32)
    labs = [("Türkiye", None)] + [(items[q]["ad"], COL[q]) for q in range(j)]
    widths = [f.getlength(s) + 46 for s, _ in labs]
    x = CX - (sum(widths) + 22 * (len(labs) - 1)) / 2
    y = 1205
    for (s, c), w in zip(labs, widths):
        if c is None:
            dashed_circle(d, x + 14, y, 12, PENCIL + (int(255 * al),), width=3, n=10)
        else:
            d.ellipse([x + 2, y - 12, x + 26, y + 12], fill=c + (int(200 * al),), outline=c + (int(255 * al),), width=2)
        d.text((x + 36, y), s, font=f, fill=INK + (int(235 * al),), anchor="lm")
        x += w + 22

def draw_card(d, t, j, a, b):
    m = items[j]
    st = a + GROW0 + GROW * 0.55
    ap = ease_out(prog(t, st, st + 0.45)); out = prog(t, b - 0.3, b)
    al = ap * (1 - out)
    if al <= 0: return
    A = lambda x: int(x * al)
    top = 1260 + 40 * (1 - ap)
    col = TXT[j]
    d.rounded_rectangle([120, top, 960, top + 272], 30, fill=(252, 248, 240, A(240)), outline=col + (A(230),), width=4)
    text(d, (205, top + 62), f"#{m['sira']}", F("black", 78), col + (A(255),))
    d.text((290, top + 62), m["yer"], font=F("bold", 42), fill=INK + (A(250),), anchor="lm")
    for k, line in enumerate(m["bilgi"]):
        lf = fit_font("semi", line, 740, 38)
        d.text((170, top + 140 + k * 48), line, font=lf, fill=INK + (A(240),), anchor="lm")
    d.text((170, top + 238), "≈ " + pct_text(VAL[j]), font=F("bold", 36), fill=col + (A(255),), anchor="lm")

def name_in_stain(d, t, j, a, b, cx, cy):
    p = ease_back(prog(t, a + GROW0 + GROW * 0.45, a + GROW0 + GROW * 0.45 + 0.5)); out = prog(t, b - 0.3, b)
    al = clamp(p) * (1 - out)
    if al <= 0: return
    s = items[j]["ad"]
    f = fit_font("black", s, 2 * RAD[j] * 0.82, 84 if j < N - 1 else 90)
    text(d, (cx, cy + 24 * (1 - p)), s, f, (255, 255, 255, int(255 * al)), stroke=6, stroke_fill=TXT[j] + (int(255 * al),))

# ---------------------------------------------------------------- frame
def stain_center(t):
    dx, dy, z = camera(t)
    return CX + dx, CY0 + dy, z

def frame(t):
    i, k, a, b = tl.at(t)
    arr = PAPER_NP.astype(np.float32)
    cx, cy, z = stain_center(t)

    if k == "hook":
        out = prog(t, b - 0.45, b)
        # a few loose colour drops fall and bloom on the paper (no answer, just palette)
        for q, (ox, oy, rr, tt) in enumerate([(-170, -60, 90, 0.5), (150, 40, 110, 0.9), (-40, 170, 80, 1.3), (120, -190, 70, 1.7)]):
            p = ease_out(prog(t, tt, tt + 1.0))
            paint(arr, q, rr * p, 0.85 * (1 - out), cx + ox, cy + 60 + oy, wob=1 - p)
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img, "RGBA")
        dashed_circle(d, cx, cy + 60, RT * ease_out(prog(t, 0.2, 1.2)), PENCIL + (int(200 * (1 - out)),), width=3)
        pul = 0.5 + 0.5 * math.sin(t * 3)
        text(d, (cx, cy + 60), "?", F("black", 190 + 10 * pul), INK + (int(225 * (1 - out)),), stroke=6, stroke_fill=PAPER + (230,))
        for n_, (s, f, col, y) in enumerate([("TAMAMI AVRUPA'DA", F("black", 80), INK, 300),
                                              ("EN BÜYÜK", F("black", 112), (200, 48, 74), 410),
                                              ("5 ÜLKE", F("black", 132), INK, 535)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 60 * out + 30 * (1 - ap)), s, f, col + (int(255 * clamp(ap) * (1 - out)),), stroke=6, stroke_fill=PAPER + (240,))
        hp = ease_out(prog(t, 1.0, 1.5)) * (1 - out)
        d.rounded_rectangle([120, 1255, 960, 1465], 34, fill=(252, 248, 240, int(235 * hp)), outline=INK + (int(220 * hp),), width=4)
        for n_, s in enumerate(topic["kanca"]):
            f = fit_font("bold", s, 780, 50)
            text(d, (CX, 1317 + n_ * 82), s, f, INK + (int(255 * hp),))
        return img

    if k == "outro":
        ap = ease_out(prog(t, a, a + 0.9))
        sc = 0.42; gap = 280
        POS = [(CX - gap, 790), (CX, 790), (CX + gap, 790), (CX - gap / 2, 1125), (CX + gap / 2, 1125)]
        for j in range(N):
            p = ease_out(prog(t, a + 0.15 + j * 0.15, a + 0.85 + j * 0.15))
            paint(arr, j, RAD[j] * sc * p, 0.95, POS[j][0], POS[j][1], wob=1 - p)
        img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img, "RGBA")
        for j in range(N):
            X, Y = POS[j]
            dashed_circle(d, X, Y, RT * sc, PENCIL + (int(190 * ap),), width=3, n=36)
            s = items[j]["ad"]
            text(d, (X, Y + RT * sc + 34), s, fit_font("bold", s, gap - 20, 38), INK + (int(255 * ap),))
        text(d, (CX, 590), "Kesik daire: Türkiye", F("semi", 36), PENCIL + (int(240 * ap),))
        bp = ease_back(prog(t, a + 0.3, a + 0.8)); bal = clamp(bp)
        d.rounded_rectangle([120, 260, 960, 500], 40, fill=(252, 248, 240, int(235 * bal)), outline=TXT[4] + (int(230 * bal),), width=4)
        text(d, (CX, 335 + 30 * (1 - bp)), topic["kapanis_ust"], F("black", 76), INK + (int(255 * bal),))
        text(d, (CX, 435 + 30 * (1 - bp)), topic["kapanis_vurgu"], F("black", 80), TXT[4] + (int(255 * bal),))
        d.rounded_rectangle([170, 1370, 910, 1470], 30, fill=INK + (int(225 * bal),))
        text(d, (CX, 1420), "Yorumlara yaz  ·  Takip et", F("bold", 44), PAPER + (int(250 * bal),))
        return img

    j = int(k[1:])
    if j > 0:                                        # previous stain fades out
        fo = 1 - ease_io(prog(t, a, a + 0.6))
        paint(arr, j - 1, RAD[j - 1] * z, 0.95 * fo, cx, cy)
    p = ease_out(prog(t, a + GROW0, a + GROW0 + GROW))
    paint(arr, j, RAD[j] * z * p, 0.95, cx, cy, wob=(1 - p), z=1.0)
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(img, "RGBA")

    # falling drop
    dp = prog(t, a + 0.05, a + GROW0 + 0.02)
    if 0 < dp < 1:
        yy = lerp(cy - 520, cy, dp ** 2)
        d.ellipse([cx - 14, yy - 22, cx + 14, yy + 14], fill=COL[j] + (230,))
    # splatters
    if p > 0:
        for ang, dd, rr in SPL[j]:
            sp = clamp((p - 0.15) * 3)
            R = RAD[j] * z * dd * (0.7 + 0.3 * sp)
            x = cx + R * math.cos(ang); y = cy + R * math.sin(ang)
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=COL[j] + (int(150 * sp),))
    # Türkiye scale + previous outlines
    dashed_circle(d, cx, cy, RT * z, PENCIL + (235,), width=4)
    lx, ly = cx + RT * z * 0.74, cy - RT * z * 0.74
    d.text((lx + 6, ly - 10), "Türkiye", font=F("bold", 34), fill=PENCIL + (255,), anchor="ls")
    for q in range(j):
        gal = ease_out(prog(t, a + 0.3, a + 0.8)) if q == j - 1 else 1.0
        pts = outline_pts(q, RAD[q] * z, cx, cy)
        d.line(pts + [pts[0]], fill=COL[q] + (int(230 * gal),), width=3)
    if j == N - 1:                                   # #1: golden sparkles once the stain settles
        sp = prog(t, a + GROW0 + GROW, a + GROW0 + GROW + 1.6)
        if 0 < sp < 1:
            rr_ = np.random.default_rng(9)
            for q in range(26):
                ang = rr_.uniform(0, 2 * math.pi); dd = rr_.uniform(0.3, 1.0) * RAD[j] * z
                ph = clamp(sp * 2.2 - q / 26)
                if 0 < ph < 1:
                    s_ = 10 * math.sin(math.pi * ph)
                    x, y = cx + dd * math.cos(ang), cy + dd * math.sin(ang)
                    d.polygon([(x, y - s_), (x + s_ * 0.3, y), (x, y + s_), (x - s_ * 0.3, y)], fill=(255, 250, 220, 230))
                    d.polygon([(x - s_, y), (x, y - s_ * 0.3), (x + s_, y), (x, y + s_ * 0.3)], fill=(255, 250, 220, 230))
    name_in_stain(d, t, j, a, b, cx, cy)
    hal = ease_out(prog(t, scenes[1][1] - 0.1, scenes[1][1] + 0.4))
    header(d, t, j, a, hal)
    legend(d, t, j, ease_out(prog(t, scenes[1][1] + 0.2, scenes[1][1] + 0.6)))
    draw_card(d, t, j, a, b)
    return img

# ---------------------------------------------------------------- audio
def drip(sr=44100, f0=900):
    x = np.arange(int(0.35 * sr)) / sr
    return 0.22 * np.sin(2 * np.pi * (f0 + 1400 * np.exp(-x / 0.02)) * x) * np.exp(-x / 0.07)

def build_audio():
    bed = soft_music(TOTAL, bpm=80)
    amb = ambient_bed(TOTAL, root=49.0, chord=(196.0, 246.9, 293.7)); n = min(len(bed), len(amb))
    bed[:n] += 0.3 * amb[:n]
    for tt in (0.5, 0.9, 1.3, 1.7):
        add_sound(bed, tt, drip(f0=700 + 120 * tt) * 0.6)
    for j in range(N):
        _, a, b = scenes[j + 1]
        add_sound(bed, a, whoosh())
        add_sound(bed, a + GROW0, drip())
        add_sound(bed, a + GROW0 + GROW * 0.45, pop())
        add_sound(bed, a + GROW0 + GROW + 0.05, ping(f=1100 if j < N - 1 else 1480))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        sc_ = scenes
        print(stills(frame, [1.8, sc_[1][1] + 1.2, sc_[1][2] - 0.5, sc_[3][2] - 0.5, sc_[4][2] - 0.5, sc_[5][1] + 0.3,
                             sc_[5][2] - 0.6, sc_[6][1] + 1.5], OUT))
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
