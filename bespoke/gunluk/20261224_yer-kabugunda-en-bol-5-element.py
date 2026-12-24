"""Özel video: 'Yer kabuğunda en bol 5 element' — renkli kum şişesi / sondaj karotu.
Ortada cam bir tüp durur: "Bu tüp = 100 g yer kabuğu". Her maddede üstteki huniden o elementin renginde
taneler akar ve tüpün içinde kütlece payı kadar (%1 = sabit yükseklik) bir katman birikir; katmanlar alttan
üste üst üste diziliyor, böylece Silisyum'un ve #1'in kalın katmanları küçüklerin yanında doğrudan görünür.
Solda element adı, sağda simge ve yüzde, çizgilerle katmana bağlı. Kartta periyodik tablo karosu ve
"100 g kayada X gram" tanıdık ölçeği. #1'de altın taneler tüpün neredeyse yarısını doldurur, en üste kalan
%7,7 'diğer elementler' gri katman olarak eklenir. Arka plan: yavaşça yukarı kayan koyu kayaç tabakaları
(kamera derine iniyormuş gibi). Renk dünyası: koyu mürdüm-kahve bazalt zemin, sıcak kırık beyaz yazılar;
tebeşir beyazı (Ca), pas kırmızısı (Fe), gümüş mavisi (Al), kuvars lavantası (Si), #1 altın.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("yer-kabugunda-en-bol-5-element")
items = topic["maddeler"]                     # smallest -> #1
N = len(items)
VAL = [m["deger"] for m in items]
SYM = ["Ca", "Fe", "Al", "Si", "O"]
ZNUM = [20, 26, 13, 14, 8]
OTHER = round(100 - sum(VAL), 1)              # 7,7

CREAM = (246, 238, 226)
DIM = (196, 182, 170)
PANEL = (24, 16, 20)
COLS = [(236, 228, 208), (200, 86, 58), (150, 182, 214), (178, 146, 232), GOLD]
GREY = (120, 112, 108)

# tube geometry
TX0, TX1 = 435, 645                           # inner x
TY_BOT = 1120                                 # inner bottom
PXP = 7.0                                     # px per percent
TY_TOP = TY_BOT - 100 * PXP                   # 420
WALL = 10

tl = Timeline(topic, OUT, extra={"hook": 0.5, "m0": 0.7, "m1": 0.7, "m2": 0.9, "m3": 0.8, "m4": 2.2, "outro": 0.4})
scenes, TOTAL = tl.scenes, tl.total

def fill_win(j):
    _, a, b = scenes[j + 1]
    return (a + 0.45, a + (3.0 if j == N - 1 else 2.0))

# ---------------------------------------------------------------- background: dark rock strata
rng = np.random.default_rng(1224)
def _bg():
    h2 = H * 2
    ys = np.arange(h2)[:, None]
    base = np.zeros((h2, W, 3), float)
    base[:] = (30, 21, 26)
    # bands of slightly different tone with wavy boundaries
    xs = np.arange(W)[None, :]
    band = np.zeros((h2, W))
    y0 = 0
    k = 0
    while y0 < h2:
        hh = rng.uniform(90, 260)
        amp, ph, fr = rng.uniform(6, 22), rng.uniform(0, 6), rng.uniform(0.003, 0.008)
        edge = y0 + amp * np.sin(xs * fr + ph)
        band += (ys > edge) * rng.uniform(-1, 1)
        y0 += hh; k += 1
    band = (band - band.mean()) / (band.std() + 1e-6)
    base += band[..., None] * np.array([5.5, 4.0, 3.5])
    noise = rng.standard_normal((h2, W)) * 3.2
    base += noise[..., None]
    # vignette
    yy = (np.arange(h2) % H)[:, None] / H; xx = np.arange(W)[None, :] / W
    vig = 1 - 0.35 * (((xx - 0.5) * 1.6) ** 2 + ((yy - 0.45) * 1.1) ** 2)
    base *= vig[..., None]
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
    return img.filter(ImageFilter.GaussianBlur(1.2))
BG = _bg()

def bg_at(t):
    off = int((60 + 9 * t) % H)
    return BG.crop((0, off, W, off + H)).copy()

# ---------------------------------------------------------------- grain textures per colour
TW, TH = TX1 - TX0, int(TY_BOT - TY_TOP) + 40
def _grain(col, seed):
    r = np.random.default_rng(seed)
    n = r.standard_normal((TH, TW))
    sm = np.asarray(Image.fromarray(((n * 30) + 128).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), float) / 128 - 1
    sh = 1 + 0.16 * sm + 0.10 * r.standard_normal((TH, TW))
    sp = r.uniform(0, 1, (TH, TW)) < 0.025
    sh = np.where(sp, sh + 0.35, sh)
    # cylinder shading: darker at the edges, a soft highlight left of centre
    xx = (np.arange(TW) / (TW - 1)) * 2 - 1
    cyl = 0.72 + 0.28 * np.sqrt(np.clip(1 - xx ** 2, 0, 1)) + 0.10 * np.exp(-((xx + 0.35) / 0.18) ** 2)
    rgb = np.array(col, float)[None, None, :] * (sh * cyl[None, :])[..., None]
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA")
GRAIN = [_grain(c, 40 + i) for i, c in enumerate(COLS)]
GRAIN_O = _grain(GREY, 77)

# mask for the tube interior (rounded bottom)
MASK = Image.new("L", (TW, TH), 0)
ImageDraw.Draw(MASK).rounded_rectangle([0, -60, TW - 1, TH - 41], 30, fill=255)

def level_pct(t):
    """list of (j, pct) heights in percent currently in the tube (bottom -> top) + top surface pct."""
    out = []
    for j in range(N):
        s, e = fill_win(j)
        p = ease_io(prog(t, s, e))
        if p > 0: out.append((j, VAL[j] * p))
    return out

def other_p(t):
    _, a, b = scenes[N]
    return ease_io(prog(t, a + 4.2, a + 5.0))

def draw_tube(img, t, alpha=1.0, flow_j=None):
    """glass tube with the sand layers inside."""
    lay = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    acc = 0.0
    surf = None
    layers = level_pct(t)
    for j, pct in layers:
        h = pct * PXP
        y1 = TH - 40 - acc * PXP; y0 = y1 - h
        if h > 0.5:
            lay.alpha_composite(GRAIN[j].crop((0, int(y0), TW, int(y1) + 1)), (0, int(y0)))
        acc += pct
        surf = (j, y0)
    op = other_p(t)
    if op > 0:
        h = OTHER * op * PXP
        y1 = TH - 40 - acc * PXP; y0 = y1 - h
        if h > 0.5:
            lay.alpha_composite(GRAIN_O.crop((0, int(y0), TW, int(y1) + 1)), (0, int(y0)))
        surf = (None, y0)
    # small mound under the pouring stream
    if flow_j is not None and surf is not None:
        s, e = fill_win(flow_j)
        mp = math.sin(math.pi * prog(t, s, e + 0.3)) if s < t < e + 0.3 else 0
        if mp > 0:
            dd = ImageDraw.Draw(lay)
            y0 = surf[1]; hh = 16 * mp
            dd.polygon([(TW / 2 - 70, y0 + 1), (TW / 2, y0 - hh), (TW / 2 + 70, y0 + 1)], fill=COLS[flow_j] + (255,))
    # thin boundary lines between layers
    dd = ImageDraw.Draw(lay)
    acc = 0.0
    for j, pct in layers:
        acc += pct
        y = TH - 40 - acc * PXP
        dd.line([(0, y), (TW, y)], fill=(20, 12, 14, 90), width=2)
    m = MASK
    lay.putalpha(Image.fromarray((np.asarray(lay.getchannel("A"), float) * np.asarray(m, float) / 255 * alpha).astype(np.uint8)))
    # glass back
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    gd.rounded_rectangle([TX0, TY_TOP - 40, TX1, TY_BOT], 30, fill=(255, 255, 255, int(16 * alpha)))
    img.alpha_composite(g)
    img.alpha_composite(lay, (TX0, int(TY_TOP)))
    # glass front: walls + highlights + rim
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    gd.rounded_rectangle([TX0 - WALL, TY_TOP - 40, TX1 + WALL, TY_BOT + WALL], 40, outline=(235, 240, 250, int(150 * alpha)), width=5)
    gd.rounded_rectangle([TX0 + 18, TY_TOP - 10, TX0 + 34, TY_BOT - 60], 8, fill=(255, 255, 255, int(55 * alpha)))
    gd.rounded_rectangle([TX1 - 26, TY_TOP + 20, TX1 - 18, TY_BOT - 120], 4, fill=(255, 255, 255, int(30 * alpha)))
    gd.rounded_rectangle([TX0 - WALL - 14, TY_TOP - 52, TX1 + WALL + 14, TY_TOP - 36], 8, fill=(220, 225, 235, int(170 * alpha)))
    # tick marks every 10 %
    for q in range(1, 10):
        y = TY_BOT - q * 10 * PXP
        gd.line([(TX1 - 2, y), (TX1 + WALL + 2, y)], fill=(235, 240, 250, int(110 * alpha)), width=3)
    img.alpha_composite(g)

def tube_top_pct(t):
    return sum(p for _, p in level_pct(t)) + OTHER * other_p(t)

def draw_funnel_and_stream(img, t, j, al):
    if al <= 0: return
    d = ImageDraw.Draw(img)
    fy = TY_TOP - 140
    c = (210, 205, 215, int(200 * al))
    d.polygon([(CX - 95, fy), (CX + 95, fy), (CX + 14, fy + 72), (CX - 14, fy + 72)], fill=(60, 50, 58, int(220 * al)), outline=c)
    d.rectangle([CX - 14, fy + 72, CX + 14, fy + 100], fill=(60, 50, 58, int(220 * al)), outline=c)
    if j is None: return
    s, e = fill_win(j)
    if not (s - 0.15 < t < e + 0.1): return
    surf_y = TY_BOT - tube_top_pct(t) * PXP
    head = fy + 100 + (surf_y - fy - 100) * clamp((t - s + 0.15) / 0.35)
    tail = fy + 100 + (surf_y - fy - 100) * clamp((t - e) / 0.25)
    col = COLS[j]
    d.rectangle([CX - 5, tail, CX + 5, head], fill=col + (int(235 * al),))
    r = np.random.default_rng(int(t * 30) + 7)
    for _ in range(26):
        y = r.uniform(tail, head); x = CX + r.normal(0, 7)
        d.ellipse([x - 2.5, y - 2.5, x + 2.5, y + 2.5], fill=col + (int(255 * al),))
    # splash at the surface
    if head >= surf_y - 2 and t < e:
        for _ in range(10):
            x = CX + r.uniform(-40, 40); y = surf_y - r.uniform(0, 18)
            d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=col + (int(220 * al),))

# ---------------------------------------------------------------- labels next to the tube
def label_positions(t, upto):
    """y centre of each visible layer label (relaxed so they never overlap)."""
    centers = []
    acc = 0.0
    for j, pct in level_pct(t):
        centers.append([j, TY_BOT - (acc + VAL[j] / 2) * PXP]); acc += pct
    ys = [c[1] for c in centers]
    gap = 50
    for _ in range(30):
        for k in range(1, len(ys)):
            if ys[k - 1] - ys[k] < gap:
                mid = (ys[k - 1] + ys[k]) / 2
                ys[k - 1] = mid + gap / 2; ys[k] = mid - gap / 2
        for k in range(len(ys)):
            ys[k] = min(ys[k], TY_BOT - 8)
    return [(centers[k][0], centers[k][1], ys[k]) for k in range(len(ys))]

def draw_labels(d, t, al):
    if al <= 0: return
    acc = 0.0
    for j, cy, ly in label_positions(t, N):
        s, e = fill_win(j)
        la = ease_out(prog(t, e - 0.2, e + 0.3)) * al
        if la <= 0: continue
        col = COLS[j]
        # left: name
        d.line([(TX0 - WALL - 6, cy), (TX0 - 40, cy), (TX0 - 62, ly), (TX0 - 72, ly)], fill=col + (int(200 * la),), width=3)
        d.text((TX0 - 82, ly), items[j]["ad"], font=fit_font("bold", items[j]["ad"], 270, 40), fill=CREAM + (int(255 * la),),
               anchor="rm", stroke_width=4, stroke_fill=(10, 6, 8, int(200 * la)))
        # right: symbol + percent
        d.line([(TX1 + WALL + 6, cy), (TX1 + 40, cy), (TX1 + 62, ly), (TX1 + 72, ly)], fill=col + (int(200 * la),), width=3)
        s_ = f"{SYM[j]}  %{num(VAL[j])}"
        d.text((TX1 + 82, ly), s_, font=F("black", 40), fill=col + (int(255 * la),), anchor="lm",
               stroke_width=4, stroke_fill=(10, 6, 8, int(200 * la)))
    op = other_p(t)
    if op > 0:
        top = sum(VAL)
        cy = TY_BOT - (top + OTHER / 2) * PXP
        a2 = ease_out(prog(op, 0.6, 1.0)) * al
        d.line([(TX1 + WALL + 6, cy), (TX1 + 72, cy)], fill=GREY + (int(220 * a2),), width=3)
        d.text((TX1 + 82, cy - 20), "Diğerleri", font=F("bold", 36), fill=DIM + (int(255 * a2),), anchor="lm",
               stroke_width=4, stroke_fill=(10, 6, 8, int(200 * a2)))
        d.text((TX1 + 82, cy + 22), f"%{num(OTHER)}", font=F("black", 36), fill=DIM + (int(255 * a2),), anchor="lm",
               stroke_width=4, stroke_fill=(10, 6, 8, int(200 * a2)))

def tube_caption(d, al):
    if al <= 0: return
    text(d, (CX, TY_BOT + 52), "Bu tüp = 100 g yer kabuğu", F("semi", 36), DIM + (int(240 * al),),
         stroke=4, stroke_fill=(10, 6, 8, int(200 * al)))

def header(d, al):
    if al <= 0: return
    s = "YER KABUĞUNDA EN BOL 5 ELEMENT"
    text(d, (CX, 250), s, fit_font("black", s, 800, 48), CREAM + (int(245 * al),), stroke=4, stroke_fill=(10, 6, 8, 200))

# ---------------------------------------------------------------- card
def tile(d, x, y, s, j, al):
    col = COLS[j]
    d.rounded_rectangle([x, y, x + s, y + s], 18, fill=col + (int(240 * al),))
    ink = (28, 18, 22, int(255 * al))
    d.text((x + 16, y + 12), str(ZNUM[j]), font=F("bold", 30), fill=ink, anchor="la")
    d.text((x + s / 2, y + s / 2 + 12), SYM[j], font=F("black", 78), fill=ink, anchor="mm")

def draw_card(d, t, j, a, b):
    m = items[j]
    ap = ease_out(prog(t, a + 0.7, a + 1.15)); out = prog(t, b - 0.4, b)
    al = ap * (1 - out)
    if al <= 0: return
    top = 1218 + 50 * (1 - ap)
    acc = COLS[j]
    d.rounded_rectangle([110, top, 970, top + 318], 32, fill=PANEL + (int(232 * al),), outline=acc + (int(230 * al),), width=4)
    tile(d, 140, top + 28, 150, j, al)
    text(d, (215, top + 214), f"#{N - j}", F("black", 64), acc + (int(255 * al),))
    x0 = 320
    d.text((x0, top + 62), m["ad"], font=fit_font("black", m["ad"], 400, 60), fill=CREAM + (int(255 * al),), anchor="lm")
    d.text((940, top + 62), f"%{num(m['deger'])}", font=F("black", 60), fill=acc + (int(255 * al),), anchor="rm")
    d.text((x0, top + 122), m["yer"], font=fit_font("semi", m["yer"], 620, 36), fill=DIM + (int(245 * al),), anchor="lm")
    d.text((x0, top + 170), f"100 g kayada {num(m['deger'])} gram", font=F("bold", 36), fill=acc + (int(245 * al),), anchor="lm")
    lines = [s for s in m["bilgi"] if s.strip()]
    s = " ".join(lines)
    if F("bold", 38).getlength(s) <= 620:
        d.text((x0, top + 236), s, font=F("bold", 38), fill=CREAM + (int(250 * al),), anchor="lm")
    else:
        for k, line in enumerate(lines):
            d.text((x0, top + 226 + k * 46), line, font=F("bold", 38), fill=CREAM + (int(250 * al),), anchor="lm")

# ---------------------------------------------------------------- frame
def sparkles(d, t, a, cy0, cy1):
    sp = prog(t, a + 2.8, a + 5.0)
    if not 0 < sp < 1: return
    rr_ = np.random.default_rng(9)
    for q in range(26):
        px = rr_.uniform(TX0 - 60, TX1 + 60); py = rr_.uniform(cy0, cy1)
        if TX0 - 5 < px < TX1 + 5: px += 120 if px > CX else -120
        ph = clamp(sp * 2.2 - q / 26)
        if 0 < ph < 1:
            s_ = 13 * math.sin(math.pi * ph)
            d.polygon([(px, py - s_), (px + s_ * .3, py), (px, py + s_), (px - s_ * .3, py)], fill=(255, 246, 210, 235))
            d.polygon([(px - s_, py), (px, py - s_ * .3), (px + s_, py), (px, py + s_ * .3)], fill=(255, 246, 210, 235))

def frame(t):
    i, k, a, b = tl.at(t)
    img = bg_at(t)

    if k == "hook":
        out = prog(t, b - 0.5, b)
        tp = ease_out(prog(t, 0.6, 1.6))
        draw_tube(img, t, alpha=0.55 + 0.45 * tp)
        d = ImageDraw.Draw(img)
        draw_funnel_and_stream(img, t, None, tp)
        d = ImageDraw.Draw(img)
        text(d, (CX, 850), "?", F("black", 230 + 10 * math.sin(t * 3)), CREAM + (int(200 * tp * (1 - out)),), stroke=6, stroke_fill=(10, 6, 8, 200))
        tube_caption(d, tp)
        for n_, (s, sz, col, y) in enumerate([("YER KABUĞUNDA", 92, CREAM, 300), ("EN BOL", 128, COLS[3], 420),
                                               ("5 ELEMENT", 132, CREAM, 550)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 60 * out + 30 * (1 - ap)), s, fit_font("black", s, 860, sz), col + (int(255 * clamp(ap) * (1 - out)),),
                 stroke=7, stroke_fill=(10, 6, 8, 220))
        hp = ease_out(prog(t, 1.1, 1.6)) * (1 - out)
        d.rounded_rectangle([120, 1250, 960, 1470], 34, fill=PANEL + (int(232 * hp),), outline=COLS[3] + (int(220 * hp),), width=4)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1318 + n_ * 84), s, fit_font("bold", s, 780, 52), CREAM + (int(255 * hp),))
        return img.convert("RGB")

    if k == "outro":
        draw_tube(img, t)
        d = ImageDraw.Draw(img)
        draw_labels(d, t, 1.0)
        tube_caption(d, 1.0)
        bp = ease_back(prog(t, a + 0.1, a + 0.6)); bal = clamp(bp)
        d.rounded_rectangle([150, 228, 930, 368], 36, fill=PANEL + (int(235 * bal),), outline=GOLD + (int(220 * bal),), width=4)
        text(d, (CX, 270 + 20 * (1 - bp)), topic["kapanis_ust"], F("black", 52), CREAM + (int(255 * bal),))
        text(d, (CX, 328 + 20 * (1 - bp)), topic["kapanis_vurgu"], F("black", 60), GOLD + (int(255 * bal),))
        cp = ease_back(prog(t, a + 0.4, a + 0.9)); cal = clamp(cp)
        d.rounded_rectangle([170, 1290 + 30 * (1 - cp), 910, 1390 + 30 * (1 - cp)], 30, fill=COLS[3] + (int(235 * cal),))
        text(d, (CX, 1340 + 30 * (1 - cp)), "Yorumlara yaz  ·  Takip et", F("bold", 44), (24, 16, 20, int(255 * cal)))
        return img.convert("RGB")

    j = int(k[1:])
    gold = j == N - 1
    if gold:
        gp = ease_out(prog(t, a + 2.4, a + 3.4))
        if gp > 0:            # warm glow behind the tube
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(lay)
            yt = TY_BOT - (sum(VAL)) * PXP; yb = TY_BOT - sum(VAL[:-1]) * PXP
            gd.rounded_rectangle([TX0 - 60, yt - 40, TX1 + 60, yb + 40], 60, fill=GOLD + (int(70 * gp),))
            img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(45)))
    draw_tube(img, t, flow_j=j)
    fal = 1.0
    if gold: fal = 1 - prog(t, a + 3.4, a + 3.9)
    draw_funnel_and_stream(img, t, j, fal)
    d = ImageDraw.Draw(img)
    hal = 1.0 if not gold else 1 - ease_out(prog(t, a + 2.6, a + 3.0))
    header(d, hal)
    draw_labels(d, t, 1.0)
    tube_caption(d, ease_out(prog(t, a - 0.5, a + 0.3)) if j == 0 else 1.0)
    if gold:
        banner = ease_back(prog(t, a + 3.0, a + 3.5)); bal = clamp(banner)
        if bal > 0:
            d.rounded_rectangle([130, 228, 950, 372], 34, fill=PANEL + (int(235 * bal),), outline=GOLD + (int(230 * bal),), width=4)
            text(d, (CX, 270 + 20 * (1 - banner)), "KABUĞUN NEREDEYSE YARISI", F("black", 52), GOLD + (int(255 * bal),))
            text(d, (CX, 330 + 20 * (1 - banner)), "Gaz değil, kayaçlara bağlı", F("bold", 38), CREAM + (int(255 * bal),))
        yt = TY_BOT - sum(VAL) * PXP; yb = TY_BOT - sum(VAL[:-1]) * PXP
        sparkles(d, t, a, yt, yb)
    draw_card(d, t, j, a, b)
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def pour(dur, sr=44100, seed=11, amp=0.08):
    n = int(dur * sr); x = np.arange(n) / sr
    r = np.random.default_rng(seed)
    nz = r.standard_normal(n)
    nz = nz - np.convolve(nz, np.ones(6) / 6, mode="same")         # brighter, sandy
    grains = (r.uniform(0, 1, n) < 0.004) * r.uniform(0.5, 1.0, n)
    env = np.minimum(1, x / 0.15) * np.minimum(1, (dur - x) / 0.3)
    return amp * env * (0.6 * nz + 2.5 * np.convolve(grains, np.exp(-np.arange(80) / 12), mode="same"))

def build_audio():
    bed = soft_music(TOTAL, bpm=88)
    amb = ambient_bed(TOTAL, root=49.0, chord=(196.0, 233.1, 293.7)); n = min(len(bed), len(amb))
    bed[:n] += 0.3 * amb[:n]
    for j in range(N):
        _, a, b = scenes[j + 1]
        s, e = fill_win(j)
        add_sound(bed, max(0, a - 0.3), whoosh())
        add_sound(bed, s, pour(e - s + 0.1, seed=11 + j))
        add_sound(bed, a + 0.75, pop())
        add_sound(bed, e, ping(f=1180 if j < N - 1 else 1480))
    _, a4, _ = scenes[N]
    add_sound(bed, a4 + 3.05, ping(f=1760) * 0.7)
    add_sound(bed, a4 + 4.2, pour(0.9, seed=99, amp=0.05))
    add_sound(bed, scenes[-1][1] - 0.3, whoosh(seed=8))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        sc_ = scenes
        print(stills(frame, [1.8, sc_[1][1] + 2.6, sc_[3][2] - 0.3, sc_[4][2] - 0.5, sc_[5][1] + 2.0,
                             sc_[5][1] + 5.2, sc_[6][1] + 1.2], OUT))
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
