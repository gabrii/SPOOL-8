import os,sys; T=os.environ['TREE'].rstrip('/')+'/'; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),T+'tools']; os.chdir(T)
import sys,math,collections
import gen_font as g
F={}
for e in g.SIZES:
    h,glyphs=g.render(*e[1:])
    L=[]
    for i,(adv,bw,cell) in enumerate(glyphs):
        bx,by,w,bh=g.ink_box(cell,bw,h)
        L.append((adv,(bx,by,w,bh),[[cell[(by+y)*bw+bx+x] for x in range(w)] for y in range(bh)]))
    F[e[0]]=L
cl=lambda a:0 if a==0 else 2 if a==15 else 1
def cl5(a): return 0 if a==0 else 1 if a<6 else 2 if a<11 else 3 if a<15 else 4
def H(cnt):
    n=sum(cnt.values()); return -sum(v*math.log2(v/n) for v in cnt.values() if v) if n else 0
def huffbits(cnt):
    l=g.huff_lengths(dict(cnt)) if cnt else {}
    return sum(cnt[k]*l[k] for k in cnt), len(l)
def run(name,ctxf,faces,shared):
    tot=0;hub=0;tab=0;out=[]
    groups=[faces] if shared else [[f] for f in faces]
    for gr in groups:
        c=collections.defaultdict(collections.Counter)
        for f in gr:
            for adv,b,rows in F[f]:
                for y,r in enumerate(rows):
                    up=rows[y-1] if y else [0]*len(r)
                    for x,a in enumerate(r):
                        c[ctxf(r,up,x)][a]+=1
        e=sum(H(v) for v in c.values())/8
        hb=[huffbits(v) for v in c.values()]
        hu=sum(b for b,_ in hb)/8; t=sum(12+n for _,n in hb)
        tot+=e;hub+=hu;tab+=t
        out.append(f"{'+'.join(gr)}:{e:.0f}/{hu:.0f}+{t}")
    print(f"{name:26} {'shared' if shared else 'own':6} entropy {tot:6.0f}  huffman {hub:6.0f} + tables {tab}   ",' '.join(out))
L=lambda r,x:r[x-1] if x else 0
UR=lambda u,x:u[x+1] if x+1<len(u) else 0
UL=lambda u,x:u[x-1] if x else 0
M={'left':lambda r,u,x:cl(L(r,x)),
 'left,up':lambda r,u,x:(cl(L(r,x)),cl(u[x])),
 'left5,up5':lambda r,u,x:(cl5(L(r,x)),cl5(u[x])),
 'left,up,upright':lambda r,u,x:(cl(L(r,x)),cl(u[x]),cl(UR(u,x))),
 'left,up,upleft':lambda r,u,x:(cl(L(r,x)),cl(u[x]),cl(UL(u,x))),
 'l,u,ul,ur':lambda r,u,x:(cl(L(r,x)),cl(u[x]),cl(UL(u,x)),cl(UR(u,x))),
}
img=['XS','S','B','M']
if __name__=='__main__':
    for n,f in M.items():
        for sh in (False,True): run(n,f,img,sh)
    print('L'); 
    for n,f in M.items(): run(n,f,['L'],False)
    # rows equal to the one above
    for f in F:
        n=eq=px=epx=0
        for adv,b,rows in F[f]:
            for y,r in enumerate(rows):
                n+=1;px+=len(r)
                if y and r==rows[y-1]: eq+=1;epx+=len(r)
        print(f,'rows',n,'equal to the one above',eq,'pixels',px,'in equal rows',epx)
