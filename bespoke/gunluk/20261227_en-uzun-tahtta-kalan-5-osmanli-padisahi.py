"""Özel video: 'En uzun tahtta kalan 5 Osmanlı padişahı' — saltanatın kum saati + imparatorluğun zaman şeridi.
Koyu bordo, ince altın sekiz köşeli yıldız desenli (çini/tezhip havası) bir zeminin ortasında altın çerçeveli
büyük bir kum saati durur. Her padişahta kum saati 180° döner ve o saltanatın süresi kadar kum akar
(kum miktarı süreyle orantılı; kartta sayaç 0'dan yıla çıkar, "≈ X gün" tanıdık ölçeği). Kum saatinin altında
1299–1922 Osmanlı zaman şeridi uzanır: her saltanat kendi renginde yanar (Fatih'in iki dönemi ayrı ayrı).
Renk dünyası: bordo + altın + İznik renkleri (turkuaz, kobalt, mercan, zümrüt); #1 parlak altın kum ve
altın şerit. Kamera: kum saati her sahnede yavaşça yakınlaşır, döndüğü anda hafifçe geri çekilir; desen
zemin çok yavaş kayar. Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("en-uzun-tahtta-kalan-5-osmanli-padisahi")
items = topic["maddeler"]                     # smallest -> #1
N = len(items)
VAL = [m["deger"] for m in items]
SPANS = [[(1808.6, 1839.5)], [(1444.6, 1446.7), (1451.1, 1481.3)], [(1876.7, 1909.3)],
         [(1648.6, 1687.9)], [(1520.7, 1566.7)]]

BG0, BG1 = (74, 12, 26), (30, 5, 14)
PANEL = (40, 6, 16)
CREAM = (250, 240, 222)
DIM = (226, 196, 170)
GOLDC = (226, 180, 88)
GOLD_D = (150, 108, 40)
COLS = [(70, 206, 200), (118, 156, 255), (240, 112, 96), (100, 204, 130), (255, 206, 72)]

tl = Timeline(topic, OUT, extra={"hook": 0.4, "m0": 0.8, "m1": 0.8, "m2": 0.8, "m3": 0.9, "m4": 1.8, "outro": 0.6})
scenes, TOTAL = tl.scenes, tl.total

FLIP = 0.6
def pour_win(j):
    _, a, b = scenes[j + 1]
    return (a + FLIP + 0.15, a + FLIP + 0.15 + (3.4 if j == N - 1 else 2.3))

# ---------------------------------------------------------------- background (precomputed, slowly drifting)
BGW, BGH = W + 200, H + 200
def _bg():
    yy = np.linspace(0, 1, BGH)[:, None, None]
    xx = np.linspace(-1, 1, BGW)[None, :, None]
    c0, c1 = np.array(BG0, float), np.array(BG1, float)
    vign = np.clip(np.abs(xx) * 0.5 + np.abs(yy - 0.42) * 0.8, 0, 1)
    arr = c0 * (1 - vign) + c1 * vign
    img = Image.fromarray(np.broadcast_to(arr, (BGH, BGW, 3)).astype(np.uint8))
    lay = Image.new("RGBA", (BGW, BGH), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    s = 120
    for gy in range(-1, BGH // s + 2):
        for gx in range(-1, BGW // s + 2):
            cx, cy = gx * s + (s // 2 if gy % 2 else 0), gy * s
            r = 30
            sq1 = [(cx + r * math.cos(math.pi / 4 * k * 2), cy + r * math.sin(math.pi / 4 * k * 2)) for k in range(4)]
            sq2 = [(cx + r * math.cos(math.pi / 4 * (k * 2 + 1)), cy + r * math.sin(math.pi / 4 * (k * 2 + 1))) for k in range(4)]
            d.polygon(sq1, outline=(230, 180, 90, 34))
            d.polygon(sq2, outline=(230, 180, 90, 34))
            d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], outline=(230, 180, 90, 28))
    img = img.convert("RGBA"); img.alpha_composite(lay)
    return img.convert("RGB")
BG = _bg()

def background(t):
    ox = int(100 + 60 * math.sin(t * 0.05)); oy = int(100 - t * 1.2) % 120 + 40
    return BG.crop((ox, oy, ox + W, oy + H)).convert("RGBA")

# ---------------------------------------------------------------- hourglass geometry
LW, LH = 600, 760
LCX, LCY = LW // 2, LH // 2
HH, R, NECK = 262, 172, 11
def _w(r):
    u = r / HH
    if u < 0.72: return NECK + (R - NECK) * math.sin(math.pi / 2 * u / 0.72) ** 0.9
    return R - R * 0.22 * ((u - 0.72) / 0.28) ** 2
WID = np.array([_w(r) for r in range(HH)])            # half width, r = distance from the neck
CUM = np.concatenate([[0], np.cumsum(2 * WID)])       # area from neck outwards
CUMB = np.concatenate([[0], np.cumsum(2 * WID[::-1])])  # area from the far end inwards
CAP = CUM[-1]
AMT = [0.93 * CAP * v / 50.0 for v in VAL]

def _lvl(cum, a):
    return int(np.searchsorted(cum, a))

def glass_layer(top_amt, bot_amt, col, stream, t, glow=0.0):
    lay = Image.new("RGBA", (LW, LH), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    # glass interior
    left = [(LCX - WID[r], LCY - r) for r in range(HH - 1, -1, -1)] + [(LCX - WID[r], LCY + r) for r in range(HH)]
    right = [(LCX + WID[r], LCY + r) for r in range(HH - 1, -1, -1)] + [(LCX + WID[r], LCY - r) for r in range(HH)]
    d.polygon(left + right, fill=(255, 236, 220, 26))
    sc = tuple(col) + (255,)
    sd = tuple(int(c * 0.72) for c in col) + (255,)
    # top sand (settled against the neck)
    if top_amt > 1:
        rt = min(HH - 1, _lvl(CUM, top_amt))
        dip = min(14, rt * 0.3)
        surf = [(LCX + x, LCY - rt + dip * (1 - (x / WID[rt]) ** 2)) for x in np.linspace(WID[rt], -WID[rt], 24)]
        d.polygon([(LCX + WID[r], LCY - r) for r in range(0, rt + 1)] + surf + [(LCX - WID[r], LCY - r) for r in range(rt, -1, -1)], fill=sc)
    # bottom sand (pile with a mound)
    yb = LCY + HH
    if bot_amt > 1:
        kb = min(HH - 1, _lvl(CUMB, bot_amt))
        r0 = HH - 1 - kb
        mound = min(34, 6 + kb * 0.25)
        surf = [(LCX + x, LCY + r0 - mound * max(0, 1 - abs(x) / WID[r0]) ** 1.4) for x in np.linspace(-WID[r0], WID[r0], 30)]
        poly = surf + [(LCX + WID[r], LCY + r) for r in range(r0, HH)] + [(LCX - WID[r], LCY + r) for r in range(HH - 1, r0 - 1, -1)]
        d.polygon(poly, fill=sc)
        for q in range(0, kb, 18):                       # faint strata
            rr = HH - 1 - q
            d.line([(LCX - WID[rr] + 4, LCY + rr), (LCX + WID[rr] - 4, LCY + rr)], fill=sd[:3] + (45,), width=2)
        yb = LCY + r0 - mound
    # falling stream
    if stream > 0 and top_amt > 1:
        d.line([(LCX, LCY - 4), (LCX, yb)], fill=sc, width=4)
        rng = np.random.default_rng(int(t * 30))
        for _ in range(8):
            y = rng.uniform(LCY, yb)
            d.ellipse([LCX - 3 + rng.uniform(-3, 3), y - 3, LCX + 3 + rng.uniform(-3, 3), y + 3], fill=sc)
    # outline + highlight
    d.line(left + [left[0]], fill=(255, 238, 220, 170), width=3)
    d.line(right + [right[0]], fill=(255, 238, 220, 170), width=3)
    for side in (-1, 1):
        hl = [(LCX - WID[r] * 0.72, LCY + side * r) for r in range(int(HH * 0.35), int(HH * 0.86), 4)]
        d.line(hl, fill=(255, 255, 255, 70), width=6)
    # frame: posts + caps
    for sx in (-1, 1):
        x = LCX + sx * (R + 30)
        d.rounded_rectangle([x - 9, LCY - HH - 6, x + 9, LCY + HH + 6], 8, fill=GOLD_D + (255,))
        d.rectangle([x - 4, LCY - HH - 6, x + 1, LCY + HH + 6], fill=GOLDC + (255,))
        for yy in (LCY - HH * 0.5, LCY, LCY + HH * 0.5):
            d.ellipse([x - 13, yy - 13, x + 13, yy + 13], fill=GOLDC + (255,), outline=GOLD_D + (255,), width=3)
    for sy in (-1, 1):
        y = LCY + sy * (HH + 14)
        d.rounded_rectangle([LCX - R - 62, y - 22, LCX + R + 62, y + 22], 14, fill=GOLDC + (255,), outline=GOLD_D + (255,), width=4)
        d.rectangle([LCX - R - 40, y - 5, LCX + R + 40, y + 5], fill=GOLD_D + (255,))
        for k in range(-3, 4):
            cx = LCX + k * 50
            d.regular_polygon((cx, y, 8), 4, rotation=45, fill=(255, 226, 150, 255))
    return lay

# ---------------------------------------------------------------- state of the hourglass over time
HGY = 682
def glass_state(t):
    """-> (angle, top, bot, color_idx, stream, scale)"""
    i, k, a, b = tl.at(t)
    if k == "hook":
        p = prog(t, 0.6, b)
        hook_amt = AMT[0] * 0.8
        return 0, hook_amt * (1 - p), hook_amt * p, 0, p < 1 and p > 0, 0.96 + 0.03 * p
    if k == "outro":
        return 0, 0, AMT[N - 1], N - 1, False, 1.0
    j = int(k[1:])
    prev = AMT[0] * 0.8 if j == 0 else AMT[j - 1]
    fp = ease_io(prog(t, a, a + FLIP))
    s, e = pour_win(j)
    if t < a + FLIP:
        ang = 180 * fp
        col = j - 1 if j > 0 else 0
        return ang, 0, prev, col, False, lerp(1.0, 0.94, math.sin(math.pi * fp))
    m = ease_io(prog(t, a + FLIP, a + FLIP + 0.3))
    total = lerp(prev, AMT[j], m)
    p = ease_io(prog(t, s, e))
    scale = 0.97 + 0.05 * prog(t, a + FLIP, b)
    return 0, total * (1 - p), total * p, j, 0 < p < 1, scale

def draw_glass(img, t):
    ang, top, bot, ci, stream, scale = glass_state(t)
    scale *= 0.9
    col = COLS[ci]
    if 0 < ang < 180:     # during the flip the old sand sits in the (rotating) lower bulb
        lay = glass_layer(0, bot, col, False, t)
        lay = lay.rotate(-ang, resample=Image.BICUBIC, expand=False)
    else:
        lay = glass_layer(top, bot, col, stream, t)
    if abs(scale - 1) > 0.002:
        lay = lay.resize((int(LW * scale), int(LH * scale)), Image.BICUBIC)
    # soft glow behind for #1
    i, k, a, b = tl.at(t)
    if k in (f"m{N-1}", "outro"):
        g = prog(t, pour_win(N - 1)[0], pour_win(N - 1)[1]) if k != "outro" else 1
        if g > 0:
            gl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(gl)
            gd.ellipse([CX - 300, HGY - 300, CX + 300, HGY + 300], fill=(255, 200, 80, int(70 * g)))
            img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(70)))
    img.alpha_composite(lay, (int(CX - lay.width / 2), int(HGY - lay.height / 2)))

# ---------------------------------------------------------------- timeline strip 1299–1922
TY, TX0, TX1, Y0, Y1 = 1026, 150, 930, 1299, 1922
def yx(y): return TX0 + (y - Y0) / (Y1 - Y0) * (TX1 - TX0)

def draw_timeline(d, t, upto, cur_p):
    al = int(255 * ease_out(prog(t, scenes[0][2] - 0.6, scenes[0][2] + 0.2)))
    if al <= 0: return
    d.rounded_rectangle([TX0, TY - 9, TX1, TY + 9], 9, fill=(20, 3, 8, int(al * 0.85)), outline=GOLDC + (int(al * 0.7),), width=2)
    for yr in (1300, 1400, 1500, 1600, 1700, 1800, 1900):
        x = yx(yr)
        d.line([(x, TY + 12), (x, TY + 22)], fill=DIM + (al,), width=2)
        text(d, (x, TY + 42), str(yr), F("semi", 30), DIM + (al,))
    for j in range(upto + 1):
        p = 1.0 if j < upto else cur_p
        if p <= 0: continue
        for (s, e) in SPANS[j]:
            x0, x1 = yx(s), yx(e)
            xe = lerp(x0, x1, p)
            d.rounded_rectangle([x0, TY - 14, max(x0 + 4, xe), TY + 14], 6, fill=COLS[j] + (al,))
        cx = yx(SPANS[j][-1][0] / 2 + SPANS[j][-1][1] / 2)
        if j == 1: cx = yx(1463)
        ca = int(al * clamp(p * 3))
        d.ellipse([cx - 20, TY - 64, cx + 20, TY - 24], fill=COLS[j] + (ca,), outline=PANEL + (ca,), width=3)
        text(d, (cx, TY - 44), str(items[j]["sira"]), F("black", 28), PANEL + (ca,))

# ---------------------------------------------------------------- card
CARD = (130, 1178, 950, 1538)
def gun(v): return num(int(round(v * 365.25 / 10.0)) * 10)

def draw_card(d, t, j, a, b):
    m = items[j]
    ap = ease_back(prog(t, a + 0.25, a + 0.75)); al = clamp(ap)
    out = prog(t, b - 0.3, b); al *= (1 - out)
    if al <= 0: return
    A = lambda c, f=1.0: tuple(c) + (int(255 * al * f),)
    dy = 30 * (1 - ap)
    x0, y0, x1, y1 = CARD
    col = COLS[j]
    d.rounded_rectangle([x0, y0 + dy, x1, y1 + dy], 34, fill=A(PANEL, 0.92), outline=A(col, 0.95), width=4)
    # rank chip
    d.ellipse([CX - 44, y0 - 44 + dy, CX + 44, y0 + 44 + dy], fill=A(col), outline=A(PANEL), width=5)
    text(d, (CX, y0 + dy), f"#{m['sira']}", F("black", 44), A(PANEL))
    if j == N - 1:   # small crown above the chip
        cy = y0 - 62 + dy
        crown = [(CX - 40, cy + 14), (CX - 44, cy - 20), (CX - 20, cy), (CX, cy - 30), (CX + 20, cy), (CX + 44, cy - 20), (CX + 40, cy + 14)]
        d.polygon(crown, fill=A(GOLD), outline=A(GOLD_D))
    text(d, (CX, y0 + 78 + dy), m["ad"], fit_font("black", m["ad"], 740, 64, 40), A(CREAM), stroke=3, stroke_fill=A(PANEL))
    s, e = pour_win(j)
    v = m["deger"] * ease_out(prog(t, s, e))
    vs = f"{num(round(v, 1))} {topic['birim']}"
    text(d, (CX, y0 + 160 + dy), vs, F("black", 88), A(col if j < N - 1 else GOLD), stroke=3, stroke_fill=A(PANEL))
    text(d, (CX, y0 + 226 + dy), f"{m['yer']}  ·  ≈ {gun(m['deger'])} gün", fit_font("semi", f"{m['yer']}  ·  ≈ {gun(m['deger'])} gün", 740, 38), A(DIM))
    for n_, s_ in enumerate(m["bilgi"]):
        text(d, (CX, y0 + 280 + n_ * 46 + dy), s_, F("bold", 38), A(CREAM))

def draw_header(d, t):
    al = ease_out(prog(t, scenes[0][2] - 0.4, scenes[0][2] + 0.3))
    if al <= 0: return
    text(d, (CX, 282), "EN UZUN TAHTTA KALAN", F("black", 56), GOLDC + (int(255 * al),), stroke=3, stroke_fill=PANEL + (200,))
    text(d, (CX, 346), "5 OSMANLI PADİŞAHI", F("bold", 40), CREAM + (int(235 * al),))

# ---------------------------------------------------------------- frame
def frame(t):
    img = background(t)
    i, k, a, b = tl.at(t)
    hook_out = 1 - prog(t, scenes[0][2] - 0.4, scenes[0][2]) if k == "hook" else 0
    draw_glass(img, t)
    d = ImageDraw.Draw(img)
    draw_header(d, t)
    if k == "hook":
        for n_, (s, sz, col, y) in enumerate([(topic["baslik"][0], 96, CREAM, 1150), (topic["baslik"][1], 84, GOLD, 1252),
                                              (topic["baslik"][2], 70, CREAM, 1344)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15)); al = clamp(ap) * hook_out
            text(d, (CX, y + 30 * (1 - ap)), s, fit_font("black", s, 800, sz), col + (int(255 * al),), stroke=5, stroke_fill=PANEL + (int(220 * al),))
        hp = ease_out(prog(t, 1.2, 1.7)) * hook_out
        d.rounded_rectangle([150, 1408, 930, 1530], 26, fill=PANEL + (int(200 * hp),))
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1442 + n_ * 56), s, F("bold" if n_ == 0 else "black", 42 if n_ == 0 else 46), (GOLD if n_ else CREAM) + (int(255 * hp),))
    elif k == "outro":
        draw_timeline(d, t, N - 1, 1)
        ap = ease_back(prog(t, a + 0.1, a + 0.6)); al = clamp(ap)
        x0, y0, x1, y1 = CARD
        d.rounded_rectangle([x0, y0 - 30, x1, y1], 34, fill=PANEL + (int(235 * al),), outline=GOLD + (int(230 * al),), width=4)
        text(d, (CX, y0 + 20 + 20 * (1 - ap)), topic["kapanis_ust"], F("bold", 46), CREAM + (int(255 * al),))
        text(d, (CX, y0 + 84 + 20 * (1 - ap)), topic["kapanis_vurgu"], F("black", 70), GOLD + (int(255 * al),))
        for r, j in enumerate(range(N - 1, -1, -1)):
            m = items[j]; y = y0 + 158 + r * 44
            ra = int(255 * clamp(prog(t, a + 0.5 + r * 0.12, a + 0.8 + r * 0.12)))
            d.ellipse([200, y - 15, 230, y + 15], fill=COLS[j] + (ra,))
            text(d, (250, y), f"{m['sira']}. {m['ad']}", F("bold", 34), CREAM + (ra,), anchor="lm")
            text(d, (880, y), f"{num(m['deger'])} yıl", F("black", 34), COLS[j] + (ra,), anchor="rm")
    else:
        j = int(k[1:])
        s, e = pour_win(j)
        draw_timeline(d, t, j, ease_io(prog(t, s, e)))
        draw_card(d, t, j, a, b)
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def sand_hiss(dur, sr=44100, seed=3, amp=0.05):
    n = int(dur * sr); x = np.arange(n) / sr
    nz = np.random.default_rng(seed).standard_normal(n)
    nz = nz - np.convolve(nz, np.ones(6) / 6, mode="same")
    return amp * nz * np.minimum(1, x / 0.2) * np.minimum(1, (dur - x) / 0.3)

def build_audio():
    bed = soft_music(TOTAL, bpm=76)
    amb = ambient_bed(TOTAL, root=46.25, chord=(185.0, 220.0, 277.2)); n = min(len(bed), len(amb))
    bed[:n] += 0.3 * amb[:n]
    _, h0, h1 = scenes[0]
    add_sound(bed, 0.6, sand_hiss(h1 - 0.6, seed=1, amp=0.03))
    for j in range(N):
        _, a, b = scenes[j + 1]
        s, e = pour_win(j)
        add_sound(bed, max(0, a - 0.1), whoosh(seed=5 + j))
        add_sound(bed, a + 0.3, pop())
        add_sound(bed, s, sand_hiss(e - s, seed=10 + j, amp=0.05 if j < N - 1 else 0.07))
        add_sound(bed, e, ping(f=1180 if j < N - 1 else 1480))
    add_sound(bed, scenes[-1][1] - 0.3, whoosh(seed=8))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        sc_ = scenes
        print(TOTAL)
        print(stills(frame, [1.9, sc_[1][1] + 0.35, sc_[1][1] + 2.0, sc_[2][2] - 0.5, sc_[3][2] - 0.5,
                             sc_[5][2] - 0.6, sc_[6][1] + 1.8], OUT))
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
