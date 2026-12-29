"""TikTok (tt/) and YouTube Shorts (yt/) through Buffer's free plan.

usage: python poster/buffer_queue.py tt|yt
Hands each video to Buffer up to 24 h (YouTube 36 h) ahead with its exact time, then logs the live
link after it goes out.
Pause: add tt/PAUSE or yt/PAUSE. Dry run: checks the key and channel, posts nothing.
Buffer Free publishes only 1 YouTube Short per 24 h (Dec 2026), so YouTube gets one
a day (scripts/youtube_one_a_day.py). TikTok's cap there is 25 a day.
Buffer sometimes pauses YouTube for its whole free plan (first seen Dec 29 2026). That is not
our failure: the Short is marked "paused", no try is used up, the run stays green, and every
later run tries again until the Short's time has passed.
Buffer Free holds 10 waiting posts per channel; we keep at most 8.
"""
import datetime
import json
import os
import re
import sys
import time
import urllib.parse

import common as c

KEY = os.environ.get("BUFFER_API_KEY", "").strip()
GQL = "https://api.buffer.com"
UPLOAD = "https://uploads.buffer.com/uploads/url"
AHEAD_H = {"tt": 24, "yt": 36}
MAX_WAITING = 8
SERVICE = {"tt": "tiktok", "yt": "youtube"}

PAUSED = re.compile(r"not available on the free plan|(temporarily )?paused youtube|youtube[^.]*paused", re.I)

CREATE = """mutation($input: CreatePostInput!) { createPost(input: $input) { __typename
  ... on PostActionSuccess { post { id status dueAt } } ... on MutationError { message } } }"""
STATUS = "query($input: PostInput!) { post(input: $input) { id status externalLink error { message } } }"
WAITING = """query($input: PostsInput!) { posts(input: $input) { edges { node { id text dueAt } } } }"""
ASSETS = "query($input: AssetsInput!) { assets(input: $input) { edges { node { id status } } } }"


def post_json(url, body, timeout=120):
    return c.http("POST", url, json.dumps(body).encode(),
                  {"Authorization": "Bearer " + KEY, "Content-Type": "application/json"}, timeout)


def gql(query, **variables):
    """Returns (data, error text, answered)."""
    code, r = post_json(GQL, {"query": query, "variables": variables})
    if code == 0:
        return None, r["error"]["message"], False
    if code >= 400 or r.get("errors") or not r.get("data"):
        return None, f"HTTP {code} " + json.dumps(r.get("errors") or r)[:400], True
    return r["data"], None, True


def find_channel(service):
    data, e, _ = gql("{ account { organizations { id } } }")
    if e:
        sys.exit("Buffer key problem: " + e)
    for org in data["account"]["organizations"]:
        d, e, _ = gql("query($input: ChannelsInput!) { channels(input: $input) { id name service } }",
                      input={"organizationId": org["id"]})
        if e:
            sys.exit("Buffer channel list problem: " + e)
        hits = [x for x in d["channels"] if x["service"] == service]
        if len(hits) > 1:
            sys.exit(f"More than one {service} channel in Buffer; not guessing which to use")
        if hits:
            return org["id"], hits[0]
    return None, None


def upload(org, video):
    """Copy the video into Buffer now, so publishing can't fail on a slow download."""
    code, r = post_json(UPLOAD, {"url": c.RAW + "v/" + urllib.parse.quote(video),
                                 "metadata": {"filename": video, "organizationId": org}})
    if not r.get("id"):
        return None, f"upload HTTP {code} " + json.dumps(r)[:300]
    wait = 5
    state = r.get("status")
    while state == "processing" and wait <= 60:
        time.sleep(wait)
        wait *= 2
        d, e, _ = gql(ASSETS, input={"organizationId": org, "ids": [r["id"]]})
        nodes = [x["node"] for x in d["assets"]["edges"]] if d else []
        state = nodes[0]["status"] if nodes else state
    return (r["id"], None) if state == "ready" else (None, f"upload ended as {state}")


def post_text(folder, item):
    """Buffer takes at most 5 hashtags on TikTok: keep the first 4 and the last (#vennmaps)."""
    if folder == "yt":
        return item["description"]
    tags = re.findall(r"#\w+", item["caption"])
    if len(tags) <= 5:
        return item["caption"]
    body = re.sub(r"\s*#\w+", "", item["caption"]).rstrip()
    return body + "\n\n" + " ".join(tags[:4] + tags[-1:])


def build(folder, item, channel_id, asset, due):
    ai = bool(item.get("ai_voice"))
    text = post_text(folder, item)
    if folder == "tt":
        meta = {"tiktok": {"isAiGenerated": ai, "isBrandedContent": False, "isBrandOrganic": True}}
    else:
        meta = {"youtube": {"title": item["title"][:100], "categoryId": "27", "privacy": "public",
                            "madeForKids": False, "notifySubscribers": True, "isAiGenerated": ai}}
    return {"channelId": channel_id, "text": text, "schedulingType": "automatic", "mode": "customScheduled",
            "dueAt": due.strftime("%Y-%m-%dT%H:%M:%S.000Z"), "needsApproval": False,
            "assets": [{"video": {"id": asset}}], "metadata": meta}


def waiting(org, channel_id):
    d, e, _ = gql(WAITING, input={"organizationId": org, "filter": {"status": "scheduled",
                                                                  "channelIds": [channel_id]}})
    return ([x["node"] for x in d["posts"]["edges"]], None) if d else (None, e)


def same(node, text, due):
    d = datetime.datetime.fromisoformat(node["dueAt"].replace("Z", "+00:00"))
    return " ".join(node["text"].split()) == " ".join(text.split()) and abs((d - due).total_seconds()) < 120


def follow_up(folder, posted):
    failed = False
    times = {i["key"]: c.when(i) for i in c.load(folder, "schedule.json", [])}
    for k, rec in posted.items():
        if rec.get("via") != "buffer" or rec.get("status") != "scheduled" or k not in times:
            continue
        if c.utcnow() < times[k] + datetime.timedelta(minutes=5):
            continue
        d, e, _ = gql(STATUS, input={"id": rec["buffer_id"]})
        if not d:
            print(f"Could not check {k}: {e}")
            continue
        p = d["post"]
        if p["status"] == "sent":
            rec.update(status="posted", url=p.get("externalLink") or "")
            print(f"CONFIRMED {k} {rec['url']}")
        elif p["status"] == "error":
            msg = ((p.get("error") or {}).get("message") or "Buffer could not publish")[:400]
            if folder == "yt" and PAUSED.search(msg):
                rec.update(status="error", paused=True, last_error=msg)
                print(f"BUFFER PAUSED {k}: {msg}")
                continue
            failed = True
            rec.update(status="error", tries=rec.get("tries", 0) + 1, last_error=msg)
            print(f"FAILED {k}: {msg}")
    c.save_posted(folder, posted)
    return failed


def one_a_day(todo, posted):
    """Never give Buffer two Shorts for one day, and never post a missed one late:
    either would use up the next day's only slot."""
    day_of = {i["key"]: i["when_local"][:10] for i in c.load("yt", "schedule.json", [])}
    taken = {day_of.get(k) for k, r in posted.items() if r.get("via") == "buffer" and r["status"] != "error"}
    out = []
    for i in todo:
        day = i["when_local"][:10]
        if day not in taken and c.when(i) > c.utcnow() - datetime.timedelta(minutes=20):
            taken.add(day)
            out.append(i)
    return out


def main():
    folder = sys.argv[1]
    service = SERVICE[folder]
    if not KEY:
        sys.exit("BUFFER_API_KEY secret is missing")
    if c.paused(folder):
        print(f"{service} paused ({folder}/PAUSE exists).")
        return
    org, ch = find_channel(service)
    if not ch:
        sys.exit(f"{service} is not connected in Buffer: reconnect it at publish.buffer.com")
    print(f"Buffer {service}: {ch['name']}")
    queue, e = waiting(org, ch["id"])
    if queue is None:
        sys.exit("Could not read the Buffer queue: " + e)
    if c.DRY:
        print(f"DRY RUN: key and channel OK, {len(queue)} waiting. Nothing posted.")
        return
    posted = c.load(folder, "posted.json", {})
    failed = follow_up(folder, posted)
    room = MAX_WAITING - len(queue)
    todo = c.open_items(folder, posted, AHEAD_H[folder])
    if folder == "yt":
        todo = one_a_day(todo, posted)
    for item in todo:
        due = max(c.when(item), c.utcnow() + datetime.timedelta(minutes=4))
        tries = posted.get(item["key"], {}).get("tries", 0)
        text = post_text(folder, item)
        hit = next((n for n in queue if same(n, text, c.when(item))), None)
        problem = None
        if not hit:
            if room <= 0:
                print("Buffer queue is full; the rest go in on the next run")
                break
            asset, problem = upload(org, item["video"])
            if asset:
                body = build(folder, item, ch["id"], asset, due)
                d, problem, answered = gql(CREATE, input=body)
                if d:
                    r = d["createPost"]
                    hit = r.get("post")
                    problem = None if hit else f"{r['__typename']}: {r.get('message')}"
                elif not answered:  # it may have been accepted: look before trying again
                    time.sleep(20)
                    again, _ = waiting(org, ch["id"])
                    hit = next((n for n in again or [] if same(n, text, due)), None)
                    if again is None:
                        tries = c.MAX_TRIES  # can't tell, so never risk posting twice
        if hit:
            room -= 1
            posted[item["key"]] = {"status": "scheduled", "via": "buffer", "buffer_id": hit["id"],
                                   "for_local": item["when_local"], "tries": tries}
            print(f"SCHEDULED {item['key']} for {item['when_local']}")
        elif folder == "yt" and PAUSED.search(str(problem)):
            posted[item["key"]] = {"status": "error", "via": "buffer", "tries": tries, "paused": True,
                                   "last_error": str(problem)[:400]}
            print(f"BUFFER PAUSED {item['key']}: will try again next run")
            c.save_posted(folder, posted)
            break  # the pause covers the whole channel, so don't ask for the others
        else:
            failed = True
            posted[item["key"]] = {"status": "error", "via": "buffer", "tries": tries + 1,
                                   "last_error": str(problem)[:400]}
            print(f"FAILED {item['key']}: {problem}")
        c.save_posted(folder, posted)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
