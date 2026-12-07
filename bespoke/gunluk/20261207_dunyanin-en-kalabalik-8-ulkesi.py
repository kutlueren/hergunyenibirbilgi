"""Özel video: 'Dünyanın en kalabalık 8 ülkesi' — dünya nüfusu bir ayçiçeği nokta bulutu
(1 nokta = 10 milyon kişi); her ülke kendi payı kadar dilimi kendi rengiyle yakar.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("dunyanin-en-kalabalik-8-ulkesi")
items = topic["maddeler"]
POP = [m["deger"] for m in items]                  # milyon, küçükten büyüğe
WORLD = 8300                                       # milyon (BM 2026 tahmini ~8,3 milyar)
PER = 10                                           # 1 nokta = 10 milyon
N = WORLD // PER
CX, CY, R = 540, 780, 350
COLS = [(120, 200, 255), (90, 220, 150), (255, 140, 90), (180, 140, 255), (255, 110, 160), (90, 210, 220), (255, 90, 80), GOLD]

# sunflower (phyllotaxis) layout
k = np.arange(N)
rr = R * np.sqrt((k + 0.5) / N)
th = k * math.radians(137.508)
DX, DY = CX + rr * np.sin(th), CY - rr * np.cos(th)
ANG = (np.degrees(np.arctan2(DX - CX, -(DY - CY))) + 360) % 360      # 0 = top, clockwise
ORDER = np.argsort(ANG)
counts = [int(round(p / PER)) for p in POP]
OWNER = np.full(N, -1)
pos, SECT = 0, []
for j, c in enumerate(counts):
    idx = ORDER[pos:pos + c]; OWNER[idx] = j
    SECT.append((ANG[idx].min(), ANG[idx].max())); pos += c
RANK_IN = np.zeros(N)                              # light-up order inside each slice (centre outwards)
for j in range(len(items)):
    idx = np.where(OWNER == j)[0]
    RANK_IN[idx[np.argsort(rr[idx])]] = np.linspace(0, 1, len(idx))
TR = ORDER[-9:]                                    # Türkiye ≈ 86 milyon ≈ 9 nokta (hook reference)

tl = Timeline(topic, OUT, extra={"hook": 1.0, "m7": 1.0})
scenes, TOTAL = tl.scenes, tl.total

def light_t(j):
    k_, a, b = scenes[j + 1]
    return a + 0.35, a + 0.35 + min(1.6, (b - a) * 0.45)

rng = np.random.default_rng(4)
BG_DOTS = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0.6, 1.8)) for _ in range(90)]

def background(t):
    ys = np.linspace(0, 1, H)[:, None]
    top, bot = np.array([18, 16, 48]), np.array([40, 18, 60])
    img = (top + (bot - top) * ys).astype(np.uint8)
    im = Image.fromarray(np.repeat(img[:, None, :], W, 1).reshape(H, W, 3), "RGB").convert("RGBA")
    d = ImageDraw.Draw(im)
    for x, y, r in BG_DOTS:
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 40))
    return im

def frame(t):
    i, key, a, b = tl.at(t)
    img = background(t)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
    d = ImageDraw.Draw(img)
    stage = -1 if key == "hook" else (8 if key == "outro" else int(key[1:]))
    # dots appear spiralling out during the hook
    appear = ease_out(prog(t, 0.2, 2.6))
    tr_on = ease_out(prog(t, scenes[0][2] - 2.6, scenes[0][2] - 2.0)) * (1 - prog(t, scenes[0][2] - 0.5, scenes[0][2]))
    for n in range(N):
        if (n + 0.5) / N > appear: continue
        x, y = DX[n], DY[n]
        o = OWNER[n]; col, rad, al = (110, 110, 140), 6.2, 150
        lit = 0.0
        if o >= 0 and o <= stage:
            s0, s1 = light_t(o)
            lit = 1.0 if o < stage or key == "outro" else ease_out(prog(t, lerp(s0, s1, RANK_IN[n] * 0.8), lerp(s0, s1, RANK_IN[n] * 0.8) + 0.25))
        if n in TR and tr_on > 0 and lit == 0:
            col = tuple(int(lerp(c1, c2, tr_on)) for c1, c2 in zip(col, (235, 40, 50))); rad += 1.5 * tr_on
        if lit > 0:
            col = tuple(int(lerp(c1, c2, lit)) for c1, c2 in zip(col, COLS[o])); al = int(lerp(150, 255, lit))
            rad = 6.2 + 1.8 * lit + (1.2 * math.sin(t * 6 + n) * lit if o == stage and key != "outro" else 0)
            if o == stage or key == "outro":
                g.ellipse([x - rad * 2.2, y - rad * 2.2, x + rad * 2.2, y + rad * 2.2], fill=COLS[o] + (int(70 * lit),))
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=col + (al,))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(img)
    # legend
    la = ease_out(prog(t, 2.0, 2.6))
    if la > 0:
        d.ellipse([300, 1173, 316, 1189], fill=(110, 110, 140, int(255 * la)))
        d.text((330, 1181), f"1 nokta = {PER} milyon kişi", font=F("semi", 34), fill=(220, 220, 240, int(230 * la)), anchor="lm")
    if tr_on > 0:
        text(d, (W / 2, 1245), "Türkiye ≈ 9 nokta (~86 milyon)", F("bold", 40), (255, 110, 110, int(255 * tr_on)))
    # running share of the world
    if stage >= 0:
        lit_n = 0
        for j in range(min(stage + 1, 8)):
            s0, s1 = light_t(j)
            lit_n += counts[j] * (1 if j < stage or key == "outro" else ease_out(prog(t, s0, s1)))
        share = lit_n / N * 100
        d.rounded_rectangle([660, 150, 1010, 262], 26, fill=(0, 0, 0, 120))
        text(d, (835, 186), "DÜNYA NÜFUSUNUN", F("bold", 24), (255, 255, 255, 180))
        text(d, (835, 228), f"%{num(round(share, 1))}", F("black", 50), GOLD)
    # rank badges on lit slices
    for j in range(min(stage, 8) if key != "outro" else 8):
        mid = math.radians((SECT[j][0] + SECT[j][1]) / 2)
        rb = R + (46 if j % 2 == 0 or j >= 5 else 104)
        bx, by = CX + rb * math.sin(mid), CY - rb * math.cos(mid)
        d.ellipse([bx - 30, by - 30, bx + 30, by + 30], fill=COLS[j] + (235,))
        text(d, (bx, by), f"#{8 - j}", F("black", 28), (20, 20, 30))
    if key == "hook":
        out = prog(t, b - 0.5, b)
        pa = clamp(ease_out(prog(t, 0.0, 0.4))) * (1 - out)
        d.rounded_rectangle([100, 225, 980, 625], 44, fill=(15, 10, 40, int(205 * pa)))
        for n_, (s, f, col, y) in enumerate([("DÜNYANIN", F("black", 64), (255, 255, 255), 300), ("EN KALABALIK", F("black", 104), GOLD, 405),
                                              ("8 ÜLKESİ", F("black", 140), (255, 255, 255), 540)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15)); al = clamp(ap) * (1 - out) * (1 - 0.0)
            text(d, (W / 2, y - 80 * out + 30 * (1 - ap)), s, f, col + (int(255 * al),), stroke=7, stroke_fill=(15, 10, 40, 230))
        hp = ease_out(prog(t, 1.0, 1.5)) * (1 - out) * (1 - tr_on)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (W / 2, 1300 + n_ * 76), s, F("bold", 54), (255, 255, 255, int(255 * hp)), stroke=5, stroke_fill=(15, 10, 40, 230))
    elif key == "outro":
        ap = ease_back(prog(t, a + 0.1, a + 0.6)); al = clamp(ap)
        d.rounded_rectangle([130, 1250, 950, 1510], 40, fill=(15, 10, 40, int(225 * al)))
        text(d, (W / 2, 1330 + 30 * (1 - ap)), topic["kapanis_ust"], F("black", 80), (255, 255, 255, int(255 * al)))
        text(d, (W / 2, 1435 + 30 * (1 - ap)), topic["kapanis_vurgu"], F("black", 88), GOLD + (int(255 * al),))
    else:
        j = int(key[1:]); m = items[j]
        s0, s1 = light_t(j)
        ap = ease_out(prog(t, s0 - 0.1, s0 + 0.4)); out = prog(t, b - 0.35, b); al = ap * (1 - out)
        if al > 0:
            top = 1240 + 60 * (1 - ap) - 40 * out
            d.rounded_rectangle([90, top, 990, top + 300], 36, fill=(15, 10, 40, int(215 * al)), outline=COLS[j] + (int(230 * al),), width=4)
            text(d, (180, top + 86), f"#{8 - j}", F("black", 92), COLS[j] + (int(255 * al),))
            d.text((272, top + 58), m["ad"], font=fit_font("black", m["ad"], 680, 58), fill=(255, 255, 255, int(255 * al)), anchor="lm")
            cnt = POP[j] * ease_out(prog(t, s0, s1))
            d.text((272, top + 116), f"{num(round(cnt, 1))} milyon · {m['yer']}", font=F("semi", 34), fill=COLS[j] + (int(240 * al),), anchor="lm")
            for n_, line in enumerate(m["bilgi"]):
                d.text((140, top + 184 + n_ * 50), line, font=F("bold", 38), fill=(255, 255, 255, int(235 * al)), anchor="lm")
        if j == 7:
            rp = ease_back(prog(t, s1, s1 + 0.5)); al2 = clamp(rp) * (1 - out)
            d.rounded_rectangle([110, 276, 970, 416], 32, fill=(15, 10, 40, int(230 * al2)), outline=GOLD + (int(220 * al2),), width=4)
            text(d, (W / 2, 316), "DÜNYANIN EN KALABALIK ÜLKESİ", F("black", 38), GOLD + (int(255 * al2),))
            text(d, (W / 2, 374 + 10 * (1 - rp)), "1,48 milyar kişi", F("black", 66), (255, 255, 255, int(255 * al2)))
    return img.convert("RGB")


def build_audio():
    bed = beat_bed(TOTAL) * 0.8
    for j in range(8):
        s0, s1 = light_t(j)
        for q in np.linspace(0, 1, 6 if j < 6 else 10):         # a little cascade of pops as the slice lights
            add_sound(bed, lerp(s0, s1, q * 0.8), pop() * 0.5)
        add_sound(bed, s1, ping(f=990 if j < 7 else 740) * 0.8)
    add_sound(bed, 0.2, whoosh(dur=1.0))
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        ts = [1.4, scenes[0][2] - 1.4, light_t(0)[1] + 0.5, light_t(5)[1] + 0.5, light_t(6)[1] + 0.5, light_t(7)[1] + 0.8, scenes[-1][1] + 1.2]
        print(stills(frame, ts, OUT)); sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, round(TOTAL, 1), check(out, topic))
