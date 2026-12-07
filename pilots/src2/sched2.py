"""Dec 7 2026: captions for Ghost Towns, Weird Borders, County in 15, Weird Town Names 2, Face-off 2, Back in the Day 2."""
import json, collections, importlib.util
R = '/home/claude/vennmaps-pins/'
NAMES = json.load(open('/home/claude/pilots/names48.json'))
tt = json.load(open(R + 'tt/schedule.json'))
ORDER = [x['state'] for x in sorted(tt, key=lambda x: x['when_utc']) if x['series'] == 'History (Jessie)']
assert len(ORDER) == 48
SHOP = set("AL AZ CA CO FL GA IL IN KY MA MD MI MN MO MT NC NJ NM NV NY OH OR PA SC TN TX UT VA WA WI WY".split())
def mod(path, name):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
P = '/home/claude/pilots/'
G = mod(P + 's2_ghost.py', 'g').G; B = mod(P + 's2_border.py', 'b').B; C = mod(P + 's2_county.py', 'c').C
T2 = mod(P + 'towns2.py', 't2').T; S2 = mod('/home/claude/hist/stories2.py', 'h2').S2
FO = mod(P + 's2_fo.py', 'fo')
def tag(st): return '#' + NAMES[st].lower().replace(' ', '')
def cta(st, txt):
    return txt if st in SHOP else txt.replace('Print: VennMaps on Etsy.', f'Want {NAMES[st]} in the shop? Comment below.')
items = []
for st in ORDER:
    nm = NAMES[st]
    t, la, lo, ff = G[st]
    base = cta(st, f"A real ghost town in {nm}: {t}. {ff[0]} Would you visit? Print: VennMaps on Etsy.")
    items.append(dict(series='Ghost Towns (Jessie)', state=st, video=f'{st}_ghost_town.mp4',
        caption=base + f"\n\n{tag(st)} #ghosttown #abandoned #history #roadtrip #maps #mapart #vennmaps",
        title=f"A real ghost town in {nm}: {t} #Shorts", description=base + f"\n\n{tag(st)} #ghosttown #vennmaps"))
    l, la, lo, ff = B[st]
    base = cta(st, f"{nm} has a weird border: {l}. {ff[0]} Did you know that? Print: VennMaps on Etsy.")
    items.append(dict(series='Weird Borders (Jessie)', state=st, video=f'{st}_weird_border.mp4',
        caption=base + f"\n\n{tag(st)} #borders #geography #mapfacts #didyouknow #maps #mapart #vennmaps",
        title=f"{nm}'s weird border: {l} #Shorts", description=base + f"\n\n{tag(st)} #geography #vennmaps"))
    c, ff = C[st]
    base = cta(st, f"{c}, {nm}, in 15 seconds. {ff[0]} Is this your county? Print: VennMaps on Etsy.")
    items.append(dict(series='County in 15 (Jessie)', state=st, video=f'{st}_county_in_15.mp4',
        caption=base + f"\n\n{tag(st)} #county #geography #hometown #mapfacts #maps #mapart #vennmaps",
        title=f"{c}, {nm}, in 15 seconds #Shorts", description=base + f"\n\n{tag(st)} #county #vennmaps"))
    tw = [x[0] for x in T2[st]]
    base = cta(st, f"Even more weird town names in {nm}: {tw[0]}, {tw[1]}, {tw[2]} and {tw[3]}. Which one's your favorite? Print: VennMaps on Etsy.")
    items.append(dict(series='Weird Town Names 2 (Jessie)', state=st, video=f'{st}_weird_town_names_2.mp4',
        caption=base + f"\n\n{tag(st)} #townnames #weirdnames #funny #roadtrip #maps #mapart #vennmaps",
        title=f"Even more weird town names in {nm} #Shorts", description=base + f"\n\n{tag(st)} #townnames #vennmaps"))
    ss = S2[st][1]
    base = cta(st, f"{nm}, back in the day, part two: {ss[0][1]}. {ss[1][1]}. {ss[2][1]}. Print: VennMaps on Etsy.")
    items.append(dict(series='Back in the Day 2 (Jessie)', state=st, video=f'{st}_back_in_the_day_2.mp4',
        caption=base + f"\n\n{tag(st)} #history #ushistory #backintheday #oldphotos #maps #vennmaps",
        title=f"{nm}, back in the day: part two #Shorts", description=base + f"\n\n{tag(st)} #history #vennmaps"))
fo2 = []
for a, b, xa, xb in FO.PAIRS:
    A, Bn = NAMES[a], NAMES[b]
    base = f"{A} vs {Bn}, round two: highest peak, elevation, area and more, scored. Bonus: {xa} or {xb}? Print: VennMaps on Etsy."
    if a not in SHOP and b not in SHOP:
        base = base.replace('Print: VennMaps on Etsy.', f'Want {A} or {Bn} in the shop? Comment below.')
    fo2.append(dict(series='Face-off 2 (Jessie)', state=f'{a}-{b}', video=f'{a}-{b}_faceoff_2.mp4',
        caption=base + f"\n\n{tag(a)} {tag(b)} #statevsstate #geography #maps #mapart #rivalry #vennmaps",
        title=f"{A} vs {Bn}: Face-off round two #Shorts", description=base + f"\n\n{tag(a)} {tag(b)} #vennmaps"))
fo2.sort(key=lambda x: -sum(s in SHOP for s in x['state'].split('-')))
items += fo2
json.dump(items, open(P + 'sched2_items.json', 'w'), indent=1, ensure_ascii=False)
print(collections.Counter(x['series'] for x in items))
