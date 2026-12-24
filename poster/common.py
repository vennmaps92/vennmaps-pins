"""Shared helpers for the VennMaps poster (schedules, logs, HTTP, git)."""
import datetime
import json
import os
import subprocess
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "https://raw.githubusercontent.com/vennmaps92/vennmaps-pins/reels/"
LATE_LIMIT_H = 12   # never post anything more than this late
MAX_TRIES = 3
DRY = os.environ.get("DRY_RUN", "false").lower() == "true"


def utcnow():
    return datetime.datetime.now(datetime.timezone.utc)


def when(item):
    return datetime.datetime.strptime(item["when_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def stamp(t=None):
    return (t or utcnow()).strftime("%Y-%m-%dT%H:%M:%SZ")


def load(folder, name, default):
    p = os.path.join(ROOT, folder, name)
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save_posted(folder, posted):
    p = os.path.join(ROOT, folder, "posted.json")
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(posted, f, indent=1, ensure_ascii=False)
    os.replace(p + ".tmp", p)


def paused(folder):
    return os.path.exists(os.path.join(ROOT, folder, "PAUSE"))


def open_items(folder, posted, ahead_h):
    """Schedule rows still to go out, from 12 h late to ahead_h early, oldest first."""
    now = utcnow()
    lo, hi = now - datetime.timedelta(hours=LATE_LIMIT_H), now + datetime.timedelta(hours=ahead_h)
    out = []
    for i in load(folder, "schedule.json", []):
        rec = posted.get(i["key"])
        if rec and not (rec.get("status") == "error" and rec.get("tries", 0) < MAX_TRIES):
            continue
        if lo <= when(i) <= hi:
            out.append(i)
    return sorted(out, key=lambda i: i["when_utc"])


def http(method, url, body=None, headers=None, timeout=90):
    """Returns (status, json). Status 0 means no answer: the request may or may not have worked."""
    req = urllib.request.Request(url, data=body, method=method,
                                 headers={"User-Agent": "vennmaps-poster", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.load(e)
        except Exception:
            return e.code, {"error": {"message": f"HTTP {e.code}"}}
    except Exception as e:  # timeout, dropped connection, unreadable reply
        return 0, {"error": {"message": f"no answer ({type(e).__name__})"}}


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def pull():
    git("pull", "--rebase", "-q")


def push_logs(folders):
    """Commit the posted logs straight away, so a later crash can't cause a double post."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return True
    git("config", "user.name", "vennmaps-bot")
    git("config", "user.email", "vennmaps-bot@users.noreply.github.com")
    git("add", *[f"{f}/posted.json" for f in folders])
    if git("diff", "--cached", "--quiet").returncode:
        git("commit", "-q", "-m", "Update posted logs")
    for _ in range(4):
        pull()
        if git("push", "-q").returncode == 0:
            return True
    print("WARNING: could not push the posted log")
    return False
