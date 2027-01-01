"""waitshow.py PROF.json ELF: the flash functions that wait for their code more than NORM of their time, on the first core, in the
three stress songs: how much, and what that is for their bytes (candidates for tools/ram_far.py). The profile: patch_stalls.py,
stallprof.py. NORM is a choice: tight loops in flash waited 9 to 16 % (2026-12-31)."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from stallshow import load
P,E=sys.argv[1:3]; BLK=256/44100*360e6; NORM=0.15
S=('stress','stress_new','stress_lace'); F={s:load(P,E,[s]) for s in S}
ex=lambda f: max(0,f[3]-NORM*f[2])
for s in S: print(f"{s:12} code in flash: waits {sum(f[3] for f in F[s].values() if not f[5]):.2f} points, beyond {NORM*100:.0f} % of its time: {sum(ex(f) for f in F[s].values() if not f[5]):.2f}")
T={}
for s in S:
    for k,f in F[s].items():
        if not f[5] and f[0]: T.setdefault(k,[f[0],0,0,0])[1+S.index(s)]=ex(f)
print('function                      bytes  stress    new   lace   mean, points; cycles a block per 100 B')
for k,(b,*v) in sorted(T.items(),key=lambda x:-sum(x[1][1:]))[:28]:
    m=sum(v)/3; print(f"{k[:28]:28} {b:6}  {v[0]:6.2f} {v[1]:6.2f} {v[2]:6.2f}  {m:6.3f}   {m/100*BLK/b*100:6.0f}")
