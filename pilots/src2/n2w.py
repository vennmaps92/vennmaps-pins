import re
ONES="zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS="_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
def n2w(n):
    n=int(n)
    if n<20: return ONES[n]
    if n<100: return TENS[n//10]+("-"+ONES[n%10] if n%10 else "")
    if n<1000: return ONES[n//100]+" hundred"+(" "+n2w(n%100) if n%100 else "")
    for d,w in ((10**9,"billion"),(10**6,"million"),(1000,"thousand")):
        if n>=d: return n2w(n//d)+" "+w+(" "+n2w(n%d) if n%d else "")
def expand(s):
    def rep(m):
        t=m.group(0).replace(",","")
        if "." in t:
            a,b=t.split("."); return n2w(a)+" point "+" ".join(ONES[int(c)] for c in b)
        if len(t)==4 and 1100<=int(t)<=2099 and "," not in m.group(0):
            return n2w(int(t[:2]))+" "+(n2w(int(t[2:])) if int(t[2:])>=10 else ("hundred" if t[2:]=="00" else "oh "+n2w(int(t[3]))))
        return n2w(t)
    return re.sub(r"\d[\d,]*(\.\d+)?", rep, s)
