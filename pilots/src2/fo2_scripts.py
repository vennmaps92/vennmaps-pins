import json, glob, re
SRC='/home/claude/pilots/fo2data/'
TITLE={}
def title(t): return TITLE.get(t, t.capitalize())
def spoken(v):
    s=v
    s=re.sub(r'^~\s*','about ',s)
    s=re.sub(r'\bsq mi\b','square miles',s); s=re.sub(r'\bft\b','feet',s); s=re.sub(r'\bmi\b','miles',s)
    s=s.replace('%',' percent')
    return s
def bname(n): return n
def pname(n): return n.replace('Mt. Frissell slope','the slope of Mount Frissell').replace('Mt.','Mount')
NUM={0:'zero',1:'one',2:'two',3:'three',4:'four',5:'five'}
out={}
for f in sorted(glob.glob(SRC+'*.json')):
    d=json.load(open(f)); A,B=d['a_name'],d['b_name']
    parts=[f"[excited] {A} versus {B}!"]; sa=sb=0
    for r in d['rounds']:
        av,bv=spoken(r['a'][2]),spoken(r['b'][2])
        if r['kind']=='peak': stmt=f"{title(r['t'])}: {pname(r['a'][0])}, {av}, versus {pname(r['b'][0])}, {bv}."
        else: stmt=f"{title(r['t'])}: {av} versus {bv}."
        w=A if r['win']=='a' else B
        if r['win']=='a': sa+=1
        else: sb+=1
        parts += [stmt, f"Point, {w}!"]
    win = A if sa>sb else B
    parts.append(f"Final score: {A} {NUM[sa]}, {B} {NUM[sb]}. {win} takes it!")
    b=d['bonus']
    parts.append(f"[curious] Bonus round: {bname(b['a'][0])} or {bname(b['b'][0])}? You decide. Comment below!")
    out[d['pair']]=dict(parts=parts, script=' '.join(parts), score=[sa,sb])
json.dump(out,open('/home/claude/pilots/fo2_scripts.json','w'),indent=1)
print(sum(len(v['script']) for v in out.values()))
