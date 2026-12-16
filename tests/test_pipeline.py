"""End-to-end test with Telegram, Pexels and Instagram mocked (no network).
Run: PIPER_MODEL=... python -m pytest -q tests  (or python tests/test_pipeline.py)"""
import io, json, os, re, shutil, sys, tempfile
import responses
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src import state as S

TG = "https://api.telegram.org/botTEST"


def s_caption():
    t = json.load(open(os.path.join(S.ROOT, "topics", "001-turkiyenin-en-buyuk-10-golu.json"), encoding="utf-8"))
    return (t["aciklama"] + "\n\n" + " ".join(t["etiketler"])).strip()


def jpeg():
    b = io.BytesIO(); Image.new("RGB", (1200, 1800), (40, 120, 160)).save(b, "JPEG"); return b.getvalue()


def run():
    # responses does not validate timeouts; make sure no call passes an invalid one (bug seen in production)
    import requests.adapters as _ad
    _orig_send = _ad.HTTPAdapter.send
    import requests as _rq
    for _m in ("get", "post"):
        _f = getattr(_rq, _m)
        def _wrap(*a, _f=_f, **k):
            t = k.get("timeout")
            assert t is None or (t if not isinstance(t, tuple) else min(t)) > 0, f"invalid timeout {t!r}"
            return _f(*a, **k)
        setattr(_rq, _m, _wrap)
    tmp = tempfile.mkdtemp()
    S.PATH = os.path.join(tmp, "state.json")
    os.environ.update(TELEGRAM_BOT_TOKEN="TEST", TELEGRAM_CHAT_ID="42", PEXELS_API_KEY="PX",
                      IG_USER_ID="1789", IG_ACCESS_TOKEN="IGT")
    from src import daily, approve, instagram
    sent = {}

    with responses.RequestsMock(assert_all_requests_are_fired=False) as rs:
        rs.add(responses.GET, re.compile(r"https://api\.pexels\.com/v1/search.*"),
               json={"photos": [{"src": {"original": "https://images.pexels.com/p/1.jpg"}}]})
        rs.add(responses.GET, re.compile(r"https://images\.pexels\.com/p/1\.jpg.*"), body=jpeg())

        def send_video(req):
            sent["caption"] = re.search(rb'name="caption"\r\n\r\n(.*?)\r\n--', req.body, re.S).group(1).decode()
            return (200, {}, json.dumps({"ok": True, "result": {"message_id": 7, "video": {"file_id": "FILE1"}}}))
        rs.add_callback(responses.POST, f"{TG}/sendVideo", callback=send_video)
        rs.add(responses.POST, f"{TG}/sendMessage", json={"ok": True, "result": {"message_id": 8}})
        daily.main()

    s = json.load(open(S.PATH))
    assert s["pending"]["topic_id"] == "turkiyenin-en-buyuk-10-golu", s
    assert os.path.getsize(os.path.join(S.ROOT, "work", "video.mp4")) > 500_000
    assert len(os.listdir(os.path.join(S.ROOT, "work", "images"))) >= 3
    key = s["pending"]["key"]
    print("daily ok →", sent["caption"].splitlines()[0])

    instagram.time.sleep = lambda *_: None
    from src import hosting
    hosted = []
    hosting.publish = lambda b, name: (hosted.append(name), f"https://raw.githubusercontent.com/o/r/media/{name}")[1]
    hosting.cleanup = lambda: hosted.append("cleanup")
    os.environ["IG_LOGIN"] = "instagram"
    G = "https://graph.instagram.com/v25.0"
    with responses.RequestsMock(assert_all_requests_are_fired=True) as rs:
        rs.add(responses.POST, f"{TG}/getUpdates", json={"ok": True, "result": [
            {"update_id": 100, "callback_query": {"id": "cbX", "from": {"id": 999}, "data": f"ok|{key}", "message": {"chat": {"id": 999}}}},
            {"update_id": 101, "callback_query": {"id": "cb1", "from": {"id": 42}, "data": f"ok|{key}", "message": {"chat": {"id": 42}}}}]})
        rs.add(responses.POST, f"{TG}/answerCallbackQuery", json={"ok": True, "result": True})
        rs.add(responses.POST, f"{TG}/getFile", json={"ok": True, "result": {"file_path": "videos/f.mp4"}})
        rs.add(responses.GET, "https://api.telegram.org/file/botTEST/videos/f.mp4", body=b"\x00" * 1000)
        # resumable is refused on Instagram Login -> must fall back to video_url
        rs.add(responses.POST, f"{G}/1789/media", status=400, json={"error": {"message": "upload_type not supported"}},
               match=[responses.matchers.urlencoded_params_matcher({"media_type": "REELS", "upload_type": "resumable",
                      "caption": s_caption(), "share_to_feed": "true", "access_token": "IGT"})])
        rs.add(responses.POST, f"{G}/1789/media", json={"id": "C1"},
               match=[responses.matchers.urlencoded_params_matcher({"media_type": "REELS",
                      "video_url": f"https://raw.githubusercontent.com/o/r/media/{key}.mp4",
                      "caption": s_caption(), "share_to_feed": "true", "access_token": "IGT"})])
        rs.add(responses.GET, re.compile(G.replace(".", r"\.") + r"/C1\?.*"), json={"status_code": "IN_PROGRESS"})
        rs.add(responses.GET, re.compile(G.replace(".", r"\.") + r"/C1\?.*"), json={"status_code": "FINISHED"})
        rs.add(responses.POST, f"{G}/1789/media_publish", json={"id": "M1"})
        rs.add(responses.GET, re.compile(G.replace(".", r"\.") + r"/M1\?.*"), json={"permalink": "https://instagram.com/reel/X"})
        rs.add(responses.POST, f"{TG}/editMessageReplyMarkup", json={"ok": True, "result": True})
        rs.add(responses.POST, f"{TG}/sendMessage", json={"ok": True, "result": {"message_id": 9}})
        approve.main()
        answered = [c.request.body for c in rs.calls if c.request.url.endswith("answerCallbackQuery")]
        assert len(answered) == 1 and "cb1" in answered[0], "stranger's button must be ignored"
    assert hosted == [f"{key}.mp4", "cleanup"], hosted

    # Facebook Login path: resumable upload succeeds, no public URL is made
    hosted.clear()
    os.environ["IG_LOGIN"] = "facebook"
    GF = "https://graph.facebook.com/v25.0"
    with responses.RequestsMock(assert_all_requests_are_fired=True) as rs:
        rs.add(responses.POST, f"{GF}/1789/media", json={"id": "C2", "uri": "https://rupload.facebook.com/ig-api-upload/v25.0/C2"})
        rs.add(responses.POST, "https://rupload.facebook.com/ig-api-upload/v25.0/C2", json={"success": True},
               match=[responses.matchers.header_matcher({"Authorization": "OAuth IGT", "offset": "0", "file_size": "5"})])
        rs.add(responses.GET, re.compile(GF.replace(".", r"\.") + r"/C2\?.*"), json={"status_code": "FINISHED"})
        rs.add(responses.POST, f"{GF}/1789/media_publish", json={"id": "M2"})
        rs.add(responses.GET, re.compile(GF.replace(".", r"\.") + r"/M2\?.*"), json={"permalink": "https://instagram.com/reel/Y"})
        assert instagram.publish_reel(b"12345", "c", public_url_fn=lambda b: hosted.append("x")) == ("M2", "https://instagram.com/reel/Y")
    assert hosted == []
    os.environ["IG_LOGIN"] = "instagram"

    # token refresh: new token is stored as the repo secret
    from src import refresh_token as RT
    stored = {}
    RT.store_secret = lambda n, v: stored.update({n: v})
    os.environ["GH_PAT"] = "PAT"
    with responses.RequestsMock() as rs:
        rs.add(responses.GET, re.compile(r"https://graph\.instagram\.com/refresh_access_token\?.*"),
               json={"access_token": "IGT2", "token_type": "bearer", "expires_in": 5184000})
        RT.main()
    assert stored == {"IG_ACCESS_TOKEN": "IGT2"}, stored
    print("instagram login / facebook login / token refresh ok")

    s = json.load(open(S.PATH))
    assert s["pending"] is None and s["published"][0]["permalink"] == "https://instagram.com/reel/X", s
    assert s["tg_offset"] == 102
    assert S.next_topic(s)[1]["id"] == "dunyanin-en-yuksek-10-dagi"
    print("approve ok →", s["published"][0])

    # waiting mode (daily job): nothing at first, then a ❌ arrives while long polling -> handled, loop exits
    s["pending"] = {"key": "K2", "topic_id": "x", "file_id": "F", "message_id": 5, "caption": "c"}
    S.save(s)
    os.environ["WAIT_SECONDS"] = "120"
    with responses.RequestsMock(assert_all_requests_are_fired=True) as rs:
        rs.add(responses.POST, f"{TG}/getUpdates", json={"ok": True, "result": []})
        rs.add(responses.POST, f"{TG}/getUpdates", json={"ok": True, "result": [
            {"update_id": 200, "callback_query": {"id": "cb9", "from": {"id": 42}, "data": "no|K2", "message": {"chat": {"id": 42}}}}]})
        rs.add(responses.POST, f"{TG}/answerCallbackQuery", json={"ok": True, "result": True})
        rs.add(responses.POST, f"{TG}/editMessageReplyMarkup", json={"ok": True, "result": True})
        rs.add(responses.POST, f"{TG}/sendMessage", json={"ok": True, "result": {"message_id": 10}})
        approve.main()
        polls = [c.request.body for c in rs.calls if c.request.url.endswith("getUpdates")]
        assert "timeout=0" in polls[0] and "timeout=50" in polls[1], polls
    s = json.load(open(S.PATH))
    assert s["pending"] is None and s["rejected"][-1]["id"] == "x" and s["tg_offset"] == 201, s
    os.environ["WAIT_SECONDS"] = "0"
    print("wait mode ok")
    shutil.rmtree(tmp)


def test_no_spoilers():
    """The #1 answer may appear only in the #1 scene: never in the caption, hashtags, hook or earlier scenes."""
    import glob
    from src.spoilers import find_spoilers
    bad = {p: find_spoilers(json.load(open(p, encoding="utf-8"))) for p in glob.glob(os.path.join(S.ROOT, "topics", "*.json"))}
    bad = {p: v for p, v in bad.items() if v}
    assert not bad, bad
    # and the caption guard strips a leak even if a topic slips through
    from src.spoilers import safe_caption
    t = json.load(open(os.path.join(S.ROOT, "topics", "008-dunyanin-en-buyuk-10-ulkesi.json"), encoding="utf-8"))
    t["aciklama"] = "Rusya tek başına Türkiye'nin 22 katı!"; t["etiketler"] = ["#rusya", "#ülkeler"]
    c = safe_caption(t)
    assert "rusya" not in c.lower() and "#ülkeler" in c, c
    print("spoiler check ok")


def test_ozel():
    """Claude's bespoke video is used when it passes the checks; otherwise the template renders."""
    import subprocess
    from src import daily
    tmp = tempfile.mkdtemp(); S.PATH = os.path.join(tmp, "state.json")
    os.environ.update(TELEGRAM_BOT_TOKEN="TEST", TELEGRAM_CHAT_ID="42"); os.environ.pop("PEXELS_API_KEY", None)
    good = os.path.join(tmp, "ozel.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=navy:s=1080x1920:r=30:d=20",
                    "-f", "lavfi", "-i", "sine=f=440:d=20", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", good], check=True)
    assert daily.check_video(good) is None
    bad = os.path.join(tmp, "bad.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=navy:s=720x1280:r=30:d=5",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", bad], check=True)
    assert daily.check_video(bad)
    real_render, real_ozel = daily.render, daily.ozel_video
    msgs = []
    def fake_render(path, work, **k):
        shutil.copy(good, os.path.join(work, "video.mp4")); msgs.append("template"); return "okyanus"
    def no_render(*a, **k):
        raise AssertionError("template must not render when the bespoke video is fine")
    try:
        with responses.RequestsMock(assert_all_requests_are_fired=False) as rs:
            def send_video(req):
                msgs.append(re.search(rb'name="caption"\r\n\r\n(.*?)\r\n--', req.body, re.S).group(1).decode())
                return (200, {}, json.dumps({"ok": True, "result": {"message_id": 7, "video": {"file_id": "F"}}}))
            rs.add_callback(responses.POST, f"{TG}/sendVideo", callback=send_video)
            rs.add(responses.POST, f"{TG}/sendMessage", json={"ok": True, "result": {"message_id": 8}})
            os.environ["OZEL_REF"] = "ozel"
            # 1) bespoke video OK -> sent as is
            daily.render = no_render
            def ok(ref, topic, work):
                p = os.path.join(work, "video.mp4"); shutil.copy(good, p); return p, None
            daily.ozel_video = ok
            daily.main()
            assert "özel tasarım" in msgs[-1], msgs[-1]
            # 2) bespoke video unusable -> template, with a note
            s = json.load(open(S.PATH)); s["pending"] = None; s["last_daily"] = None; json.dump(s, open(S.PATH, "w"))
            daily.render = fake_render
            daily.ozel_video = lambda ref, topic, work: (None, "süre uygun değil (5 sn)")
            daily.main()
            assert msgs[-2] == "template" and "🔁 Özel video kullanılamadı" in msgs[-1], msgs[-2:]
        # 3) GitHub renders a bespoke script: good script -> video, wrong topic / crash -> reason
        tid = json.load(open(S.next_topic(S.load())[0]))["id"]
        sdir = os.path.join(daily.ROOT, "bespoke", "gunluk"); os.makedirs(sdir, exist_ok=True)
        okp = os.path.join(sdir, f"00000000_{tid}.py"); badp = os.path.join(sdir, f"00000001_{tid}.py")
        open(okp, "w").write(f"import sys,os,shutil; os.makedirs(sys.argv[1],exist_ok=True); shutil.copy({good!r}, os.path.join(sys.argv[1],'video.mp4'))\n")
        open(badp, "w").write("raise SystemExit('boom')\n")
        w = tempfile.mkdtemp()
        try:
            topic = json.load(open(S.next_topic(S.load())[0]))
            pth, why = daily.ozel_betik(f"bespoke/gunluk/00000000_{tid}.py", topic, w)
            assert why is None and pth == os.path.join(w, "video.mp4") and os.path.exists(pth), (pth, why)
            assert daily.ozel_betik(f"bespoke/gunluk/00000001_{tid}.py", topic, w)[1]
            assert "başka konu" in daily.ozel_betik("bespoke/gunluk/20261207_afrikanin-en-yuksek-5-dagi.py", topic, w)[1] or tid == "afrikanin-en-yuksek-5-dagi"
            assert daily.ozel_betik("../etc/passwd", topic, w)[1]
        finally:
            os.unlink(okp); os.unlink(badp); shutil.rmtree(w)
    finally:
        daily.render, daily.ozel_video = real_render, real_ozel
        os.environ.pop("OZEL_REF", None); shutil.rmtree(tmp)
    print("ozel video ok")


def test_approve_survives_connection_drop():
    """A dropped Telegram connection while waiting for the button must not end the wait."""
    from src import approve
    from src.telegram import Telegram
    tmp = tempfile.mkdtemp(); S.PATH = os.path.join(tmp, "state.json")
    s = S.load(); s["pending"] = {"key": "20990101", "topic_id": "x", "file_id": "F", "message_id": 1}; S.save(s)
    os.environ.update(TELEGRAM_BOT_TOKEN="TEST", TELEGRAM_CHAT_ID="42", WAIT_SECONDS="8")
    calls = []
    real = Telegram.get_updates
    def flaky(self, offset, wait=0):
        calls.append(wait)
        if len(calls) == 2:
            raise ConnectionError("Connection reset by peer")
        return []
    Telegram.get_updates = flaky
    try:
        approve.main()
    finally:
        Telegram.get_updates = real; os.environ.pop("WAIT_SECONDS", None); shutil.rmtree(tmp)
    assert len(calls) >= 3, calls       # kept listening after the error
    print("approve survives connection drop ok")


def test_youtube():
    """✅ publishes to Instagram and YouTube Shorts; a YouTube failure gets its own retry button,
    an Instagram failure puts ✅ back without uploading to YouTube twice."""
    from src import approve, youtube
    # 1) the upload itself (token -> resumable session -> PUT)
    os.environ.update(YT_CLIENT_ID="cid", YT_CLIENT_SECRET="sec", YT_REFRESH_TOKEN="rt")
    f = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False); f.write(b"\x00" * 100); f.close()
    with responses.RequestsMock(assert_all_requests_are_fired=True) as rs:
        rs.add(responses.POST, youtube.TOKEN_URL, json={"access_token": "AT"},
               match=[responses.matchers.urlencoded_params_matcher({"client_id": "cid", "client_secret": "sec",
                      "refresh_token": "rt", "grant_type": "refresh_token"})])
        rs.add(responses.POST, re.compile(re.escape(youtube.UPLOAD_URL) + r"\?uploadType=resumable.*"),
               headers={"Location": "https://upload.example/session1"},
               match=[responses.matchers.header_matcher({"Authorization": "Bearer AT", "X-Upload-Content-Length": "100"}, strict_match=False)])
        rs.add(responses.PUT, "https://upload.example/session1", json={"id": "VID1"})
        assert youtube.upload(f.name, "Başlık #Shorts", "açıklama", ["#bilgi"]) == ("VID1", "https://youtube.com/shorts/VID1")
        meta = json.loads(rs.calls[1].request.body)
        assert meta["status"]["privacyStatus"] == "public" and meta["snippet"]["tags"] == ["bilgi"], meta
    os.unlink(f.name)
    t = youtube.title_from_caption("Dünyanın en derin 5 gölü 🌊 1 numara dünyadaki tatlı suyun beşte birini tutuyor! Sence?", "x")
    assert t == "Dünyanın en derin 5 gölü #Shorts", t
    assert len(youtube.title_from_caption("a " * 120, "x")) <= 100

    # 2) the approval flow
    class TG:
        chat_id = "42"
        def __init__(self): self.msgs, self.kbs = [], []
        def answer_callback(self, *a): pass
        def clear_buttons(self, *a): pass
        def send_video_buttons(self, *a): self.msgs.append("BUTTONS_BACK")
        def download(self, fid): return b"video"
        def send_message(self, text, **kw):
            self.msgs.append(text)
            if "reply_markup" in kw: self.kbs.append(json.loads(kw["reply_markup"]))
    real = (approve.publish_reel, approve.hosting.publish, approve.hosting.cleanup, youtube.upload)
    approve.hosting.cleanup = lambda: None
    approve.hosting.publish = lambda b, n: "u"
    def cb(data, uid=1):
        return {"update_id": uid, "callback_query": {"id": "c", "from": {"id": 42}, "data": data, "message": {"chat": {"id": 42}}}}
    pend = lambda: {"key": "K", "topic_id": "turkiyenin-en-buyuk-10-golu", "file_id": "F", "message_id": 3,
                    "caption": "Türkiye'nin en büyük 10 gölü 🤔 Sence 1 numara hangisi?"}
    try:
        # both work
        approve.publish_reel = lambda v, c, public_url_fn: ("M1", "https://instagram.com/reel/A")
        ups = []
        youtube.upload = lambda path, title, desc, tags=(): (ups.append(title), ("Y1", "https://youtube.com/shorts/Y1"))[1]
        st = {"pending": pend(), "published": [], "rejected": []}; tg = TG()
        approve.handle(tg, st, cb("ok|K"))
        assert st["pending"] is None and st["published"][0]["youtube"].endswith("Y1"), st
        assert ups == ["Türkiye'nin en büyük 10 gölü #Shorts"], ups
        assert "YouTube Shorts" in tg.msgs[-1]
        # YouTube fails -> Instagram still done, retry button, retry works
        youtube.upload = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("quota"))
        st = {"pending": pend(), "published": [], "rejected": []}; tg = TG()
        approve.handle(tg, st, cb("ok|K"))
        assert st["pending"] is None and "youtube" not in st["published"][0] and st["yt_retry"]["key"] == "K"
        assert tg.kbs and tg.kbs[-1]["inline_keyboard"][0][0]["callback_data"] == "yt|K"
        youtube.upload = lambda *a, **k: ("Y2", "https://youtube.com/shorts/Y2")
        approve.handle(tg, st, cb("yt|K", 2))
        assert st["published"][0]["youtube"].endswith("Y2") and st["yt_retry"] is None, st
        # Instagram fails, YouTube ok -> buttons back; second ✅ must not upload to YouTube again
        approve.publish_reel = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("ig down"))
        ups.clear()
        youtube.upload = lambda path, title, desc, tags=(): (ups.append(1), ("Y3", "https://youtube.com/shorts/Y3"))[1]
        st = {"pending": pend(), "published": [], "rejected": []}; tg = TG()
        approve.handle(tg, st, cb("ok|K"))
        assert st["pending"] and st["pending"]["youtube"].endswith("Y3") and "BUTTONS_BACK" in tg.msgs
        approve.publish_reel = lambda v, c, public_url_fn: ("M4", "https://instagram.com/reel/D")
        approve.handle(tg, st, cb("ok|K", 2))
        assert ups == [1] and st["published"][0]["youtube"].endswith("Y3") and st["published"][0]["ig_media_id"] == "M4", st
        # YouTube not configured -> Instagram only
        for k_ in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"): os.environ.pop(k_)
        st = {"pending": pend(), "published": [], "rejected": []}; tg = TG()
        approve.handle(tg, st, cb("ok|K"))
        assert "youtube" not in st["published"][0] and "YouTube" not in " ".join(tg.msgs)
    finally:
        approve.publish_reel, approve.hosting.publish, approve.hosting.cleanup, youtube.upload = real
        for k_ in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"): os.environ.pop(k_, None)
    print("youtube ok")


if __name__ == "__main__":
    test_no_spoilers()
    test_youtube()
    test_approve_survives_connection_drop()
    test_ozel()
    run()

def test_pipeline():
    run()
