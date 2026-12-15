"""Özel video: 'Dünyanın en kalabalık 5 adası' — turkuaz bir okyanusta adadan adaya yolculuk.
Kamera açık denizden başlar ve yatay kayarak sıradaki adaya gelir. Her ada kuşbakışı bir kum/yeşil
silüettir; üstü insan simgeleriyle dolar (1 simge = 1 milyon kişi), simge yoğunluğu her adada aynı,
yani ada ne kadar büyükse o kadar kalabalık. Altta bir nüfus çubuğu ve kesik "Türkiye 85,7 milyon" çizgisi:
tanıdık ölçek. Renk dünyası: tropik turkuaz deniz, kum beji, mercan/krem insanlar; #1'de altın.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("dunyanin-en-kalabalik-5-adasi")
items = topic["maddeler"]                           # smallest -> #1
N = len(items)
VAL = [m["deger"] for m in items]
TR = 85.7                                           # Türkiye nüfusu, milyon (TÜİK 2024)
SPACING = 1200                                      # world distance between islands
IY = 730                                            # island centre (screen y)
R0 = 300                                            # base radius of the #1 island
CREAM = (255, 240, 226)
CORAL = (255, 128, 102)
INK = (8, 40, 58)

# island shapes: (aspect x, aspect y, rotation deg, wobble seed) — roughly the real outlines' feel
SHAPES = [(1.55, 0.65, -40, 1), (0.70, 1.43, 8, 2), (0.70, 1.43, -6, 3), (1.60, 0.62, -32, 4), (1.35, 0.74, 4, 5)]

def radius(v): return R0 * math.sqrt(v / VAL[-1])

def wob(th, seed):
    return 1 + 0.10 * math.sin(2 * th + seed) + 0.06 * math.sin(3 * th + seed * 1.7) + 0.04 * math.sin(5 * th + seed * 0.6)

def shape_pt(j, rr, th):
    ax, ay, rot, sd = SHAPES[j]
    R = radius(VAL[j]) * rr * wob(th, sd)
    x, y = R * math.cos(th) * ax, R * math.sin(th) * ay
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return x * c - y * s, x * s + y * c

def outline(j, scale=1.0, n=120):
    return [shape_pt(j, scale, 2 * math.pi * k / n) for k in range(n)]

# pre-rendered island tiles (shallows + beach + land)
PAD = 640
def make_tile(j):
    im = Image.new("RGBA", (2 * PAD, 2 * PAD), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
    P = lambda pts: [(PAD + x, PAD + y) for x, y in pts]
    d.polygon(P(outline(j, 1.32)), fill=(120, 225, 225, 150))
    d.polygon(P(outline(j, 1.16)), fill=(150, 235, 225, 200))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22)))
    d = ImageDraw.Draw(im, "RGBA")
    d.polygon(P(outline(j, 1.06)), fill=(242, 222, 170, 255))
    d.polygon(P(outline(j, 0.98)), fill=(92, 168, 98, 255))
    rng = np.random.default_rng(j + 10)
    for _ in range(40):                              # darker hills
        rr, th = math.sqrt(rng.uniform(0, 0.7)), rng.uniform(0, 2 * math.pi)
        x, y = shape_pt(j, rr, th); r = rng.uniform(14, 34)
        d.ellipse([PAD + x - r, PAD + y - r * 0.7, PAD + x + r, PAD + y + r * 0.7], fill=(70, 146, 84, 150))
    return im

TILES = [make_tile(j) for j in range(N)]

# people positions: sunflower layout inside the island, one per million
GOLDEN = math.radians(137.508)
def people(j):
    n = int(round(VAL[j]))
    return [shape_pt(j, 0.84 * math.sqrt((k + 0.5) / n), k * GOLDEN) for k in range(n)]
PEOPLE = [people(j) for j in range(N)]

tl = Timeline(topic, OUT, extra={"hook": 0.5, "m4": 1.4})
scenes, TOTAL = tl.scenes, tl.total
PAN = 1.0

def fill_window(j):
    _, a, b = scenes[j + 1]
    return a + PAN + 0.1, a + PAN + 0.1 + min(2.8, (b - a) - PAN - 1.6)

def cam_x(t):
    i, k, a, b = tl.at(t)
    if k == "hook": return -SPACING + 20 * math.sin(t * 0.6)
    if k == "outro": return (N - 1) * SPACING
    j = int(k[1:]); x0 = (j - 1) * SPACING
    return lerp(x0, j * SPACING, ease_io(prog(t, a, a + PAN)))

def count_at(j, t):
    """people shown on island j at time t (float, 0..n)."""
    i, k, a, b = tl.at(t)
    if k == "hook": return 0.0
    cur = N if k == "outro" else int(k[1:])
    if j < cur: return float(len(PEOPLE[j]))
    if j > cur: return 0.0
    f0, f1 = fill_window(j)
    return len(PEOPLE[j]) * ease_io(prog(t, f0, f1))

# ---------------------------------------------------------------- sea
def make_sea():
    ys = np.arange(H)[:, None]
    top, bot = np.array([34, 170, 190]), np.array([6, 74, 112])
    col = top + (bot - top) * (ys / H) ** 0.9
    img = np.repeat(col[:, None, :], W, 1).reshape(H, W, 3)
    return Image.fromarray(img.astype(np.uint8), "RGB").convert("RGBA")
SEA = make_sea()
rng = np.random.default_rng(15)
WAVES = [(rng.uniform(0, 3000), rng.uniform(0, H), rng.uniform(26, 60), rng.uniform(0, 6.28)) for _ in range(120)]

def draw_waves(d, cam, t):
    for wx, wy, ln, ph in WAVES:
        x = (wx - cam * 0.9 + t * 14) % 3000 - 960
        if x < -80 or x > W + 80: continue
        y = wy + 6 * math.sin(t * 1.3 + ph)
        a = int(60 + 50 * math.sin(t * 1.7 + ph))
        d.arc([x - ln, y - 10, x + ln, y + 10], 200, 340, fill=(220, 250, 255, max(0, a)), width=3)

# ---------------------------------------------------------------- people
def draw_person(d, x, y, s, col, al):
    if al <= 0 or s < 0.2: return
    a = int(255 * al)
    d.ellipse([x - 5 * s + 2, y - 2 * s + 3, x + 9 * s, y + 13 * s + 3], fill=(20, 60, 40, int(70 * al)))   # shadow
    d.rounded_rectangle([x - 8 * s, y - 1 * s, x + 8 * s, y + 12 * s], int(5 * s), fill=col + (a,), outline=INK + (int(160 * al),), width=1)
    d.ellipse([x - 5.5 * s, y - 13 * s, x + 5.5 * s, y - 2 * s], fill=col + (a,), outline=INK + (int(160 * al),), width=1)

def draw_island(img, j, sx, t):
    if sx < -PAD or sx > W + PAD: return
    img.alpha_composite(TILES[j], (int(sx - PAD), int(IY - PAD)))
    d = ImageDraw.Draw(img, "RGBA")
    c = count_at(j, t); n = int(math.ceil(c))
    col = GOLD if j == N - 1 else CREAM
    for k in range(n):
        x, y = PEOPLE[j][k]
        grow = clamp(c - k) if k == n - 1 else 1.0
        sc = 1.15 * max(0.0, ease_back(clamp(grow))) if grow < 1 else 1.15
        bob = 1.5 * math.sin(t * 3 + k * 0.7)
        draw_person(d, sx + x, IY + y + bob, sc, col, clamp(grow * 2))

# ---------------------------------------------------------------- meter (population bar with Türkiye line)
BX0, BX1, BY = 160, 920, 1150
VMAX = 160.0
def bx(v): return BX0 + (BX1 - BX0) * v / VMAX

def draw_meter(d, t, al, cur, val):
    if al <= 0: return
    A = lambda x: int(x * al)
    d.rounded_rectangle([110, 1070, 970, 1220], 26, fill=(4, 30, 48, A(190)))
    # legend: one icon = one million
    draw_person(d, 168, 1106, 1.15, CREAM, al)
    d.text((190, 1104), "= 1 milyon kişi", font=F("bold", 34), fill=(255, 255, 255, A(235)), anchor="lm")
    d.rounded_rectangle([BX0, BY - 13, BX1, BY + 13], 13, fill=(34, 78, 98, A(255)))
    if val > 0:
        col = GOLD if cur == N - 1 else CORAL
        d.rounded_rectangle([BX0, BY - 13, max(BX0 + 26, bx(val)), BY + 13], 13, fill=col + (A(255),))
    for j in range(cur):                              # previous islands: small ticks
        x = bx(VAL[j]); d.line([(x, BY - 20), (x, BY + 20)], fill=(255, 255, 255, A(170)), width=3)
    x = bx(TR)                                        # Türkiye line
    for yy in range(BY - 30, BY + 20, 10):
        d.line([(x, yy), (x, yy + 5)], fill=(255, 255, 255, A(240)), width=4)
    d.text((x, 1198), f"Türkiye {num(TR)} milyon", font=F("bold", 32), fill=(255, 255, 255, A(235)), anchor="mm")

# ---------------------------------------------------------------- texts
def counter(d, t, j, al, reveal):
    if al <= 0: return
    c = count_at(j, t) / len(PEOPLE[j]); v = VAL[j] * c
    s = num(VAL[j]) if c >= 1 else f"{v:.1f}".replace(".", ",")
    A = int(255 * al)
    lab = "DÜNYANIN EN KALABALIK ADASI" if reveal > 0 else "NÜFUS"
    if reveal > 0:
        d.rounded_rectangle([120, 210, 960, 400], 34, fill=(4, 30, 48, int(200 * al * reveal)), outline=GOLD + (int(220 * al * reveal),), width=4)
    text(d, (CX, 250), lab, F("black", 42 if reveal > 0 else 36), (GOLD if reveal > 0 else (230, 250, 255)) + (A,), stroke=4, stroke_fill=INK + (A,))
    f1, f2 = F("black", 104), F("bold", 50)
    w1, w2 = f1.getlength(s), f2.getlength(" milyon")
    x0 = CX - (w1 + w2) / 2
    d.text((x0, 372), s, font=f1, fill=(GOLD if j == N - 1 else (255, 255, 255)) + (A,), anchor="ls", stroke_width=5, stroke_fill=INK + (A,))
    d.text((x0 + w1, 372), " milyon", font=f2, fill=(255, 255, 255, A), anchor="ls", stroke_width=4, stroke_fill=INK + (A,))

def draw_card(d, t, j, a, b):
    m = items[j]
    ap = ease_out(prog(t, a + PAN, a + PAN + 0.45)); out = prog(t, b - 0.3, b)
    al = ap * (1 - out)
    if al <= 0: return
    A = lambda x: int(x * al)
    top = 1250 + 50 * (1 - ap)
    col = GOLD if j == N - 1 else CORAL
    d.rounded_rectangle([100, top, 980, top + 285], 34, fill=(4, 30, 48, A(215)), outline=col + (A(230),), width=4)
    text(d, (192, top + 82), f"#{m['sira']}", F("black", 92), col + (A(255),))
    nf = fit_font("black", m["ad"], 660, 58)
    d.text((285, top + 58), m["ad"], font=nf, fill=(255, 255, 255, A(255)), anchor="lm")
    d.text((285, top + 114), m["yer"], font=F("semi", 34), fill=(170, 230, 235, A(240)), anchor="lm")
    for k, line in enumerate(m["bilgi"]):
        d.text((150, top + 186 + k * 50), line, font=F("bold", 38), fill=(255, 255, 255, A(240)), anchor="lm")

def frame(t):
    cam = cam_x(t)
    i, k, a, b = tl.at(t)
    img = SEA.copy(); d = ImageDraw.Draw(img, "RGBA")
    draw_waves(d, cam, t)
    for j in range(N):
        draw_island(img, j, CX + j * SPACING - cam, t)
    d = ImageDraw.Draw(img, "RGBA")
    hook_end = scenes[0][2]
    mal = ease_out(prog(t, hook_end - 0.2, hook_end + 0.5))
    if k == "hook":
        out = prog(t, b - 0.45, b)
        for n_, (s, f, col, y) in enumerate([("DÜNYANIN", F("black", 70), (255, 255, 255), 330),
                                              ("EN KALABALIK", F("black", 104), GOLD, 450),
                                              ("5 ADASI", F("black", 150), (255, 255, 255), 600)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 60 * out + 30 * (1 - ap)), s, f, col + (int(255 * clamp(ap) * (1 - out)),), stroke=7, stroke_fill=INK + (200,))
        hp = ease_out(prog(t, 1.0, 1.5)) * (1 - out)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1180 + n_ * 78), s, F("bold", 56), (255, 255, 255, int(255 * hp)), stroke=5, stroke_fill=INK + (220,))
    elif k == "outro":
        draw_meter(d, t, 1.0, N - 1, VAL[-1])
        ap = ease_back(prog(t, a + 0.1, a + 0.6)); al = clamp(ap)
        d.rounded_rectangle([120, 230, 960, 470], 40, fill=(4, 30, 48, int(225 * al)), outline=GOLD + (int(200 * al),), width=4)
        text(d, (CX, 305 + 30 * (1 - ap)), topic["kapanis_ust"], F("black", 76), (255, 255, 255, int(255 * al)), stroke=5, stroke_fill=INK + (200,))
        text(d, (CX, 405 + 30 * (1 - ap)), topic["kapanis_vurgu"], F("black", 82), GOLD + (int(255 * al),), stroke=5, stroke_fill=INK + (200,))
        d.rounded_rectangle([170, 1300, 910, 1400], 30, fill=(4, 30, 48, int(200 * al)))
        text(d, (CX, 1350), "Yorumlara yaz  ·  Takip et", F("bold", 44), (255, 255, 255, int(235 * al)))
    else:
        j = int(k[1:])
        val = VAL[j] * count_at(j, t) / len(PEOPLE[j])
        if j > 0 and t < a + PAN + 0.1:                 # bar shrinks back while panning
            val = VAL[j - 1] * (1 - ease_io(prog(t, a, a + PAN)))
        draw_meter(d, t, mal, j, val)
        f0, f1 = fill_window(j)
        cal = ease_out(prog(t, a + PAN - 0.2, a + PAN + 0.2)) * (1 - prog(t, b - 0.3, b))
        reveal = ease_out(prog(t, f1, f1 + 0.4)) if j == N - 1 else 0.0
        counter(d, t, j, cal, reveal)
        draw_card(d, t, j, a, b)
        if j == N - 1 and reveal > 0:                  # how many Türkiye's
            al = reveal * (1 - prog(t, b - 0.3, b))
            text(d, (CX, 1040), f"Türkiye'nin {num(round(VAL[j] / TR, 1))} katı!", F("black", 50), GOLD + (int(255 * al),), stroke=5, stroke_fill=INK + (int(230 * al),))
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def build_audio():
    bed = soft_music(TOTAL)
    amb = ambient_bed(TOTAL); n = min(len(bed), len(amb))
    bed[:n] += 0.3 * amb[:n]
    for j in range(N):
        _, a, b = scenes[j + 1]
        add_sound(bed, a, whoosh())
        add_sound(bed, a + PAN, pop())
        add_sound(bed, fill_window(j)[1], ping(f=1180 if j < N - 1 else 1480))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        sc = scenes
        print(stills(frame, [1.8, sc[1][1] + 0.5, sc[2][2] - 0.5, sc[3][2] - 0.5, sc[4][2] - 0.5, sc[5][2] - 0.6, sc[6][1] + 1.5], OUT))
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
