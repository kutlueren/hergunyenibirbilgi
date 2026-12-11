"""Özel video: 'Türkiye'nin en kalabalık 5 ilçesi' — alacakaranlıkta tek bir apartman kulesi.
Açılışta kamera gökyüzünden şehre iner. Her ilçede kulenin pencereleri aşağıdan yukarıya yanar:
her pencere 5.000 kişi. Kulenin üstünde kesik bir "1 MİLYON" çizgisi durur; önceki ilçenin seviyesi
yan tarafta küçük bir işaretle kalır. Gün sahneden sahneye geceye döner. Tanıdık ölçek: 50 bin kişilik
stadyumdan kaç tane dolardı. Renk dünyası: mor/mercan alacakaranlık + sıcak sarı pencereler, gece laciverti.
Kullanım: python3 <bu dosya> [cikti] [--kareler]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from kit import *                                   # noqa: F401,F403

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "/tmp/ozel"
os.makedirs(OUT, exist_ok=True)
topic = load_topic("turkiyenin-en-kalabalik-5-ilcesi")
items = topic["maddeler"]
N = len(items)
VAL = [m["deger"] for m in items]
UNIT = 5000                                         # people per window
COLS, ROWS = 10, 21                                 # 20 rows = 1 million, one extra row on top
PX, PY = 58, 28                                     # window pitch
WW, WH = 40, 17                                     # window size
GROUND = 1150
TW = COLS * PX + 36                                 # tower width
TX0 = CX - TW / 2
WX0 = CX - (COLS * PX) / 2
TTOP = GROUND - ROWS * PY - 22
MIL_Y = GROUND - 20 * PY - 6                        # 1 million line (top of row 20)
CREAM = (255, 242, 225)
AMBER = (255, 205, 110)
CORAL = (255, 140, 120)
INK = (16, 10, 34)
CARD_BG = (24, 16, 48)
PAN = 520                                           # hook camera starts this many px above the city
FILL = 2.6

# Pronunciation fixes for this topic (espeak puts the stress on the wrong syllable / opens "e" to "æ").
# Only the phonemes change; the narration text in the topic file stays as it is.
import src.voice as _voice
_voice.PHONEMES.update({
    "gaziantep": "ɡaziˈantɛp", "çankaya": "tʃˈankaja", "keçiören": "ketʃiˈœɾen",
    "sırada": "sɯɾadˈa", "ankara": "ˈankaraː", "ilçe": "iltʃˈe", "ilçede": "iltʃedˈe", "en": "ˈen",
    "yaşıyorsun": "jaʃɯjˈɔrsʊn", "bırakıyor": "bɯɾakɯjˈɔr", "etmeyi": "ɛtmejˈi",
})
_voice.SPEED = 1.0                                  # a touch slower than the default 1.05: clearer names

tl = Timeline(topic, OUT, extra={"hook": 0.5, f"m{N-1}": 1.4})
scenes, TOTAL = tl.scenes, tl.total

rng = np.random.default_rng(7)
ORDER = []                                          # lighting order: bottom row first, random within a row
for r in range(ROWS):
    for c in rng.permutation(COLS):
        ORDER.append((r, int(c)))
TONE = {(r, c): tuple(int(v) for v in rng.choice([(255, 214, 120), (255, 196, 96), (255, 230, 170), (255, 180, 110),
                                                  (235, 240, 255)], p=[.35, .25, .2, .12, .08]))
        for r in range(ROWS) for c in range(COLS)}

def win_rect(r, c, dy=0):
    x = WX0 + c * PX + (PX - WW) / 2
    y = GROUND - (r + 1) * PY + (PY - WH) / 2 - 4 + dy
    return [x, y, x + WW, y + WH]

# ------------------------------------------------------------------ background
def sky(night):
    """Tall sky (H + PAN). night 0 = dusk, 1 = deep night."""
    hh = H + PAN
    v = np.linspace(0, 1, hh, dtype=np.float32)[:, None]
    dusk_top, dusk_mid, dusk_low = np.array([40, 22, 80]), np.array([150, 60, 120]), np.array([255, 150, 120])
    nite_top, nite_mid, nite_low = np.array([4, 6, 22]), np.array([14, 18, 52]), np.array([60, 40, 90])
    top = lerp(dusk_top, nite_top, night); mid = lerp(dusk_mid, nite_mid, night); low = lerp(dusk_low, nite_low, night)
    hz = (GROUND + PAN - 180) / hh                  # horizon glow sits behind the city
    a = np.clip(v / hz, 0, 1)
    col = np.where(a[..., None] < 0.6, top + (mid - top) * (a[..., None] / 0.6),
                   mid + (low - mid) * ((a[..., None] - 0.6) / 0.4))
    img = np.repeat(col, W, axis=1).astype(np.float32)
    xs = np.arange(W, dtype=np.float32)[None, :]
    vig = 1 - 0.35 * ((xs - CX) / W * 2) ** 2
    img *= vig[..., None]
    out = Image.fromarray(img.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")
    d = ImageDraw.Draw(out)
    r = np.random.default_rng(3)
    for _ in range(170):                            # stars, stronger at night
        x, y = r.uniform(0, W), r.uniform(0, hh * 0.62)
        s = r.uniform(1, 2.6); a_ = int((40 + 200 * night) * r.uniform(0.4, 1))
        d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 250, 235, a_))
    mx, my = 820, 300                               # crescent moon
    d.ellipse([mx - 46, my - 46, mx + 46, my + 46], fill=(255, 240, 210, int(120 + 120 * night)))
    sh = lerp(np.array([150, 60, 120]) * 0.55, np.array([8, 10, 32]), night)
    d.ellipse([mx - 26, my - 56, mx + 62, my + 32], fill=tuple(int(v) for v in sh) + (255,))
    return out

SKY = [sky(k / 6) for k in range(7)]

def city_layer():
    """Background skyline + tower body + ground, drawn at camera offset 0."""
    im = Image.new("RGBA", (W, H + PAN), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    g = GROUND + PAN
    r = np.random.default_rng(11)
    x = -40
    while x < W:                                    # far skyline
        w = int(r.integers(70, 150)); h = int(r.integers(160, 420))
        d.rectangle([x, g - h, x + w, g], fill=(46, 30, 78, 255))
        for yy in range(g - h + 18, g - 10, 26):
            for xx in range(x + 10, x + w - 14, 22):
                if r.random() < 0.22:
                    d.rectangle([xx, yy, xx + 9, yy + 11], fill=(255, 200, 120, int(r.integers(60, 150))))
        x += w + int(r.integers(4, 20))
    x = -60
    while x < W:                                    # near skyline
        w = int(r.integers(110, 190)); h = int(r.integers(90, 260))
        d.rectangle([x, g - h, x + w, g], fill=(28, 18, 52, 255))
        for yy in range(g - h + 16, g - 8, 30):
            for xx in range(x + 12, x + w - 16, 26):
                if r.random() < 0.18:
                    d.rectangle([xx, yy, xx + 11, yy + 13], fill=(255, 190, 110, int(r.integers(70, 170))))
        x += w + int(r.integers(10, 40))
    # tower
    t0 = TTOP + PAN
    d.rectangle([TX0 - 10, t0 + 30, TX0 + TW + 10, g], fill=(10, 6, 24, 255))     # outline / shadow
    d.rectangle([TX0, t0 + 22, TX0 + TW, g], fill=(34, 26, 62, 255))
    d.rectangle([TX0 + 30, t0, TX0 + TW - 30, t0 + 24], fill=(26, 20, 50, 255))   # roof parapet
    d.rectangle([CX - 4, t0 - 110, CX + 4, t0], fill=(26, 20, 50, 255))            # antenna
    d.rectangle([TX0, t0 + 22, TX0 + 8, g], fill=(60, 46, 100, 255))                # rim light
    for rr in range(ROWS):
        for c in range(COLS):
            d.rectangle(win_rect(rr, c, PAN), fill=(18, 14, 36, 255))
    d.rectangle([0, g, W, H + PAN], fill=(12, 8, 26, 255))
    d.line([(0, g), (W, g)], fill=(120, 80, 140, 200), width=3)
    return im

CITY = city_layer()

def night_at(t):
    i, k, a, b = tl.at(t)
    p = prog(t, a, b)
    return clamp((i + p * 0.999) / (N + 1)) * 6

def bg(t, dy):
    """dy: camera offset (PAN at the start of the hook, 0 afterwards)."""
    n = night_at(t); k = int(n); f = n - k
    s = SKY[k] if f < 0.02 or k >= 6 else Image.blend(SKY[k], SKY[min(6, k + 1)], f)
    img = s.crop((0, PAN - dy, W, PAN - dy + H))
    img.alpha_composite(CITY.crop((0, PAN - dy, W, PAN - dy + H)))
    return img

# ------------------------------------------------------------------ windows
def lit_count(j, t):
    k, a, b = scenes[j + 1]
    tot = math.ceil(VAL[j] / UNIT - 1e-9)
    p = prog(t, a + 0.35, a + 0.35 + FILL)
    return tot * ease_io(p) if p < 1 else tot, tot

def draw_windows(img, n_lit, t, alpha=1.0, flash_from=None, dy=0, gold=False):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    full = int(n_lit)
    for idx in range(min(full + (1 if n_lit - full > 0.05 else 0), len(ORDER))):
        r, c = ORDER[idx]
        col = (255, 215, 90) if gold else TONE[(r, c)]
        f = 1.0 if idx < full else (n_lit - full)
        a_ = int(235 * alpha * f)
        d.rectangle(win_rect(r, c, dy), fill=col + (a_,))
        if flash_from is not None and idx >= flash_from - 6 and idx < full:
            x0, y0, x1, y1 = win_rect(r, c, dy)
            d.rectangle([x0 - 3, y0 - 3, x1 + 3, y1 + 3], outline=(255, 255, 230, int(150 * alpha)), width=2)
    glow = lay.filter(ImageFilter.GaussianBlur(9))
    img.alpha_composite(glow); img.alpha_composite(glow); img.alpha_composite(lay)

def draw_million(d, t, al, hot=0.0):
    if al <= 0: return
    col = tuple(int(lerp(a_, b_, hot)) for a_, b_ in zip((235, 225, 255), (255, 210, 80)))
    x = TX0 - 30
    while x < TX0 + TW + 30:
        d.line([(x, MIL_Y), (min(x + 22, TX0 + TW + 30), MIL_Y)], fill=col + (int(230 * al),), width=4 + int(2 * hot))
        x += 36
    s = "1 MİLYON AŞILDI!" if hot > 0.5 else "1 MİLYON"
    d.text((TX0 + TW + 24, MIL_Y - 10), s, font=F("black", 36), fill=col + (int(255 * al),), anchor="rb",
           stroke_width=4, stroke_fill=INK + (int(220 * al),))

def draw_prev_mark(d, j, al):
    if j == 0 or al <= 0: return
    n = math.ceil(VAL[j - 1] / UNIT - 1e-9)
    r_top = (n - 1) // COLS
    y = GROUND - (r_top + 1) * PY - 4
    x = TX0 - 14
    d.polygon([(x, y), (x - 24, y - 14), (x - 24, y + 14)], fill=CORAL + (int(230 * al),))
    d.text((x - 30, y), f"#{items[j-1]['sira']}", font=F("black", 34), fill=CORAL + (int(240 * al),), anchor="rm",
           stroke_width=4, stroke_fill=INK + (int(220 * al),))

def dec1(x): return f"{x:.1f}".replace(".", ",")

# ------------------------------------------------------------------ text pieces
def draw_header(d, t, j):
    k, a, b = scenes[j + 1]
    ap = ease_back(prog(t, a + 0.05, a + 0.55)); out = prog(t, b - 0.35, b - 0.05); al = clamp(ap) * (1 - out)
    if al <= 0: return
    text(d, (CX, 268 + 20 * (1 - ap)), f"{items[j]['sira']}. SIRA", F("black", 76), CREAM + (int(255 * al),),
         stroke=5, stroke_fill=INK + (220,))
    n, tot = lit_count(j, t)
    v = VAL[j] if n >= tot else min(VAL[j], int(n) * UNIT)
    text(d, (CX, 365), f"{num(int(v))} kişi", F("black", 92), AMBER + (int(255 * al),), stroke=6, stroke_fill=INK + (230,))
    cp = ease_out(prog(t, a + 0.45 + FILL, a + 0.85 + FILL)) * al
    if cp > 0:
        s = f"≈ {int(round(VAL[j] / 50000))} dolu stadyum (50 bin kişilik)"
        text(d, (CX, 448), s, fit_font("bold", s, 800, 40), (255, 225, 215, int(245 * cp)), stroke=4, stroke_fill=INK + (210,))

def draw_legend(d, al):
    if al <= 0: return
    s = "= 5.000 kişi"
    w = F("bold", 36).getlength(s) + WW + 18
    x = CX - w / 2; y = 506
    d.rounded_rectangle([x - 20, y - 26, x + w + 20, y + 26], 18, fill=CARD_BG + (int(190 * al),))
    d.rectangle([x, y - WH / 2 - 1, x + WW, y + WH / 2], fill=(255, 210, 120, int(255 * al)))
    d.text((x + WW + 18, y), s, font=F("bold", 36), fill=CREAM + (int(240 * al),), anchor="lm")

def card_alpha(t, j):
    k, a, b = scenes[j + 1]
    ap = ease_out(prog(t, a + 0.5, a + 0.95)); out = prog(t, b - 0.35, b - 0.05)
    return ap, ap * (1 - out)

def draw_card(d, t, j):
    ap, al = card_alpha(t, j); m = items[j]
    if al <= 0: return
    top = 1186 + 40 * (1 - ap)
    hl = AMBER if j == N - 1 else CORAL
    d.rounded_rectangle([110, top, 970, top + 300], 34, fill=CARD_BG + (int(235 * al),), outline=hl + (int(220 * al),), width=4)
    text(d, (212, top + 80), f"#{m['sira']}", F("black", 84), hl + (int(255 * al),))
    d.text((300, top + 56), m["ad"], font=fit_font("black", m["ad"], 620, 62), fill=CREAM + (int(255 * al),), anchor="lm")
    sub = f"{num(VAL[j])} kişi · {m['yer']}"
    d.text((300, top + 114), sub, font=fit_font("semi", sub, 620, 40), fill=(255, 205, 170, int(240 * al)), anchor="lm")
    for n_, line in enumerate(m["bilgi"]):
        d.text((160, top + 192 + n_ * 52), line, font=F("bold", 42), fill=(255, 255, 255, int(245 * al)), anchor="lm")

# ------------------------------------------------------------------ frame
def frame(t):
    i, k, a, b = tl.at(t)
    if k == "hook":
        dy = int(PAN * (1 - ease_io(prog(t, 0.2, b - 0.3))))
        img = bg(t, dy)
        r = np.random.default_rng(int(t * 3))      # a few windows flicker while we descend
        n = 30 + 40 * prog(t, 0, b)
        draw_windows(img, n * 0.0, t, dy=dy)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(lay)
        rr = np.random.default_rng(5)
        for idx in range(int(n)):
            rw, c = int(rr.integers(0, ROWS)), int(rr.integers(0, COLS))
            if r.random() < 0.85:
                g.rectangle(win_rect(rw, c, dy), fill=TONE[(rw, c)] + (200,))
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(8))); img.alpha_composite(lay)
        d = ImageDraw.Draw(img)
        out = prog(t, b - 0.5, b - 0.05)
        for n_, (s, size, col, y) in enumerate([(topic["baslik"][0], 90, CREAM, 300), (topic["baslik"][1], 106, AMBER, 410),
                                                 ("5 İLÇESİ", 96, CREAM, 520)]):
            ap = ease_back(prog(t, 0.1 + n_ * 0.15, 0.6 + n_ * 0.15))
            text(d, (CX, y - 50 * out + 30 * (1 - ap)), s, fit_font("black", s, 800, size), col + (int(255 * clamp(ap) * (1 - out)),),
                 stroke=6, stroke_fill=INK + (230,))
        hp = ease_out(prog(t, 1.3, 1.8)) * (1 - out)
        if hp > 0:
            d.rounded_rectangle([130, 1215, 950, 1405], 32, fill=CARD_BG + (int(215 * hp),))
            for n_, s in enumerate(topic["kanca"]):
                text(d, (CX, 1268 + n_ * 84), s, fit_font("black" if n_ else "bold", s, 760, 58),
                     (AMBER if n_ else (255, 255, 255)) + (int(255 * hp),))
        return img.convert("RGB")

    img = bg(t, 0)
    if k == "outro":
        ap = ease_back(prog(t, a + 0.1, a + 0.7)); al = clamp(ap)
        draw_windows(img, ROWS * COLS, t, alpha=1.0)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([130, 270, 950, 540], 40, fill=CARD_BG + (int(230 * al),), outline=AMBER + (int(210 * al),), width=4)
        text(d, (CX, 355 + 30 * (1 - ap)), topic["kapanis_ust"], fit_font("black", topic["kapanis_ust"], 720, 78), CREAM + (int(255 * al),))
        text(d, (CX, 460 + 30 * (1 - ap)), topic["kapanis_vurgu"], fit_font("black", topic["kapanis_vurgu"], 720, 92), AMBER + (int(255 * al),))
        d.rounded_rectangle([170, 1240, 910, 1340], 30, fill=CARD_BG + (int(220 * al),))
        text(d, (CX, 1290), "Yorumlara yaz  ·  Takip et", F("bold", 46), (255, 255, 255, int(240 * al)))
        return img.convert("RGB")

    j = int(k[1:])
    fade = prog(t, b - 0.35, b - 0.05)
    n, tot = lit_count(j, t)
    done = n >= tot
    hot = ease_out(prog(t, a + 0.35 + FILL, a + 0.9 + FILL)) if (j == N - 1) else 0.0
    if hot > 0:
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(glow)
        g.ellipse([TX0 - 120, TTOP - 160, TX0 + TW + 120, GROUND + 60], fill=(255, 190, 80, int(80 * hot * (1 - fade))))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(70)))
    draw_windows(img, n, t, alpha=1 - fade, flash_from=None if done else int(n))
    d = ImageDraw.Draw(img)
    draw_million(d, t, (1 - fade) * prog(t, scenes[1][1], scenes[1][1] + 0.5) if j == 0 else 1 - fade * (j == N - 1), hot)
    draw_prev_mark(d, j, ease_out(prog(t, a + 0.2, a + 0.6)) * (1 - fade))
    if hot <= 0:
        draw_legend(d, prog(t, scenes[1][1], scenes[1][1] + 0.5) * (1 - fade if j == N - 1 else 1))
    draw_header(d, t, j)
    draw_card(d, t, j)
    return img.convert("RGB")

# ------------------------------------------------------------------ audio
def tick(sr=44100, f=1800, seed=0):
    x = np.arange(int(0.08 * sr)) / sr
    f = f * np.random.default_rng(seed).uniform(0.92, 1.08)
    return 0.10 * np.sin(2 * np.pi * f * x) * np.exp(-x / 0.02)

def soft_music(total, sr=44100, bpm=84):
    """Light, warm evening music: electric-piano arpeggios over Fmaj7 - Dm7 - Bbmaj7 - C,
    a soft bass note per bar and quiet hi-hat ticks. No heavy kick, sits easily under the voice."""
    n = int((total + 1) * sr); out = np.zeros(n)
    beat = 60 / bpm; bar = 4 * beat; e8 = beat / 2
    prog_ = [(87.31, [174.6, 220.0, 261.6, 329.6]), (73.42, [146.8, 174.6, 220.0, 261.6]),
             (58.27, [116.5, 146.8, 174.6, 220.0]), (65.41, [130.8, 164.8, 196.0, 246.9])]
    def tone(f, dur, amp, dec):
        x = np.arange(int(dur * sr)) / sr
        w = np.sin(2 * np.pi * f * x) + 0.35 * np.sin(4 * np.pi * f * x) * np.exp(-x / 0.25) + 0.1 * np.sin(6 * np.pi * f * x)
        return amp * w * np.exp(-x / dec) * np.minimum(1, x / 0.006)
    pattern = [0, 2, 1, 3, 2, 1, 3, 2]                 # arpeggio order within the chord (8 eighths)
    rng = np.random.default_rng(4)
    for bi in range(int(total / bar) + 1):
        root, ch = prog_[bi % 4]; t0 = bi * bar
        add_sound(out, t0, tone(root, bar, 0.16, 1.4))                     # bass
        for f in ch:                                                        # soft pad
            add_sound(out, t0, tone(f, bar, 0.018, 2.2))
        for k, idx in enumerate(pattern):                                   # arpeggio, one octave up
            f = ch[idx] * 2
            add_sound(out, t0 + k * e8 + rng.uniform(0, 0.012), tone(f, 0.9, 0.05 if k % 2 == 0 else 0.035, 0.35))
        for k in range(8):                                                  # hi-hat
            hs = int((t0 + k * e8) * sr); he = min(n, hs + int(0.04 * sr))
            if hs < n:
                x = np.arange(he - hs) / sr
                out[hs:he] += (0.025 if k % 2 else 0.012) * rng.standard_normal(he - hs) * np.exp(-x / 0.012)
    t = np.arange(n) / sr
    out *= np.minimum(1, t / 1.5)                                           # gentle fade-in
    return out


def build_audio():
    sr = 44100
    bed = ambient_bed(TOTAL, root=43.65, chord=(174.6, 220.0, 261.6), seed=21) * 0.35    # faint evening air
    mus = soft_music(TOTAL); L = min(len(bed), len(mus)); bed[:L] += mus[:L]
    k, a, b = scenes[0]
    add_sound(bed, 0.2, whoosh(dur=1.4, seed=9) * 0.6)
    for j in range(N):
        k, a, b = scenes[j + 1]
        tot = math.ceil(VAL[j] / UNIT - 1e-9)
        last = -1
        for idx in range(tot):                      # tick when each window lights (rate limited)
            # invert ease_io numerically
            lo, hi = 0.0, 1.0
            target = (idx + 1) / tot
            for _ in range(20):
                mid = (lo + hi) / 2
                if ease_io(mid) < target: lo = mid
                else: hi = mid
            tt = a + 0.35 + FILL * hi
            if tt - last >= 0.06:
                add_sound(bed, tt, tick(f=1500 + 25 * (idx % 9), seed=idx) * 0.7); last = tt
        add_sound(bed, a + 0.5, pop() * 0.5)
        add_sound(bed, a + 0.45 + FILL, ping(f=1046 if j < N - 1 else 784) * 0.8)
        if j > 0: add_sound(bed, b - 0.3, whoosh(dur=0.5, seed=j) * 0.4)
    k, a, b = scenes[-1]
    add_sound(bed, a + 0.1, ping(f=1318) * 0.7)
    return mix_audio(tl, bed, os.path.join(OUT, "mix.wav"))


if __name__ == "__main__":
    if "--kareler" in sys.argv:
        ts = [1.0, scenes[0][2] - 0.7]
        for j in (0, 2, 3, 4):
            k, a, b = scenes[j + 1]; ts.append(a + 0.9 + FILL)
        ts += [scenes[1][1] + 1.6, scenes[-1][1] + 1.5]
        print(stills(frame, ts, OUT)); sys.exit()
    out = encode(frame, TOTAL, build_audio(), os.path.join(OUT, "video.mp4"))
    print(out, round(TOTAL, 1), check(out, topic))
