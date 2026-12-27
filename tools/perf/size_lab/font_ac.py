import os,sys; T=os.environ['TREE'].rstrip('/')+'/'; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),T+'tools']; os.chdir(T)
import sys,math,collections,itertools
from font_model import F,cl,cl5
def q(p): return min(255,max(1,round(p*256)))
class M:
    def __init__(s): s.c=collections.defaultdict(lambda:[0,0])
    def bit(s,ctx,b): s.c[ctx][b]+=1
    def cost(s):
        t=0
        for n0,n1 in s.c.values():
            p=q(n0/(n0+n1)) if n0+n1 else 128
            t-= n0*math.log2(p/256)+n1*math.log2(1-p/256)
        return t/8,len(s.c),sum(a+b for a,b in s.c.values())
def pix(faces,enc,extra=None):
    m=M()
    for f in faces:
        for adv,b,rows in F[f]:
            for y,r in enumerate(rows):
                up=rows[y-1] if y else [0]*len(r)
                up2=rows[y-2] if y>1 else [0]*len(r)
                for x,a in enumerate(r):
                    l=r[x-1] if x else 0; u=up[x]; ul=up[x-1] if x else 0; ur=up[x+1] if x+1<len(r) else 0
                    ll=r[x-2] if x>1 else 0
                    enc(m,a,l,u,ul,ur,ll,up2[x],x,y,len(r),len(rows))
    return m.cost()
def tree(m,pre,v,n,bits):
    node=1
    for i in range(bits-1,-1,-1):
        b=v>>i&1; m.bit((pre,node),b); node=node*2+b
def zfm(c0,c1,cm):
    """zero? / full? / the middle by a 4-bit tree"""
    def e(m,a,*n):
        k=c0(*n); m.bit(('z',k),int(a!=0))
        if a:
            k=c1(*n); m.bit(('f',k),int(a!=15))
            if a!=15: tree(m,('m',cm(*n)),a,16,4)
    return e
def eqm(ce,c0,c1,cm):
    """same as above? then the rest"""
    def e(m,a,*n):
        l,u=n[0],n[1]
        m.bit(('e',ce(*n)),int(a!=u))
        if a!=u:
            if u!=0:
                m.bit(('z',c0(*n)),int(a!=0))
                if a==0: return
            if u!=15:
                m.bit(('f',c1(*n)),int(a!=15))
                if a==15: return
            tree(m,('m',cm(*n)),a,16,4)
    return e
img=['XS','S','B','M']
nb=['l','u','ul','ur','ll','uu','x','y','w','h']
C={
'lu':lambda l,u,ul,ur,ll,uu,*k:(cl(l),cl(u)),
'l':lambda l,u,ul,ur,ll,uu,*k:cl(l),
'u':lambda l,u,ul,ur,ll,uu,*k:cl(u),
'-':lambda *k:0,
'luul':lambda l,u,ul,ur,ll,uu,*k:(cl(l),cl(u),cl(ul)),
'luulur':lambda l,u,ul,ur,ll,uu,*k:(cl(l),cl(u),cl(ul),cl(ur)),
'lu5':lambda l,u,ul,ur,ll,uu,*k:(cl5(l),cl5(u)),
'lu5ul':lambda l,u,ul,ur,ll,uu,*k:(cl5(l),cl5(u),cl(ul)),
'lue':lambda l,u,ul,ur,ll,uu,*k:(cl(l),cl(u),l==ul),
'lueul':lambda l,u,ul,ur,ll,uu,*k:(cl(l),cl(u),cl(ul),l==ul),
'luulure':lambda l,u,ul,ur,ll,uu,*k:(cl(l),cl(u),cl(ul),cl(ur),l==ul),
'l5':lambda l,u,ul,ur,ll,uu,*k:cl5(l),
'u5':lambda l,u,ul,ur,ll,uu,*k:cl5(u),
'grad':lambda l,u,ul,ur,ll,uu,*k:max(0,min(15,l+u-ul))//4,
'grad8':lambda l,u,ul,ur,ll,uu,*k:max(0,min(15,l+u-ul))//2,
'sum':lambda l,u,ul,ur,ll,uu,*k:(l+u)//6,
'sum4':lambda l,u,ul,ur,ll,uu,*k:(l+u+ul+ur)//8,
}
if __name__=='__main__':
    for nm,e in [('zfm lu lu -',zfm(C['lu'],C['lu'],C['-'])),('zfm luul luul -',zfm(C['luul'],C['luul'],C['-'])),
      ('zfm luul luul l',zfm(C['luul'],C['luul'],C['l'])),('zfm luul luul lu',zfm(C['luul'],C['luul'],C['lu'])),
      ('zfm luulur luulur -',zfm(C['luulur'],C['luulur'],C['-'])),
      ('zfm luulur luulur lu',zfm(C['luulur'],C['luulur'],C['lu'])),
      ('zfm luulure luulur l',zfm(C['luulure'],C['luulure'],C['l'])),
      ('zfm lu5ul lu5ul l',zfm(C['lu5ul'],C['lu5ul'],C['l'])),
      ('zfm luul luul grad',zfm(C['luul'],C['luul'],C['grad'])),
      ('eqm lue lu lu -',eqm(C['lue'],C['lu'],C['lu'],C['-'])),
      ('eqm lueul luul luul -',eqm(C['lueul'],C['luul'],C['luul'],C['-'])),
      ('eqm lueul lu lu l',eqm(C['lueul'],C['lu'],C['lu'],C['l'])),
      ('eqm luulure luul luul l',eqm(C['luulure'],C['luul'],C['luul'],C['l'])),
      ('eqm luulure luulur luulur l',eqm(C['luulure'],C['luulur'],C['luulur'],C['l'])),
      ('eqm luulure luulur luulur grad',eqm(C['luulure'],C['luulur'],C['luulur'],C['grad'])),
      ]:
        t,n,d=pix(img,e); s=f"{nm:34} img {t:6.0f} + {n:4} = {t+n:6.0f}  decisions {d}  (own:"
        for f in img: a=pix([f],e); s+=f" {a[0]+a[1]:.0f}"
        a=pix(['L'],e); print(s+f")  L {a[0]:.0f}+{a[1]}, {a[2]}")
