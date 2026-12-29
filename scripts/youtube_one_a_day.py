"""Cut yt/schedule.json to one Short a day (Buffer Free publishes 1 per rolling 24 h).

For each day it keeps the video whose series has gone longest without a turn, and avoids
repeating yesterday's state. Each Short goes out 5 minutes later than the day before, because
at exactly 24 h apart a few seconds' delay makes Buffer refuse the next one (Dec 28 2026).
Times run from 02:00 to 03:55 UTC (7:00-8:55 PM Denver in winter, 8:00-9:55 PM in summer);
then one day is skipped and it starts again at 02:00. Keys stay the same, so the master
calendar still matches. Videos not used go to yt/unused.json.
Safe to re-run after new videos are added.
"""
import datetime as d
import json
import os
from zoneinfo import ZoneInfo

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEN = ZoneInfo("America/Denver")
STEP, LAST = 5, 115   # minutes later each day; latest minute after 02:00 UTC


def read(p, default):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


sched, posted, unused = read("yt/schedule.json", []), read("yt/posted.json", {}), read("yt/unused.json", [])
today = d.datetime.now(DEN).strftime("%Y-%m-%d")
fixed = [i for i in sched if i["when_local"][:10] <= today
         or posted.get(i["key"], {}).get("status", "error") != "error"]
days = {}
for i in sched:
    if i not in fixed:
        days.setdefault(i["when_local"][:10], []).append(i)
last, prev, keep = {}, None, []
before = max((d.datetime.fromisoformat(i["when_utc"].replace("Z", "+00:00")) for i in fixed), default=None)
for day in sorted(days):
    utc = d.datetime.combine(d.date.fromisoformat(day) + d.timedelta(days=1), d.time(2), d.timezone.utc)
    if before and utc - before < d.timedelta(days=1, minutes=STEP):
        utc = before + d.timedelta(days=1, minutes=STEP)
        if utc.hour * 60 + utc.minute > 120 + LAST or utc.astimezone(DEN).strftime("%Y-%m-%d") != day:
            unused += days[day]   # skipped day: the next one starts again at 02:00 UTC
            continue
    before = utc
    pick = min(days[day], key=lambda i: (i["state"] == prev, last.get(i["series"], ""), i["when_utc"]))
    last[pick["series"]], prev = day, pick["state"]
    unused += [i for i in days[day] if i is not pick]
    pick["when_utc"] = utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    pick["when_local"] = utc.astimezone(DEN).strftime("%Y-%m-%d %H:%M")
    assert pick["when_local"][:10] == day
    keep.append(pick)
for p, x in (("yt/schedule.json", fixed + keep), ("yt/unused.json", unused)):
    json.dump(x, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(f"kept {len(keep)} Shorts, one a day {keep[0]['when_local']} to {keep[-1]['when_local']}; set aside {len(unused)}")
