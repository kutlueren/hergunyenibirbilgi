"""Read the Telegram buttons and publish (or drop) the pending video.

WAIT_SECONDS=0     look once and exit (hourly backup run)
WAIT_SECONDS=N     keep listening (Telegram long polling) until the pending video is approved/rejected
                   or N seconds have passed. The daily job runs this right after sending the video,
                   so a button press is handled within seconds.
"""
import datetime as dt, json, os, sys, tempfile, time, traceback

from . import state as S
from . import hosting
from .telegram import Telegram
from .instagram import publish_reel
from . import youtube


def _topic(topic_id):
    for path in S.topic_files():
        t = json.load(open(path, encoding="utf-8"))
        if t["id"] == topic_id:
            return t
    return {}


def _youtube(tg, video_bytes, job):
    """Uploads to YouTube Shorts. Returns the Shorts URL; raises on failure."""
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as f:
        f.write(video_bytes); path = f.name
    try:
        _, url = youtube.upload(path, job["title"], job["description"], job.get("tags", ()))
        return url
    finally:
        os.unlink(path)


def _yt_job(p):
    t = _topic(p["topic_id"])
    fallback = " ".join(t.get("baslik", [])).capitalize() or p["topic_id"]
    return {"key": p["key"], "topic_id": p["topic_id"], "file_id": p["file_id"],
            "title": youtube.title_from_caption(p["caption"], fallback),
            "description": p["caption"] + "\n\n#Shorts", "tags": t.get("etiketler", [])}


def _yt_retry_button(tg, key, err):
    tg.send_message(f"⚠️ YouTube'a yüklenemedi: {err}",
                    reply_markup=json.dumps({"inline_keyboard": [[{"text": "🔁 YouTube'u tekrar dene", "callback_data": f"yt|{key}"}]]}))


def handle(tg, s, u):
    s["tg_offset"] = u["update_id"] + 1
    cb = u.get("callback_query")
    if not cb:
        print(f"- {u['update_id']}: buton değil ({', '.join(k for k in u if k != 'update_id')}), atlandı", flush=True)
        return
    action, _, key = cb.get("data", "").partition("|")
    from_id = str(cb["from"]["id"]); chat = str(cb.get("message", {}).get("chat", {}).get("id"))
    if from_id != tg.chat_id and chat != tg.chat_id:
        print(f"- {u['update_id']}: {action}|{key} başka birinden (…{from_id[-3:]}), atlandı", flush=True)
        return  # only the owner may approve
    print(f"- {u['update_id']}: {action}|{key}", flush=True)
    if action == "yt":                               # retry a failed YouTube upload
        job = s.get("yt_retry")
        if not job or job["key"] != key:
            tg.answer_callback(cb["id"], "Bekleyen YouTube yüklemesi yok."); return
        tg.answer_callback(cb["id"], "YouTube'a yükleniyor…")
        try:
            url = _youtube(tg, tg.download(job["file_id"]), job)
        except Exception as e:
            traceback.print_exc(); _yt_retry_button(tg, key, e); return
        for e_ in reversed(s["published"]):
            if e_["id"] == job["topic_id"]:
                e_["youtube"] = url; break
        s["yt_retry"] = None
        tg.send_message(f"▶️ YouTube Shorts'ta paylaşıldı! {url}")
        return
    p = s.get("pending")
    if not p or p["key"] != key:
        tg.answer_callback(cb["id"], "Bu video artık beklemede değil.")
        return
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    if action == "no":
        tg.answer_callback(cb["id"], "Reddedildi")
        tg.clear_buttons(p["message_id"])
        s["rejected"].append({"id": p["topic_id"], "date": now})
        s["pending"] = None
        tg.send_message(f"🗑️ Reddedildi, bu konu bir daha gelmeyecek: {p['topic_id']}")
    elif action == "ok":
        tg.answer_callback(cb["id"], "Paylaşılıyor…")
        tg.clear_buttons(p["message_id"])  # no double taps while uploading
        yt_on = youtube.configured()
        tg.send_message("⏳ Instagram'a" + (" ve YouTube'a" if yt_on else "") + " yükleniyor…")
        try:
            video = tg.download(p["file_id"])
        except Exception as e:
            traceback.print_exc()
            tg.send_video_buttons(p["message_id"], p["key"])
            tg.send_message(f"❌ Video Telegram'dan alınamadı: {e}\nTekrar denemek için ✅ Paylaş'a yeniden basabilirsin.")
            return
        # Instagram (skipped if an earlier attempt already published it)
        ig_err = None
        if not p.get("ig"):
            try:
                mid, link = publish_reel(video, p["caption"],
                                         public_url_fn=lambda b: hosting.publish(b, f"{p['key']}.mp4"))
                p["ig"] = {"ig_media_id": mid, "permalink": link}
            except Exception as e:
                traceback.print_exc(); ig_err = e
            finally:
                hosting.cleanup()
        # YouTube Shorts (independent of Instagram; skipped if already uploaded)
        yt_err = None
        if yt_on and not p.get("youtube"):
            try:
                p["youtube"] = _youtube(tg, video, _yt_job(p))
            except Exception as e:
                traceback.print_exc(); yt_err = e
        if ig_err:
            tg.send_video_buttons(p["message_id"], p["key"])  # put the buttons back so it can be retried
            extra = f"\n▶️ YouTube'da paylaşıldı: {p['youtube']}" if p.get("youtube") else ""
            tg.send_message(f"❌ Instagram'a yüklenemedi: {ig_err}{extra}\nTekrar denemek için ✅ Paylaş'a yeniden basabilirsin"
                            + (" (YouTube'a tekrar yüklenmez)." if p.get("youtube") else "."))
            return
        entry = {"id": p["topic_id"], "date": now, **p["ig"]}
        if p.get("youtube"):
            entry["youtube"] = p["youtube"]
        s["published"].append(entry)
        s["pending"] = None
        msg = f"✅ Instagram'da paylaşıldı! {p['ig'].get('permalink') or ''}".strip()
        if p.get("youtube"):
            msg += f"\n▶️ YouTube Shorts'ta paylaşıldı! {p['youtube']}"
        tg.send_message(msg)
        if yt_err:
            s["yt_retry"] = _yt_job(p)
            _yt_retry_button(tg, p["key"], yt_err)


def main():
    tg = Telegram()
    s = S.load()
    wait_total = int(os.environ.get("WAIT_SECONDS", "0"))
    start = time.monotonic()
    p0 = s.get("pending")
    print(f"bekleyen: {p0['key'] + ' ' + p0['topic_id'] if p0 else 'yok'}; dinleme süresi: {wait_total} sn", flush=True)
    first = True
    while True:
        left = wait_total - (time.monotonic() - start)
        wait = 0 if first else int(max(0, min(50, left)))
        first = False
        try:
            updates = tg.get_updates(s.get("tg_offset", 0), wait=wait)
        except Exception as e:      # a dropped connection while long-polling must not end the wait
            print(f"getUpdates hatası, tekrar denenecek: {e}", flush=True)
            if left <= 0:
                break
            time.sleep(5)
            continue
        for u in updates:
            handle(tg, s, u)
            S.save(s)  # after every update, so a crash/cancel can't replay a handled button
        if not s.get("pending") or left <= 0:
            break
    S.save(s)
    print(f"bitti; bekleyen: {s['pending']['topic_id'] if s.get('pending') else 'yok'}", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        traceback.print_exc()
        sys.exit(1)
