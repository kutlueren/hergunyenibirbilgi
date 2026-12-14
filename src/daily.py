"""Daily job: pick the next topic, render the video and send it to Telegram for approval."""
import datetime as dt, json, os, shutil, subprocess, sys, traceback

from . import state as S
from .render import render
from .telegram import Telegram
from .photos import fetch as fetch_photos
from .themes import pick_theme
from .spoilers import find_spoilers, safe_caption
from .render import CAMERA_VISUALS
import random

ROOT = S.ROOT


def caption_for(t):
    """Instagram caption + hashtags. Never contains the #1 answer (see spoilers.py)."""
    return safe_caption(t)


def ozel_video(ref, topic, work):
    """Claude's bespoke video for today's topic, pushed to branch `ref` as video.mp4 + meta.json.
    Returns (path, None) when it passes every check, otherwise (None, reason) -> the template is used."""
    try:
        subprocess.run(["git", "fetch", "-q", "--depth", "1", "origin", ref], cwd=ROOT, check=True, capture_output=True, timeout=180)
        meta = json.loads(subprocess.run(["git", "show", "FETCH_HEAD:meta.json"], cwd=ROOT, check=True, capture_output=True, timeout=60).stdout)
        if meta.get("topic_id") != topic["id"]:
            return None, f"özel video başka konu için ({meta.get('topic_id')}), sıradaki: {topic['id']}"
        path = os.path.join(work, "video.mp4")
        with open(path, "wb") as f:
            f.write(subprocess.run(["git", "show", "FETCH_HEAD:video.mp4"], cwd=ROOT, check=True, capture_output=True, timeout=120).stdout)
        return (path, None) if not (why := check_video(path)) else (None, why)
    except Exception as e:
        return None, f"özel video alınamadı: {e}"


def ozel_betik(script, topic, work):
    """Renders Claude's bespoke script for today's topic here on GitHub.
    Returns (path, None) or (None, reason) -> the template is used."""
    full = os.path.join(ROOT, script)
    if not (script.startswith("bespoke/gunluk/") and script.endswith(".py") and os.path.exists(full)):
        return None, f"betik bulunamadı: {script}"
    if topic["id"] not in os.path.basename(script):
        return None, f"betik başka konu için ({os.path.basename(script)}), sıradaki: {topic['id']}"
    out = os.path.join(work, "ozel")
    try:
        r = subprocess.run([sys.executable, full, out], cwd=ROOT, capture_output=True, text=True, timeout=25 * 60)
    except subprocess.TimeoutExpired:
        return None, "betik 25 dakikada bitmedi"
    print(r.stdout[-2000:], r.stderr[-3000:])
    path = os.path.join(out, "video.mp4")
    if r.returncode != 0 or not os.path.exists(path):
        last = (r.stderr.strip().splitlines() or ["?"])[-1][:200]
        return None, f"betik hata verdi: {last}"
    if why := check_video(path):
        return None, why
    final = os.path.join(work, "video.mp4")      # where the rest of main() expects the video
    shutil.move(path, final)
    return final, None


def check_video(path):
    """Instagram Reels format checks. Returns a reason string if the file is not usable."""
    try:
        info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", path],
                                         check=True, capture_output=True, timeout=60).stdout)
    except Exception as e:
        return f"ffprobe okuyamadı: {e}"
    v = [x for x in info["streams"] if x["codec_type"] == "video"]
    a = [x for x in info["streams"] if x["codec_type"] == "audio"]
    dur = float(info["format"].get("duration", 0)); size = os.path.getsize(path)
    if not v or (v[0]["width"], v[0]["height"]) != (1080, 1920) or v[0]["codec_name"] != "h264":
        return "görüntü 1080x1920 H.264 değil"
    if not a:
        return "ses yok"
    if not 15 <= dur <= 90:
        return f"süre uygun değil ({dur:.0f} sn)"
    if size > 100 * 1024 * 1024:
        return "dosya 100 MB'tan büyük"
    return None


TG_MAX = 19 * 1024 * 1024   # Telegram bots cannot download files over 20 MB (getFile), approve.py needs that


def fit_for_telegram(path):
    """Re-encodes the video with a capped bitrate when it is too big to be downloaded back from Telegram."""
    if os.path.getsize(path) <= TG_MAX:
        return path
    dur = float(json.loads(subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", path],
                                          check=True, capture_output=True).stdout)["format"]["duration"])
    for budget in (17.5, 15.0, 12.0):                     # MB, retried smaller if the encoder overshoots
        vk = int(budget * 8 * 1024 / dur - 192)          # kbit/s left for the picture
        tmp = path[:-4] + ".kucuk.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-c:v", "libx264", "-preset", "medium",
                        "-b:v", f"{vk}k", "-maxrate", f"{vk}k", "-bufsize", f"{2 * vk}k", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", tmp], check=True, timeout=1200)
        print(f"Telegram için küçültüldü: {os.path.getsize(path) / 2**20:.1f} MB -> {os.path.getsize(tmp) / 2**20:.1f} MB", flush=True)
        if os.path.getsize(tmp) <= TG_MAX:
            os.replace(tmp, path)
            return path
    raise RuntimeError("video Telegram sınırının (20 MB) altına indirilemedi")


SEND_WINDOW = (dt.time(12, 35), dt.time(14, 30))  # Berlin saati; zamanlanmış çalışma sadece son yedek


def main():
    s = S.load()
    now = dt.datetime.now()  # TZ=Europe/Berlin in the workflow
    today = now.date()
    key = today.strftime("%Y%m%d")
    if os.environ.get("EVENT") == "schedule":
        if not (SEND_WINDOW[0] <= now.time() <= SEND_WINDOW[1]):
            print(f"{now:%H:%M} gönderim penceresinin dışında, atlanıyor."); return
        if s.get("last_daily") == key:
            print("Bugünün videosu zaten gönderildi, atlanıyor."); return
    tg = Telegram()

    old = s.get("pending")
    if old:
        # not answered in time: the topic goes back into the queue
        tg.clear_buttons(old.get("message_id"))
        tg.send_message(f"⌛ Dünkü video onaylanmadı, konu sıraya geri döndü: {old['topic_id']}")
        s["pending"] = None

    path, topic = S.next_topic(s)
    if not topic:
        tg.send_message("⚠️ Konu bankası bitti! Yeni konu dosyaları eklenmeli (topics/ klasörü).")
        S.save(s); return

    work = os.path.join(ROOT, "work"); shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    img_dir = os.path.join(work, "images")
    got = []
    ozel, ozel_note = None, None
    if os.environ.get("OZEL_BETIK"):
        ozel, ozel_note = ozel_betik(os.environ["OZEL_BETIK"], topic, work)
    elif os.environ.get("OZEL_REF"):
        ozel, ozel_note = ozel_video(os.environ["OZEL_REF"], topic, work)
        if ozel_note:
            print("Özel video kullanılamadı:", ozel_note)
    if not ozel and os.environ.get("PEXELS_API_KEY"):
        got = fetch_photos(topic, img_dir, os.environ["PEXELS_API_KEY"],
                           ratio=float(os.environ.get("PHOTO_RATIO", "0.5")), seed=key)
    if ozel:
        theme, stil = "özel", "özel tasarım"
    else:
        prev = s.get("last_theme") or (s["published"][-1].get("theme") if s.get("published") else None)
        # sometimes the classic scenes, sometimes the continuous camera animation (where the visual supports it)
        anim = random.choice(["kamera", "klasik"]) if topic.get("gorsel") in CAMERA_VISUALS else "klasik"
        theme = render(path, work, theme=pick_theme(exclude=prev), img_dir=img_dir, animasyon=anim)
        s["last_theme"] = theme
        stil = "animasyonlu" if anim == "kamera" else "klasik"

    cap = caption_for(topic)
    left = S.remaining(s) - 1
    msg = (f"📅 {today.strftime('%d.%m.%Y')} · {topic['id']}\n🎨 Tema: {theme} · 🎬 Stil: {stil} · 📷 Foto: {len(got)}\n"
           f"📚 Kalan konu: {left}\n👉 ✅ Paylaş'a bastığın anda Instagram'a yüklenir.\n\n— Instagram açıklaması —\n{cap}")
    if topic.get("notlar"):
        msg += f"\n\n📝 Not: {topic['notlar']}"
    if ozel_note:
        msg += f"\n\n🔁 Özel video kullanılamadı, şablonla üretildi: {ozel_note}"
    sp = find_spoilers(topic)
    if sp:
        msg += "\n\n⚠️ Cevabı erken veren yerler (açıklama/hashtag'den otomatik çıkarıldı; videodakileri kontrol et):\n" + \
               "\n".join(f"• {w}: {txt}" for w, txt in sp)
    fit_for_telegram(os.path.join(work, "video.mp4"))
    res = tg.send_video_for_approval(os.path.join(work, "video.mp4"), msg, key)
    s["pending"] = {"key": key, "topic_id": topic["id"], "file_id": res["video"]["file_id"],
                    "message_id": res["message_id"], "caption": cap, "theme": theme,
                    "created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    s["last_daily"] = key
    S.save(s)
    if os.environ.get("GITHUB_OUTPUT"):            # tells the workflow to wait for the approval button
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write("sent=true\n")
    if left <= 5:
        tg.send_message(f"📚 Konu bankasında {left} konu kaldı, yenilerini eklemeyi unutma.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        traceback.print_exc()
        try:
            Telegram().send_message(f"❌ Günlük video üretilemedi: {e}")
        except Exception:
            pass
        sys.exit(1)
