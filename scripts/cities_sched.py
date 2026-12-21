"""City wipe videos (Alan, Dec 21 2026: "same city, two maps" — vintage atlas wipes into the watershed map).
1 a day: TikTok + YouTube Shorts from 2027-07-31 (replacing the state series, which ends Jul 30),
Instagram Reels from 2027-05-23 (after the non-park reels end May 22). usage: cities_sched.py cities.json"""
import json, random, re, sys, datetime as dt
from zoneinfo import ZoneInfo
TZ = ZoneInfo("America/Denver")
CITIES = json.load(open(sys.argv[1]))           # [{id, name, st, state}]
TOUR = json.load(open("ig/tags.json"))["tourism_ig"]
START = {"tt": dt.date(2027, 7, 31), "yt": dt.date(2027, 7, 31), "ig": dt.date(2027, 5, 23)}
SLOTS = ["11:00", "13:00", "09:30", "19:30", "08:00", "20:30", "15:00", "07:00", "22:00"]
R = random.Random(1221)
S = {p: json.load(open(f"{p}/schedule.json")) for p in ("tt", "yt", "ig")}
igc = json.load(open("igc/schedule.json"))
isc = lambda x: x.get("series") == "City Wipe"
for p in S: S[p] = [x for x in S[p] if not isc(x)]            # re-runnable
def busy(rows, gap, acc):
    for v in rows:
        d, t = v["when_local"].split(" "); h, m = map(int, t.split(":")); acc.setdefault(d, []).append((h * 60 + m, gap))
B = {"tt": {}, "ig": {}}
busy(S["tt"], 120, B["tt"]); busy(S["ig"], 90, B["ig"]); busy(igc, 90, B["ig"])
B["yt"] = B["tt"]
def slot(p, day):
    for s in SLOTS:
        h, m = map(int, s.split(":")); mm = h * 60 + m
        if all(abs(mm - b) >= g for b, g in B[p].get(day.isoformat(), [])): return s
    raise SystemExit("no slot %s %s" % (p, day))
# order: shuffled, the same state never within 6 days
TOP = ["New York City", "Los Angeles", "Chicago", "Houston", "Phoenix", "Philadelphia", "San Antonio", "San Diego", "Dallas", "Austin",
       "Denver", "Seattle", "Nashville", "Boston", "Atlanta", "Miami", "Portland", "Minneapolis", "New Orleans", "Las Vegas",
       "San Francisco Bay Area", "Salt Lake City", "Pittsburgh", "Charlotte", "Kansas City", "St. Louis", "Detroit", "Baltimore",
       "Washington", "Asheville", "Savannah", "Charleston", "Boise", "Tucson", "Albuquerque", "Santa Fe", "Sacramento", "Orlando"]
pool = CITIES[:]; R.shuffle(pool)
pool.sort(key=lambda c: (0, TOP.index(c["name"])) if c["name"] in TOP else (1, 0))   # big, well-known cities first, every other day
big = [c for c in pool if c["name"] in TOP]; rest = [c for c in pool if c["name"] not in TOP]
pool = []
while big or rest:
    if big: pool.append(big.pop(0))
    if rest: pool.append(rest.pop(0))
order = []; last = {}
while pool:
    d = len(order)
    i = next((c for c in pool if d - last.get(c["st"], -99) >= 6), pool[0])
    pool.remove(i); order.append(i); last[i["st"]] = d
slug = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
new = {p: [] for p in S}
for p in S:
    for d, c in enumerate(order):
        day = START[p] + dt.timedelta(days=d); s = slot(p, day)
        loc = dt.datetime.combine(day, dt.time(*map(int, s.split(":")))).replace(tzinfo=TZ)
        utc = loc.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        n = c["name"]; ct = "#" + slug(n.split(" & ")[0]); stt = "#" + slug(c["state"])
        hook = (f"{n}, drawn as an 1890s-style county atlas… then as nothing but water: every river, creek and lake "
                f"in the same frame. Which one goes on your wall? 👇")
        shop = f"Want {n} on your wall? Comment below. VennMaps is on Etsy (link in bio)."
        base = {"key": f"{day.isoformat()}_{s.replace(':', '')}_{c['id']}_wipe", "when_local": f"{day.isoformat()} {s}",
                "when_utc": utc, "state": c["st"], "series": "City Wipe", "video": f"{c['id']}_wipe.mp4", "ai_voice": False}
        if p == "tt":
            x = dict(base, caption=hook + "\n\n" + shop + "\n\n" + " ".join([ct, stt, "#vintagemap", "#oldmaps", "#rivers", "#maps", "#mapart", "#vennmaps"]))
        elif p == "yt":
            x = dict(base, title=f"{n}: 1890s-style atlas vs. every river #Shorts"[:100], description=hook + "\n\n" + shop + "\n\n" + " ".join([ct, "#maps", "#vennmaps"]))
        else:
            cr = "Map data: @usgs" + (f" · @{TOUR[c['st']]}" if c["st"] in TOUR else "")
            x = dict(base, caption=hook + "\n\n" + shop + "\n\n" + cr + "\n\n" + " ".join([ct, stt, "#vintagemaps", "#rivers", "#vennmaps"]))
        txt = x.get("caption") or x.get("description"); assert len(txt) <= 2200
        if p == "ig": assert txt.count("#") == 5
        B[p if p != "yt" else "tt"].setdefault(day.isoformat(), [])   # (one city video a day; no extra gap needed)
        new[p].append(x)
for p in S:
    S[p] = sorted(S[p] + new[p], key=lambda x: x["when_utc"])
    json.dump(S[p], open(f"{p}/schedule.json", "w"), indent=1, ensure_ascii=False)
json.dump(new, open("/tmp/city_sched.json", "w"), indent=1, ensure_ascii=False)
for p in new: print(p, len(new[p]), new[p][0]["when_local"], "->", new[p][-1]["when_local"])
