"""Örnek özel video: 'Dünyanın en derin 5 gölü' tek kesintisiz dalış olarak.
Kullanım: python3 bespoke/ornekler/derin_goller.py [cikti_klasoru] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("dunyanin-en-derin-5-golu")
items = topic["maddeler"]                     # smallest -> largest
DEPTHS = [m["deger"] for m in items]
S = 1.05                                      # pixels per metre
ANCHOR = 860                                  # screen y of the submarine
fmt_num = num

tl = Timeline(topic, OUT, extra={"hook": 0.6, "m4": 1.05})
scenes, TOTAL = tl.scenes, tl.total
LEAD = tl.lead
def scene_at(t): return tl.at(t)

# camera depth over time: above water during the hook, then dive to each lake's bottom
def cam_depth(t):
    i, k, a, b = scene_at(t)
    if k == "hook":
        p = prog(t, a, b)
        return -520 + 520 * ease_io(prog(p, 0.15, 1.0)) ** 1.4
    if k == "outro":
        return DEPTHS[-1] - 120 + 4 * math.sin(t * 1.4)
    j = int(k[1:]); prev = 0 if j == 0 else DEPTHS[j - 1]
    dive = (b - a) * (0.62 if j < 4 else 0.45)
    p = ease_io(prog(t, a, a + dive))
    target = DEPTHS[j] - (120 if j == 4 else 0)
    return prev + (target - prev) * p + 5 * math.sin(t * 1.3) * prog(t, a + dive, a + dive + 0.5)

def cam_speed(t):
    return (cam_depth(t + 1 / FPS) - cam_depth(t)) * FPS

def sy(depth, cam):                            # world depth -> screen y
    return ANCHOR + (depth - cam) * S

# ---------------------------------------------------------------- background
STOPS = [(-600, (255, 196, 140)), (-250, (150, 200, 235)), (-1, (95, 175, 225)),
         (0, (40, 155, 200)), (120, (18, 95, 150)), (350, (8, 48, 95)), (700, (4, 22, 52)),
         (1100, (2, 10, 28)), (1700, (1, 5, 14))]
_sd = np.array([s[0] for s in STOPS], float); _sc = np.array([s[1] for s in STOPS], float)

def background(cam):
    ys = np.arange(H)
    dep = cam + (ys - ANCHOR) / S
    col = np.stack([np.interp(dep, _sd, _sc[:, c]) for c in range(3)], 1)
    img = np.repeat(col[:, None, :], W, 1).astype(np.uint8)
    return Image.fromarray(img, "RGB").convert("RGBA")

rng = np.random.default_rng(7)
SNOW = [(rng.uniform(0, W), rng.uniform(0, 2000), rng.uniform(1.2, 3.6), rng.uniform(0.4, 1.0)) for _ in range(260)]
FISH = [(rng.uniform(40, 420), rng.uniform(0, 1)) for _ in range(9)]

def draw_snow(d, cam, t, lit):
    # marine snow: two parallax layers, drifting slowly; brighter inside the headlight
    for x, wy, r, layer in SNOW:
        y = (wy - cam * S * layer - t * 12 * layer) % 2000 - 40
        if y < -10 or y > H + 10: continue
        xx = x + 6 * math.sin(t * 0.7 + wy)
        a = 60 + 70 * layer
        if lit(xx, y): a = 230
        if cam < 60: a *= clamp((cam + 40) / 100)
        rr = r * layer
        d.ellipse([xx - rr, y - rr, xx + rr, y + rr], fill=(210, 230, 255, int(a)))

def draw_surface(d, cam, t):
    y0 = sy(0, cam)
    if y0 < -60 or y0 > H + 60: return
    pts = [(x, y0 + 10 * math.sin(x / 70 + t * 2.2) + 5 * math.sin(x / 31 - t * 3.1)) for x in range(0, W + 20, 20)]
    d.polygon(pts + [(W, y0 + 60), (0, y0 + 60)], fill=(70, 170, 215, 120))
    d.line(pts, fill=(235, 250, 255, 230), width=5)
    # sun glitter
    for k in range(18):
        x = (k * 73 + t * 40) % W; g = math.sin(t * 4 + k) * 0.5 + 0.5
        d.line([(x - 14 * g, y0 - 4), (x + 14 * g, y0 - 4)], fill=(255, 255, 255, int(200 * g)), width=3)

def draw_rays(img, cam, t):
    a = clamp(1 - cam / 420) * clamp((cam + 200) / 200)
    if a <= 0: return
    y0 = sy(0, cam)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for k in range(6):
        x = 80 + k * 190 + 40 * math.sin(t * 0.5 + k)
        w = 40 + 25 * math.sin(t * 0.8 + k * 2)
        d.polygon([(x, y0), (x + w, y0), (x + w * 2.6 + 160, y0 + 900), (x + 120, y0 + 900)], fill=(200, 240, 255, int(38 * a)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(14)))

def draw_sun(d, cam):
    y0 = sy(0, cam)
    if y0 < 200: return
    cy = y0 - 330
    for r, al in ((150, 40), (105, 70), (70, 255)):
        d.ellipse([760 - r, cy - r, 760 + r, cy + r], fill=(255, 236, 170, al))

def draw_gauge(d, cam):
    # left ruler: ticks every 50 m, labels every 100 m
    d.line([(70, 0), (70, H)], fill=(255, 255, 255, 60), width=2)
    first = int((cam - ANCHOR / S) // 50) * 50
    for m in range(max(0, first), int(cam + (H - ANCHOR) / S) + 50, 50):
        y = sy(m, cam)
        big = m % 100 == 0
        d.line([(70, y), (70 + (34 if big else 18), y)], fill=(255, 255, 255, 170 if big else 90), width=3 if big else 2)
        if big and m > 0:
            d.text((112, y), f"{fmt_num(m)}", font=F("semi", 30), fill=(255, 255, 255, 150), anchor="lm")

def draw_compare(d, cam, t):
    if cam < 40: return
    # height brackets on the right: how tall things are, measured from the surface down
    for x, h, name in ((1000, 330, "Eyfel Kulesi"), (1040, 828, "Burj Khalifa")):
        ya, yb = sy(0, cam), sy(h, cam)
        if yb < -50 or ya > H: continue
        d.line([(x, max(-5, ya)), (x, min(H + 5, yb))], fill=(255, 255, 255, 110), width=4)
        d.line([(x - 16, yb), (x + 16, yb)], fill=(255, 255, 255, 170), width=4)
        if 0 < yb < H:
            d.text((x - 26, yb), f"{name} · {h} m", font=F("bold", 32), fill=(255, 255, 255, 190), anchor="rm")

def draw_lake_marks(d, cam, t, upto):
    for j in range(upto + 1):
        if j == 4: continue
        y = sy(DEPTHS[j], cam)
        if y < -40 or y > H + 40: continue
        for x in range(150, 980, 46):
            d.line([(x, y), (x + 24, y)], fill=GOLD + (200,), width=4)
        d.rounded_rectangle([150, y - 64, 150 + 74, y - 14], 12, fill=GOLD + (235,))
        d.text((187, y - 39), f"#{5 - j}", font=F("black", 32), fill=(20, 20, 30, 255), anchor="mm")
        d.text((240, y - 39), f"{items[j]['ad']} · {fmt_num(DEPTHS[j])} m", font=F("bold", 34), fill=(255, 255, 255, 230), anchor="lm")

def draw_seabed(d, cam, t, a):
    y = sy(DEPTHS[-1], cam)
    if y > H + 50: return
    pts = [(0, H + 10)]
    for x in range(0, W + 30, 30):
        pts.append((x, y + 28 * math.sin(x / 90) + 14 * math.sin(x / 23 + 1.3) + (60 if x < 140 or x > 940 else 0) * -1))
    pts.append((W, H + 10))
    d.polygon(pts, fill=(38, 34, 30, int(255 * a)))
    d.line(pts[1:-1], fill=(90, 80, 66, int(255 * a)), width=5)
    for k in range(9):                        # sponges / plants swaying on the floor
        x = 160 + k * 92; base = y + 28 * math.sin(x / 90) + 14 * math.sin(x / 23 + 1.3)
        for j in range(3):
            sw = 10 * math.sin(t * 1.4 + k + j)
            d.line([(x + j * 12, base), (x + j * 12 + sw, base - 40 - 14 * ((k + j) % 3))], fill=(70, 150, 110, int(220 * a)), width=7)

def headlight(cam, t):
    v = clamp(cam_speed(t) / 260, -1, 1)
    ang = math.radians(98 - 14 * v)          # pointing down, a little forward when diving
    return (860, ANCHOR + 40), ang

def draw_light(img, t, cam, strength):
    if strength <= 0: return lambda x, y: False
    (lx, ly), ang = headlight(cam, t)
    L, spread = 1100, math.radians(17)
    p1 = (lx + L * math.cos(ang - spread), ly + L * math.sin(ang - spread))
    p2 = (lx + L * math.cos(ang + spread), ly + L * math.sin(ang + spread))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).polygon([(lx, ly), p1, p2], fill=(255, 225, 140, int(95 * strength)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(26)))
    def lit(x, y):
        a = math.atan2(y - ly, x - lx)
        return abs(a - ang) < spread and 0 < math.hypot(x - lx, y - ly) < L
    return lit

def draw_sub(img, t, cam, a):
    if a <= 0: return
    tilt = clamp(cam_speed(t) / 260, -1, 1) * 16
    tile = Image.new("RGBA", (360, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(tile)
    d.rounded_rectangle([40, 70, 300, 150], 40, fill=(242, 194, 48, 255), outline=(120, 90, 20, 255), width=5)
    d.rounded_rectangle([140, 40, 220, 82], 14, fill=(242, 194, 48, 255), outline=(120, 90, 20, 255), width=5)
    d.line([(178, 40), (178, 14)], fill=(120, 90, 20, 255), width=5)
    for k in range(3):
        cx = 110 + k * 62
        d.ellipse([cx - 18, 92, cx + 18, 128], fill=(60, 140, 190, 255), outline=(255, 255, 255, 255), width=4)
    d.ellipse([292, 98, 316, 122], fill=(255, 250, 210, 255))          # lamp
    ph = t * 18                                                          # propeller
    d.ellipse([22, 92, 44, 128], fill=(120, 90, 20, 255))
    for k in range(2):
        yy = 110 + 34 * math.sin(ph + k * math.pi)
        d.line([(30, 110), (24, yy)], fill=(200, 200, 200, 255), width=6)
    tile = tile.rotate(-tilt, resample=Image.BICUBIC, expand=True)
    if a < 1:
        al = tile.getchannel("A").point(lambda v: int(v * a)); tile.putalpha(al)
    img.alpha_composite(tile, (int(790 - tile.width / 2), int(ANCHOR - tile.height / 2 + 6 * math.sin(t * 2))))

BUBBLES = [(rng.uniform(0, 1), rng.uniform(-30, 30), rng.uniform(4, 11)) for _ in range(26)]
def draw_bubbles(d, t, a):
    if a <= 0: return
    for ph, dx, r in BUBBLES:
        q = (t * 0.6 + ph) % 1.0
        x = 680 + dx + 14 * math.sin(q * 9 + ph * 10); y = ANCHOR + 10 - q * 520
        d.ellipse([x - r, y - r, x + r, y + r], outline=(220, 240, 255, int(200 * a * (1 - q))), width=3)

def text_c(d, xy, s, f, fill, anchor="mm", stroke=0):
    text(d, xy, s, f, fill, anchor, stroke)

def draw_depth_readout(d, cam, a):
    if a <= 0: return
    v = max(0, cam)
    d.rounded_rectangle([700, 150, 1010, 262], 26, fill=(0, 0, 0, int(120 * a)))
    text_c(d, (855, 186), "DERİNLİK", F("bold", 26), (255, 255, 255, int(170 * a)))
    text_c(d, (855, 228), f"{fmt_num(int(round(v)))} m", F("black", 50), GOLD + (int(255 * a),))

def draw_card(d, t, j, a, b):
    m = items[j]
    dive = (b - a) * (0.62 if j < 4 else 0.45)
    ap = ease_out(prog(t, a + dive * 0.75, a + dive * 0.75 + 0.45)); out = prog(t, b - 0.35, b)
    al = ap * (1 - out)
    if al <= 0: return
    dy = 60 * (1 - ap) - 40 * out
    top = 1240 + dy
    d.rounded_rectangle([90, top, 990, top + 330], 36, fill=(5, 12, 28, int(200 * al)), outline=GOLD + (int(220 * al),), width=4)
    rank = 5 - j
    text_c(d, (180, top + 92), f"#{rank}", F("black", 96), GOLD + (int(255 * al),))
    d.text((272, top + 58), m["ad"], font=F("black", 54 if len(m["ad"]) < 18 else 44), fill=(255, 255, 255, int(255 * al)), anchor="lm")
    d.text((272, top + 118), m["yer"], font=F("semi", 32), fill=(190, 215, 240, int(230 * al)), anchor="lm")
    for k, line in enumerate(m["bilgi"]):
        d.text((140, top + 196 + k * 50), line, font=F("bold", 38), fill=(255, 255, 255, int(235 * al)), anchor="lm")

def frame(t):
    cam = cam_depth(t)
    i, k, a, b = scene_at(t)
    img = background(cam); d = ImageDraw.Draw(img)
    draw_sun(d, cam)
    draw_rays(img, cam, t); d = ImageDraw.Draw(img)
    dark = clamp((cam - 150) / 500)
    lit = draw_light(img, t, cam, dark); d = ImageDraw.Draw(img)
    draw_snow(d, cam, t, lit)
    draw_surface(d, cam, t)
    draw_gauge(d, cam)
    draw_compare(d, cam, t)
    upto = -1 if k == "hook" else (4 if k == "outro" else int(k[1:]))
    # a lake's line appears once the sub reaches it
    shown = [j for j in range(5) if j < upto or (j == upto and cam >= DEPTHS[j] - 40)]
    draw_lake_marks(d, cam, t, max(shown) if shown else -1)
    if upto >= 3:
        draw_seabed(d, cam, t, clamp((cam - 1250) / 200))
    sub_a = ease_out(prog(t, 0.4, 1.3))
    draw_bubbles(d, t, sub_a * clamp(cam / 60 + 1))
    draw_sub(img, t, cam, sub_a); d = ImageDraw.Draw(img)
    draw_depth_readout(d, cam, prog(t, scenes[0][2] - 0.4, scenes[0][2]))

    if k == "hook":
        out = prog(t, b - 0.5, b)
        for n_, (s, f, col, y) in enumerate([("DÜNYANIN", F("black", 64), (255, 255, 255), 300), ("EN DERİN", F("black", 110), GOLD, 410),
                                              ("5 GÖLÜ", F("black", 150), (255, 255, 255), 550)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text_c(d, (W / 2, y - 80 * out + 30 * (1 - ap)), s, f, col + (int(255 * clamp(ap) * (1 - out)),), stroke=6)
        hp = ease_out(prog(t, 1.0, 1.5)) * (1 - out)
        for n_, s in enumerate(topic["kanca"]):
            text_c(d, (W / 2, 1180 + n_ * 76), s, F("bold", 56), (255, 255, 255, int(255 * hp)), stroke=5)
    elif k == "outro":
        ap = ease_back(prog(t, a + 0.1, a + 0.6)); al = clamp(ap)
        d.rounded_rectangle([130, 320, 950, 580], 40, fill=(3, 8, 20, int(225 * al)))
        text_c(d, (W / 2, 400 + 30 * (1 - ap)), "Sen hangisini", F("black", 84), (255, 255, 255, int(255 * al)), stroke=6)
        text_c(d, (W / 2, 510 + 30 * (1 - ap)), "biliyordun?", F("black", 100), GOLD + (int(255 * al),), stroke=6)
        text_c(d, (W / 2, 1300), "Yorumlara yaz  ·  Takip et", F("bold", 44), (255, 255, 255, int(230 * al)), stroke=4)
    else:
        j = int(k[1:])
        draw_card(d, t, j, a, b)
        if j == 4:   # the big reveal at the bottom
            rp = ease_back(prog(t, a + (b - a) * 0.45, a + (b - a) * 0.45 + 0.5)); out = prog(t, b - 0.35, b)
            al = clamp(rp) * (1 - out)
            d.rounded_rectangle([110, 310, 970, 545], 36, fill=(3, 8, 20, int(225 * al)), outline=GOLD + (int(220 * al),), width=4)
            text_c(d, (W / 2, 380), "DÜNYANIN EN DERİN GÖLÜ", F("black", 50), GOLD + (int(255 * al),), stroke=5)
            text_c(d, (W / 2, 470 + 20 * (1 - rp)), f"{fmt_num(DEPTHS[4])} metre", F("black", 96), (255, 255, 255, int(255 * al)), stroke=6)
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def build_audio():
    bed = ambient_bed(TOTAL)
    sp = np.random.default_rng(3).standard_normal(int(0.9 * 44100)) * np.exp(-np.arange(int(0.9 * 44100)) / 44100 / 0.25) * 0.5
    add_sound(bed, scenes[0][2] - 0.5, np.convolve(sp, np.ones(12) / 12, mode="same"))     # splash
    for k, a, b in scenes[1:6]:                                                              # sonar on arrival
        j = int(k[1:]); add_sound(bed, a + (b - a) * (0.62 if j < 4 else 0.45), ping())
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        print(stills(frame, [1.8, scenes[1][1] + 3.6, scenes[3][1] + 3.0, scenes[5][1] + 5.0, scenes[6][1] + 2.0], OUT))
        sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, check(out, topic))
