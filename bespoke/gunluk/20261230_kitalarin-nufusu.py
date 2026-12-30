"""Özel video: 'Kıtaların nüfusu' — "Dünya 100 kişi olsaydı" halkası.
Ortada yavaşça dönen çizgili bir küre, çevresinde iki sıra halinde 100 küçük insan figürü (1 kişi ≈ 82 milyon).
Her kıta sahnesinde figürler saat yönünde, aşağıdan yukarıya "dolarak" kıtanın rengine boyanır (kesirli figürler
de kısmen dolar: Okyanusya bir kişinin yarısı kadar). Arkada aynı açıda yarı saydam bir pasta dilimi büyür.
Önceki kıtalar soluk kalır; kürenin içindeki sayaç milyonları sayar. Kartta: "Dünya nüfusunda payı: %X".
Kamera: halka sahne boyunca çok yavaş döner, dolum sırasında küre hafifçe nabız atar.
Renk dünyası: derin gece mavisi-mürdüm radyal zemin, kırık beyaz yazılar; turkuaz, lime, mercan, gök mavisi,
turuncu ve #1 altın.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("kitalarin-nufusu")
items = topic["maddeler"]                     # smallest -> #1
N = len(items)
VAL = [m["deger"] for m in items]             # million people
TOTALPOP = sum(VAL)
PER = TOTALPOP / 100.0                        # million people per figure
CUM = [0.0]
for v in VAL:
    CUM.append(CUM[-1] + 100.0 * v / TOTALPOP)
CUM[-1] = 100.0

WHITE = (255, 255, 255)
DIM = (196, 200, 228)
PANEL = (16, 16, 40)
GREY = (78, 82, 118)
COLS = [(64, 214, 208), (170, 228, 84), (255, 122, 104), (110, 176, 255), (232, 88, 200), GOLD]

CY = 915
R_OUT, R_IN = 355, 282
GLOBE_R = 205
SLOTS = 50
FW, FH = 30, 46

tl = Timeline(topic, OUT, extra={"hook": 0.4, "m0": 0.8, "m1": 0.8, "m2": 0.8, "m3": 0.8, "m4": 1.0, "m5": 1.8})
scenes, TOTAL = tl.scenes, tl.total
F0 = 0.6
FILL = [1.0, 1.6, 1.8, 1.9, 2.6, 4.0]

def level_at(t):
    """How many figures (0..100, fractional) are coloured at time t."""
    lv = 0.0
    for j in range(N):
        a = scenes[j + 1][1]
        p = ease_io(prog(t, a + F0, a + F0 + FILL[j]))
        if t >= a + F0:
            lv = CUM[j] + (CUM[j + 1] - CUM[j]) * p
    if t >= scenes[-1][1]:
        lv = 100.0
    return lv

# ---------------------------------------------------------------- background
def _bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt((xx - CX) ** 2 + ((yy - CY) * 0.9) ** 2) / 1100
    d = np.clip(d, 0, 1)[..., None]
    inner = np.array([58, 34, 86.0]); outer = np.array([8, 10, 30.0])
    c = inner + (outer - inner) * d ** 0.8
    img = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).convert("RGBA")
    dr = ImageDraw.Draw(img); r = np.random.default_rng(30)
    for _ in range(260):
        x, y = r.uniform(0, W), r.uniform(0, H); s = r.choice([0.8, 1.3, 1.8], p=[.6, .3, .1])
        dr.ellipse([x - s, y - s, x + s, y + s], fill=(230, 225, 255, int(r.uniform(40, 150))))
    return img
BG = _bg()

# ---------------------------------------------------------------- figure sprite (alpha mask)
def _fig():
    s = 4; w, h = FW * s, FH * s
    im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
    d.ellipse([w / 2 - 8 * s, 0, w / 2 + 8 * s, 16 * s], fill=255)
    d.rounded_rectangle([w / 2 - 14 * s, 18 * s, w / 2 + 14 * s, h], 10 * s, fill=255)
    d.rectangle([w / 2 - 14 * s, h - 6 * s, w / 2 + 14 * s, h], fill=255)
    d.line([(w / 2, 32 * s), (w / 2, h)], fill=0, width=2 * s)       # leg split
    return im.resize((FW, FH), Image.LANCZOS)
MASK = _fig()

_sc = {}
def solid(col, sc, al):
    key = (col, round(sc, 2), round(al, 2))
    if key not in _sc:
        w, h = max(2, int(FW * sc)), max(2, int(FH * sc))
        m = MASK.resize((w, h), Image.LANCZOS).point(lambda v: int(v * al))
        s = Image.new("RGBA", (w, h), col + (0,)); s.putalpha(m); _sc[key] = s
    return _sc[key]

def fig_img(k, lv, sc, cur_j, dim_al):
    """Figure k (covers [k, k+1]) coloured up to level lv; bottom-up bands per continent."""
    w, h = max(2, int(FW * sc)), max(2, int(FH * sc))
    fill = clamp(lv - k)
    if fill >= 0.999 or fill <= 0.001:
        if fill <= 0.001:
            return solid(GREY, sc, 0.85)
        for c in range(N):
            if CUM[c] <= k + 0.0001 and CUM[c + 1] >= k + 0.9999:
                return solid(COLS[c], sc, 1.0 if c == cur_j else dim_al)
    col = Image.new("RGBA", (w, h), GREY + (255,)); d = ImageDraw.Draw(col)
    for c in range(N):
        lo, hi = max(CUM[c], k), min(CUM[c + 1], k + fill)
        if hi > lo:
            y0 = h * (1 - (hi - k)); y1 = h * (1 - (lo - k))
            cc = COLS[c] if c == cur_j else tuple(int(GREY[q] + (COLS[c][q] - GREY[q]) * dim_al) for q in range(3))
            d.rectangle([0, y0, w, y1], fill=cc + (255,))
    col.putalpha(MASK.resize((w, h), Image.LANCZOS))
    return col

def slot_pos(k, rot):
    s, ring = divmod(k, 2)
    ang = math.radians(-90 + rot + (s + 0.5) * 360 / SLOTS)
    r = R_OUT if ring == 0 else R_IN
    return CX + r * math.cos(ang), CY + r * math.sin(ang), (1.0 if ring == 0 else 0.86)

def rot_at(t): return 4.0 * t                     # degrees, slow camera turn

def wedges(img, t, lv, cur_j, al=1.0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    rot = rot_at(t); R = R_OUT + 46
    for c in range(N):
        lo, hi = CUM[c], min(CUM[c + 1], lv)
        if hi <= lo: continue
        a0 = -90 + rot + lo / 2 * 360 / SLOTS; a1 = -90 + rot + hi / 2 * 360 / SLOTS
        a_ = int((62 if c == cur_j else 30) * al)
        d.pieslice([CX - R, CY - R, CX + R, CY + R], a0, a1, fill=COLS[c] + (a_,))
    rr = R_IN - 40
    d.ellipse([CX - rr, CY - rr, CX + rr, CY + rr], fill=(0, 0, 0, 0))
    img.alpha_composite(lay)

def ring(img, t, lv, cur_j, appear=None, dim_al=0.7):
    rot = rot_at(t)
    for k in range(100):
        x, y, sc = slot_pos(k, rot)
        g = 1.0
        if appear is not None:
            g = ease_back(prog(t, appear + k * 0.012, appear + k * 0.012 + 0.35))
            if g <= 0.02: continue
        f = clamp(lv - k)
        if 0 < f < 1:
            sc *= 1 + 0.25 * math.sin(math.pi * f)
        sp = fig_img(k, lv, sc * g, cur_j, dim_al)
        img.alpha_composite(sp, (int(x - sp.width / 2), int(y - sp.height / 2)))

def globe(img, t, pulse=0.0, al=1.0):
    r = GLOBE_R * (1 + 0.03 * pulse)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for k in range(6, 0, -1):
        rr = r + k * 9
        d.ellipse([CX - rr, CY - rr, CX + rr, CY + rr], fill=(120, 150, 255, int(8 * al)))
    d.ellipse([CX - r, CY - r, CX + r, CY + r], fill=(18, 30, 70, int(255 * al)), outline=(120, 160, 255, int(200 * al)), width=3)
    lc = (90, 120, 210, int(110 * al))
    for q in range(-2, 3):                                     # parallels
        yy = CY + q * r * 0.33; hw = math.sqrt(max(0, r * r - (yy - CY) ** 2))
        d.line([(CX - hw, yy), (CX + hw, yy)], fill=lc, width=2)
    for q in range(6):                                         # rotating meridians
        th = q * math.pi / 6 + t * 0.35
        ww = abs(r * math.cos(th))
        if ww > 3:
            d.ellipse([CX - ww, CY - r, CX + ww, CY + r], outline=lc, width=2)
    img.alpha_composite(lay)

# ---------------------------------------------------------------- overlays
def header(d, al):
    if al <= 0: return
    text(d, (CX, 282), "DÜNYA 100 KİŞİ OLSAYDI", F("black", 60), WHITE + (int(255 * al),), stroke=5, stroke_fill=(0, 0, 0, 200))
    text(d, (CX, 350), f"1 kişi ≈ {num(round(PER))} milyon", F("semi", 38), DIM + (int(240 * al),), stroke=3, stroke_fill=(0, 0, 0, 180))

def counter(d, val, col, al):
    if al <= 0: return
    text(d, (CX, CY - 28), num(int(round(val))), fit_font("black", num(int(round(val))), 330, 112), col + (int(255 * al),),
         stroke=5, stroke_fill=(0, 0, 0, 200))
    text(d, (CX, CY + 58), "milyon kişi", F("bold", 42), WHITE + (int(235 * al),), stroke=3, stroke_fill=(0, 0, 0, 200))

def share(d, j, al):
    if al <= 0: return
    text(d, (CX, CY + 118), pct_str(j), F("black", 50), COLS[j] + (int(255 * al),), stroke=4, stroke_fill=(0, 0, 0, 200))

def pct_str(j):
    p = 100.0 * VAL[j] / TOTALPOP
    return "%" + num(round(p, 1))

def draw_card(d, t, j, a, b):
    m = items[j]
    ap = ease_out(prog(t, a + 0.6, a + 1.05)); out = prog(t, b - 0.4, b)
    al = ap * (1 - out)
    if al <= 0: return
    top = 1300 + 40 * (1 - ap)
    acc = COLS[j]
    d.rounded_rectangle([110, top, 970, top + 238], 30, fill=PANEL + (int(238 * al),), outline=acc + (int(230 * al),), width=4)
    text(d, (190, top + 52), f"#{N - j}", F("black", 72), acc + (int(255 * al),))
    d.text((268, top + 50), m["ad"], font=fit_font("black", m["ad"], 400, 58), fill=WHITE + (int(255 * al),), anchor="lm")
    text(d, (CX, top + 108), f"{m['yer']}  ·  dünyanın {pct_str(j)}", F("bold", 36), acc + (int(245 * al),))
    for k, line in enumerate(m["bilgi"]):
        text(d, (CX, top + 158 + k * 44), line, F("bold", 38), WHITE + (int(245 * al),))

# ---------------------------------------------------------------- frame
def frame(t):
    i, k, a, b = tl.at(t)
    img = BG.copy()

    if k == "hook":
        out = prog(t, b - 0.4, b)
        globe(img, t, al=1 - out)
        ring(img, t, 0.0, -1, appear=0.5)
        d = ImageDraw.Draw(img)
        for n_, (s, sz, col, y) in enumerate([(topic["baslik"][0], 74, WHITE, 270),
                                               (topic["baslik"][1], 96, GOLD, 368),
                                               (topic["baslik"][2], 74, WHITE, 462)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y + 30 * (1 - ap)), s, fit_font("black", s, 800, sz), col + (int(255 * clamp(ap) * (1 - out)),),
                 stroke=7, stroke_fill=(0, 0, 0, 215))
        qp = ease_out(prog(t, 1.6, 2.1)) * (1 - out)
        text(d, (CX, CY - 10), "?", F("black", 200), WHITE + (int(230 * qp),))
        hp = ease_out(prog(t, 1.0, 1.5)) * (1 - out)
        d.rounded_rectangle([120, 1320, 960, 1520], 32, fill=PANEL + (int(238 * hp),), outline=GOLD + (int(220 * hp),), width=4)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1380 + n_ * 80), s, fit_font("bold", s, 780, 50), WHITE + (int(255 * hp),))
        return img.convert("RGB")

    if k == "outro":
        wedges(img, t, 100.0, -1, al=1.0)
        globe(img, t)
        ring(img, t, 100.0, -1, dim_al=1.0)
        d = ImageDraw.Draw(img)
        text(d, (CX, CY - 30), num(round(TOTALPOP / 1000, 1)), F("black", 112), WHITE, stroke=5, stroke_fill=(0, 0, 0, 200))
        text(d, (CX, CY + 58), "milyar kişi", F("bold", 42), WHITE, stroke=3, stroke_fill=(0, 0, 0, 200))
        bp = ease_back(prog(t, a + 0.1, a + 0.6)); bal = clamp(bp)
        text(d, (CX, 280 + 30 * (1 - bp)), topic["kapanis_ust"], F("black", 72), WHITE + (int(255 * bal),), stroke=6, stroke_fill=(0, 0, 0, 210))
        text(d, (CX, 375 + 30 * (1 - bp)), topic["kapanis_vurgu"], F("black", 80), GOLD + (int(255 * bal),), stroke=6, stroke_fill=(0, 0, 0, 210))
        lp = ease_out(prog(t, a + 0.3, a + 0.8))
        d.rounded_rectangle([110, 1300, 970, 1536], 30, fill=PANEL + (int(238 * lp),))
        for jj in range(N):
            j = N - 1 - jj
            col_, row = divmod(jj, 3)
            x = 150 + col_ * 420; y = 1345 + row * 74
            p = ease_out(prog(t, a + 0.5 + jj * 0.1, a + 1.0 + jj * 0.1))
            d.ellipse([x, y - 14, x + 28, y + 14], fill=COLS[j] + (int(255 * p),))
            d.text((x + 44, y), items[j]["ad"], font=fit_font("bold", items[j]["ad"], 230, 36), fill=WHITE + (int(255 * p),), anchor="lm")
            d.text((x + 390, y), num(VAL[j]), font=F("black", 36), fill=COLS[j] + (int(255 * p),), anchor="rm")
        return img.convert("RGB")

    j = int(k[1:])
    lv = level_at(t)
    filling = 0 < prog(t, a + F0, a + F0 + FILL[j]) < 1
    pulse = math.sin(math.pi * prog(t, a + F0, a + F0 + FILL[j])) if filling else 0
    wedges(img, t, lv, j)
    globe(img, t, pulse)
    ring(img, t, lv, j)
    d = ImageDraw.Draw(img)
    header(d, ease_out(prog(t, scenes[1][1] - 0.1, scenes[1][1] + 0.4)))
    gp = ease_io(prog(t, a + F0, a + F0 + FILL[j]))
    cal = ease_out(prog(t, a + 0.2, a + 0.6)) * (1 - prog(t, b - 0.3, b))
    counter(d, VAL[j] * gp, COLS[j], cal)
    share(d, j, cal * ease_out(prog(t, a + F0 + FILL[j], a + F0 + FILL[j] + 0.4)))
    if j == N - 1:                                         # sparkles on #1
        sp = prog(t, a + F0 + FILL[j], a + F0 + FILL[j] + 2.0)
        if 0 < sp < 1:
            rr_ = np.random.default_rng(9)
            for q in range(30):
                ang = rr_.uniform(0, 2 * math.pi); dd = rr_.uniform(R_OUT + 50, R_OUT + 110)
                ph = clamp(sp * 2.2 - q / 30)
                if 0 < ph < 1:
                    s_ = 16 * math.sin(math.pi * ph); qx, qy = CX + dd * math.cos(ang), CY + dd * math.sin(ang)
                    d.polygon([(qx, qy - s_), (qx + s_ * .3, qy), (qx, qy + s_), (qx - s_ * .3, qy)], fill=(255, 240, 190, 230))
                    d.polygon([(qx - s_, qy), (qx, qy - s_ * .3), (qx + s_, qy), (qx, qy + s_ * .3)], fill=(255, 240, 190, 230))
    draw_card(d, t, j, a, b)
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def tick(sr=44100, f=900):
    x = np.arange(int(0.06 * sr)) / sr
    return 0.05 * np.sin(2 * np.pi * f * x) * np.exp(-x / 0.015)

def build_audio():
    bed = soft_music(TOTAL, bpm=90)
    amb = ambient_bed(TOTAL, root=49.0, chord=(196.0, 246.9, 293.7), seed=12); n = min(len(bed), len(amb))
    bed[:n] += 0.25 * amb[:n]
    for q in range(0, 100, 4):
        add_sound(bed, 0.5 + q * 0.012, tick(f=700 + 4 * q) * 0.7)
    for j in range(N):
        _, a, b = scenes[j + 1]
        add_sound(bed, max(0, a - 0.25), whoosh(seed=5 + j) * 0.6)
        add_sound(bed, a + 0.65, pop())
        nfig = int(math.ceil(CUM[j + 1] - CUM[j]))
        for q in range(min(nfig, 30)):
            add_sound(bed, a + F0 + FILL[j] * q / max(1, min(nfig, 30)), tick(f=820 + 25 * (q % 8)))
        add_sound(bed, a + F0 + FILL[j], ping(f=1100 if j < N - 1 else 1480))
    add_sound(bed, scenes[-1][1] - 0.3, whoosh(seed=9))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        sc_ = scenes
        print(stills(frame, [2.4, sc_[1][1] + 2.5, sc_[3][1] + 2.0, sc_[5][1] + 3.0, sc_[6][1] + 5.5,
                             sc_[7][1] + 2.0], OUT))
        print("toplam", TOTAL)
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
