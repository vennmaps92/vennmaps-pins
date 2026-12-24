"""Cut yt/schedule.json to one Short a day (Buffer Free publishes 1 per rolling 24 h).

For each day it keeps the video whose series has gone longest without a turn, and avoids
repeating yesterday's state. Everything goes out at 02:00 UTC (7 PM Denver in winter, 8 PM
in summer): a fixed UTC time keeps the gap at 24 h across clock changes. Keys stay the same,
so the master calendar still matches. Videos not used go to yt/unused.json.
Safe to re-run after new videos are added.
"""
import datetime as d
import json
import os
from zoneinfo import ZoneInfo

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEN = ZoneInfo("America/Denver")


def read(p, default):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


sched, posted, unused = read("yt/schedule.json", []), read("yt/posted.json", {}), read("yt/unused.json", [])
today = d.datetime.now(DEN).strftime("%Y-%m-%d")
fixed = [i for i in sched if i["key"] in posted or i["when_local"][:10] <= today]
days = {}
for i in sched:
    if i not in fixed:
        days.setdefault(i["when_local"][:10], []).append(i)
last, prev, keep = {}, None, []
for day in sorted(days):
    pick = min(days[day], key=lambda i: (i["state"] == prev, last.get(i["series"], ""), i["when_utc"]))
    last[pick["series"]], prev = day, pick["state"]
    unused += [i for i in days[day] if i is not pick]
    utc = d.datetime.combine(d.date.fromisoformat(day) + d.timedelta(days=1), d.time(2), d.timezone.utc)
    pick["when_utc"] = utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    pick["when_local"] = utc.astimezone(DEN).strftime("%Y-%m-%d %H:%M")
    assert pick["when_local"][:10] == day
    keep.append(pick)
for p, x in (("yt/schedule.json", fixed + keep), ("yt/unused.json", unused)):
    json.dump(x, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(f"kept {len(keep)} Shorts, one a day {keep[0]['when_local']} to {keep[-1]['when_local']}; set aside {len(unused)}")
