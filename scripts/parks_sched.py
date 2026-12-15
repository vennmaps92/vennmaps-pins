"""Mix the 200 National Park videos (layer build + trail hike) into the TikTok / YouTube / Instagram schedules.
One park video a day from START, in a free slot >= 2 h from that day's other posts; parks shuffled for variety."""
import json, random, re, sys, datetime as dt
from zoneinfo import ZoneInfo
TZ = ZoneInfo("America/Denver")
META = json.load(open(sys.argv[1]))          # meta.json from the renderer
START = dt.date(2026, 12, 15); NOW_LOCAL = dt.datetime(2026, 12, 15, 10, 30)
R = random.Random(2026)
tt = json.load(open("tt/schedule.json")); yt = json.load(open("yt/schedule.json"))
ig = json.load(open("ig/schedule.json")); igc = json.load(open("igc/schedule.json"))
busy = {}
for s, gap in ((tt, 120), (ig, 90), (igc, 90)):
    for v in s:
        if "PARK" in v.get("series", "").upper(): continue
        d, t = v["when_local"].split(" "); h, m = map(int, t.split(":"))
        busy.setdefault(d, []).append((h * 60 + m, gap))
SLOTS = ["17:00", "09:00", "21:00", "14:00", "10:00", "20:00", "11:00", "16:30", "08:00", "19:00", "07:00", "22:30"]
def slot_for(day):
    ds = day.isoformat()
    for s in SLOTS:
        h, m = map(int, s.split(":")); mm = h * 60 + m
        if day == START and dt.datetime.combine(day, dt.time(h, m)) < NOW_LOCAL + dt.timedelta(hours=2): continue
        if all(abs(mm - b) >= g for b, g in busy.get(ds, [])): return s
    raise SystemExit("no slot " + ds)
# ---- items
items = []
for c, p in META.items():
    items.append({"park": c, "kind": "build"})
    for t in p["trails"]: items.append({"park": c, "kind": "hike", "t": t})
shop = {c for c, p in META.items() if p["in_shop"]}
NB = sum(1 for i in items if i["kind"] == "build"); N = len(items)
order = []; last = {}; built = set(); pool = items[:]
for d in range(N):
    want_build = sum(1 for o in order if o["kind"] == "build") < NB * (d + 1) / N
    best = None
    prev = [o["kind"] for o in order[-2:]]
    for i in pool:
        c = i["park"]
        gap = d - last.get(c, -99)
        sc = min(gap, 14) * 10 + (40 if (i["kind"] == "build") == want_build else 0)
        if i["kind"] == "build" and "build" in prev: sc -= 60
        sc += (25 if c in shop else 0) * (1 - d / N) + R.random() * 6
        if best is None or sc > best[0]: best = (sc, i)
    i = best[1]; pool.remove(i); order.append(i); last[i["park"]] = d
    if i["kind"] == "build": built.add(i["park"])
# ---- captions
def tag(p): return "#" + re.sub(r"[^a-z0-9]", "", p["short"].lower()) + ("nationalpark" if "Park" in p["name"] else "")
def shop_line(c, p):
    if c in shop: return "Prints in 12x18 and 24x36 on Etsy: VennMaps (link in bio)."
    return f"Want {p['short']} in the shop? Comment below. {len(shop)} other national parks are already on Etsy: VennMaps (link in bio)."
CREDIT = "Map data: @usgs · @nationalparkservice"
new = {"tt": [], "yt": [], "ig": []}
for d, i in enumerate(order):
    day = START + dt.timedelta(days=d); s = slot_for(day); c = i["park"]; p = META[c]
    loc = dt.datetime.combine(day, dt.time(*map(int, s.split(":")))).replace(tzinfo=TZ)
    utc = loc.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if i["kind"] == "build":
        stem = f"{c}_layer_build"; series = "Park Layer Build"
        hook = (f"Watch a {p['short']} map build itself, one layer at a time: shaded relief, the land around it, "
                f"every rock unit, then the rivers, trails and peaks. Which layer is your favorite? 👇")
        title = f"Watch a {p['short']} map build itself"
        ttags = [tag(p), "#nationalparks", "#geology", "#cartography", "#gis", "#mapmaking", "#mapart", "#vennmaps"]
        itags = [tag(p), "#nationalparks", "#geology", "#maps", "#vennmaps"]
    else:
        t = i["t"]; stem = f"{c}_hike_{t['id']}"; series = "Park Hike"
        g = f"-{t['down']:,} ft" if t["descent"] else f"+{t['up']:,} ft"
        rock = f" Underfoot: {t['unit']}" + (f" ({t['age']})." if t["age"] else ".") if t["unit"] else ""
        hook = (f"Hiking {t['title']} in {p['short']} on a geology map 🥾 {t['miles']} mi, {g}, ending at "
                f"{t['end_ft']:,} ft.{rock} Have you hiked it? 👇")
        title = f"Hiking {t['title']} on a geology map"
        ttags = [tag(p), "#nationalparks", "#hiking", "#trails", "#geology", "#geologytok", "#mapart", "#vennmaps"]
        itags = [tag(p), "#nationalparks", "#hiking", "#geology", "#vennmaps"]
    key = f"{day.isoformat()}_{s.replace(':','')}_{stem}"
    base = {"key": key, "when_local": f"{day.isoformat()} {s}", "when_utc": utc, "state": c, "series": series,
            "video": stem + ".mp4", "ai_voice": False}
    body = hook + "\n\n" + shop_line(c, p)
    new["tt"].append(dict(base, caption=body + "\n\n" + " ".join(ttags)))
    new["yt"].append(dict(base, title=(title[:90] + " #Shorts"), description=body + "\n\n" + " ".join([tag(p), "#nationalparks", "#vennmaps"])))
    new["ig"].append(dict(base, caption=body + "\n\n" + CREDIT + "\n\n" + " ".join(itags)))
for k, v in new.items():
    for x in v:
        txt = x.get("caption") or x.get("description")
        assert len(txt) <= 2200
        if k == "ig": assert txt.count("#") == 5
json.dump(new, open("/tmp/park_sched_new.json", "w"), indent=1)
print(len(order), "first", order[0]["park"], "last day", new["tt"][-1]["when_local"])
for x in new["tt"][:14]: print(x["when_local"], x["series"], x["state"], x["video"])
