"""Özel video: 'Dünyanın en uzun 4 demiryolu tüneli' — trenin ön camından tünel içi yolculuk.
Tünel halkaları ve sodyum lambaları kameraya doğru akar; ortada kilometre sayacı döner. Altta bir yan kesit
o tünelin üstündeki araziyi gösterir (tepeler / deniz / dağ), tren noktası kesitte ilerler, 50 km çizgisi
sabit durur ve önceki tünelin bitişi hayalet çizgi olarak kalır. Varışta tünelin ucundaki ışık büyür.
Tanıdık ölçek: 160 km/sa giden bir trenle kaç dakika sürer. Renk dünyası: antrasit + petrol mavisi +
sodyum turuncusu lambalar, krem yazılar. Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("dunyanin-en-uzun-4-demiryolu-tuneli")
items = topic["maddeler"]
N = len(items)
VAL = [m["deger"] for m in items]                  # 50.3 50.5 53.9 57.1
HOOK_KM = 50.0

SODIUM = (255, 160, 60)
CREAM = (255, 240, 220)
TEAL = (70, 200, 210)
INK = (8, 14, 20)
CARD_BG = (12, 22, 30)
VX, VY = CX, 610                                   # vanishing point of the tunnel view

tl = Timeline(topic, OUT, extra={"hook": 0.4, "m0": 0.6, "m1": 0.6, "m2": 0.6, f"m{N-1}": 1.4})
scenes, TOTAL = tl.scenes, tl.total
RIDE = 2.6                                          # seconds the train needs for one tunnel

def ride_window(k, a, b):
    if k == "hook":
        return a + 1.0, a + 1.0 + RIDE
    return a + 0.3, a + 0.3 + RIDE

def km_at(t):
    """(km shown on the odometer, target km, ride progress 0..1)."""
    i, k, a, b = tl.at(t)
    if k == "outro":
        return VAL[-1], VAL[-1], 1.0
    target = HOOK_KM if k == "hook" else VAL[int(k[1:])]
    r0, r1 = ride_window(k, a, b)
    p = prog(t, r0, r1)
    q = p * p * (3 - 2 * p) * 0.25 + p * 0.75          # nearly linear: train at speed, soft start/stop
    return target * q, target, p

def travel_dist(t):
    """Monotone 'distance' that drives the moving rings (fast while riding, slow drift otherwise)."""
    i, k, a, b = tl.at(t)
    base = 0.0
    for j in range(i):
        base += 60 + (scenes[j][2] - scenes[j][1]) * 0.4
    km, target, p = km_at(t)
    if k == "outro":
        return base + (t - a) * 0.4
    return base + km + (t - a) * 0.4

# ------------------------------------------------------------------ static background (tunnel interior shading)
def make_bg():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot(xx - VX, (yy - VY) * 1.0)
    rr = np.clip(r / 1150, 0, 1)
    c0 = np.array([2, 4, 8], np.float32); c1 = np.array([26, 46, 56], np.float32); c2 = np.array([40, 62, 70], np.float32)
    col = np.where(rr[..., None] < 0.5, c0 + (c1 - c0) * (rr[..., None] / 0.5), c1 + (c2 - c1) * ((rr[..., None] - 0.5) / 0.5))
    # warm wash on the upper walls (lamps), floor a bit darker
    warm = np.exp(-((yy - (VY - 420)) / 420) ** 2) * (rr > 0.15) * 22
    col[..., 0] += warm; col[..., 1] += warm * 0.55
    floor = (yy > VY) * np.clip((yy - VY) / 900, 0, 1) * 10
    col -= floor[..., None]
    return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB").convert("RGBA")

BG = make_bg()
R0 = 420.0                                          # ring radius at depth 1

def proj(ang, z, sway):
    """Point on the tunnel wall at angle ang (0 = right, pi/2 = down) and depth z."""
    s = R0 / z
    return VX + sway[0] / z + s * math.cos(ang), VY + sway[1] / z + s * 0.92 * math.sin(ang)

FLOOR = 300.0                                       # floor plane: y = VY + FLOOR / z
RAIL = 85.0                                         # rails: x = VX +- RAIL / z

def draw_tunnel(d, t, exit_glow=0.0):
    D = travel_dist(t)
    km, target, p = km_at(t)
    sway = (14 * math.sin(t * 0.9), 6 * math.sin(t * 1.7))
    def P(x, y, z):                                 # world (x, y) at depth z -> screen
        return VX + (x * R0 + sway[0]) / z, VY + (y * R0 + sway[1]) / z
    spacing = 0.45
    phase = (D * 1.6) % spacing
    zs = [0.3 + k * spacing - phase for k in range(60)]
    zs = [z for z in zs if z > 0.22][::-1]
    fy = FLOOR / R0                                 # floor height in ring units
    side = math.degrees(math.asin(min(0.99, fy / 0.92)))
    for n_, z in enumerate(zs):
        cx, cy = P(0, 0, z); s = R0 / z
        a = int(clamp(1.25 - z / 26) * 200)
        w = max(2, int(10 / z))
        col = (150, 180, 185, a) if (int((D * 1.6 + z) / spacing) % 4) else (200, 215, 215, min(255, a + 30))
        d.arc([cx - s, cy - s * 0.92, cx + s, cy + s * 0.92], 180 - side, 360 + side, fill=col, width=w)
        # floor edge of the ring
        xl, yl = P(-math.cos(math.radians(side)), fy, z); xr, yr = P(math.cos(math.radians(side)), fy, z)
        d.line([(xl, yl), (xr, yr)], fill=(60, 55, 52, int(a * 0.8)), width=max(1, int(6 / z)))
    # lamps: two rows on the upper walls, sodium orange, streak when fast
    lspace = 0.9
    lphase = (D * 1.6) % lspace
    fast = 1.0 if 0 < p < 1 else 0.0
    for k in range(32):
        z = 0.32 + k * lspace - lphase
        if z < 0.25: continue
        for ang in (math.radians(215), math.radians(325)):
            x, y = P(math.cos(ang), 0.92 * math.sin(ang), z)
            x2, y2 = P(math.cos(ang), 0.92 * math.sin(ang), z + 0.3 * fast + 0.03)
            al = int(clamp(1.25 - z / 26) * 255)
            wd = max(2, int(16 / z))
            d.line([(x, y), (x2, y2)], fill=SODIUM + (al,), width=wd)
            d.ellipse([x - wd * 0.7, y - wd * 0.7, x + wd * 0.7, y + wd * 0.7], fill=(255, 215, 150, al))
    # sleepers then rails on the floor plane
    sphase = (D * 1.6) % 0.22
    for k in range(120):
        z = 0.2 + k * 0.22 - sphase
        if z < 0.2: continue
        x1, y1 = P(-RAIL * 1.5 / R0, fy, z); x2, _ = P(RAIL * 1.5 / R0, fy, z)
        if y1 > H + 30: continue
        d.line([(x1, y1), (x2, y1)], fill=(95, 80, 68, int(clamp(1.2 - z / 22) * 230)), width=max(1, int(9 / z)))
    for sgn in (-1, 1):
        pts = [P(sgn * RAIL / R0, fy, z) for z in (0.18, 0.5, 2, 8, 30)]
        d.line(pts, fill=(185, 195, 205, 230), width=5)
    # the light at the end of the tunnel
    if exit_glow > 0:
        r = 6 + 150 * exit_glow ** 2
        d.ellipse([VX - r, VY - r * 0.92, VX + r, VY + r * 0.92], fill=(255, 250, 235, int(255 * min(1, exit_glow * 1.6))))

def glow_layer(img, exit_glow):
    if exit_glow <= 0: return
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    r = 60 + 320 * exit_glow ** 2
    gd.ellipse([VX - r, VY - r, VX + r, VY + r], fill=(255, 235, 200, int(150 * exit_glow)))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(70)))

# ------------------------------------------------------------------ cross-section strip
PX0, PX1 = 150, 930                                 # 0 .. 60 km
KM_MAX = 60.0
def kx(km): return PX0 + (PX1 - PX0) * km / KM_MAX
SY0, SY1 = 925, 1185                                # panel
TUN_Y = 1115                                        # tunnel line

def terrain(kind, target):
    """Polygon (list of points) for the ground above the tunnel; plus optional sea polygon."""
    xa, xb = kx(0) - 10, kx(target) + 10
    pts, sea = [], None
    xs = np.linspace(xa, xb, 70)
    if kind == "hills":
        ys = TUN_Y - 55 - 35 * np.abs(np.sin((xs - xa) / 55)) - 20 * np.sin((xs - xa) / 23) ** 2
    elif kind == "sea":
        # land - sea floor - land; sea surface at 1010
        q = (xs - xa) / (xb - xa)
        ys = np.where((q > 0.15) & (q < 0.9), TUN_Y - 40, TUN_Y - 75 - 30 * np.sin(q * 30) ** 2)
        sea = [(kx(0) + (xb - xa) * 0.15, 1010), (kx(0) + (xb - xa) * 0.9, 1010),
               (kx(0) + (xb - xa) * 0.9, TUN_Y - 40), (kx(0) + (xb - xa) * 0.15, TUN_Y - 40)]
    elif kind == "deepsea":
        q = (xs - xa) / (xb - xa)
        ys = np.where((q > 0.28) & (q < 0.7), TUN_Y - 28, TUN_Y - 80 - 25 * np.sin(q * 25) ** 2)
        sea = [(xa + (xb - xa) * 0.28, 990), (xa + (xb - xa) * 0.7, 990), (xa + (xb - xa) * 0.7, TUN_Y - 28), (xa + (xb - xa) * 0.28, TUN_Y - 28)]
    else:  # alps
        q = (xs - xa) / (xb - xa)
        ys = TUN_Y - 40 - 140 * np.sin(np.pi * q) ** 0.7 * (0.75 + 0.25 * np.abs(np.sin(q * 17)))
    pts = [(xa, TUN_Y + 40)] + list(zip(xs, ys)) + [(xb, TUN_Y + 40)]
    return pts, sea

KIND = ["hills", "sea", "deepsea", "alps"]

def draw_section(d, t, al, k):
    if al <= 0: return
    km, target, p = km_at(t)
    kind = "hills" if k == "hook" else ("alps" if k == "outro" else KIND[int(k[1:])])
    d.rounded_rectangle([90, SY0, 990, SY1], 28, fill=(6, 12, 18, int(215 * al)), outline=(70, 200, 210, int(120 * al)), width=2)
    pts, sea = terrain(kind, target)
    if sea:
        d.polygon(sea, fill=(30, 90, 140, int(220 * al)))
        d.line([sea[0], sea[1]], fill=(140, 210, 240, int(230 * al)), width=3)
    land = (60, 70, 60) if kind != "alps" else (90, 92, 100)
    d.polygon(pts, fill=land + (int(235 * al),))
    if kind == "alps":                              # snow caps
        top = min(y for x, y in pts)
        for x, y in pts:
            if y < top + 28:
                d.ellipse([x - 7, y - 3, x + 7, y + 9], fill=(240, 245, 255, int(230 * al)))
    # tunnel: full length dim, travelled part lit
    d.line([(kx(0), TUN_Y), (kx(target), TUN_Y)], fill=(120, 130, 140, int(200 * al)), width=8)
    d.line([(kx(0), TUN_Y), (kx(km), TUN_Y)], fill=SODIUM + (int(255 * al),), width=8)
    for xx in (kx(0), kx(target)):                  # portals
        d.rectangle([xx - 5, TUN_Y - 14, xx + 5, TUN_Y + 14], fill=(200, 210, 220, int(230 * al)))
    # 50 km line
    x50 = kx(50)
    for yy in range(SY0 + 22, SY1 - 50, 14):
        d.line([(x50, yy), (x50, yy + 7)], fill=(255, 255, 255, int(170 * al)), width=2)
    # ghost of the previous tunnel's end
    if k.startswith("m") and int(k[1:]) > 0:
        xp = kx(VAL[int(k[1:]) - 1])
        d.line([(xp, TUN_Y - 30), (xp, TUN_Y + 30)], fill=TEAL + (int(200 * al),), width=4)
    # train
    x = kx(km)
    d.rounded_rectangle([x - 26, TUN_Y - 8, x + 6, TUN_Y + 8], 7, fill=(255, 255, 255, int(255 * al)))
    d.ellipse([x + 2, TUN_Y - 5, x + 12, TUN_Y + 5], fill=(255, 230, 120, int(255 * al)))
    # labels
    lf = F("bold", 34)
    text(d, (kx(0), SY1 - 28), "0", lf, (200, 215, 220, int(230 * al)))
    text(d, (x50, SY1 - 28), "50 km", lf, (255, 255, 255, int(240 * al)))

# ------------------------------------------------------------------ odometer / cards / text
def draw_odometer(d, t, al):
    if al <= 0: return
    km, target, p = km_at(t)
    s = f"{num(round(km, 1))} km" if km >= 0.05 else "0 km"
    f = F("black", 92)
    w = max(f.getlength(f"{num(57.1)} km"), f.getlength(s))
    y = 785
    d.rounded_rectangle([CX - w / 2 - 34, y - 62, CX + w / 2 + 34, y + 62], 30, fill=INK + (int(215 * al),),
                        outline=SODIUM + (int(200 * al),), width=3)
    text(d, (CX, y), s, f, (CREAM if p < 1 else GOLD) + (int(255 * al),))

def draw_minutes(d, t, al, target):
    if al <= 0: return
    mins = int(round(target / 160 * 60))
    s = f"160 km/sa trenle ≈ {mins} dakika"
    text(d, (CX, 880), s, F("bold", 38), (210, 235, 240, int(240 * al)), stroke=4, stroke_fill=(4, 8, 12, 220))

def draw_card(d, t, j):
    k, a, b = scenes[j + 1]; m = items[j]
    r0, r1 = ride_window(k, a, b)
    ap = ease_out(prog(t, r1 - 0.1, r1 + 0.4)); out = prog(t, b - 0.35, b)
    al = ap * (1 - out)
    if al <= 0: return
    top = 1215 + 50 * (1 - ap)
    d.rounded_rectangle([110, top, 970, top + 315], 34, fill=CARD_BG + (int(230 * al),), outline=SODIUM + (int(220 * al),), width=4)
    text(d, (200, top + 82), f"#{m['sira']}", F("black", 88), SODIUM + (int(255 * al),))
    d.text((290, top + 58), m["ad"], font=fit_font("black", m["ad"], 640, 58), fill=(255, 255, 255, int(255 * al)), anchor="lm")
    sub = f"{num(m['deger'])} km · {m['yer']}"
    d.text((290, top + 116), sub, font=fit_font("semi", sub, 640, 38), fill=(255, 215, 160, int(240 * al)), anchor="lm")
    for n_, line in enumerate(m["bilgi"]):
        d.text((160, top + 200 + n_ * 54), line, font=F("bold", 42), fill=(255, 255, 255, int(240 * al)), anchor="lm")

def draw_header(d, t, j):
    k, a, b = scenes[j + 1]
    ap = ease_back(prog(t, a, a + 0.5)); out = prog(t, b - 0.3, b); al = clamp(ap) * (1 - out)
    if al <= 0: return
    if j == N - 1:
        r0, r1 = ride_window(k, a, b)
        rp = clamp(ease_back(prog(t, r1, r1 + 0.5))) * (1 - out)
        text(d, (CX, 300), "DÜNYA REKORU", F("black", 64), GOLD + (int(255 * rp),), stroke=5, stroke_fill=(30, 15, 5, 230))
        text(d, (CX, 385), "1. SIRA", F("black", 78), (255, 255, 255, int(255 * al)), stroke=5, stroke_fill=(4, 8, 12, 230))
    else:
        text(d, (CX, 300), "TÜNEL UZUNLUĞU", F("bold", 42), (190, 230, 235, int(235 * al)), stroke=4, stroke_fill=(4, 8, 12, 220))
        text(d, (CX, 385 + 20 * (1 - ap)), f"{items[j]['sira']}. SIRA", F("black", 78), (255, 255, 255, int(255 * al)),
             stroke=5, stroke_fill=(4, 8, 12, 230))

def draw_summary(d, t, a):
    """Outro: all four tunnels as bars at true scale."""
    for j in range(N):
        ap = ease_out(prog(t, a + 0.3 + j * 0.25, a + 0.9 + j * 0.25)); al = ap
        if al <= 0: continue
        y = 900 + j * 92
        m = items[j]
        d.rounded_rectangle([90, y - 40, 990, y + 40], 20, fill=CARD_BG + (int(220 * al),))
        x1 = lerp(kx(0), kx(m["deger"]), ap)
        d.rounded_rectangle([kx(0) - 20, y + 10, x1, y + 28], 9, fill=(GOLD if j == N - 1 else SODIUM) + (int(255 * al),))
        d.text((kx(0) - 20, y - 14), f"#{m['sira']}  {m['ad']}", font=F("bold", 36), fill=(255, 255, 255, int(255 * al)), anchor="lm")
        d.text((970, y - 14), f"{num(m['deger'])} km", font=F("black", 36), fill=(255, 225, 170, int(255 * al)), anchor="rm")

def frame(t):
    i, k, a, b = tl.at(t)
    img = BG.copy()
    km, target, p = km_at(t)
    if k == "outro":
        eg = 1.0
    else:
        r0, r1 = ride_window(k, a, b)
        eg = ease_io(prog(t, r1 - 0.9, r1 + 0.2)) * 0.75 * (1 - prog(t, b - 0.4, b))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
    draw_tunnel(ld, t, eg if k != "outro" else 0)
    img.alpha_composite(lay)
    if k == "outro":                                # daylight outside the tunnel
        day = Image.new("RGBA", (W, H), (255, 236, 205, int(120 * ease_io(prog(t, a, a + 0.8)))))
        img.alpha_composite(day)
    glow_layer(img, eg if k != "outro" else 0.9)
    d = ImageDraw.Draw(img)
    if k == "hook":
        out = prog(t, b - 0.5, b)
        for n_, (s, f, col, y) in enumerate([("DÜNYANIN", F("black", 72), CREAM, 290), ("EN UZUN", F("black", 124), SODIUM, 400),
                                              ("TREN TÜNELİ", fit_font("black", "TREN TÜNELİ", 800, 110), CREAM, 520)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 60 * out + 30 * (1 - ap)), s, f, col + (int(255 * clamp(ap) * (1 - out)),), stroke=6, stroke_fill=(4, 8, 12, 230))
        sa = prog(t, 0.6, 1.0) * (1 - out)
        draw_odometer(d, t, sa)
        draw_section(d, t, sa, k)
        hp = ease_out(prog(t, 1.2, 1.7)) * (1 - out)
        for n_, s in enumerate(topic["kanca"]):
            text(d, (CX, 1290 + n_ * 82), s, fit_font("bold", s, 800, 58), (255, 255, 255, int(255 * hp)), stroke=5, stroke_fill=(4, 8, 12, 235))
    elif k == "outro":
        ap = ease_back(prog(t, a + 0.1, a + 0.6)); al = clamp(ap)
        d.rounded_rectangle([110, 290, 970, 560], 40, fill=CARD_BG + (int(225 * al),), outline=SODIUM + (int(210 * al),), width=4)
        text(d, (CX, 375 + 30 * (1 - ap)), topic["kapanis_ust"], fit_font("black", topic["kapanis_ust"], 760, 76), (255, 255, 255, int(255 * al)))
        text(d, (CX, 480 + 30 * (1 - ap)), topic["kapanis_vurgu"], fit_font("black", topic["kapanis_vurgu"], 760, 96), SODIUM + (int(255 * al),))
        draw_summary(d, t, a)
        text(d, (CX, 1340), "Yorumlara yaz  ·  Takip et", F("bold", 46), (255, 255, 255, int(240 * al)), stroke=4, stroke_fill=(4, 8, 12, 230))
    else:
        j = int(k[1:])
        al = prog(t, a, a + 0.35) * (1 - prog(t, b - 0.3, b))
        draw_header(d, t, j)
        draw_odometer(d, t, al)
        r0, r1 = ride_window(k, a, b)
        draw_minutes(d, t, ease_out(prog(t, r1, r1 + 0.4)) * (1 - prog(t, b - 0.3, b)), VAL[j])
        draw_section(d, t, al, k)
        draw_card(d, t, j)
    return img.convert("RGB")

# ------------------------------------------------------------------ audio
def rumble(total, sr=44100):
    """Train-in-tunnel rumble: low filtered noise + rail clacks, only while the train rides."""
    n = int((total + 1) * sr); out = np.zeros(n)
    r = np.random.default_rng(31)
    nz = np.convolve(r.standard_normal(n), np.ones(600) / 600, mode="same") * 6
    env = np.zeros(n)
    for k, a, b in scenes[:-1]:
        r0, r1 = ride_window(k, a, b)
        s, e = int(r0 * sr), int(r1 * sr)
        ramp = np.ones(e - s); m = min(len(ramp) // 4, int(0.4 * sr))
        ramp[:m] = np.linspace(0, 1, m); ramp[-m:] = np.linspace(1, 0, m)
        env[s:e] = np.maximum(env[s:e], ramp)
        x = np.arange(int(0.05 * sr)) / sr
        clack = 0.12 * np.sin(2 * np.pi * 180 * x) * np.exp(-x / 0.012)
        tt = r0 + 0.2
        while tt < r1 - 0.2:
            add_sound(out, tt, clack); add_sound(out, tt + 0.11, clack * 0.8); tt += 0.42
    return out + nz * env * 0.5

def build_audio():
    bed = soft_music(TOTAL, bpm=92) * 0.9 + ambient_bed(TOTAL, root=46.25, chord=(185, 220, 277.2), seed=14) * 0.25
    rb = rumble(TOTAL); bed[:len(rb)] += rb[:len(bed)]
    for j in range(N):
        k, a, b = scenes[j + 1]
        r0, r1 = ride_window(k, a, b)
        add_sound(bed, a + 0.05, whoosh(dur=0.7, seed=40 + j) * 0.6)
        add_sound(bed, r1, ping(f=990 if j < N - 1 else 740))
        add_sound(bed, r1 + 0.1, pop() * 0.6)
    add_sound(bed, scenes[-1][1] + 0.1, whoosh(dur=1.0, seed=50) * 0.6)
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        ts = [2.0, scenes[0][2] - 0.8]
        for j in (0, 1, 3):
            k, a, b = scenes[j + 1]; ts.append(a + 1.5 if j == 1 else ride_window(k, a, b)[1] + 1.0)
        ts.append(scenes[-1][1] + 2.5)
        print([round(x, 1) for x in ts], round(TOTAL, 1))
        print(stills(frame, ts, OUT)); sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, round(TOTAL, 1), check(out, topic))
