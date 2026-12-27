import os,sys; T=os.environ['TREE'].rstrip('/')+'/'; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),T+'tools']; os.chdir(T)
import sys,math,re,heapq,importlib.util,collections
from multiprocessing import Pool
from pathlib import Path
R=T
import gen_cards as G
def fresh(sub=()):
    s=open(R+'tools/textpack.py').read()
    for a,b in sub:
        assert a in s,a; s=s.replace(a,b)
    m=type(sys)('tp'); exec(compile(s,'tp','exec'),m.__dict__); return m
def digit(b):
    d=1<<b
    return [('while len(q) % 3 != 1 or len(q) < 4','while (len(q)-1) % %d or len(q) < %d'%(d-1,d)),('for _ in range(4)]','for _ in range(%d)]'%d),
            ('sum(2 * n * w for','sum(%d * n * w for'%b),('w + math.log2(sum(c.values()) / c[s]) / 2','(%d * w + math.log2(sum(c.values()) / c[s])) / 2'%b)]
def digit(b):
    d=1<<b
    return [('while len(q) % 3 != 1 or len(q) < 4','while (len(q) - 1) % '+str(d-1)+' or len(q) < '+str(d)),('for _ in range(4)]','for _ in range(%d)]'%d),
            ('sum(2 * n * w for','sum(%d * n * w for'%b),('w + math.log2(sum(c.values()) / c[s]) / 2','(%d * w + math.log2(sum(c.values()) / c[s])) / 2'%b)]
ONE=[('return int(s[-1] in PAST)','return 0')]
V={'2-bit digits, two codes (chosen)':(2,digit(2),1),'1-bit digits, two codes':(1,digit(1),1),'4-bit digits, two codes':(4,digit(4),1),
   '3-bit digits, two codes':(3,digit(3),1),'2-bit digits, one code':(2,digit(2)+ONE,1),'2-bit, START 14':(2,digit(2)+[('START = 18.0','START = 14.0')],1),
   '2-bit, START 24':(2,digit(2)+[('START = 18.0','START = 24.0')],1)}
def texts(share):
    cap=[]
    class Stop(Exception): pass
    class P:
        def __init__(s,t): cap.append(t); raise Stop
    old=G.textpack.Pack; G.textpack.Pack=P
    src=None
    if not share:
        g=type(sys)('g'); g.__file__=G.__file__; s=open(G.__file__).read(); a='to = x[0] in STRINGS and ('; assert a in s
        exec(compile(s.replace(a,'to = 0 and ('),'g','exec'),g.__dict__); g.textpack.Pack=P
    else: g=G
    try: g.header(*g.names_tables(Path(R+'app/build/gen')))
    except Stop: pass
    return cap[0]
def run(k):
    b,sub,share=V[k]; m=fresh(sub); T=texts(share)
    s,h,c=m.grow(T); s=m.refine(T,s,h,c); cnt=m.uses(s); L=[m.lengths(x) for x in cnt]; pc=len(m.pieces(cnt,h))
    text=sum(b*n*L[i][x] for i in (0,1) for x,n in cnt[i].items())
    ent=sum(n*math.log2(sum(cnt[i].values())/n) for i in (0,1) for x,n in cnt[i].items())
    d=(2*pc+len(cnt[1]))*10; long=max(max(x.values(),default=0) for x in L); tab=4*long
    digits=text//b
    return f"{k:36} text {text/8:7.0f}  dictionary {d/8+tab:5.0f}  all {text/8+d/8+tab:6.0f} B; pieces {pc}; longest code {long}; places up to {digits}; text's entropy {ent/8:.0f}"
if __name__=='__main__':
    with Pool(4) as p:
        for r in p.imap(run,V): print(r,flush=True)
