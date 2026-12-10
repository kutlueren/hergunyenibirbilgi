"""Özel video: 'En çok altın rezervi olan 10 ülke' — bir merkez bankası kasasının içi.
Açılışta yuvarlak kasa kapısı döner ve açılır; her ülkede 100 tonluk altın külçeler yukarıdan düşüp
10'arlı sıralar halinde bir duvar örer. Arkada bir önceki ülkenin külçeleri hayalet çerçeve olarak durur,
böylece fark (özellikle sondaki dev sıçrama) gözle görülür. Tanıdık ölçek: tüm altın tek bir küp olsaydı
kenarı kaç metre olurdu (yoğunluk 19,32 t/m³). Renk dünyası: koyu bordo / şarap + sıcak altın, krem yazılar.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("en-cok-altin-rezervi-olan-10-ulke")
items = topic["maddeler"]
N = len(items)
VAL = [m["deger"] for m in items]
UNIT = 100                                          # tonnes per bar
BW, BH, ROWH, GAP = 82, 34, 42, 4                   # bar width / front height / row pitch / gap
PER_ROW = 10
CX = 490                                            # composition centre (right safe margin)
X0 = CX - (PER_ROW * (BW + GAP) - GAP) / 2
FLOOR = 1140
CREAM = (255, 240, 215)
GOLD_L = (255, 214, 110)
WINE = (40, 6, 14)
CARD_BG = (34, 6, 12)

tl = Timeline(topic, OUT, extra={"hook": 0.6, f"m{N-1}": 1.4})
scenes, TOTAL = tl.scenes, tl.total

def fill_dur(j):
    return 0.7 + 2.3 * math.sqrt(VAL[j] / VAL[-1])

def bar_pos(n):
    r, c = divmod(n, PER_ROW)
    return X0 + c * (BW + GAP), FLOOR - r * ROWH      # left x, bottom y of the bar's front face

# ------------------------------------------------------------------ background
def make_bg():
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.zeros((H, W, 3), np.float32)
    v = ys / H
    base[..., 0] = 34 + 30 * np.exp(-((v - 0.4) / 0.35) ** 2); base[..., 1] = 5 + 4 * v; base[..., 2] = 12 + 6 * v
    # spotlight cone from above, centred on the wall
    cone = np.clip(1 - np.abs(xs - CX) / (120 + 0.42 * ys), 0, 1) ** 1.6 * (ys < FLOOR)
    for c, k in enumerate((70, 38, 22)): base[..., c] += k * cone
    floor = ys >= FLOOR
    base[floor] = base[floor] * 0.55
    fl = np.exp(-(((xs - CX) / 520) ** 2 + ((ys - FLOOR - 40) / 180) ** 2)) * floor
    for c, k in enumerate((60, 34, 10)): base[..., c] += k * fl
    vig = 1 - 0.55 * (((xs - W / 2) / W) ** 2 + ((ys - H / 2) / H) ** 2) * 2.2
    base *= np.clip(vig, 0.3, 1)[..., None]
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(img)
    # vault wall panels + rivets
    for col in range(-1, 7):
        x = col * 190 + 20
        for row in range(0, 6):
            y = row * 200 + 20
            if y + 180 > FLOOR: break
            d.rounded_rectangle([x, y, x + 170, y + 180], 10, outline=(90, 20, 30, 70), width=3)
            for rx, ry in ((x + 14, y + 14), (x + 156, y + 14), (x + 14, y + 166), (x + 156, y + 166)):
                d.ellipse([rx - 4, ry - 4, rx + 4, ry + 4], fill=(120, 40, 45, 90))
    d.line([(0, FLOOR), (W, FLOOR)], fill=(190, 120, 50, 150), width=3)
    for k in range(-8, 9):                             # floor perspective lines
        d.line([(CX + k * 60, FLOOR), (CX + k * 260, H)], fill=(120, 60, 30, 45), width=2)
    return img

BG = make_bg()

def make_bar(ghost=False):
    w, h = BW, BH + 8
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    front = [(0, h - 1), (w - 1, h - 1), (w - 9, 8), (8, 8)]
    top = [(8, 8), (w - 9, 8), (w - 15, 1), (14, 1)]
    if ghost:
        d.polygon(front, outline=(255, 210, 120, 110))
        d.polygon(top, outline=(255, 210, 120, 80))
        return im
    # vertical gradient on the front face
    g = np.zeros((h, w, 4), np.uint8)
    for y in range(h):
        q = clamp((y - 8) / (h - 8))
        g[y, :, :3] = [int(lerp(250, 185, q)), int(lerp(190, 120, q)), int(lerp(60, 20, q))]
        g[y, :, 3] = 255
    grad = Image.fromarray(g, "RGBA")
    mask = Image.new("L", (w, h), 0); ImageDraw.Draw(mask).polygon(front, fill=255)
    im.paste(grad, (0, 0), mask)
    d.polygon(top, fill=(255, 236, 160, 255))
    d.polygon(front, outline=(140, 85, 15, 255))
    d.line([(12, 13), (w - 13, 13)], fill=(255, 245, 200, 200), width=2)
    return im

BAR, GHOST = make_bar(), make_bar(True)
MINI = BAR.resize((62, 13), Image.LANCZOS)

def draw_bars(img, count, t0=None, t=None, dur=1.0, alpha=1.0, ghost=False):
    """Draw `count` bars (fractional last bar). With t0/t the bars drop in over `dur` seconds."""
    full = int(math.floor(count)); frac = count - full
    total = full + (1 if frac > 0.02 else 0)
    spr = GHOST if ghost else BAR
    if alpha < 1:
        spr = spr.copy(); spr.putalpha(spr.getchannel("A").point(lambda v: int(v * alpha)))
    for n in range(total):
        y_off = 0
        if t0 is not None:
            st = t0 + dur * n / max(1, total)
            p = prog(t, st, st + 0.28)
            if p <= 0: break
            y_off = -260 * (1 - ease_in(p))
        x, yb = bar_pos(n)
        s = spr
        if n == full:                                  # partial bar: cut on the right
            s = spr.crop((0, 0, max(14, int(BW * frac)), BH + 8))
        img.alpha_composite(s, (int(x), int(yb - BH - 8 + y_off)))

def ease_in(x): return x * x

def bars_landed(j, t):
    """How many tonnes are 'on the wall' at time t in item scene j."""
    k, a, b = scenes[j + 1]
    total = math.ceil(VAL[j] / UNIT - 0.02)
    st = a + 0.35; dur = fill_dur(j)
    landed = sum(1 for n in range(total) if t >= st + dur * n / total + 0.28)
    return min(VAL[j], landed * UNIT) if landed < total else VAL[j]

def cube_side(v): return (v / 19.32) ** (1 / 3)

def dec1(x): return f"{x:.1f}".replace(".", ",")

# ------------------------------------------------------------------ vault door (hook)
def draw_door(img, t, open_p):
    R = 300; cx, cy = CX, 880
    lay = Image.new("RGBA", (2 * R + 40, 2 * R + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    c = R + 20
    d.ellipse([c - R - 14, c - R - 14, c + R + 14, c + R + 14], fill=(60, 14, 20, 255), outline=(200, 140, 60, 255), width=6)
    d.ellipse([c - R, c - R, c + R, c + R], fill=(92, 26, 32, 255))
    for rr in (R - 30, R - 95, 120):
        d.ellipse([c - rr, c - rr, c + rr, c + rr], outline=(210, 150, 70, 200), width=5)
    for k in range(24):                                # bolts
        a_ = 2 * math.pi * k / 24
        x, y = c + (R - 62) * math.cos(a_), c + (R - 62) * math.sin(a_)
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(230, 175, 80, 255))
    rot = t * 70 + open_p * 200                        # spinning wheel
    for k in range(6):
        a_ = math.radians(rot + 60 * k)
        d.line([(c, c), (c + 165 * math.cos(a_), c + 165 * math.sin(a_))], fill=(240, 190, 90, 255), width=16)
        x, y = c + 165 * math.cos(a_), c + 165 * math.sin(a_)
        d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=(255, 215, 120, 255))
    d.ellipse([c - 46, c - 46, c + 46, c + 46], fill=(255, 205, 100, 255), outline=(140, 85, 20, 255), width=4)
    text(d, (c, c + 2), "?", F("black", 64), WINE + (255,))
    if open_p > 0:                                     # swings open: squeeze toward the left hinge
        sx = max(0.05, 1 - open_p)
        lay = lay.resize((max(2, int(lay.width * sx)), lay.height), Image.LANCZOS)
        a = lay.getchannel("A").point(lambda v: int(v * (1 - open_p ** 2)))
        lay.putalpha(a)
        img.alpha_composite(lay, (int(cx - R - 20), int(cy - c)))
    else:
        img.alpha_composite(lay, (int(cx - c), int(cy - c)))

# ------------------------------------------------------------------ text pieces
def draw_header(d, t, j):
    k, a, b = scenes[j + 1]
    ap = ease_back(prog(t, a + 0.05, a + 0.55)); out = prog(t, b - 0.35, b - 0.05); al = clamp(ap) * (1 - out)
    if al <= 0: return
    top = "EN BÜYÜK ALTIN REZERVİ" if j == N - 1 else "ALTIN REZERVİ"
    text(d, (CX, 272), top, fit_font("black", top, 820, 50), (GOLD_L if j == N - 1 else (235, 190, 170)) + (int(240 * al),),
         stroke=4, stroke_fill=(20, 0, 5, 220))
    text(d, (CX, 350 + 20 * (1 - ap)), f"{items[j]['sira']}. SIRA", F("black", 74), CREAM + (int(255 * al),),
         stroke=5, stroke_fill=(20, 0, 5, 220))
    v = bars_landed(j, t)
    lbl = f"{num(int(round(v)))} ton"
    text(d, (CX, 462), lbl, F("black", 96), GOLD_L + (int(255 * al),), stroke=6, stroke_fill=(50, 20, 0, 230))
    cp = ease_out(prog(t, a + 0.35 + fill_dur(j), a + 0.75 + fill_dur(j))) * al
    if cp > 0:
        s = f"Tek küp olsa: kenarı {dec1(cube_side(VAL[j]))} m"
        text(d, (CX, 548), s, F("bold", 40), (240, 215, 200, int(240 * cp)), stroke=3, stroke_fill=(20, 0, 5, 200))

def draw_legend(img, d, al):
    if al <= 0: return
    x, y = 70, 640
    s = BAR.copy(); s.putalpha(s.getchannel("A").point(lambda v: int(v * al)))
    img.alpha_composite(s, (x, y - 21))
    d.text((x + BW + 16, y), "= 100 ton", font=F("bold", 38), fill=CREAM + (int(230 * al),), anchor="lm",
           stroke_width=3, stroke_fill=(20, 0, 5, int(200 * al)))

def card_alpha(t, j):
    k, a, b = scenes[j + 1]
    ap = ease_out(prog(t, a + 0.5, a + 0.95)); out = prog(t, b - 0.35, b - 0.05)
    return ap, ap * (1 - out)

def draw_card(d, t, j):
    ap, al = card_alpha(t, j); m = items[j]
    if al <= 0: return
    top = 1196 + 40 * (1 - ap)
    d.rounded_rectangle([50, top, 930, top + 300], 34, fill=CARD_BG + (int(232 * al),), outline=GOLD + (int(210 * al),), width=4)
    text(d, (142, top + 78), f"#{m['sira']}", fit_font("black", f"#{m['sira']}", 160, 84), GOLD_L + (int(255 * al),))
    d.text((236, top + 54), m["ad"], font=fit_font("black", m["ad"], 660, 60), fill=CREAM + (int(255 * al),), anchor="lm")
    sub = f"{num(VAL[j])} ton · {m['yer']}"
    d.text((236, top + 112), sub, font=fit_font("semi", sub, 660, 38), fill=(250, 200, 150, int(240 * al)), anchor="lm")
    for n_, line in enumerate(m["bilgi"]):
        d.text((100, top + 190 + n_ * 52), line, font=F("bold", 40), fill=(255, 255, 255, int(240 * al)), anchor="lm")

# ------------------------------------------------------------------ frame
def frame(t):
    i, k, a, b = tl.at(t)
    img = BG.copy(); d = ImageDraw.Draw(img)
    if k == "hook":
        open_p = ease_io(prog(t, b - 1.0, b - 0.15))
        draw_door(img, t, open_p)
        d = ImageDraw.Draw(img)
        out = prog(t, b - 0.6, b - 0.1)
        for n_, (s, size, col, y) in enumerate([("EN ÇOK", 92, CREAM, 290), ("ALTIN REZERVİ", 104, GOLD_L, 400),
                                                 ("OLAN 10 ÜLKE", 88, CREAM, 505)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 60 * out + 30 * (1 - ap)), s, fit_font("black", s, 820, size), col + (int(255 * clamp(ap) * (1 - out)),),
                 stroke=6, stroke_fill=(20, 0, 5, 230))
        hp = ease_out(prog(t, 1.2, 1.7)) * (1 - out)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1300 + n_ * 84), s, fit_font("bold", s, 840, 58), (255, 255, 255, int(255 * hp)), stroke=5, stroke_fill=(20, 0, 5, 230))
    elif k == "outro":
        ap = ease_back(prog(t, a + 0.1, a + 0.7)); al = clamp(ap)
        cw, gap = 62, 22
        x0 = CX - (N * cw + (N - 1) * gap) / 2
        base = 1170
        for j in range(N):
            nb = VAL[j] / 200 * lerp(0.0, 1.0, ease_out(prog(t, a + 0.1 + j * 0.06, a + 0.9 + j * 0.06)))
            x = x0 + j * (cw + gap)
            full = int(nb)
            for n in range(full + (1 if nb - full > 0.05 else 0)):
                s = MINI if n < full else MINI.crop((0, 0, cw, max(3, int(13 * (nb - full)))))
                img.alpha_composite(s, (int(x), int(base - (n + 1) * 14 + (13 - s.height))))
        d = ImageDraw.Draw(img)
        for j in range(N):
            x = x0 + j * (cw + gap) + cw / 2
            text(d, (x, base + 34), f"#{items[j]['sira']}", F("black", 34), CREAM + (int(230 * al),), stroke=3, stroke_fill=(20, 0, 5, 220))
        d.rounded_rectangle([90, 290, 890, 550], 40, fill=CARD_BG + (int(228 * al),), outline=GOLD + (int(210 * al),), width=4)
        text(d, (CX, 372 + 30 * (1 - ap)), topic["kapanis_ust"], fit_font("black", topic["kapanis_ust"], 700, 76), CREAM + (int(255 * al),))
        text(d, (CX, 475 + 30 * (1 - ap)), topic["kapanis_vurgu"], fit_font("black", topic["kapanis_vurgu"], 700, 92), GOLD_L + (int(255 * al),))
        text(d, (CX, 1330), "Yorumlara yaz  ·  Takip et", F("bold", 46), (255, 255, 255, int(235 * al)), stroke=4, stroke_fill=(20, 0, 5, 220))
    else:
        j = int(k[1:])
        fade = prog(t, b - 0.35, b - 0.05)
        if j > 0:                                       # previous country's level as ghost frames
            draw_bars(img, VAL[j - 1] / UNIT, ghost=True, alpha=1 - fade * 0.3)
        draw_bars(img, VAL[j] / UNIT, t0=a + 0.35, t=t, dur=fill_dur(j), alpha=1 - fade)
        if j == N - 1:                                  # warm glow behind the record wall
            hal = ease_io(prog(t, a + 0.35 + fill_dur(j), a + 1.2 + fill_dur(j))) * (1 - fade)
            if hal > 0:
                glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
                g.ellipse([X0 - 60, FLOOR - 9 * ROWH - 120, X0 + 920, FLOOR + 60], fill=(255, 190, 70, int(70 * hal)))
                img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(60)))
                draw_bars(img, VAL[j] / UNIT)
        d = ImageDraw.Draw(img)
        draw_legend(img, d, prog(t, scenes[1][1], scenes[1][1] + 0.5) * (1 - fade if j == N - 1 else 1))
        d = ImageDraw.Draw(img)
        draw_header(d, t, j)
        draw_card(d, t, j)
    return img.convert("RGB")

# ------------------------------------------------------------------ audio
def clink(sr=44100, f=2400, seed=0):
    x = np.arange(int(0.18 * sr)) / sr
    r = np.random.default_rng(seed)
    f = f * r.uniform(0.9, 1.1)
    return 0.16 * (np.sin(2 * np.pi * f * x) + 0.6 * np.sin(2 * np.pi * f * 2.76 * x)) * np.exp(-x / 0.035)

def build_audio():
    sr = 44100
    bed = ambient_bed(TOTAL, root=49.0, chord=(196.0, 233.1, 293.7), seed=11) * 0.9     # G minor, warm and low
    k, a, b = scenes[0]
    add_sound(bed, b - 1.0, whoosh(dur=0.9, seed=3) * 0.9)
    for j in range(N):
        k, a, b = scenes[j + 1]
        total = math.ceil(VAL[j] / UNIT - 0.02); dur = fill_dur(j)
        last = -1
        for n in range(total):
            tt = a + 0.35 + dur * n / total + 0.28
            if tt - last >= 0.07:
                add_sound(bed, tt, clink(f=2200 + 30 * (n % 7), seed=n) * 0.8); last = tt
        add_sound(bed, a + 0.5, pop() * 0.5)
        add_sound(bed, a + 0.35 + dur + 0.3, ping(f=1046 if j < N - 1 else 784) * 0.8)
    k, a, b = scenes[-1]
    add_sound(bed, a + 0.1, ping(f=1318) * 0.7)
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        ts = [1.9, scenes[0][2] - 0.6]
        for j in (0, 5, 8, 9):
            k, a, b = scenes[j + 1]; ts.append(a + 0.6 + fill_dur(j) + 0.6)
        ts += [scenes[10][1] + 1.2, scenes[11][1] + 1.5]
        print(stills(frame, ts, OUT)); sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, round(TOTAL, 1), check(out, topic))
