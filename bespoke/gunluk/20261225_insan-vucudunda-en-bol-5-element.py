"""Özel video: 'İnsan vücudunda en bol 5 element' — 1000 ışık noktasından bir insan silüeti.
Ortada, kodla çizilmiş sade bir insan silüeti 1000 küçük noktadan oluşur: 1 nokta = vücut kütlesinin binde biri.
Başta noktaların hepsi sönük. Her maddede o elementin payı kadar nokta (Kalsiyum 15, Azot 32 ...) vücudun her
yerine dağılmış olarak tek tek yanar (biyolüminesans gibi parlayıp oturur); yanan noktalar kalıcıdır, böylece
silüet madde madde renklenir. Altta küçük rozet satırı (simge + %) birikir. Kartta atom rozeti ve tanıdık ölçek:
"70 kiloluk birinde X kg". #1'de 650 nokta dalga hâlinde yanar, silüet neredeyse tamamen dolar; sönük kalan
23 nokta 'geri kalan her şey'. Kamera: sahne boyunca yavaşça yaklaşır, her yanma dalgasında hafif nabız atar.
Renk dünyası: derin petrol-mürekkep zemin, yükselen soluk hücre kabarcıkları; fildişi (Ca), menekşe (N),
mercan pembesi (H), kehribar (C), #1 elektrik turkuazı (altın değil; dünkü altın/kum tüpünden farklı).
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("insan-vucudunda-en-bol-5-element")
items = topic["maddeler"]                     # smallest -> #1
N = len(items)
VAL = [m["deger"] for m in items]
SYM = ["Ca", "N", "H", "C", "O"]
CNT = [int(round(v * 10)) for v in VAL]       # dots out of 1000
KG = [round(70 * v / 100 + 1e-9, 1) for v in VAL]

INK = (6, 22, 30)
CREAM = (238, 244, 240)
DIM = (160, 190, 192)
PANEL = (8, 26, 34)
COLS = [(240, 232, 210), (170, 140, 255), (255, 120, 150), (255, 172, 70), (60, 228, 236)]
OFF = (54, 86, 96)

tl = Timeline(topic, OUT, extra={"hook": 0.5, "m0": 0.7, "m1": 0.7, "m2": 0.8, "m3": 0.8, "m4": 2.2, "outro": 0.4})
scenes, TOTAL = tl.scenes, tl.total

def fill_win(j):
    _, a, b = scenes[j + 1]
    return (a + 0.45, a + (3.2 if j == N - 1 else 2.0))

# ---------------------------------------------------------------- body silhouette -> 1000 dots
BX, BY = CX, 735            # body centre (camera pivot)
def _body_mask():
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    d.ellipse([CX - 60, 368, CX + 60, 492], fill=255)                     # head
    d.rectangle([CX - 24, 480, CX + 24, 530], fill=255)                   # neck
    d.polygon([(CX - 128, 548), (CX + 128, 548), (CX + 112, 700), (CX + 92, 820), (CX + 104, 880),
               (CX - 104, 880), (CX - 92, 820), (CX - 112, 700)], fill=255)  # torso
    d.ellipse([CX - 150, 530, CX - 86, 600], fill=255); d.ellipse([CX + 86, 530, CX + 150, 600], fill=255)  # shoulders
    for s in (-1, 1):
        d.line([(CX + s * 122, 570), (CX + s * 160, 730), (CX + s * 182, 900)], fill=255, width=46, joint="curve")  # arms
        d.ellipse([CX + s * 182 - 27, 880, CX + s * 182 + 27, 942], fill=255)  # hands
        d.polygon([(CX + s * 8, 860), (CX + s * 104, 860), (CX + s * 92, 1000), (CX + s * 78, 1098),
                   (CX + s * 22, 1098), (CX + s * 14, 1000)], fill=255)  # legs
        d.ellipse([CX + s * 50 - 40, 1078, CX + s * 50 + 40, 1112], fill=255)  # feet
    return m
MASK = _body_mask()
MA = np.asarray(MASK) > 0

def _dots():
    best = None
    for sp in np.arange(11.0, 16.0, 0.05):
        pts = []
        dy = sp * math.sqrt(3) / 2
        r = 0
        y = 360.0
        while y < 1120:
            off = (sp / 2) if r % 2 else 0
            x = CX - 30 * sp + off
            while x < CX + 30 * sp:
                if MA[int(y), int(x)]: pts.append((x, y))
                x += sp
            y += dy; r += 1
        if len(pts) >= 1000: best = (sp, pts)
        else: break
    sp, pts = best
    pts = np.array(pts)
    # drop the extras evenly (deterministic)
    extra = len(pts) - 1000
    if extra > 0:
        idx = np.round(np.linspace(0, len(pts) - 1, extra)).astype(int)
        pts = np.delete(pts, idx, axis=0)
    return sp, pts
SP, PTS = _dots()
RAD = SP * 0.36
rng = np.random.default_rng(1225)
ORDER = rng.permutation(1000)
OWNER = np.full(1000, -1); LIT_T = np.full(1000, 1e9)
_c = 0
for j in range(N):
    s, e = fill_win(j)
    sel = ORDER[_c:_c + CNT[j]]
    # light from feet to head in a wave, with jitter, so it reads as spreading through the body
    ys = PTS[sel, 1]; rank = np.argsort(np.argsort(-ys + rng.normal(0, 60, len(sel))))
    OWNER[sel] = j
    LIT_T[sel] = s + (e - s) * rank / max(1, len(sel) - 1)
    _c += CNT[j]

def camera(t):
    z = 0.97 + 0.06 * ease_io(prog(t, 0, TOTAL))
    for j in range(N):
        s, e = fill_win(j)
        z += 0.012 * math.sin(math.pi * prog(t, s, e + 0.3)) * (2.0 if j == N - 1 else 1.0)
    return z

# ---------------------------------------------------------------- background
def _bg():
    ys = np.linspace(0, 1, H)[:, None]; xs = np.linspace(0, 1, W)[None, :]
    r = np.sqrt(((xs - 0.5) * 1.3) ** 2 + ((ys - 0.40) * 0.9) ** 2)
    base = np.array(INK, float)[None, None, :] * (1.0 - 0.3 * r[..., None]) + np.array([4, 22, 26])[None, None, :] * np.exp(-(r / 0.35) ** 2)[..., None]
    base += np.random.default_rng(3).standard_normal((H, W, 1)) * 2.0
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
BG = _bg()
BUB = [(rng.uniform(60, W - 60), rng.uniform(0, H), rng.uniform(10, 46), rng.uniform(12, 30), rng.uniform(0, 6)) for _ in range(26)]
GLOW = MASK.filter(ImageFilter.GaussianBlur(26))
OUTL = MASK.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1.5))

def _halo_layer():
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    halo = Image.new("RGBA", (W, H), (30, 120, 130, 0)); halo.putalpha(GLOW.point(lambda v: int(v * 0.45)))
    lay.alpha_composite(halo)
    ol = Image.new("RGBA", (W, H), (90, 170, 180, 0)); ol.putalpha(OUTL.point(lambda v: min(255, int(v * 1.2))))
    lay.alpha_composite(ol)
    return lay
HALO_LAYER = _halo_layer()

def bg_at(t, body_al=1.0):
    img = BG.copy()
    d = ImageDraw.Draw(img)
    for x, y0, r, sp, ph in BUB:
        y = (y0 - sp * t) % (H + 120) - 60
        xx = x + 14 * math.sin(t * 0.5 + ph)
        d.ellipse([xx - r, y - r, xx + r, y + r], outline=(40, 90, 100, 70), width=2)
    return img

def draw_body(img, t, body_al=1.0):
    z = camera(t)
    # soft halo + outline of the silhouette, scaled with the camera
    lay = HALO_LAYER.transform((W, H), Image.AFFINE, (1 / z, 0, BX - BX / z, 0, 1 / z, BY - BY / z), Image.BILINEAR)
    if body_al < 1:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * body_al)))
    img.alpha_composite(lay)
    d = ImageDraw.Draw(img)
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(gl); any_glow = False
    for k in range(1000):
        x = BX + (PTS[k, 0] - BX) * z; y = BY + (PTS[k, 1] - BY) * z
        lt = LIT_T[k]
        if t >= lt:
            col = COLS[OWNER[k]]
            age = t - lt
            pop_ = 1 + 0.9 * math.exp(-age / 0.12) if age < 0.6 else 1.0
            r = RAD * z * pop_
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (int(255 * body_al),))
            if age < 0.8:
                g = (1 - age / 0.8)
                R = RAD * 3.2 * z
                gd.ellipse([x - R, y - R, x + R, y + R], fill=col + (int(170 * g * body_al),)); any_glow = True
        else:
            r = RAD * z * 0.78
            d.ellipse([x - r, y - r, x + r, y + r], fill=OFF + (int(200 * body_al),))
    if any_glow:
        box = (150, 300, 930, 1180)
        g = gl.crop(box).filter(ImageFilter.GaussianBlur(7))
        img.alpha_composite(g, (box[0], box[1]))

def lit_count(j, t):
    return int(np.sum((OWNER == j) & (LIT_T <= t)))

# ---------------------------------------------------------------- chips row (symbol + %)
CHIP_Y = 1146
def draw_chips(d, t, upto, al=1.0):
    cw, gap = 150, 12
    x0 = CX - (5 * cw + 4 * gap) / 2
    for j in range(upto + 1):
        s, e = fill_win(j)
        ca = ease_back(prog(t, e - 0.1, e + 0.35)) * al
        if ca <= 0: continue
        x = x0 + j * (cw + gap); col = COLS[j]; a_ = clamp(ca)
        yy = CHIP_Y + 16 * (1 - ca)
        d.rounded_rectangle([x, yy, x + cw, yy + 58], 29, fill=PANEL + (int(230 * a_),), outline=col + (int(230 * a_),), width=3)
        s_ = f"{SYM[j]} %{num(VAL[j])}"
        text(d, (x + cw / 2, yy + 29), s_, fit_font("black", s_, cw - 22, 34, 26), col + (int(255 * a_),))

def header(d, al):
    if al <= 0: return
    s = "İNSAN VÜCUDUNDA EN BOL 5 ELEMENT"
    text(d, (CX, 252), s, fit_font("black", s, 800, 48), CREAM + (int(245 * al),), stroke=4, stroke_fill=(2, 10, 14, 200))
    s2 = "1 nokta = vücut kütlesinin binde biri"
    text(d, (CX, 306), s2, F("semi", 34), DIM + (int(235 * al),), stroke=3, stroke_fill=(2, 10, 14, 200))

# ---------------------------------------------------------------- card
def atom_badge(d, cx, cy, j, al, t):
    col = COLS[j]
    d.ellipse([cx - 66, cy - 66, cx + 66, cy + 66], fill=col + (int(235 * al),))
    for q in range(2):
        ang = t * 1.3 + q * math.pi / 2
        pts = []
        for u in range(0, 361, 12):
            uu = math.radians(u)
            px, py = 92 * math.cos(uu), 30 * math.sin(uu)
            ca, sa = math.cos(ang + q), math.sin(ang + q)
            pts.append((cx + px * ca - py * sa, cy + px * sa + py * ca))
        d.line(pts, fill=col + (int(150 * al),), width=3)
        ex, ey = pts[int((t * 8 + q * 10) % (len(pts) - 1))]
        d.ellipse([ex - 7, ey - 7, ex + 7, ey + 7], fill=CREAM + (int(255 * al),))
    text(d, (cx, cy + 2), SYM[j], F("black", 70), INK + (int(255 * al),))

def draw_card(d, t, j, a, b):
    m = items[j]
    ap = ease_out(prog(t, a + 0.7, a + 1.15)); out = prog(t, b - 0.4, b)
    al = ap * (1 - out)
    if al <= 0: return
    top = 1222 + 50 * (1 - ap)
    acc = COLS[j]
    d.rounded_rectangle([110, top, 970, top + 312], 32, fill=PANEL + (int(236 * al),), outline=acc + (int(230 * al),), width=4)
    atom_badge(d, 222, top + 112, j, al, t)
    text(d, (222, top + 250), f"#{N - j}", F("black", 62), acc + (int(255 * al),))
    x0 = 340
    d.text((x0, top + 60), m["ad"], font=fit_font("black", m["ad"], 380, 60), fill=CREAM + (int(255 * al),), anchor="lm")
    d.text((940, top + 60), f"%{num(m['deger'])}", font=F("black", 60), fill=acc + (int(255 * al),), anchor="rm")
    d.text((x0, top + 118), m["yer"], font=fit_font("semi", m["yer"], 600, 36), fill=DIM + (int(245 * al),), anchor="lm")
    s_ = f"70 kiloluk birinde {num(KG[j])} kg"
    d.text((x0, top + 166), s_, font=fit_font("bold", s_, 600, 36), fill=acc + (int(245 * al),), anchor="lm")
    lines = [s for s in m["bilgi"] if s.strip()]
    s = " ".join(lines)
    if F("bold", 38).getlength(s) <= 600:
        d.text((x0, top + 236), s, font=F("bold", 38), fill=CREAM + (int(250 * al),), anchor="lm")
    else:
        for k, line in enumerate(lines):
            d.text((x0, top + 220 + k * 46), line, font=fit_font("bold", line, 600, 38), fill=CREAM + (int(250 * al),), anchor="lm")

# ---------------------------------------------------------------- frame
def frame(t):
    i, k, a, b = tl.at(t)
    img = bg_at(t)

    if k == "hook":
        out = prog(t, b - 0.5, b)
        bp = ease_out(prog(t, 0.4, 1.6))
        draw_body(img, t, body_al=0.35 + 0.35 * bp + 0.3 * out)
        d = ImageDraw.Draw(img)
        for n_, (s, sz, col, y) in enumerate([("İNSAN VÜCUDUNDA", 88, CREAM, 300), ("EN BOL", 128, COLS[1], 420),
                                               ("5 ELEMENT", 132, CREAM, 550)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 60 * out + 30 * (1 - ap)), s, fit_font("black", s, 860, sz), col + (int(255 * clamp(ap) * (1 - out)),),
                 stroke=8, stroke_fill=(2, 10, 14, 230))
        hp = ease_out(prog(t, 1.1, 1.6)) * (1 - out)
        d.rounded_rectangle([120, 1250, 960, 1470], 34, fill=PANEL + (int(236 * hp),), outline=COLS[1] + (int(220 * hp),), width=4)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1318 + n_ * 84), s, fit_font("bold", s, 780, 52), CREAM + (int(255 * hp),))
        return img.convert("RGB")

    if k == "outro":
        draw_body(img, t)
        d = ImageDraw.Draw(img)
        draw_chips(d, t, N - 1)
        bp = ease_back(prog(t, a + 0.1, a + 0.6)); bal = clamp(bp)
        d.rounded_rectangle([150, 228, 930, 352], 36, fill=PANEL + (int(238 * bal),), outline=COLS[4] + (int(220 * bal),), width=4)
        text(d, (CX, 266 + 20 * (1 - bp)), topic["kapanis_ust"], F("black", 50), CREAM + (int(255 * bal),))
        text(d, (CX, 318 + 20 * (1 - bp)), topic["kapanis_vurgu"], F("black", 58), COLS[4] + (int(255 * bal),))
        cp = ease_back(prog(t, a + 0.4, a + 0.9)); cal = clamp(cp)
        d.rounded_rectangle([170, 1300 + 30 * (1 - cp), 910, 1400 + 30 * (1 - cp)], 30, fill=COLS[4] + (int(235 * cal),))
        text(d, (CX, 1350 + 30 * (1 - cp)), "Yorumlara yaz  ·  Takip et", F("bold", 44), INK + (int(255 * cal),))
        return img.convert("RGB")

    j = int(k[1:])
    last = j == N - 1
    draw_body(img, t)
    d = ImageDraw.Draw(img)
    hal = 1.0 if not last else 1 - ease_out(prog(t, a + 3.2, a + 3.6))
    header(d, ease_out(prog(t, a - 0.4, a + 0.3)) if j == 0 else hal)
    # live counter next to the header while dots light up
    s, e = fill_win(j)
    cp_ = prog(t, s - 0.1, s + 0.2) * (1 - prog(t, e + 0.6, e + 1.0))
    if cp_ > 0 and not (last and t > a + 3.2):
        n_ = lit_count(j, t)
        s_ = f"{n_} nokta"
        x = 820
        d.rounded_rectangle([x - 110, 1060, x + 110, 1112], 26, fill=PANEL + (int(220 * cp_),), outline=COLS[j] + (int(200 * cp_),), width=3)
        text(d, (x, 1086), s_, F("black", 36), COLS[j] + (int(255 * cp_),))
    draw_chips(d, t, j)
    if last:
        banner = ease_back(prog(t, a + 3.5, a + 4.0)); bal = clamp(banner)
        if bal > 0:
            d.rounded_rectangle([130, 228, 950, 360], 34, fill=PANEL + (int(238 * bal),), outline=COLS[4] + (int(230 * bal),), width=4)
            text(d, (CX, 268 + 20 * (1 - banner)), "VÜCUDUNUN ÜÇTE İKİSİ", F("black", 54), COLS[4] + (int(255 * bal),))
            text(d, (CX, 324 + 20 * (1 - banner)), "1000 noktanın 650'si", F("bold", 38), CREAM + (int(255 * bal),))
    draw_card(d, t, j, a, b)
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def sparkle_run(dur, n, sr=44100, seed=21, base=1400, amp=0.05):
    out = np.zeros(int((dur + 0.4) * sr))
    r = np.random.default_rng(seed)
    for q in range(n):
        st = dur * q / max(1, n - 1) + r.uniform(0, 0.02)
        f = base * (1 + 0.5 * q / max(1, n - 1)) * r.choice([1, 1.25, 1.5])
        x = np.arange(int(0.18 * sr)) / sr
        add_sound(out, st, amp * np.sin(2 * np.pi * f * x) * np.exp(-x / 0.04))
    return out

def build_audio():
    bed = soft_music(TOTAL, bpm=78)
    amb = ambient_bed(TOTAL, root=46.25, chord=(185.0, 233.1, 277.2)); n = min(len(bed), len(amb))
    bed[:n] += 0.3 * amb[:n]
    for j in range(N):
        _, a, b = scenes[j + 1]
        s, e = fill_win(j)
        add_sound(bed, max(0, a - 0.3), whoosh(seed=5 + j))
        add_sound(bed, s, sparkle_run(e - s, min(24, 6 + CNT[j] // 8), seed=21 + j, amp=0.035 if j < N - 1 else 0.03))
        add_sound(bed, a + 0.75, pop())
        add_sound(bed, e, ping(f=1180 if j < N - 1 else 1480))
    _, a4, _ = scenes[N]
    add_sound(bed, a4 + 3.55, ping(f=1760) * 0.7)
    add_sound(bed, scenes[-1][1] - 0.3, whoosh(seed=8))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        sc_ = scenes
        print(SP, len(PTS), TOTAL)
        print(stills(frame, [1.8, sc_[1][1] + 1.2, sc_[3][2] - 0.3, sc_[4][2] - 0.5, sc_[5][1] + 2.0,
                             sc_[5][1] + 4.6, sc_[6][1] + 1.2], OUT))
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
