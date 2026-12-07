"""Hands Claude's bespoke video to the daily pipeline, or falls back to the template.

  python3 bespoke/gonder.py video.mp4 <topic_id>   # push to branch `ozel` and start daily.yml with it
  python3 bespoke/gonder.py --betik bespoke/gunluk/X.py <topic_id>   # GitHub renders the (pushed) script
  python3 bespoke/gonder.py --sablon               # start daily.yml with the template renderer
  ... --zorla                                       # (test only) send even if today's video already went out

Refuses to start anything if today's video was already sent or a pipeline run is active,
so a late bespoke run can never produce a second video on the same day."""
import datetime as dt, json, os, subprocess, sys, tempfile
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.environ.get("REPO", "kutlueren/hergunyenibirbilgi")
BRANCH = "ozel"
sys.path.insert(0, ROOT)


def sh(*a, **k):
    return subprocess.run(a, check=True, capture_output=True, text=True, **k).stdout


FORCE = "--zorla" in sys.argv
if FORCE:
    sys.argv.remove("--zorla")


def guard():
    # read the live state from GitHub (the local checkout may be stale or have uncommitted work)
    import base64
    st = json.loads(base64.b64decode(sh("gh", "api", f"repos/{REPO}/contents/state/state.json?ref=main", "--jq", ".content")))
    today = dt.datetime.now(ZoneInfo("Europe/Berlin")).strftime("%Y%m%d")
    if st.get("last_daily") == today and not FORCE:
        sys.exit("Bugünün videosu zaten gönderilmiş; hiçbir şey tetiklenmedi.")
    runs = json.loads(sh("gh", "run", "list", "-R", REPO, "-L", "10", "--json", "status,workflowName"))
    if any(r["status"] in ("queued", "in_progress", "waiting", "pending") and r["workflowName"] in ("Günlük video", "Onay kontrolü") for r in runs):
        sys.exit("Şu an çalışan bir akış var; hiçbir şey tetiklenmedi.")
    return st


def main():
    if sys.argv[1:] == ["--sablon"]:
        guard()
        sh("gh", "workflow", "run", "daily.yml", "-R", REPO, "--ref", "main")
        print("Şablon video tetiklendi."); return
    if sys.argv[1] == "--betik":
        script, topic_id = sys.argv[2], sys.argv[3]
        from src import state as S
        st = guard()
        _, nxt = S.next_topic(st)
        if not nxt or nxt["id"] != topic_id or topic_id not in os.path.basename(script):
            sys.exit(f"Sıradaki konu {nxt and nxt['id']}, betik {script}  ->  --sablon ile şablona düş.")
        try:   # the script must already be on main, GitHub renders that copy
            sh("gh", "api", f"repos/{REPO}/contents/{script}?ref=main", "--jq", ".sha")
        except subprocess.CalledProcessError:
            sys.exit(f"{script} main dalında yok: önce commit edip pushla.")
        sh("gh", "workflow", "run", "daily.yml", "-R", REPO, "--ref", "main", "-f", f"ozel_betik={script}")
        print(f"Özel video betiği ({topic_id}) GitHub'a verildi; render edip Telegram'a gönderecek."); return
    video, topic_id = sys.argv[1], sys.argv[2]
    from src.daily import check_video
    from src import state as S
    why = check_video(video)
    if why:
        sys.exit(f"Video kontrolden geçmedi: {why}  ->  --sablon ile şablona düş.")
    st = guard()
    _, nxt = S.next_topic(st)
    if not nxt or nxt["id"] != topic_id:
        sys.exit(f"Sıradaki konu {nxt and nxt['id']}, video {topic_id} için  ->  --sablon ile şablona düş.")
    remote = sh("git", "-C", ROOT, "remote", "get-url", "origin").strip()
    with tempfile.TemporaryDirectory() as d:
        sh("git", "init", "-q", "-b", BRANCH, cwd=d)
        sh("cp", video, os.path.join(d, "video.mp4"))
        json.dump({"topic_id": topic_id, "created": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")},
                  open(os.path.join(d, "meta.json"), "w"))
        sh("git", "add", ".", cwd=d)
        sh("git", "-c", "user.name=Claude", "-c", "user.email=noreply@anthropic.com", "commit", "-q", "-m", f"özel video: {topic_id}", cwd=d)
        sh("git", "push", "-q", "-f", remote, f"{BRANCH}:{BRANCH}", cwd=d)
    sh("gh", "workflow", "run", "daily.yml", "-R", REPO, "--ref", "main", "-f", f"ozel_ref={BRANCH}")
    print(f"Özel video ({topic_id}) gönderildi, günlük akış başlatıldı.")


if __name__ == "__main__":
    main()
