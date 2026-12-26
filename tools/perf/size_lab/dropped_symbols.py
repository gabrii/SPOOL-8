# C strings of the app (comments out) that have one of the marks the trimmed fonts lack, outside the simulator's own and formats
import re,sys,glob
T=sys.argv[1]; M=set('"$&*=@[\\]`{|}')
tok=re.compile(r'/\*.*?\*/|//[^\n]*|"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)+\'',re.S)
for f in sorted(glob.glob(T+'/app/*.c')+glob.glob(T+'/app/dsp/*.c')+glob.glob(T+'/app/seq/*.c')+glob.glob(T+'/app/*.h')):
    s=open(f,encoding='utf8').read()
    if f.endswith('host.c'): continue
    for m in tok.finditer(s):
        t=m[0]
        if t[0]!='"': continue
        v=t[1:-1].encode().decode('unicode_escape',errors='replace')
        if set(v)&M:
            ln=s.count('\n',0,m.start())+1; line=s.split('\n')[ln-1].strip()
            if line.startswith('#include') or 'printf' in line or '_Static_assert' in line: continue
            print(f"{f[len(T)+1:]}:{ln}: {t[:60]}   | {line[:90]}")
