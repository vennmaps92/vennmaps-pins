import json
from s2_fo import NAME
import s2_ghost, s2_border, s2_county
exec(open('towns2.py').read())
FO = json.load(open('fo2_scripts.json'))
ST = sorted(NAME, key=lambda s: NAME[s])
def names2(st):
    tw = T[st]; out = f"[excited] {NAME[st]} has even more weird town names! "
    for i,(n,f,sp) in enumerate(tw):
        out += ("And " if i==3 else "") + f"{sp or n}. {f}. "
    return out + "Which one's your favorite?"
S = {"ghost": {s: s2_ghost.script(s, NAME[s]) for s in ST}, "border": {s: s2_border.script(s, NAME[s]) for s in ST},
     "county": {s: s2_county.script(s, NAME[s]) for s in ST}, "names2": {s: names2(s) for s in ST},
     "fo2": {k: v["script"] for k, v in FO.items()}}
SIZE = dict(ghost=8, border=8, county=8, names2=8, fo2=5)
batches = []
for ser, d in S.items():
    keys = list(d)
    for i in range(0, len(keys), SIZE[ser]):
        ks = keys[i:i+SIZE[ser]]
        batches.append(dict(series=ser, keys=ks, text=" [long pause] ".join(d[k] for k in ks)))
json.dump(dict(scripts=S, batches=batches), open('s2_batches.json','w'), indent=1)
print(len(batches), [len(b['text']) for b in batches])
