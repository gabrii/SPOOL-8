import os,sys; T=os.environ['TREE'].rstrip('/')+'/'; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),T+'tools']; os.chdir(T)
import text_formats,math
m=text_formats.fresh([('        self.digits = []','        self.seqs, self.halves, self.order, self.size = seqs, halves, order, size\n        self.digits = []')])
P=m.Pack(text_formats.texts(1)); H=P.halves; order=P.order[0]; sz=P.size[0]; n=len(order); now=(2*n+P.second)*10/8
print('now',round(now),'B;',n,'pieces, second',P.second)
chars=sum(len(s)==1 for s in order)
# one numbering: groups by code length (order inside a group is free); uncoded pieces last (order free too)
groups={}
for s in order: groups.setdefault(sz.get(s,99),[]).append(s)
best=None
for key in ('first','second'):
    k=0 if key=='first' else 1
    # sort each group by its half's number; the numbers depend on the order: iterate to a steady state
    o=list(order)
    for _ in range(30):
        at={s:i for i,s in enumerate(o)}
        new=[]
        for g in sorted(groups): new+=sorted(groups[g],key=lambda s:(len(s)==1, at[H[s][k]] if len(s)>1 else s[0], at[H[s][1-k]] if len(s)>1 else 0))
        if new==o: break
        o=new
    at={s:i for i,s in enumerate(o)}
    v=[at[H[s][k]] if len(s)>1 else s[0] for s in o]
    for B in (4,8,16,32):
        w=0; blocks=[v[i:i+B] for i in range(0,n,B)]
        spread=[max(b)-min(b) for b in blocks]
        for W in range(3,11):
            bad=sum(x>=1<<W for x in spread)
            if bad==0:
                tot=(len(blocks)*10+n*W+n*10+P.second*10)/8
                if best is None or tot<best[0]: best=(tot,key,B,W)
                break
        # a width of its own for each block (4 bits more), places by running sums need an index: a 12-bit start each
        tot=(len(blocks)*(10+12)+sum(len(b)*max(1,(x).bit_length()) for b,x in zip(blocks,spread))+n*10+P.second*10)/8
        if tot<best[0]: best=(tot,key+' own width',B,0)
print('sorted halves, a base for each block: best',best,'saves',round(now-best[0]),'B before its code')
two=sum(len(s)==2 for s in order); print('pieces of two characters',two,'of three or more',sum(len(s)>2 for s in order),'characters',chars)
# chars need no second half and no table if numbered as themselves: 
print('characters as an 7-bit list, no halves:',round(chars*(20-7)/8),'B less, a compare more')
