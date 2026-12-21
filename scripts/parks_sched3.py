"""Re-plan the National Park videos (Dec 16 2026, Alan: longer trails).
Keeps park posts already handed to Blotato; drops hikes under 2.0 mi (one way) from the plan; adds the long-trail hikes;
re-shuffles everything still to come, 1 park video a day.  usage: parks_sched3.py meta.json meta_long.json meta_forest.json KEEP_THROUGH(YYYY-MM-DD)
Dec 20 2026 (Alan: wilderness videos): keeps every park post up to KEEP_THROUGH, adds the forest/wilderness
layer builds + long hikes and re-shuffles everything after it."""
import json, random, re, sys, datetime as dt
from zoneinfo import ZoneInfo
TZ = ZoneInfo("America/Denver")
META = json.load(open(sys.argv[1])); LONGM = json.load(open(sys.argv[2])); FOR = json.load(open(sys.argv[3]))
KEEP = dt.date.fromisoformat(sys.argv[4])
sys.path.insert(0, "scripts"); from forest_tags import FT
H = json.load(open("ig/tags.json"))["park_ig"]
MIN_MI = 2.0
R = random.Random(1216)
S = {p: json.load(open(f"{p}/schedule.json")) for p in ("tt", "yt", "ig")}
POSTED = {p: json.load(open(f"{p}/posted.json")) for p in ("tt", "yt", "ig")}
igc = json.load(open("igc/schedule.json"))
isp = lambda x: x.get("series", "").startswith("Park")
locked_keys = {x["key"] for p in S for x in S[p] if isp(x) and (x["key"] in POSTED[p] or dt.date.fromisoformat(x["key"][:10]) <= KEEP)}
locked_vids = {x["video"] for p in S for x in S[p] if x["key"] in locked_keys}
last_locked = max(dt.date.fromisoformat(k[:10]) for k in locked_keys)
START = last_locked + dt.timedelta(days=1)
busy = {}
for s, gap in ((S["tt"], 120), (S["ig"], 90), (igc, 90)):
    for v in s:
        if isp(v): continue
        d, t = v["when_local"].split(" "); h, m = map(int, t.split(":"))
        busy.setdefault(d, []).append((h * 60 + m, gap))
SLOTS = ["17:00", "09:00", "21:00", "14:00", "10:00", "20:00", "11:00", "16:30", "08:00", "19:00", "07:00", "22:30"]
def slot_for(day):
    for s in SLOTS:
        h, m = map(int, s.split(":")); mm = h * 60 + m
        if all(abs(mm - b) >= g for b, g in busy.get(day.isoformat(), [])): return s
    raise SystemExit("no slot " + day.isoformat())
items = []
for c, p in META.items():
    items.append({"park": c, "kind": "build", "video": f"{c}_layer_build.mp4"})
    for t in p["trails"]:
        if t["miles"] >= MIN_MI: items.append({"park": c, "kind": "hike", "t": t, "video": f"{c}_hike_{t['id']}.mp4"})
for c, p in LONGM.items():
    for t in p["trails"]: items.append({"park": c, "kind": "long", "t": t, "video": f"{c}_hike_{t['id']}.mp4"})
for c, p in FOR.items():
    META.setdefault(c, p)
    items.append({"park": c, "kind": "build", "video": f"{c}_layer_build.mp4"})
    for t in p["trails"]: items.append({"park": c, "kind": "long", "t": t, "video": f"{c}_hike_{t['id']}.mp4"})
items = [i for i in {i["video"]: i for i in items}.values()]
items = [i for i in items if i["video"] not in locked_vids]
shop = {c for c, p in META.items() if p["in_shop"]}
for c, v in LONGM.items(): META.setdefault(c, v)   # non-park areas (MBSW) live only in meta_long
NF = sum(1 for i in items if i["park"] in FT)
N = len(items); NK = {k: sum(1 for i in items if i["kind"] == k) for k in ("build", "hike", "long")}
PIN = {}
order = []; last = {}; pool = items[:]
for d in range(N):
    if d in PIN:
        i = next(x for x in pool if x["video"] == PIN[d]); pool.remove(i); order.append(i); last[i["park"]] = d; continue
    done = {k: sum(1 for o in order if o["kind"] == k) for k in NK}
    lag = {k: NK[k] * (d + 1) / N - done[k] for k in NK}
    want = max(lag, key=lag.get)
    gdone = sum(1 for o in order if o["park"] in FT); glag = NF * (d + 1) / N - gdone   # forests spread evenly
    want_f = glag > 0
    prev = [o["kind"] for o in order[-2:]]
    best = None
    for i in pool:
        c = i["park"]; gap = d - last.get(c, -99)
        sc = min(gap, 12) * 10 + (40 if i["kind"] == want else 0)
        if i["kind"] == "build" and "build" in prev: sc -= 60
        sc += 35 if (c in FT) == want_f else 0
        if order and i["kind"] == order[-1]["kind"]: sc -= 15
        sc += (25 if c in shop else 0) * (1 - d / N) + R.random() * 6
        if best is None or sc > best[0]: best = (sc, i)
    i = best[1]; pool.remove(i); order.append(i); last[i["park"]] = d
def tag(p):
    if p.get("code") in FT: return FT[p["code"]][0]
    return "#" + re.sub(r"[^a-z0-9]", "", p["short"].lower()) + ("nationalpark" if "Park" in p["name"] else "")
def shop_line(c, p):
    if c in FT: return f"Want this map in the shop? Comment below. {len(shop)} national parks are already on Etsy: VennMaps (link in bio)."
    if c in shop: return "Prints in 12x18 and 24x36 on Etsy: VennMaps (link in bio)."
    return f"Want {p['short']} in the shop? Comment below. {len(shop)} other national parks are already on Etsy: VennMaps (link in bio)."
def credit(c):
    if c in FT: return "Map data: @usgs · @openstreetmap"
    return "Map data: @usgs · @nationalparkservice" + (f" · @{H[c]}" if c in H else "")
def the(title): return title if re.match(r"^(the|[A-Z][a-z]+ [A-Z][a-z]+ Trail$)", title, re.I) is None or title.lower().startswith("the ") else title
new = {"tt": [], "yt": [], "ig": []}
for d, i in enumerate(order):
    day = START + dt.timedelta(days=d); s = slot_for(day); c = i["park"]; p = dict(META[c], code=c)
    loc = dt.datetime.combine(day, dt.time(*map(int, s.split(":")))).replace(tzinfo=TZ)
    utc = loc.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    stem = i["video"][:-4]
    if i["kind"] == "build":
        series = "Park Layer Build"
        hook = (f"Watch a {p['short']} map build itself, one layer at a time: shaded relief, the land around it, "
                f"every rock unit, then the rivers, trails and peaks. Which layer is your favorite? 👇")
        title = f"Watch a {p['short']} map build itself"
        ttags = [tag(p), "#nationalparks", "#geology", "#cartography", "#gis", "#mapmaking", "#mapart", "#vennmaps"]
        itags = [tag(p), "#nationalparks", "#geology", "#maps", "#vennmaps"]
    else:
        t = i["t"]; series = "Park Hike"
        t = dict(t, unit=re.sub(r"\s+of [A-Z][^·(]*\(\d{4}\)", "", t["unit"] or ""))
        if t["unit"].endswith("…"): t["unit"] = t["unit"].split(" · ")[0].rstrip("…").strip()
        rock = (f" Underfoot: {t['unit']}" + (f" ({t['age']})." if t["age"] else ".")) if t["unit"] else ""
        if t["id"] == "long_rimtorim":
            hook = (f"Type 2 fun: Rim to Rim across the Grand Canyon on a geology map 🥾 {t['miles']} miles, "
                    f"{t['down']:,} ft down to the Colorado River and {t['up']:,} ft back up to the South Rim. "
                    f"Down through nearly 2 billion years of rock and back out. Have you done it, or is it on your list? 👇")
            title = "Rim to Rim across the Grand Canyon on a geology map"
        elif i["kind"] == "long" and t["miles"] >= 8:
            hook = (f"Type 2 fun: {t['miles']} miles of the {t['title']} in {p['short']}, on a geology map 🥾 "
                    f"+{t['up']:,} ft of climbing, high point {t['max_ft']:,} ft.{rock} Would you do the whole thing? 👇")
            title = f"{t['miles']} miles of the {t['title']} on a geology map"
        else:
            g = f"-{t['down']:,} ft" if t["descent"] else f"+{t['up']:,} ft"
            hook = (f"Hiking the {t['title']} in {p['short']} on a geology map 🥾 {t['miles']} mi, {g}, ending at "
                    f"{t['end_ft']:,} ft.{rock} Have you hiked it? 👇")
            title = f"Hiking the {t['title']} on a geology map"
        hook = hook.replace("the The ", "the ").replace("of the The ", "of the ")
        title = title.replace("the The ", "the ")
        ttags = [tag(p), "#nationalparks", "#hiking", "#backpacking" if i["kind"] == "long" else "#trails", "#geology", "#geologytok", "#mapart", "#vennmaps"]
        itags = [tag(p), "#nationalparks", "#hiking", "#geology", "#vennmaps"]
    if c in FT:
        rg = FT[c][1]
        ttags = [x.replace("#nationalparks", rg) for x in ttags]; itags = [x.replace("#nationalparks", rg) for x in itags]
    key = f"{day.isoformat()}_{s.replace(':','')}_{stem}"
    base = {"key": key, "when_local": f"{day.isoformat()} {s}", "when_utc": utc, "state": c, "series": series,
            "video": i["video"], "ai_voice": False}
    body = hook + "\n\n" + shop_line(c, p)
    new["tt"].append(dict(base, caption=body + "\n\n" + " ".join(ttags)))
    new["yt"].append(dict(base, title=(title[:90] + " #Shorts"), description=body + "\n\n" + " ".join([tag(p), "#nationalparks", "#vennmaps"])))
    new["ig"].append(dict(base, caption=body + "\n\n" + credit(c) + "\n\n" + " ".join(itags)))
for k, v in new.items():
    for x in v:
        txt = x.get("caption") or x.get("description"); assert len(txt) <= 2200
        if k == "ig": assert txt.count("#") == 5
for p in S:
    keep = [x for x in S[p] if not isp(x) or x["key"] in locked_keys]
    S[p] = sorted(keep + new[p], key=lambda x: x["when_utc"])
    json.dump(S[p], open(f"{p}/schedule.json", "w"), indent=1, ensure_ascii=False)
json.dump(new, open("/tmp/park_sched_v2.json", "w"), indent=1, ensure_ascii=False)
print("locked", sorted(locked_keys)); print("new", N, NK, "from", START, "to", new["tt"][-1]["when_local"])
for x in new["tt"][:21]: print(x["when_local"], x["series"], x["video"])
