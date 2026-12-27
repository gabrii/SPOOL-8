# every text of the C source and gen_cards.py: main's against the packing branch's
import re,subprocess,sys
def src(rev,f): return subprocess.run(['git','show',f'{rev}:{f}'],capture_output=True,text=True).stdout
def files(rev): return [f for f in subprocess.run(['git','ls-tree','-r','--name-only',rev,'app','tools'],capture_output=True,text=True).stdout.split() if re.fullmatch(r'app/(dsp/|seq/)?[^/]+\.[ch]',f) and not f.endswith('names.h')]
C=r'"(?:[^"\\]|\\.)*"'
def texts(rev):
    out={}; tabs={}
    for f in files(rev):
        s=re.sub(rf"({C})|/\*.*?\*/|//[^\n]*",lambda m:m[1] or ' ',src(rev,f),flags=re.S)
        s=re.sub(r'^\s*#\s*include.*$','',s,flags=re.M)
        for m in re.finditer(r'const char \*const (\w+)\[[^\]]*\](?:\[[^\]]*\])? = \{(.*?)\};',s,flags=re.S): tabs[m[1]]=[x[1:-1] for x in re.findall(C,m[2])]
        for m in re.finditer(r'\bNAMES(?:_H)?\((\w+),[^,"]*,((?:\s|,|%s)*)\)'%C,s): tabs[m[1]]=[x[1:-1] for x in re.findall(C,m[2])]
        for x in re.findall(C,s): out.setdefault(x[1:-1],set()).add(f)
        for x in re.findall(r'\b(?:NM|T)\((\w+)\)',s): out.setdefault(x.replace('_pc',' %').replace('_',' '),set()).add(f)
    return out,tabs
a,ta=texts('upstream/main'); b,tb=texts('HEAD')
print(len(a),len(b),'texts;',len(ta),len(tb),'tables')
print('only main:',sorted((k,sorted(v)) for k,v in a.items() if k not in b)); print('only packed:',sorted((k,sorted(v)) for k,v in b.items() if k not in a))
for k in sorted(set(ta)&set(tb)):
    x,y=[t for t in ta[k] if t],[t for t in tb[k] if t]
    if x!=y: print('table differs',k,[p for p in zip(x,y) if p[0]!=p[1]][:5],len(x),len(y))
print('tables only main',sorted(set(ta)-set(tb))); print('tables only packed',sorted(set(tb)-set(ta)))
print('=====')
f=lambda k,v:not re.match(r'cc \d',k) and v!={'app/dsp/bass303.c'}
print('only main:',[k for k,v in a.items() if k not in b and f(k,v)]); print('only packed:',[k for k,v in b.items() if k not in a and f(k,v)])
P={tuple(x for x in v if x) for v in tb.values()}
print('main tables with no equal packed one:',[(k,v[:6]) for k,v in ta.items() if v and tuple(x for x in v if x) not in P])
