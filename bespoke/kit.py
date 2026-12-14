"""Shared toolkit for Claude's bespoke daily videos (see bespoke/REHBER.md).
Everything that is the same in every video lives here, so each day's script only has to
contain the design: background, camera, illustrations and how the cards appear."""
import json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src import voice                              # noqa: E402  (Fahrettin + pronunciation fixes)
from src.util import fmt_num as _fmt               # noqa: E402

W, H, FPS = 1080, 1920, 30
# Instagram covers the bottom ~380 px (caption, buttons) and the top ~220 px (header).
# The composition stays CENTRED on CX = 540; keep text inside SAFE_LEFT..SAFE_RIGHT (symmetric
# 140 px margins) instead of moving the whole picture left — a left-shifted video looks lopsided.
CX = W // 2
SAFE_TOP, SAFE_BOTTOM, SAFE_LEFT, SAFE_RIGHT = 220, H - 380, 140, W - 140
GOLD = (255, 200, 60)

_fc = {}
def F(kind, size):
    """kind: black | bold | semi (Inter Display)."""
    k = (kind, int(size))
    if k not in _fc:
        name = {"black": "InterDisplay-Black.otf", "bold": "InterDisplay-Bold.otf", "semi": "InterDisplay-SemiBold.otf"}[kind]
        _fc[k] = ImageFont.truetype(os.path.join(ROOT, "fonts", name), int(size))
    return _fc[k]

def num(v):
    """Turkish number format: 1.642 / 13,9"""
    return _fmt(v, v)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, a, b): return clamp((t - a) / (b - a)) if b > a else float(t >= a)
def ease_io(x): return x * x * (3 - 2 * x)
def ease_out(x): return 1 - (1 - x) ** 3
def ease_back(x): c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, x): return a + (b - a) * x

def text(d, xy, s, font, fill, anchor="mm", stroke=0, stroke_fill=(0, 0, 0, 170)):
    d.text(xy, s, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill)

def fit_font(kind, s, max_w, start, min_size=28):
    """Largest font size (<= start) at which s fits in max_w pixels."""
    size = start
    while size > min_size and F(kind, size).getlength(s) > max_w:
        size -= 2
    return F(kind, size)

def load_topic(topic_id_or_path):
    p = topic_id_or_path
    if not os.path.exists(p):
        import glob
        p = glob.glob(os.path.join(ROOT, "topics", f"*{topic_id_or_path}*.json"))[0]
    return json.load(open(p, encoding="utf-8"))

def next_topic():
    """(path, topic) the daily pipeline will use next."""
    from src import state as S
    return S.next_topic(S.load())


class Timeline:
    """Synthesises the narration (hook, every item, outro) and lays the scenes out after it.
    scenes: list of (key, start, end); keys are "hook", "m0".."m{n-1}" (smallest -> #1), "outro"."""

    def __init__(self, topic, workdir, model=None, lead=0.25, tail=0.55, extra=None):
        model = model or os.environ.get("PIPER_MODEL")
        self.topic, self.lead, self.vodir = topic, lead, os.path.join(workdir, "vo")
        lines = {"hook": topic["kanca_seslendirme"]}
        for i, m in enumerate(topic["maddeler"]):
            lines[f"m{i}"] = m["seslendirme"]
        lines["outro"] = topic.get("kapanis_seslendirme", "Sen hangisini biliyordun? Yorumlara yaz, ve takip etmeyi unutma!")
        cache = os.path.join(self.vodir, "durs.json")
        if os.path.exists(cache) and json.load(open(cache)).get("_lines") == lines:
            self.durs = json.load(open(cache))
        else:
            self.durs = voice.synthesize_all(lines, self.vodir, model)
            json.dump({**self.durs, "_lines": lines}, open(cache, "w"))
        extra = extra or {}            # extra seconds after a scene's voice, e.g. {"m4": 1.0}
        self.scenes, t0 = [], 0.0
        for k in lines:
            d = self.durs[k] + lead + tail + extra.get(k, 0)
            self.scenes.append((k, t0, t0 + d)); t0 += d
        self.total = t0

    def at(self, t):
        """(index, key, start, end) of the scene playing at time t."""
        for i, (k, a, b) in enumerate(self.scenes):
            if t < b or i == len(self.scenes) - 1:
                return i, k, a, b

    def voice_track(self, sr=44100):
        n = int(self.total * sr) + sr
        vo, env = np.zeros(n), np.zeros(n)
        for k, a, _ in self.scenes:
            with wave.open(os.path.join(self.vodir, f"{k}.wav")) as f:
                w = np.frombuffer(f.readframes(f.getnframes()), np.int16) / 32767
            s = int((a + self.lead) * sr); e = min(n, s + len(w))
            vo[s:e] += w[:e - s]; env[s:e] = 1
        k_ = int(0.25 * sr)
        return vo, np.convolve(env, np.ones(k_) / k_, mode="same")


def mix_audio(tl, bed, out_wav, sr=44100, duck=0.6):
    """bed: numpy array (music / ambience / sound effects) at least tl.total seconds long.
    Ducks the bed under the voice, fades out, soft-limits and writes a mono wav."""
    vo, env = tl.voice_track(sr)
    n = len(vo); bed = np.pad(bed, (0, max(0, n - len(bed))))[:n]
    t = np.arange(n) / sr
    mix = bed * (1 - duck * env) + vo
    mix *= np.clip((tl.total - t) / 1.2, 0, 1)
    mix = np.tanh(mix * 1.1) * 0.85
    with wave.open(out_wav, "wb") as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr)
        f.writeframes((mix[:int(tl.total * sr)] * 32767).astype(np.int16).tobytes())
    return out_wav


def ambient_bed(total, sr=44100, root=55.0, chord=(220, 261.6, 329.6), seed=3):
    """A calm default bed: low drone + soft pad + filtered noise."""
    n = int(total * sr) + sr; t = np.arange(n) / sr
    r = np.random.default_rng(seed)
    noise = np.convolve(r.standard_normal(n), np.ones(400) / 400, mode="same") * 1.5
    drone = 0.10 * np.sin(2 * np.pi * root * t) + 0.06 * np.sin(2 * np.pi * root * 1.5 * t + np.sin(t * 0.3))
    pad = 0.035 * sum(np.sin(2 * np.pi * f * t) for f in chord) * (0.6 + 0.4 * np.sin(t * 0.4))
    return noise + drone + pad


def beat_bed(total, sr=44100):
    """The upbeat music of the template videos."""
    from src.render import make_music
    return make_music(total + 1, [0.0])


def add_sound(bed, start, sig, sr=44100):
    s = int(start * sr); e = min(len(bed), s + len(sig))
    if s < len(bed): bed[s:e] += sig[:e - s]

def soft_music(total, sr=44100, bpm=84):
    """Light background music (use it in every bespoke video, see REHBER.md): warm: electric-piano arpeggios over Fmaj7 - Dm7 - Bbmaj7 - C,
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


def ping(sr=44100, f=1180):
    pt = np.arange(int(1.6 * sr)) / sr
    return 0.30 * np.sin(2 * np.pi * f * pt) * np.exp(-pt / 0.18) + \
        0.12 * np.sin(2 * np.pi * f * (pt - 0.35)) * np.exp(-np.clip(pt - 0.35, 0, None) / 0.22) * (pt > 0.35)

def whoosh(sr=44100, dur=0.6, seed=5):
    n = int(dur * sr); x = np.arange(n) / sr
    nz = np.convolve(np.random.default_rng(seed).standard_normal(n), np.ones(10) / 10, mode="same")
    return 0.4 * nz * np.sin(np.pi * x / dur) ** 2

def pop(sr=44100):
    x = np.arange(int(0.25 * sr)) / sr
    return 0.35 * np.sin(2 * np.pi * (300 + 900 * np.exp(-x / 0.03)) * x) * np.exp(-x / 0.06)


def stills(frame_fn, times, outdir, name="kare"):
    """Writes full-size stills and one contact sheet (look at it before the full render)."""
    os.makedirs(outdir, exist_ok=True)
    ims = []
    for t in times:
        im = frame_fn(t)
        im.save(os.path.join(outdir, f"{name}_{t:05.1f}.jpg"), quality=85); ims.append(im.resize((360, 640)))
    sheet = Image.new("RGB", (360 * len(ims), 640))
    for i, im in enumerate(ims):
        sheet.paste(im, (360 * i, 0))
    p = os.path.join(outdir, f"{name}_sayfa.jpg"); sheet.save(p, quality=85)
    return p


def encode(frame_fn, total, audio_wav, out_mp4):
    """frame_fn(t) -> RGB PIL image 1080x1920. Writes to a temp .mp4 and renames when ffmpeg succeeds."""
    tmp = out_mp4[:-4] + ".tmp.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", audio_wav, "-c:v", "libx264", "-crf", "20", "-maxrate", "2800k", "-bufsize", "5600k", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest", tmp],
                         stdin=subprocess.PIPE)
    for n in range(int(total * FPS)):
        im = frame_fn(n / FPS)
        if im.mode != "RGB": im = im.convert("RGB")
        p.stdin.write(im.tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError("ffmpeg failed")
    os.replace(tmp, out_mp4)
    return out_mp4


def check(out_mp4, topic):
    """Same checks the pipeline runs (src/daily.check_video) plus the spoiler rule on the topic."""
    from src.daily import check_video
    from src.spoilers import find_spoilers
    problems = []
    why = check_video(out_mp4)
    if why: problems.append(why)
    sp = find_spoilers(topic)
    if sp: problems.append(f"spoiler: {sp}")
    return problems
