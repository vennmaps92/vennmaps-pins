"""Spread the 10 Jessie quiz/story series (432 posts) across every day from START to Jul 30 2027,
filling the days around the fixed posts (cross-posted reels, History, holiday) so each day has
3-4 TikTok/YouTube posts and a mix of series. TikTok + YouTube only."""
import json, datetime, collections, heapq, sys
from zoneinfo import ZoneInfo
R = sys.argv[1]
START = datetime.date(2026, 12, 8); END = datetime.date(2027, 7, 30)
MIX = ['Guess the State (Jessie)', 'Where the Water Goes (Jessie)', 'Weird Town Names (Jessie)', 'Face-off (Jessie)',
       'Ghost Towns (Jessie)', 'Weird Borders (Jessie)', 'County in 15 (Jessie)', 'Weird Town Names 2 (Jessie)',
       'Face-off 2 (Jessie)', 'Back in the Day 2 (Jessie)']
SLOTPREF = ['15:00', '21:00', '12:00', '19:00']
tz = ZoneInfo('America/Denver')
tt = json.load(open(R + 'tt/schedule.json')); yt = json.load(open(R + 'yt/schedule.json'))
mix_tt = {(x['series'], x['state']): x for x in tt if x['series'] in MIX}
mix_yt = {(x['series'], x['state']): x for x in yt if x['series'] in MIX}
assert len(mix_tt) == 432 and len(mix_yt) == 432
assert all(x['when_local'] >= '2026-12-27' for x in mix_tt.values())
fixed = [x for x in tt if x['series'] not in MIX]
days = [START + datetime.timedelta(d) for d in range((END - START).days + 1)]
fx = collections.defaultdict(list)
for x in fixed:
    d = datetime.date.fromisoformat(x['when_local'][:10])
    if START <= d <= END: fx[d].append(x)
def free(d):
    used = {x['when_local'][11:16] for x in fx[d]}
    # keep 2-hour gaps from fixed posts
    def ok(s):
        h = int(s[:2])
        return all(abs(h - int(u[:2])) >= 2 for u in used)
    return [s for s in SLOTPREF if ok(s)]
# 1) how many mix posts each day: water-fill to even totals, extras spread by bit-reversed day order
def br(i, bits=9): return int(format(i, f'0{bits}b')[::-1], 2)
cnt = {d: 0 for d in days}
h = [(len(fx[d]), br(i), d) for i, d in enumerate(days)]
heapq.heapify(h)
left = 432
while left:
    tot, b, d = heapq.heappop(h)
    if cnt[d] >= len(free(d)): continue
    cnt[d] += 1; left -= 1
    heapq.heappush(h, (tot + 1, b, d))
# 2) fill in date order from a priority sequence that spreads each series evenly
Q = collections.defaultdict(list)
for s, st in sorted(mix_tt, key=lambda k: mix_tt[k]['when_utc']): Q[s].append(st)
OFF = {'Weird Town Names 2 (Jessie)': 0.25, 'Face-off 2 (Jessie)': 0.25}
seq = sorted((OFF.get(s, 0) + (1 - OFF.get(s, 0)) * (i + .5) / len(q), s, st) for s, q in Q.items() for i, st in enumerate(q))
pool = list(seq); plan = []; recent_st = []; recent_ser = collections.deque(maxlen=3)
for d in days:
    slots = sorted(free(d)[:cnt[d]], key=lambda s: s)
    for slot in slots:
        today_ser = {p[2] for p in plan if p[0] == d}
        today_st = set().union(*[set(p[3].split('-')) for p in plan if p[0] == d] or [set()])
        today_st |= {s for x in fx[d] for s in x['state'].split('-')}
        def ok(it, gap, sergap):
            s, st = it[1], it[2]; sts = set(st.split('-'))
            if s in today_ser or sts & today_st: return False
            if any(sts & r for r in recent_st[-gap:]) if gap else False: return False
            if s in list(recent_ser)[-sergap:] if sergap else False: return False
            if s == 'Weird Town Names 2 (Jessie)' and any(x[1] == 'Weird Town Names (Jessie)' and x[2] == st for x in pool): return False
            return True
        pick = None
        for gap, sg in ((10, 3), (6, 2), (3, 1), (0, 0)):
            for j, it in enumerate(pool[:16]):
                if ok(it, gap, sg): pick = j; break
            if pick is not None: break
        if pick is None: pick = 0
        it = pool.pop(pick); recent_st.append(set(it[2].split('-'))); recent_ser.append(it[1])
        plan.append((d, slot, it[1], it[2]))
assert not pool and len(plan) == 432
def stamp(x, d, slot):
    x = dict(x); loc = datetime.datetime.fromisoformat(f'{d}T{slot}').replace(tzinfo=tz)
    x['when_local'] = f'{d} {slot}'; x['when_utc'] = loc.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    x['key'] = f"{d}_{slot.replace(':', '')}_{x['video'][:-4]}"; return x
for p, arr, m in (('tt', tt, mix_tt), ('yt', yt, mix_yt)):
    out = [x for x in arr if x['series'] not in MIX] + [stamp(m[(s, st)], d, slot) for d, slot, s, st in plan]
    out.sort(key=lambda x: x['when_utc'])
    assert len({x['key'] for x in out}) == len(out) == len(arr)
    json.dump(out, open(R + p + '/schedule.json', 'w'), indent=1, ensure_ascii=False)
json.dump([(str(a), b, c, e) for a, b, c, e in plan], open('/home/claude/remix3_plan.json', 'w'))
# report
a = [x for x in json.load(open(R + 'tt/schedule.json')) if x['when_local'] >= str(START)]
per = collections.Counter(x['when_local'][:10] for x in a)
print('posts/day', collections.Counter(per.values()), 'last', max(per))
wk = collections.defaultdict(set)
for x in a:
    if x['series'] in MIX: wk[datetime.date.fromisoformat(x['when_local'][:10]).isocalendar()[:2]].add(x['series'])
print('mix series per week', collections.Counter(len(v) for v in wk.values()))
dd = collections.defaultdict(list)
for x in a: dd[x['when_local'][:10]].append(x['series'])
print('days with a repeated series', sum(1 for v in dd.values() if len(v) != len(set(v))))
print('months', dict(sorted(collections.Counter(x['when_local'][:7] for x in a).items())))
