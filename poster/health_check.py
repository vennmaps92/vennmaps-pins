"""Posting health check: runs at the end of every poster run (about every 3 hours).

Looks at the last 30 hours of every platform's schedule and posted log, and at the
next 12 hours of TikTok / YouTube. If a post never went out (or Buffer never queued
an upcoming one), it opens a GitHub issue that @-mentions the owner, so GitHub emails
and pushes the alert. When everything has caught up, it closes the issue again.
Replaces the old Claude "daily posting check" and "poster kick" scheduled tasks.
"""
import datetime
import json
import os
import sys

import common as c

REPO = os.environ.get("GITHUB_REPOSITORY", "vennmaps92/vennmaps-pins")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OWNER = "vennmaps92"
TITLE = "VennMaps posting problem"
OK = {"posted", "posted_by_pc", "skipped"}
NAMES = {"ig": "Instagram reel", "igc": "Instagram carousel", "tt": "TikTok", "yt": "YouTube Short"}


def pause_misses(now):
    """YouTube Shorts missed in the last 5 days because Buffer paused its free plan."""
    posted = c.load("yt", "posted.json", {})
    return sum(1 for i in c.load("yt", "schedule.json", [])
               if datetime.timedelta(minutes=30) <= now - c.when(i) <= datetime.timedelta(days=5)
               and posted.get(i["key"], {}).get("status") == "error" and posted[i["key"]].get("paused"))


def problems():
    now = c.utcnow()
    H = datetime.timedelta(hours=1)
    out = []
    # One or two missed Shorts in a Buffer pause are expected and stay quiet; three are worth an alert.
    if not c.paused("yt") and pause_misses(now) >= 3:
        out.append("YouTube Shorts: Buffer's free-plan pause has blocked at least 3 in the last 5 days")
    for f in ("ig", "igc", "tt", "yt"):
        if c.paused(f):
            continue
        posted = c.load(f, "posted.json", {})
        for i in c.load(f, "schedule.json", []):
            t = c.when(i)
            late = now - t
            rec = posted.get(i["key"])
            st = (rec or {}).get("status")
            what = f"{NAMES[f]} {i['when_local']} Denver, {i.get('state', '')} {i.get('series', '')} ({i['key']})"
            if datetime.timedelta(minutes=30) <= late <= 30 * H:
                if st in OK or (st == "error" and rec.get("paused")):
                    continue
                if rec is None and late > H:
                    out.append(f"{what}: never sent")
                elif st == "scheduled" and late > 4 * H:
                    out.append(f"{what}: Buffer still hasn't confirmed it went out")
                elif st == "error" and (rec.get("tries", 0) >= c.MAX_TRIES or late > 3 * H):
                    out.append(f"{what}: failed: {str(rec.get('last_error', ''))[:200]}")
            elif f in ("tt", "yt") and H <= -late <= 12 * H and rec is None:
                out.append(f"{what}: coming up but not queued in Buffer yet")
    return out


def gh(method, path, body=None):
    return c.http(method, "https://api.github.com/repos/" + REPO + path,
                  json.dumps(body).encode() if body is not None else None,
                  {"Authorization": "Bearer " + TOKEN, "Accept": "application/vnd.github+json",
                   "Content-Type": "application/json"})


def main():
    c.pull()
    found = problems()
    print("\n".join(found) if found else "All posts in the last 30 h went out; upcoming ones are queued.")
    if c.DRY or not TOKEN:
        return
    st, issues = gh("GET", "/issues?state=open&per_page=50")
    if st != 200:
        sys.exit(f"Could not read issues (HTTP {st})")
    issue = next((x for x in issues if x.get("title") == TITLE), None)
    run = f"https://github.com/{REPO}/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}"
    if found:
        sig = "<!-- " + " | ".join(sorted(p.split(": ")[0] for p in found)) + " -->"
        text = (f"@{OWNER} these posts need a look:\n\n" + "\n".join("- " + p for p in found) +
                f"\n\nRun: {run}\n\nThis issue closes itself once they've gone out.\n{sig}")
        if not issue:
            gh("POST", "/issues", {"title": TITLE, "body": text})
            print("Opened an alert issue")
        else:
            _, cm = gh("GET", f"/issues/{issue['number']}/comments?per_page=100")
            last = (cm[-1]["body"] if isinstance(cm, list) and cm else issue.get("body", ""))
            if sig not in last:
                gh("POST", f"/issues/{issue['number']}/comments", {"body": text})
                print("Added the new problems to the alert issue")
    elif issue:
        gh("POST", f"/issues/{issue['number']}/comments", {"body": "All caught up: every post went out. Closing."})
        gh("PATCH", f"/issues/{issue['number']}", {"state": "closed"})
        print("Closed the alert issue")


if __name__ == "__main__":
    main()
