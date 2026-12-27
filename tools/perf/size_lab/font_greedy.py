import os,sys; T=os.environ['TREE'].rstrip('/')+'/'; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),T+'tools']; os.chdir(T)
import sys,math,collections,itertools
from font_model import F,cl
from font_ac import q
img=['XS','S','B','M']
S={'e':[], 'z':[], 'f':[], 'm0':[],'m1':[],'m2':[],'m3':[]}
for f in img:
    for adv,b,rows in F[f]:
        w,h=b[2],b[3]; E=[[0]*(w+2) for _ in range(h+1)]
        for y,r in enumerate(rows):
            up=rows[y-1] if y else [0]*w; uu=rows[y-2] if y>1 else [0]*w
            for x,a in enumerate(r):
                l=r[x-1] if x else 0; u=up[x]; ul=up[x-1] if x else 0; ur=up[x+1] if x+1<w else 0; ll=r[x-2] if x>1 else 0
                g_=max(0,min(15,l+u-ul))
                ft={'l':cl(l),'u':cl(u),'ul':cl(ul),'ur':cl(ur),'ll':cl(ll),'uu':cl(uu[x]),
                    'El':E[y+1][x],'Eu':E[y][x+1],'Eul':E[y][x],'Eur':E[y][x+2] if x+1<w else 0,'x0':x==0,'y0':y==0,'xl':x==w-1,'yl':y==h-1,
                    'l>u':l>u,'g8':g_>7,'g4':g_//4,'l8':l>7,'u8':u>7,'ur0':ur==0,'ul8':ul>7,'ur8':ur>7,'ur15':ur==15,'l0':l==0,'u0':u==0,'l15':l==15,'u15':u==15,'ul0':ul==0,'face':f,'big':f=='M'}
                E[y+1][x+1]=int(a==u)
                S['e'].append((ft,int(a!=u)))
                if a!=u:
                    if u:
                        S['z'].append((ft,int(a!=0)))
                        if not a: continue
                    if u!=15:
                        S['f'].append((ft,int(a!=15)))
                        if a==15: continue
                    n=1
                    for i in range(3,-1,-1):
                        bb=a>>i&1; ft2=dict(ft); ft2['n']=n; S['m%d'%(3-i)].append((ft2,bb)); n=n*2+bb
def cost(k,fs):
    c=collections.defaultdict(lambda:[0,0])
    for ft,b in S[k]: c[tuple(ft[f] for f in fs)][b]+=1
    t=0
    for n0,n1 in c.values():
        p=q(n0/(n0+n1)); t-=n0*math.log2(p/256)+n1*math.log2(1-p/256)
    return t/8+len(c),len(c)
feats=[f for f in S['e'][0][0]]
tot=0
for k in S:
    cur=['n'] if k[0]=='m' else []; best=cost(k,cur); print(k,len(S[k]),'start',best)
    while 1:
        r=min(((cost(k,cur+[f]),f) for f in feats if f not in cur))
        if r[0][0]>best[0]-2: break
        cur.append(r[1]); best=r[0]; print('   +',r[1],'%.0f (%d)'%best)
    tot+=best[0]
print('total',tot)
