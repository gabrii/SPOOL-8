# what the strongest compressors make of all texts (one block, nothing readable alone): the floor for any text format
import sys,re,pathlib,subprocess,lzma,zlib,bz2,math,collections
sys.dont_write_bytecode=True
R=sys.argv[1]; sys.path.insert(0,R+'/tools')
import gen_cards as g, textpack
seen=[]; orig=textpack.Pack
def spy(texts,*a):
    p=orig(texts,*a); seen.append((list(texts),p)); return p
textpack.Pack=spy
g.header(*g.names_tables(pathlib.Path(R+'/app/build/gen')))
t,p=seen[0]; t=[x if isinstance(x,str) else ''.join(map(chr,x)) for x in t]
b='\0'.join(sorted(t)).encode('latin1'); o=pathlib.Path(sys.argv[2]); o.mkdir(exist_ok=True); (o/'t').write_bytes(b)
print('texts',len(t),'bytes',len(b),'| here',sum(map(len,p.digits))/4+len(p.own)/4,'+ tables')
print('xz',len(lzma.compress(b,format=lzma.FORMAT_RAW,filters=[{'id':lzma.FILTER_LZMA2,'preset':9,'lc':4,'lp':0,'pb':0}])),'bz2',len(bz2.compress(b)))
for c in (['brotli','-q','11','-w','24','-c',str(o/'t')],['zstd','-22','--ultra','-c','-q',str(o/'t')]): print(c[0],len(subprocess.run(c,capture_output=True).stdout))
subprocess.run([str(pathlib.Path.home()/'.cargo/bin/upkr'),'-9',str(o/'t'),str(o/'u')],capture_output=True); print('upkr',(o/'u').stat().st_size)
# a mix of orders 0..5 with logistic mixing, bit by bit, learning as it goes (about what paq does)
def paq(b,orders=(0,1,2,3,4,6)):
    st=lambda x: math.log(x/(1-x)); sq=lambda x: 1/(1+math.exp(-x))
    T=[collections.defaultdict(lambda:[.5,0]) for _ in orders]; W=collections.defaultdict(lambda:[.3]*(len(orders)+1)); bits=0; h=b''; word=0
    for c in b:
        ctx=[h[len(h)-o:] if o else b'' for o in orders]; node=1
        for i in range(7,-1,-1):
            y=c>>i&1; es=[T[k][(ctx[k],node)] for k in range(len(orders))]
            xs=[st(min(max(e[0],.001),.999))*(1 if e[1] else 0) for e in es]+[.3]; w=W[sum(1 for e in es if e[1])]
            q=min(max(sq(sum(a*x for a,x in zip(w,xs))),.0005),.9995); bits-=math.log2(q if y else 1-q)
            for j,x in enumerate(xs): w[j]+=.02*x*(y-q)
            for e in es: e[1]+=1; e[0]+=(y-e[0])/min(e[1]+.6,30)
            node=node*2+y
        h=(h+bytes([c]))[-6:]
    return bits/8
print('context mixing (a paq-like model)',round(paq(b)))
