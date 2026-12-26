import re,sys
sys.setrecursionlimit(10000)
FN=re.compile(r"^(?:[0-9a-f]+ )?<?([A-Za-z_$][\w.$]*)>?:\s*$"); PUSH=re.compile(r"\[--sp\] = \{([^}]*)\}"); P1=re.compile(r"\[--sp\] = (r\d+|rets|reti|psr)\b")
SUB=re.compile(r"\bsp \+= -(\d+)"); CALL=re.compile(r"\b(?:call|goto) -?\d+ <([\w.$]+)(\+0x[0-9A-Fa-f]+)? :")
def load(p):
    F={};C={};cur=None
    for l in open(p,errors='replace'):
        m=FN.match(l.strip())
        if m: cur=m[1]; F.setdefault(cur,0); C.setdefault(cur,set()); continue
        if not cur: continue
        m=PUSH.search(l)
        if m:
            for r in m[1].split(','):
                r=r.strip(); q=re.match(r'r(\d+)-r(\d+)',r); F[cur]+=4*(abs(int(q[2])-int(q[1]))+1) if q else 4
        elif P1.search(l): F[cur]+=4
        m=SUB.search(l)
        if m: F[cur]+=int(m[1])
        m=CALL.search(l)
        if m and not m[2] and m[1]!=cur: C[cur].add(m[1])
    return F,C
def deep(F,C,root):
    memo={}
    def go(f,st):
        if f in memo: return memo[f]
        if f in st: return (0,())
        best=(0,())
        for g in C.get(f,()):
            d=go(g,st|{f})
            if d[0]>best[0]: best=d
        r=(best[0]+F.get(f,0),(f,)+best[1]); memo[f]=r; return r
    return go(root,frozenset())
for p in sys.argv[1:]:
    F,C=load(p); print(p.split('/')[-4],len(F))
    for r in ('ui_frame','app_loop','app_frame','main_loop','input','speak','draw_main','list_build','app_tick','ui_input_only'):
        if r in F: d=deep(F,C,r); print('  ',r,d[0],' > '.join('%s:%d'%(x,F[x]) for x in d[1])[:330])
