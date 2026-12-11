import json, os
import requests


class Telegram:
    def __init__(self, token=None, chat_id=None):
        self.token = (token or os.environ["TELEGRAM_BOT_TOKEN"]).strip()
        self.chat_id = str(chat_id or os.environ["TELEGRAM_CHAT_ID"]).strip()
        self.base = f"https://api.telegram.org/bot{self.token}"

    def _call(self, method, files=None, http_timeout=60, **params):
        # http_timeout = requests timeout; Telegram's own "timeout" parameter (long polling) stays in params
        # a dropped connection (e.g. "Connection reset by peer" during the TLS handshake) means the
        # request never reached Telegram, so it is safe to try again; timeouts are not retried
        # (the upload may have gone through and a retry would send the video twice)
        import time
        for attempt in range(4):
            try:
                for f in (files or {}).values():
                    fh = f[1] if isinstance(f, tuple) else f
                    if hasattr(fh, "seek"): fh.seek(0)
                r = requests.post(f"{self.base}/{method}", data=params, files=files, timeout=http_timeout)
                break
            except requests.exceptions.ConnectionError as e:
                if isinstance(e, requests.exceptions.Timeout) or attempt == 3:
                    raise
                print(f"telegram {method}: bağlantı koptu ({e.__class__.__name__}), {5 * (attempt + 1)} sn sonra tekrar", flush=True)
                time.sleep(5 * (attempt + 1))
        j = r.json()
        if not j.get("ok"):
            raise RuntimeError(f"telegram {method}: {j}")
        return j["result"]

    def send_message(self, text, **kw):
        return self._call("sendMessage", chat_id=self.chat_id, text=text[:4096], **kw)

    @staticmethod
    def _kb(key):
        return {"inline_keyboard": [[{"text": "✅ Paylaş", "callback_data": f"ok|{key}"},
                                     {"text": "❌ Reddet", "callback_data": f"no|{key}"}]]}

    def send_video_buttons(self, message_id, key):
        try:
            self._call("editMessageReplyMarkup", chat_id=self.chat_id, message_id=message_id,
                       reply_markup=json.dumps(self._kb(key)))
        except Exception:
            pass

    @staticmethod
    def _video_meta(path):
        """width/height/duration + a portrait thumbnail, so Telegram's preview has the right shape."""
        import subprocess, tempfile
        meta, thumb = {}, None
        try:
            out = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                             "stream=width,height:format=duration", "-of", "json", path],
                                            check=True, capture_output=True, timeout=60).stdout)
            st = out["streams"][0]
            meta = {"width": st["width"], "height": st["height"], "duration": int(round(float(out["format"]["duration"])))}
            thumb = tempfile.mktemp(suffix=".jpg")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1.5", "-i", path, "-frames:v", "1",
                            "-vf", "scale=320:-2", "-q:v", "4", thumb], check=True, capture_output=True, timeout=60)
        except Exception as e:
            print("video meta:", e)
            thumb = None
        return meta, thumb

    def send_video_for_approval(self, path, caption, key):
        kb = self._kb(key)
        meta, thumb = self._video_meta(path)
        with open(path, "rb") as f:
            files = {"video": ("video.mp4", f, "video/mp4")}
            th = open(thumb, "rb") if thumb else None
            if th:
                files["thumbnail"] = ("thumb.jpg", th, "image/jpeg")
            try:
                return self._call("sendVideo", files=files, http_timeout=300,
                                  chat_id=self.chat_id, caption=caption[:1024], supports_streaming="true",
                                  reply_markup=json.dumps(kb), **meta)
            finally:
                if th:
                    th.close(); os.unlink(thumb)

    def get_updates(self, offset, wait=0):
        """wait > 0: Telegram long polling, returns as soon as an update arrives (max `wait` s)."""
        return self._call("getUpdates", http_timeout=wait + 30, offset=offset, timeout=wait,
                          allowed_updates=json.dumps(["callback_query", "message"]))

    def webhook_info(self):
        return self._call("getWebhookInfo")

    def answer_callback(self, cb_id, text=""):
        try:
            self._call("answerCallbackQuery", callback_query_id=cb_id, text=text)
        except Exception:
            pass  # callbacks older than ~15 min can no longer be answered; harmless

    def clear_buttons(self, message_id):
        try:
            self._call("editMessageReplyMarkup", chat_id=self.chat_id, message_id=message_id,
                       reply_markup=json.dumps({"inline_keyboard": []}))
        except Exception:
            pass

    def download(self, file_id):
        f = self._call("getFile", file_id=file_id)
        r = requests.get(f"https://api.telegram.org/file/bot{self.token}/{f['file_path']}", timeout=300)
        r.raise_for_status()
        return r.content
