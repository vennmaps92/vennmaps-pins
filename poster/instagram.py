"""Instagram Reels (ig/) and carousels (igc/), straight to Meta's own free API.

Each run looks a little over 3 hours ahead, prepares the next post about 12 minutes
early, waits for its exact minute, publishes, and logs it. Runs start every 3 hours.
Pause: add ig/PAUSE or igc/PAUSE. Dry run: uploads the next reel and carousel to
Instagram and checks they process, but publishes nothing.
"""
import datetime
import os
import sys
import time
import urllib.parse

import common as c

IG_USER = "17841414536676971"  # @vennmaps
API = "https://graph.facebook.com/v23.0/"
TOKEN = os.environ.get("IG_TOKEN", "").strip()
FOLDERS = ("ig", "igc")
AHEAD_H = 3.25       # a run starts every 3 h; look slightly past the next one
LEAD_MIN = 12        # start preparing this long before the slot
RUN_LIMIT_MIN = 215  # the job itself is stopped at 240
MAX_OVERDUE = 2      # catch up gently after an outage


def call(method, path, **params):
    q = urllib.parse.urlencode({**params, "access_token": TOKEN})
    url = API + path + ("?" + q if method == "GET" else "")
    return c.http(method, url, None if method == "GET" else q.encode())[1]


def err(resp):
    e = resp.get("error") if isinstance(resp, dict) else None
    text = (e.get("message") if isinstance(e, dict) else None) or str(resp)
    return text.replace(TOKEN, "***")[:400] if TOKEN else text[:400]


def wait_ready(cid):
    s = {}
    for _ in range(60):  # up to 10 minutes
        s = call("GET", cid, fields="status_code,status")
        if s.get("status_code") == "FINISHED":
            return None
        if s.get("status_code") in ("ERROR", "EXPIRED"):
            return str(s.get("status") or s.get("status_code"))[:400]
        time.sleep(10)
    return "processing timed out"


def prepare(folder, item):
    """Upload the post to Instagram without publishing. Returns (container id, error)."""
    if folder == "ig":
        r = call("POST", IG_USER + "/media", media_type="REELS", share_to_feed="true",
                 video_url=c.RAW + "v/" + urllib.parse.quote(item["video"]), caption=item["caption"])
    elif len(item["images"]) == 1:  # a single picture (the "Four colors" posts); a carousel needs two or more
        r = call("POST", IG_USER + "/media", image_url=c.RAW + "c/" + urllib.parse.quote(item["images"][0]),
                 caption=item["caption"])
    else:
        kids = []
        for img in item["images"]:
            k = call("POST", IG_USER + "/media", is_carousel_item="true",
                     image_url=c.RAW + "c/" + urllib.parse.quote(img))
            if "id" not in k:
                return None, f"{img}: {err(k)}"
            kids.append(k["id"])
        for k in kids:
            bad = wait_ready(k)
            if bad:
                return None, bad
        r = call("POST", IG_USER + "/media", media_type="CAROUSEL", children=",".join(kids),
                 caption=item["caption"])
    if "id" not in r:
        return None, err(r)
    bad = wait_ready(r["id"])
    return (None, bad) if bad else (r["id"], None)


def norm(s):
    return " ".join((s or "").split())[:150]


def already_live(item):
    """The live post, if this caption already went out in the last 36 h.
    Returns (post or None, whether Instagram answered)."""
    r = call("GET", IG_USER + "/media", fields="id,caption,permalink,timestamp", limit="25")
    if "data" not in r:
        return None, False
    since = c.utcnow() - datetime.timedelta(hours=36)
    for m in r["data"]:
        t = datetime.datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z")
        if t >= since and norm(m.get("caption")) == norm(item["caption"]):
            return m, True
    return None, True


def sleep_until(t):
    s = (t - c.utcnow()).total_seconds()
    if s > 0:
        time.sleep(s)


def publish(folder, item):
    """Returns the log record for this item."""
    live, ok = already_live(item)
    if not live:
        if not ok:
            return {"status": "error", "last_error": "could not check Instagram for an existing copy"}
        cid, bad = prepare(folder, item)
        if not cid:
            return {"status": "error", "last_error": bad}
        sleep_until(c.when(item))
        if c.paused(folder):
            return None
        r = call("POST", IG_USER + "/media_publish", creation_id=cid)
        if "id" in r:
            link = call("GET", r["id"], fields="permalink").get("permalink", "")
            live = {"id": r["id"], "permalink": link}
        else:  # the reply can fail even though the post went out
            time.sleep(45)
            live, ok = already_live(item)
            if not live:
                return {"status": "error", "last_error": err(r)}
    return {"status": "posted", "via": "meta", "media_id": live["id"], "url": live.get("permalink", ""),
            "permalink": live.get("permalink", ""), "posted_utc": c.stamp()}


def next_item(ahead_h):
    todo = []
    for f in FOLDERS:
        if not c.paused(f):
            todo += [(c.when(i), f, i) for i in c.open_items(f, c.load(f, "posted.json", {}), ahead_h)]
    return min(todo, key=lambda t: t[0]) if todo else None


def dry_run():
    bad = False
    for f in FOLDERS:
        items = c.open_items(f, c.load(f, "posted.json", {}), 24 * 14)
        if not items:
            print(f"{f}: nothing upcoming")
            continue
        cid, e = prepare(f, items[0])
        print(f"DRY RUN {f} {items[0]['key']}: {'ready to publish' if cid else 'FAILED ' + e}")
        bad = bad or not cid
    print("Copy check:", "OK" if already_live({"caption": "none"})[1] else "FAILED")
    sys.exit(1 if bad else 0)


def main():
    if not TOKEN:
        sys.exit("IG_TOKEN secret is missing")
    me = call("GET", IG_USER, fields="username")
    if "username" not in me:
        sys.exit("Instagram token problem: " + err(me))
    print("Instagram: @" + me["username"])
    if c.DRY:
        dry_run()
    started, overdue, failed = c.utcnow(), 0, set()
    while True:
        c.pull()
        run_min = (c.utcnow() - started).total_seconds() / 60
        ahead = min(AHEAD_H, (RUN_LIMIT_MIN - run_min) / 60)
        nxt = next_item(ahead) if ahead > 0 else None
        if not nxt:
            print(f"Nothing more in this window ({c.stamp()})")
            break
        t, folder, item = nxt
        if t - c.utcnow() > datetime.timedelta(minutes=LEAD_MIN):
            print(f"Next: {folder} {item['key']} at {item['when_local']} Denver")
            sleep_until(t - datetime.timedelta(minutes=LEAD_MIN))
            continue  # re-read the schedule and PAUSE files after the wait
        if c.utcnow() - t > datetime.timedelta(hours=1):
            overdue += 1
            if overdue > MAX_OVERDUE:
                print("Leaving older missed posts for the next run")
                break
        rec = publish(folder, item)
        if rec is None:
            print(f"{folder} was paused while waiting")
            continue
        posted = c.load(folder, "posted.json", {})
        if rec["status"] == "error":
            rec["tries"] = posted.get(item["key"], {}).get("tries", 0) + 1
            failed.add(item["key"])
            print(f"FAILED {item['key']}: {rec['last_error']}")
        else:
            failed.discard(item["key"])
            print(f"POSTED {item['key']} {rec['url']}")
        posted[item["key"]] = rec
        c.save_posted(folder, posted)
        if not c.push_logs(FOLDERS):
            sys.exit(1)
        if rec["status"] == "error":
            time.sleep(120)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
