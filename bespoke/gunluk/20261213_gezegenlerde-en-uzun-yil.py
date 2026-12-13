"""Özel video: 'Yılı en uzun süren 5 gezegen' — yukarıdan, hafif eğik bakılan bir yörünge saati.
Ortada Güneş, etrafında Dünya'nın yörüngesi tanıdık ölçek olarak hep durur. Her maddede kamera
(logaritmik) geri çekilir, yeni gezegenin yörüngesi belirir; gezegen Güneş'in etrafında TAM BİR tur
atar, arkasında parlayan bir iz bırakır. Aynı simülasyon zamanında Dünya hızla döner ve bir sayaç
"bu sürede Dünya kaç tur attı" sayar (= o gezegenin yılı). Bütün gezegenler aynı zamanla hareket eder,
böylece oranlar gözle görülür. Ek ölçek: 30 yaşındaki biri o gezegende kaç yaşında olurdu.
Renk dünyası: gece moru / mürdüm uzay + pembe-magenta iz, lavanta yazılar, sıcak Güneş.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("gezegenlerde-en-uzun-yil")
items = topic["maddeler"]
N = len(items)
PER = [m["deger"] for m in items]                  # orbital period, Earth years
AU = [1.524, 5.203, 9.537, 19.19, 30.07]           # semi-major axes (orbit size on screen)
PCOL = [(220, 110, 70), (222, 186, 140), (232, 208, 150), (150, 225, 230), (80, 120, 245)]
PRAD = [17, 36, 28, 25, 25]                        # drawn radius (not to scale)
EARTH = (90, 170, 255)
PINK = (255, 96, 190)
LAV = (214, 196, 255)
CREAM = (255, 246, 232)
PANEL = (22, 10, 44)
CY = 770                                           # Sun (stage centre), x = CX = 540
TILT = 0.62                                        # orbit ellipse: ry = rx * TILT
FIT = 380                                          # px: featured orbit's half-width

tl = Timeline(topic, OUT, extra={"hook": 0.4, "m0": 0.6, "m1": 0.3, "m2": 0.7, f"m{N-1}": 1.4})
scenes, TOTAL = tl.scenes, tl.total
ZOOM = 1.1                                         # camera pull-back at scene start
S_HOOK = 235.0
SCALE = [FIT / a for a in AU]                      # px per AU for each item scene

def sweep_window(j):
    k, a, b = scenes[j + 1]
    s = a + 1.25
    e = min(b - 0.9, s + 4.2)
    return s, max(e, s + 2.2)
SW = [sweep_window(j) for j in range(N)]

# ------------------------------------------------------------------ simulation time & camera
def tau(t):
    """Simulated time in Earth years: slow drift + exactly PER[j] years during sweep j."""
    v = 0.35 * t
    for j in range(N):
        s, e = SW[j]
        v += PER[j] * ease_io(prog(t, s, e))
    return v

def scale_at(t):
    i, k, a, b = tl.at(t)
    if k == "hook": return S_HOOK
    if k == "outro": return SCALE[-1]
    j = int(k[1:]); prev = S_HOOK if j == 0 else SCALE[j - 1]
    p = ease_io(prog(t, a, a + ZOOM))
    return math.exp(lerp(math.log(prev), math.log(SCALE[j]), p))

TH0 = [2.3, 0.6, 3.6, 5.1, 1.4]                    # start angles (radians)
def angle(i, t):                                   # i = -1 Earth
    P = 1.0 if i < 0 else PER[i]
    base = 0.2 if i < 0 else TH0[i]
    return base + 2 * math.pi * tau(t) / P

def pos(r_au, th, sc):
    rx = r_au * sc
    return CX + rx * math.cos(th), CY + rx * TILT * math.sin(th)

# ------------------------------------------------------------------ background & sprites
def make_bg():
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.zeros((H, W, 3), np.float32)
    base[..., 0] = 14 + 10 * ys / H; base[..., 1] = 6 + 4 * ys / H; base[..., 2] = 30 + 16 * ys / H
    for cx, cy, sx, sy, col, k in [(180, 360, 420, 300, (90, 30, 120), 0.55), (900, 1250, 420, 520, (110, 20, 90), 0.5),
                                    (540, 780, 520, 360, (60, 30, 110), 0.35), (950, 330, 260, 200, (40, 40, 120), 0.4),
                                    (120, 1550, 380, 300, (70, 20, 80), 0.45)]:
        g = np.exp(-(((xs - cx) / sx) ** 2 + ((ys - cy) / sy) ** 2))
        for c in range(3): base[..., c] += col[c] * k * g
    r = np.random.default_rng(13)
    small = r.standard_normal((H // 48 + 2, W // 48 + 2)).astype(np.float32)
    noise = np.asarray(Image.fromarray(((small + 3) * 40).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
    base *= (0.75 + 0.5 * noise[..., None])
    img = Image.fromarray(base.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(img)
    for _ in range(520):
        x, y, s = r.uniform(0, W), r.uniform(0, H), r.uniform(0.5, 1.6)
        d.ellipse([x - s, y - s, x + s, y + s], fill=(235, 225, 255, int(r.uniform(50, 210))))
    return img

def sphere(R, col, seed, bands=0, light=(-0.55, -0.45, 0.7)):
    n = int(R * 2 + 4)
    ys, xs = np.mgrid[0:n, 0:n].astype(np.float32)
    x = (xs - n / 2) / R; y = (ys - n / 2) / R
    rr = x * x + y * y; inside = rr <= 1
    z = np.sqrt(np.clip(1 - rr, 0, 1))
    L = np.array(light); L /= np.linalg.norm(L)
    lam = np.clip(x * L[0] + y * L[1] + z * L[2], 0, 1)
    rgb = np.array(col, np.float32)[None, None, :] * np.ones((n, n, 1), np.float32)
    if bands:
        rgb *= (0.86 + 0.16 * np.sin(y * bands + 0.8 * np.sin(x * 3)))[..., None]
    r = np.random.default_rng(seed)
    small = r.standard_normal((7, 7)).astype(np.float32)
    nz = np.asarray(Image.fromarray(((small + 3) * 40).clip(0, 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), np.float32) / 255
    rgb *= (0.9 + 0.2 * (nz - 0.5))[..., None]
    rgb *= (0.12 + 0.95 * lam ** 0.85)[..., None]
    edge = np.clip((1 - np.sqrt(rr)) * R, 0, 1)
    a = (edge * 255 * inside).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb.clip(0, 255).astype(np.uint8), a]), "RGBA")

SPR = 120
SPRITES = [sphere(SPR, PCOL[j], 20 + j, bands=(14 if j in (1, 2) else 0)) for j in range(N)]
EARTH_SPR = sphere(SPR, EARTH, 7)

def make_sun(R=34):
    n = 360; img = Image.new("RGBA", (n, n), (0, 0, 0, 0)); g = ImageDraw.Draw(img)
    c = n / 2
    for rr, al in ((150, 40), (110, 70), (75, 120)):
        g.ellipse([c - rr, c - rr, c + rr, c + rr], fill=(255, 170, 90, al))
    img = img.filter(ImageFilter.GaussianBlur(28))
    g = ImageDraw.Draw(img)
    g.ellipse([c - R, c - R, c + R, c + R], fill=(255, 236, 190, 255))
    g.ellipse([c - R * 0.6, c - R * 0.6, c + R * 0.4, c + R * 0.4], fill=(255, 252, 235, 255))
    return img
SUN = make_sun()
BG = make_bg()

def paste_sprite(img, spr, x, y, r):
    if r < 1.5: return
    s = spr.resize((max(2, int(2 * r + 4)), max(2, int(2 * r + 4))), Image.LANCZOS)
    img.alpha_composite(s, (int(x - s.width / 2), int(y - s.height / 2)))

def draw_sun(img, sc):
    k = clamp(0.45 + 0.55 * (math.log(sc) - math.log(SCALE[-1])) / (math.log(S_HOOK) - math.log(SCALE[-1])), 0.45, 1.0)
    s = SUN.resize((int(SUN.width * k), int(SUN.height * k)), Image.LANCZOS)
    img.alpha_composite(s, (int(CX - s.width / 2), int(CY - s.height / 2)))

def planet_r(j, sc):
    rx = AU[j] * sc
    return PRAD[j] * clamp(rx / 150, 0.4, 1.0)

def draw_planet(img, d, j, x, y, r, al=1.0):
    if j == 2:                                       # Saturn ring: back half, ball, front half
        box = [x - r * 2.1, y - r * 0.75, x + r * 2.1, y + r * 0.75]
        d.arc(box, 180, 360, fill=(235, 215, 165, int(220 * al)), width=max(2, int(r * 0.22)))
        paste_sprite(img, SPRITES[j], x, y, r)
        d = ImageDraw.Draw(img)
        d.arc(box, 0, 180, fill=(245, 225, 175, int(240 * al)), width=max(2, int(r * 0.22)))
    else:
        paste_sprite(img, SPRITES[j], x, y, r)

def ellipse_pts(rx, th0, th1, n=180):
    ts = np.linspace(th0, th1, max(2, int(n * abs(th1 - th0) / (2 * math.pi)) + 2))
    return [(CX + rx * math.cos(u), CY + rx * TILT * math.sin(u)) for u in ts]

# ------------------------------------------------------------------ stage
def visible_planets(t):
    """Which planet orbits are on screen and their alpha."""
    i, k, a, b = tl.at(t)
    if k == "hook": return {}
    if k == "outro": return {j: 1.0 for j in range(N)}
    j = int(k[1:])
    vis = {p: 1.0 for p in range(j)}
    vis[j] = ease_out(prog(t, a + 0.55, a + 1.05))
    return vis

def draw_stage(img, t, featured=None):
    sc = scale_at(t)
    d = ImageDraw.Draw(img)
    # Earth orbit (familiar scale) - brighter while Earth is racing
    rxE = sc
    fast = 0.0
    for j in range(N):
        s, e = SW[j]
        fast = max(fast, math.sin(math.pi * prog(t, s, e)))
    d.ellipse([CX - rxE, CY - rxE * TILT, CX + rxE, CY + rxE * TILT], outline=EARTH + (int(110 + 120 * fast),), width=3 if rxE > 40 else 2)
    vis = visible_planets(t)
    for j, al in vis.items():
        rx = AU[j] * sc
        col = PINK if j == featured else LAV
        d.ellipse([CX - rx, CY - rx * TILT, CX + rx, CY + rx * TILT], outline=col + (int((95 if j == featured else 60) * al),), width=2)
    # trail of the featured planet's single lap
    if featured is not None:
        s, e = SW[featured]
        if t > s:
            th0 = TH0[featured] + 2 * math.pi * tau(s) / PER[featured]
            th1 = angle(featured, t)
            rx = AU[featured] * sc
            pts = ellipse_pts(rx, th0, th1)
            done = prog(t, e, e + 0.2)
            d.line(pts, fill=PINK + (70,), width=16, joint="curve")
            d.line(pts, fill=PINK + (150,), width=8, joint="curve")
            d.line(pts, fill=(255, 210, 240, 255), width=3, joint="curve")
            if done > 0:
                d.ellipse([CX - rx, CY - rx * TILT, CX + rx, CY + rx * TILT], outline=(255, 230, 245, int(255 * (1 - done) ** 0.5)), width=3)
    # bodies, back half first (behind the Sun), then Sun, then front half
    bodies = []
    rE = 11 * clamp(rxE / 150, 0.45, 1.0)
    if rxE > 30:
        th = angle(-1, t); x, y = pos(1.0, th, sc); bodies.append((math.sin(th), "E", x, y, rE, 1.0))
    for j, al in vis.items():
        rx = AU[j] * sc
        r = planet_r(j, sc)
        if rx < r * 2.2: continue
        th = angle(j, t); x, y = pos(AU[j], th, sc)
        pop_ = ease_back(prog(t, scenes[j + 1][1] + 0.85, scenes[j + 1][1] + 1.25)) if j == featured else 1.0
        bodies.append((math.sin(th), j, x, y, r * max(0, pop_), al))
    bodies.sort(key=lambda b: b[0])
    sun_done = False
    labels = []
    for sn, key, x, y, r, al in bodies:
        if sn >= 0 and not sun_done:
            draw_sun(img, sc); sun_done = True
        if key == "E":
            paste_sprite(img, EARTH_SPR, x, y, r)
            if rxE > 150: labels.append(("Dünya", x, y, r, EARTH))
        else:
            if key == featured:                   # halo
                d2 = ImageDraw.Draw(img)
                d2.ellipse([x - r * 1.8, y - r * 1.8, x + r * 1.8, y + r * 1.8], fill=PINK + (40,))
            draw_planet(img, ImageDraw.Draw(img), key, x, y, r, al)
            if key != featured and AU[key] * sc > 110:
                labels.append((items[key]["ad"], x, y, r, LAV))
    if not sun_done: draw_sun(img, sc)
    d = ImageDraw.Draw(img)
    for s_, x, y, r, col in labels:
        f = F("bold", 34); w = f.getlength(s_)
        lx = clamp(x, SAFE_LEFT + w / 2, SAFE_RIGHT - w / 2)
        ly = y - r - 30 if y - r - 30 > 470 else y + r + 30
        text(d, (lx, ly), s_, f, col + (235,), stroke=4, stroke_fill=(10, 4, 24, 230))
    return d

# ------------------------------------------------------------------ text
def age_line(j):
    y = 30 / PER[j]
    if y >= 1.5:
        v = round(y) if y >= 10 else round(y, 1)
        return f"30 yaşındaki biri burada: {num(v)} yaşında"
    if y >= 0.95:
        return "30 yaşındaki biri burada: 1 yaşında"
    return f"30 yaşındaki biri burada: {round(y * 12)} aylık"

def draw_header(d, t, j):
    k, a, b = scenes[j + 1]
    ap = ease_back(prog(t, a + 0.1, a + 0.6)); out = prog(t, b - 0.35, b - 0.05); al = clamp(ap) * (1 - out)
    if al <= 0: return
    if j == N - 1:
        s = "EN UZUN YIL"
        text(d, (CX, 270), s, F("black", 60), PINK + (int(255 * al),), stroke=5, stroke_fill=(30, 0, 30, 220))
    else:
        text(d, (CX, 270), "BİR YILI EN UZUN", F("bold", 40), LAV + (int(235 * al),), stroke=4, stroke_fill=(10, 4, 24, 210))
    text(d, (CX, 350 + 20 * (1 - ap)), f"{items[j]['sira']}. SIRA", F("black", 80), CREAM + (int(255 * al),),
         stroke=5, stroke_fill=(10, 4, 24, 220))
    s, e = SW[j]
    ag = ease_out(prog(t, e - 0.1, e + 0.4)) * (1 - out)
    if ag > 0:
        sa = age_line(j)
        text(d, (CX, 438), sa, fit_font("semi", sa, 790, 38), (255, 225, 245, int(245 * ag)), stroke=4, stroke_fill=(10, 4, 24, 220))

def draw_counter(d, t, j):
    k, a, b = scenes[j + 1]
    s, e = SW[j]
    al = ease_out(prog(t, s - 0.4, s)) * (1 - prog(t, b - 0.35, b - 0.05))
    if al <= 0: return
    v = PER[j] * ease_io(prog(t, s, e))
    vs = num(PER[j]) if t >= e else (f"{v:.2f}" if PER[j] < 10 else f"{v:.1f}").replace(".", ",")
    lbl = "Bu sürede Dünya:"
    f1, f2, f3 = F("semi", 36), F("black", 54), F("bold", 36)
    w1, w2, w3 = f1.getlength(lbl), max(f2.getlength(num(PER[j])), f2.getlength("00,00")), f3.getlength("tur")
    wt = w1 + 18 + w2 + 14 + w3
    y = 1088; x0 = CX - wt / 2
    d.rounded_rectangle([x0 - 28, y - 42, x0 + wt + 28, y + 42], 42, fill=PANEL + (int(225 * al),), outline=EARTH + (int(200 * al),), width=3)
    d.text((x0, y), lbl, font=f1, fill=(200, 225, 255, int(240 * al)), anchor="lm")
    d.text((x0 + w1 + 18 + w2, y), vs, font=f2, fill=(255, 255, 255, int(255 * al)), anchor="rm")
    d.text((x0 + w1 + 18 + w2 + 14, y), "tur", font=f3, fill=(200, 225, 255, int(240 * al)), anchor="lm")

def draw_card(d, t, j):
    k, a, b = scenes[j + 1]; m = items[j]
    ap = ease_out(prog(t, a + 0.7, a + 1.2)); al = ap * (1 - prog(t, b - 0.4, b - 0.05))
    if al <= 0: return
    top = 1160 + 40 * (1 - ap)
    d.rounded_rectangle([100, top, 980, top + 330], 36, fill=PANEL + (int(232 * al),), outline=PINK + (int(210 * al),), width=4)
    text(d, (196, top + 80), f"#{m['sira']}", F("black", 88), PINK + (int(255 * al),))
    d.text((286, top + 56), m["ad"], font=fit_font("black", m["ad"], 620, 62), fill=CREAM + (int(255 * al),), anchor="lm")
    sub = f"{num(m['deger'])} Dünya yılı · {m['yer']}"
    d.text((286, top + 114), sub, font=fit_font("semi", sub, 640, 38), fill=(235, 205, 255, int(245 * al)), anchor="lm")
    for n_, line in enumerate(m["bilgi"]):
        text(d, (CX, top + 210 + n_ * 56), line, fit_font("bold", line, 800, 44), (255, 255, 255, int(245 * al)))

def frame(t):
    i, k, a, b = tl.at(t)
    img = BG.copy()
    if k == "hook":
        out = prog(t, b - 0.5, b)
        draw_stage(img, t)
        d = ImageDraw.Draw(img)
        lines = topic["baslik"]
        cols = [CREAM, PINK, CREAM]
        for n_, s in enumerate(lines):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            f = fit_font("black", s, 800, 104 if n_ == 1 else 84)
            text(d, (CX, 290 + n_ * 100 - 50 * out + 30 * (1 - ap)), s, f, cols[n_] + (int(255 * clamp(ap) * (1 - out)),),
                 stroke=6, stroke_fill=(10, 4, 24, 220))
        lp = ease_out(prog(t, 0.6, 1.1)) * (1 - out)
        lbl = "Dünya · 1 yıl = 365 gün"
        text(d, (CX, CY + S_HOOK * TILT + 62), lbl, F("bold", 38), (190, 220, 255, int(240 * lp)), stroke=4, stroke_fill=(10, 4, 24, 220))
        hp = ease_out(prog(t, 1.3, 1.8)) * (1 - out)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1230 + n_ * 84), s, fit_font("bold", s, 800, 58), (255, 255, 255, int(255 * hp)), stroke=5, stroke_fill=(10, 4, 24, 230))
    elif k == "outro":
        draw_stage(img, t)
        d = ImageDraw.Draw(img)
        ap = ease_back(prog(t, a + 0.1, a + 0.7)); al = clamp(ap)
        d.rounded_rectangle([110, 1170, 970, 1440], 40, fill=PANEL + (int(228 * al),), outline=PINK + (int(210 * al),), width=4)
        text(d, (CX, 1250 + 30 * (1 - ap)), topic["kapanis_ust"], fit_font("black", topic["kapanis_ust"], 760, 76), CREAM + (int(255 * al),))
        text(d, (CX, 1355 + 30 * (1 - ap)), topic["kapanis_vurgu"], fit_font("black", topic["kapanis_vurgu"], 760, 92), PINK + (int(255 * al),))
        text(d, (CX, 300), "Yorumlara yaz  ·  Takip et", F("bold", 46), (255, 255, 255, int(235 * al)), stroke=4, stroke_fill=(10, 4, 24, 220))
    else:
        j = int(k[1:])
        d = draw_stage(img, t, featured=j)
        d = ImageDraw.Draw(img)
        draw_header(d, t, j)
        draw_counter(d, t, j)
        draw_card(d, t, j)
    return img.convert("RGB")

# ------------------------------------------------------------------ audio
def build_audio():
    bed = soft_music(TOTAL, bpm=78) * 0.95
    amb = ambient_bed(TOTAL, root=49.0, chord=(196.0, 233.1, 293.7), seed=17) * 0.3
    L = min(len(bed), len(amb)); bed[:L] += amb[:L]
    for j in range(N):
        k, a, b = scenes[j + 1]
        add_sound(bed, a, whoosh(dur=ZOOM, seed=40 + j) * 0.6)
        add_sound(bed, a + 0.9, pop() * 0.6)
        s, e = SW[j]
        add_sound(bed, e, ping(f=1046 if j < N - 1 else 784))
    k, a, b = scenes[-1]
    add_sound(bed, a + 0.1, ping(f=1318) * 0.7)
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        print([(k, round(a, 2), round(b, 2)) for k, a, b in scenes], [tuple(round(x, 2) for x in w) for w in SW])
        ts = [2.0]
        for j in range(N):
            s, e = SW[j]; ts.append((s + e) / 2 if j in (1, 3) else e + 0.6)
        ts.append(scenes[-1][1] + 1.5)
        print(stills(frame, ts, OUT)); sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, round(TOTAL, 1), check(out, topic))
