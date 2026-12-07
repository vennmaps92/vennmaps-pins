"""Re-mix all Jessie quiz/story series (4 existing + 6 new) into two daily slots, 15:00 and 21:00 MT, from Dec 27 2026.
TikTok + YouTube only. Writes remix2_plan.json."""
import json, datetime, collections, sys
from zoneinfo import ZoneInfo
R = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/vennmaps-pins/'
OLD = ['Guess the State (Jessie)', 'Where the Water Goes (Jessie)', 'Weird Town Names (Jessie)', 'Face-off (Jessie)']
NEWS = ['Ghost Towns (Jessie)', 'Weird Borders (Jessie)', 'County in 15 (Jessie)', 'Weird Town Names 2 (Jessie)',
        'Face-off 2 (Jessie)', 'Back in the Day 2 (Jessie)']
ALL = OLD + NEWS
tz = ZoneInfo('America/Denver'); START = datetime.date(2026, 12, 27); SLOTS = ['15:00', '21:00']
tt = json.load(open(R + 'tt/schedule.json')); yt = json.load(open(R + 'yt/schedule.json'))
new = json.load(open('/home/claude/pilots/sched2_items.json'))
byp = {'tt': {}, 'yt': {}}
for p, arr in (('tt', tt), ('yt', yt)):
    for x in arr:
        if x['series'] in OLD: byp[p][(x['series'], x['state'])] = x
for x in new:
    c = dict(series=x['series'], state=x['state'], video=x['video'])
    byp['tt'][(x['series'], x['state'])] = dict(c, ai_voice=True, caption=x['caption'])
    byp['yt'][(x['series'], x['state'])] = dict(c, ai_voice=True, title=x['title'], description=x['description'])
Q = {}
for s in OLD:
    Q[s] = [k[1] for k in sorted((k for k in byp['tt'] if k[0] == s), key=lambda k: byp['tt'][k]['when_utc'])]
for s in NEWS:
    Q[s] = [x['state'] for x in new if x['series'] == s]
total = sum(len(q) for q in Q.values())
OFF = {'Weird Town Names 2 (Jessie)': 0.25, 'Face-off 2 (Jessie)': 0.25}
seq = []
for s, q in Q.items():
    o = OFF.get(s, 0.0)
    for i, st in enumerate(q):
        seq.append((o + (1 - o) * (i + 0.5) / len(q), s, st))
seq.sort()
other = collections.defaultdict(set)
for x in tt:
    if x['series'] not in ALL:
        other[x['when_local'][:10]].update(x['state'].split('-'))
pool = list(seq); plan = []; recent = []
for n in range(total):
    day = START + datetime.timedelta(days=n // 2); ds = day.isoformat(); slot = SLOTS[n % 2]
    today = [p for p in plan if p[0] == ds]
    def ok(it, gap):
        s, st = it[1], it[2]
        sts = set(st.split('-'))
        if any(s == p[2] for p in today): return False
        if any(sts & set(p[3].split('-')) for p in today): return False
        if any(sts & set(r) for r in recent[-gap:]): return False
        if sts & other.get(ds, set()): return False
        if s == 'Weird Town Names 2 (Jessie)' and any(x[1] == 'Weird Town Names (Jessie)' and x[2] == st for x in pool): return False
        return True
    pick = None
    for gap in (10, 6, 3, 0):
        for j, it in enumerate(pool[:14]):
            if ok(it, gap): pick = j; break
        if pick is not None: break
    if pick is None: pick = 0
    it = pool.pop(pick); recent.append(it[2].split('-'))
    plan.append((ds, slot, it[1], it[2]))
for p, arr in (('tt', tt), ('yt', yt)):
    out = []
    for ds, slot, s, st in plan:
        x = dict(byp[p][(s, st)])
        loc = datetime.datetime.fromisoformat(f'{ds}T{slot}').replace(tzinfo=tz)
        x['when_local'] = f'{ds} {slot}'
        x['when_utc'] = loc.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        x['key'] = f"{ds}_{slot.replace(':', '')}_{x['video'][:-4]}"
        out.append(x)
    keep = [x for x in arr if x['series'] not in ALL]
    arr2 = sorted(keep + out, key=lambda x: x['when_utc'])
    assert len(set(x['key'] for x in arr2)) == len(arr2)
    json.dump(arr2, open(R + p + '/schedule.json', 'w'), indent=1, ensure_ascii=False)
    print(p, len(arr2))
json.dump(plan, open('/home/claude/pilots/remix2_plan.json', 'w'))
print(plan[0], plan[-1], len(plan))
print('adjacent same-state', sum(1 for a, b in zip(plan, plan[1:]) if set(a[3].split('-')) & set(b[3].split('-'))),
      'adjacent same-series', sum(1 for a, b in zip(plan, plan[1:]) if a[2] == b[2]))
