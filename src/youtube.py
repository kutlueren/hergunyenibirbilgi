"""YouTube Shorts upload (YouTube Data API v3, OAuth refresh token).

Secrets: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN (scope youtube.upload).
Optional variable YT_PRIVACY: public (default) | unlisted | private.
A vertical video up to 3 minutes is shown as a Short automatically; "#Shorts" in the title helps.
"""
import json, os, re

import requests

TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"


def configured():
    return all(os.environ.get(k, "").strip() for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))


def access_token():
    r = requests.post(TOKEN_URL, data={
        "client_id": os.environ["YT_CLIENT_ID"].strip(), "client_secret": os.environ["YT_CLIENT_SECRET"].strip(),
        "refresh_token": os.environ["YT_REFRESH_TOKEN"].strip(), "grant_type": "refresh_token"}, timeout=60)
    if r.status_code != 200:
        hint = " (yenileme anahtarı süresi dolmuş/iptal edilmiş olabilir; uygulama 'In production' mı?)" if "invalid_grant" in r.text else ""
        raise RuntimeError(f"Google token alınamadı: {r.status_code} {r.text[:200]}{hint}")
    return r.json()["access_token"]


_EMOJI = re.compile(r"[\U0001F000-\U0001FAFF☀-➿️]")


def title_from_caption(caption, fallback):
    """First sentence of the (already spoiler-free) caption, without emoji, <= 100 chars incl. #Shorts."""
    first = re.split(r"[!?\n]|  ", _EMOJI.sub(" ", caption or ""), maxsplit=1)[0]
    first = re.sub(r"\s+", " ", first).strip(" .,-") or fallback
    tail = " #Shorts"
    if len(first) + len(tail) > 100:
        first = first[:100 - len(tail) - 1].rsplit(" ", 1)[0] + "…"
    return first + tail


def upload(path, title, description, tags=(), privacy=None):
    """Resumable upload. Returns (video_id, url)."""
    tok = access_token()
    privacy = (privacy or os.environ.get("YT_PRIVACY") or "public").strip()
    meta = {
        "snippet": {"title": title[:100], "description": description[:4900], "categoryId": "27",   # Education
                    "tags": [t.lstrip("#") for t in tags][:15], "defaultLanguage": "tr", "defaultAudioLanguage": "tr"},
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False, "embeddable": True},
    }
    size = os.path.getsize(path)
    r = requests.post(f"{UPLOAD_URL}?uploadType=resumable&part=snippet,status",
                      headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json; charset=UTF-8",
                               "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)},
                      data=json.dumps(meta), timeout=60)
    if r.status_code != 200 or "Location" not in r.headers:
        raise RuntimeError(f"YouTube yükleme başlatılamadı: {r.status_code} {r.text[:300]}")
    with open(path, "rb") as f:
        r2 = requests.put(r.headers["Location"], data=f,
                          headers={"Authorization": f"Bearer {tok}", "Content-Type": "video/mp4", "Content-Length": str(size)},
                          timeout=900)
    if r2.status_code not in (200, 201):
        raise RuntimeError(f"YouTube yükleme başarısız: {r2.status_code} {r2.text[:300]}")
    vid = r2.json()["id"]
    return vid, f"https://youtube.com/shorts/{vid}"
