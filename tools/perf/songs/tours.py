#!/usr/bin/env python3
"""tours.py TREE OUTDIR [NAMES]: write the simulator's tours: tour_presets, tour_engines, tour_drums, tour_fx, tour_seq.

Long scripts for loom_host that play every preset, every value of every list, a few of every knob, each effect in each
place it can be, each trick, condition, player and weave, one after the other: for the same-sound check of two trees
(about 35 minutes of sound, half a minute to play). Not music, and not for the FM-1. Write them once (from TREE's presets and kits)
and play the same files with both trees' loom_host: each records tour.wav. tour_knobs.tsv: the knobs and their ranges."""
import collections, json, os, subprocess, sys
HERE=os.path.dirname(os.path.abspath(__file__))
if len(sys.argv)<3: sys.exit(__doc__)
H,OUT=map(os.path.abspath,sys.argv[1:3])
ENG=['knit','rayon','jacquard','bellows','cane','voile','acid','lace','tartan','tulle','sample','slice']
def knobs():
    R=[l.rstrip('\n').split('\t') for l in open(HERE+'/tour_knobs.tsv') if l[0]!='#']; who={'E':ENG+['kit'],'F':map(str,range(20)),'D':map(str,range(30))}
    who={k:list(v) for k,v in who.items()}
    return [(r[0],w,*r[1:6]) for r in R for w in who[r[0]] if r[6]=='*' or w in r[6].split(',')]
P=knobs()
PR=json.loads(subprocess.run([sys.executable,'-B',H+'/tools/gen_presets.py','--json'],capture_output=True,text=True,check=True,cwd=H).stdout)
FIRST={e:next(p['name'] for p in PR if p['engine']==e).replace(' ','_') for e in ENG}
HEAD='master 4096\nbpm 128\nknob 11 ctype reverb\nknob 11 s1x1 plate\nknob 11 cmix 90\nknob 12 ctype delay\nknob 12 camt 60\nknob 12 cmix 90\nwav tour.wav\n'
def out(name,about,lines):
    open(f'{OUT}/{name}.xy','w').write(''.join(f'# {l}\n' for l in about.splitlines())+HEAD+'\n'.join(lines)+'\nwait 1500\nwavstop\n')
def note(t,ns,on=90,off=20,v=100): return [f'play {t} {n} on {v}' for n in ns]+[f'wait {on}']+[f'play {t} {n} off' for n in ns]+[f'wait {off}']
def presets():
    L=[]
    for i,p in enumerate(PR):
        t=2+i%4; L+=[f"preset {t} {p['name'].replace(' ','_')} {p['engine']}",f'knob {t} send1 {30*(i&1)}',f'knob {t} send2 {15*(i&2)}']
        L+=note(t,['C3'],160,10)+note(t,['E4','B4'] if i%3 else ['D5'],160,90,70+i%50)
    for e in('knit','cane','lace','tartan','tulle','rayon'):       # more notes than voices, on one track, then on six: which one gives way
        L+=[f'preset {t} {FIRST[e]} {e}' for t in range(2,8)]+[f'knob {t} r 110' for t in range(2,8)]
        for i in range(48):
            t=2+(i//8 if i<24 else i)%6; n=['C3','D3','E3','G3','A3','C4','D4','E4','G4','A4','C5'][i*3%11]; L+=[f'play {t} {n} on {60+i}','wait 15']+([f'play {t} {n} off'] if i%3==0 else [])
        L+=['wait 100']+[f'play {t} {n} off' for t in range(2,8) for n in('C3','D3','E3','G3','A3','C4','D4','E4','G4','A4','C5')]+['wait 300']
    L+=[f'knob 1 d{k}.decay 127' for k in range(1,12)]+['knob 2 engine kit','knob 3 engine kit']
    for i in range(60): L+=['track %d'%(1+i//4%3),f'drumhit {1+i*7%11} {70+i%50}','wait 9']
    L+=['track 1']
    out('tour_presets','LOOM-8 simulator tour: each of the 176 presets, a low note and a chord; then more notes and hits than voices',L)
def vals(lo,hi,names): return range(lo,hi+1) if names else sorted({lo,lo+(hi-lo)//3,lo+(hi-lo)*2//3+1,hi})
SKIP={'engine','volume','level','send1','send2','pan','brain','chan','player','p1','p2','p3','p4','ap1','ap2','ap3','ap4','x5','rup'}
FXK={'ctype','camt','ctone','cmix','s1k3','s1x1','s1x2','s1x3','s1x4','itype','i1','i2','i3','s2mix','s2x1','s2x2','s2x3','s2x4'}
def engines():
    L=[]
    for n,e in enumerate(ENG):
        t=2+n%6; rows=[(r[2],*map(int,r[3:7])) for r in P if r[0]=='E' and r[1]==e]; d={r[0]:r[4] for r in rows}
        L.append(f'preset {t} {FIRST[e]} {e}')
        modes=[r for r in rows if r[0] in('e1','x1','e2','e4','x2','vmode') and r[3] and r[2]>r[1]]
        for k,lo,hi,nm,df in rows:
            if k in SKIP|FXK or k in('ldest','lspeed','lamt','lx','lx2') or hi<=lo or k.startswith('m1') or k.startswith('m2'): continue
            for v in vals(lo,hi,nm): L.append(f'knob {t} {k} {v}'); L+=note(t,['C4'] if v&1 else ['A3','E5'],70,15)
            L.append(f'preset {t} {FIRST[e]} {e}')
        for k,lo,hi,nm,df in modes:                       # each model/wave with its other knobs low and high
            for v in range(lo,hi+1):
                for x in (10,64,120):
                    L.append(f'knob {t} {k} {v}')
                    for o in('e1','e2','e3','e4'):
                        r=next((r for r in rows if r[0]==o),None)
                        if o!=k and r and not r[3]: L.append(f'knob {t} {o} {x*r[2]//127}')
                    L+=note(t,['C3'],60,0)+note(t,['G4','D6'],60,10)
        L.append(f'preset {t} {FIRST[e]} {e}')
        for w in range(1,8):                              # the LFO: each type, on each target, slow to fast
            for ld in range(4):
                L+=[f'knob {t} ltype {w}',f'knob {t} ldest {ld}',f'knob {t} lspeed {(w*3+ld*5)%16}',f'knob {t} lamt {20 if ld&1 else 120}',f'knob {t} lx {(w+ld)%4}']+note(t,['C4','G4'],140,10)
        L.append(f'preset {t} {FIRST[e]} {e}')
        for m in range(0,24):                             # the mod envelopes on each target
            L+=[f'knob {t} m1tgt {m}',f'knob {t} m1amt {110 if m&1 else 10}',f'knob {t} m1a 20',f'knob {t} m1d 50',f'knob {t} m2tgt {23-m}',f'knob {t} m2amt 100',f'knob {t} m2d 40',f'knob {t} m2loop {m&1}']+note(t,['E4'],110,10)
        L.append(f'preset {t} {FIRST[e]} {e}')
        if e!='acid':
            for ft in range(6):                           # each filter with its cutoff and resonance moving under a held chord
                L+=[f'knob {t} ftype {ft}',f'play {t} C3 on 100',f'play {t} G4 on 90']
                for c in range(0,8): L+=[f'knob {t} cut {c*18}',f'knob {t} res {127-c*17}',f'knob {t} pan {c*18}','wait 25']
                L+=[f'play {t} C3 off',f'play {t} G4 off','wait 30']
        L.append(f'preset {t} {FIRST[e]} {e}')
    L+=['preset 2 knit knit','preset 3 rayon rayon','knob 2 send1 60','knob 3 send2 60','knob 9 lamt 120','knob 9 lx 15','knob 9 lx2 15']
    for w in range(1,8):                                  # the shared LFO: each type on each target
        for ld in range(12): L+=[f'knob 9 ltype {w}',f'knob 9 ldest {ld}',f'knob 9 lspeed {(w*3+ld*5)%16}']+note(2,['C4','G4'],60,0)+note(3,['E3'],60,5)
    L.append('knob 9 ltype 0')
    for v in range(0,128,8): L+=[f'knob 2 ltype {1+v//8%4}',f'knob 2 ldest {2+v//32%2}',f'knob 2 lx {v}',f'knob 2 lx2 {v}','knob 2 lspeed 9','knob 2 lamt 110']+note(2,['C4','G4'],170,10)   # its fade, in and out
    for v in(0,40,127):
        for k in('fenv','cut'): L+=[f'knob 11 {k} {v}',f'knob 12 {k} {v}']+note(2,['C4'],80,10)
    out('tour_engines','LOOM-8 simulator tour: each synth engine: every value of every list, four of every knob, each model with its\nother knobs low, middle and high, each LFO type and target, each mod envelope target, each filter with its knobs moving',L)
KEYS=['F3','F#3','G3','G#3','A3','A#3','B3','C4','C#4','D4','D#4']
def drums():
    L=[]
    D=collections.defaultdict(list)
    for r in P:
        if r[0]=='D': D[int(r[1])].append((r[2],*map(int,r[3:7])))
    h=lambda on=90,v=110:[f'drumhit 1 1 {v}',f'wait {on}']
    for m in sorted(D):
        d={r[0]:r for r in D[m]}; base=[f'knob 1 d1.model {m}']+[f'knob 1 d1.{k} {d[k][4]}' for k in('k1','k2','k3','k4') if k in d]+['knob 1 d1.volume 90']
        L+=base+h()
        for k in('k1','k2','k3','k4','k5','k6','k7','k8'):
            if k in d and d[k][2]>0:
                for v in vals(*d[k][1:4]): L.append(f'knob 1 d1.{k} {v}'); L+=h(70)
                L.append(f'knob 1 d1.{k} {d[k][4]}')
        for x in ((0,0,0,0),(127,127,127,127),(127,0,127,0),(0,127,0,127)): L+=[f'knob 1 d1.{k} {x[i]*d[k][2]//127}' for i,k in enumerate(('k1','k2','k3','k4')) if k in d]+h(70)
        L+=base
        for md in range(6): L+=[f'knob 1 d1.mode {md}']+h(50)+h(50,60)
        L.append('knob 1 d1.mode 0')
        for ft in range(4): L+=[f'knob 1 d1.ftype {ft}','knob 1 d1.cut 60','knob 1 d1.res 100',f'knob 1 d1.fenv {110 if ft&1 else 20}','knob 1 d1.fdecay 50',f'knob 1 d1.drive {40*ft}',f'knob 1 d1.lag {30*(ft&1)}',f'knob 1 d1.attack {12*(ft>>1)}',f'knob 1 d1.decay {127-30*ft}',f'knob 1 d1.pan {40*ft}']+h(80)
        L+=['knob 1 d1.cut 127','knob 1 d1.res 0','knob 1 d1.fenv 64','knob 1 d1.drive 0','knob 1 d1.lag 0','knob 1 d1.attack 0','knob 1 d1.decay 127','knob 1 d1.pan 64','knob 1 d1.ftype 0']
    for name in subprocess.run([sys.executable,'-B',H+'/tools/gen_kits.py','--names'],capture_output=True,text=True,cwd=H).stdout.split('\n'):
        if not name.strip(): continue
        L+=[x for x in subprocess.run([sys.executable,'-B',H+'/tools/gen_kits.py','--xy',name.strip()],capture_output=True,text=True,cwd=H).stdout.split('\n') if x.strip()]
        for k in range(1,12): L+=[f'drumhit 1 {k} {60+5*k}','wait 70']
    L+=['knob 1 d1.send1 40','knob 1 d3.send2 40']                # the kit's own track knobs: its bus, filter, LFO, envelopes
    K=[(r[2],*map(int,r[3:7])) for r in P if r[0]=='E' and r[1]=='kit' and r[2] not in SKIP|FXK]
    beat=['drumhit 1 1 110','drumhit 1 3 70','wait 45','drumhit 1 2 100','drumhit 1 4 90','wait 55']
    for k,lo,hi,nm,df in K:
        if hi>lo:
            for v in vals(lo,hi,nm): L+=[f'knob 1 {k} {v}']+beat
            L.append(f'knob 1 {k} {df}')
    for a in(0,70,127):
        for b in(0,70,127):
            for c in(0,64,127): L+=[f'knob 1 e1 {a}',f'knob 1 e2 {b}',f'knob 1 e3 {c}',f'knob 1 e4 {127-a}']+beat
    for k in('e1','e2','e3','e4'): L.append(f'knob 1 {k} {next(r[4] for r in K if r[0]==k)}')
    for w in range(1,8):
        for ld in range(6): L+=[f'knob 1 ltype {w}',f'knob 1 ldest {ld}',f'knob 1 lspeed {(w*3+ld*5)%16}','knob 1 lamt 120',f'knob 1 lx {w%4}']+beat
    L.append('knob 1 ltype 0')
    out('tour_drums','LOOM-8 simulator tour: each of the 30 drum models: four values of each knob, the corners, each play mode, each filter;\nthen every factory kit, key by key',L)
FXN=['off','drive','rat','fold','crush','ring','tilt','tape','sampler','lofi','tremolo','phaser','univibe','chorus','juno','autowah','delay','rumble','reverb','gate']
S1=('camt','ctone','s1k3','s1x1','s1x2','s1x3','s1x4','cmix'); S2=('i1','i2','i3','s2x1','s2x2','s2x3','s2x4','s2mix')
R={(int(r[1]),r[2]):(int(r[3]),int(r[4]),int(r[5]),int(r[6])) for r in P if r[0]=='F'}
hit=lambda ms:['play 2 C3 on 110','play 2 G4 on 90','drumhit 1 1 110','drumhit 1 3 90',f'wait {ms}','play 2 C3 off','play 2 G4 off']
def one(t,keys,typ,ef,ms,modes=True):
    """effect EF in track T's slot: each knob's four values, then each mode with its knobs low and high, then its knobs moving"""
    L=[f'knob {t} {typ} {ef}',f'knob {t} {keys[7]} 100']; k1=[k for k in S1[:7]]
    for a,k in zip(k1,keys):
        lo,hi,nm,df=R[ef,a]
        for v in vals(lo,hi,nm or hi<30): L.append(f'knob {t} {k} {v}'); L+=hit(ms)
        L.append(f'knob {t} {k} {df}')
    if modes:
        for a,k in zip(k1,keys):
            lo,hi,nm,df=R[ef,a]
            if hi<30:
                for v in range(lo,hi+1):
                    for x in(15,110):
                        L+=[f'knob {t} {k} {v}']+[f'knob {t} {q} {x*R[ef,b][1]//127}' for b,q in zip(k1,keys) if R[ef,b][1]>=30 and b!='s1x4']+hit(ms)
        L+=['play 2 C3 on 110','play 2 E4 on 100']
        for i in range(24): L+=[f'knob {t} {k} {(i*(11+7*j))%128*R[ef,a][1]//127}' for j,(a,k) in enumerate(zip(k1,keys)) if R[ef,a][1]>=30]+['wait 12']+(['drumhit 1 2 100'] if i%6==0 else [])
        L+=['play 2 C3 off','play 2 E4 off','wait 60']
    return L
MS=('camount','ctone','ck3','cx1','cx2','cx3','cx4','cmix')
def fx():
    L=['preset 2 knit knit','knob 2 e1 2','knob 2 a 0','knob 2 level 90']
    for ef in range(1,20): L+=[f'say slot 1: {FXN[ef]}']+one(2,S1,'ctype',ef,60)
    L.append('knob 2 ctype 0')
    for ef in range(1,20): L+=one(2,S2,'itype',ef,50,False)
    for a,b in ((1,18),(18,1),(16,18),(8,16),(3,11),(13,14),(19,17),(6,7)): L+=[f'knob 2 ctype {a}',f'knob 2 itype {b}','knob 2 cmix 70','knob 2 s2mix 60']+hit(120)
    L+=['knob 2 ctype 0','knob 2 itype 0']
    for ef in range(1,20): L+=one(1,S1,'ctype',ef,50)
    L+=['knob 1 ctype 0','knob 2 send1 90','knob 1 send1 60']
    for ef in range(1,20): L+=one(11,S1,'ctype',ef,60)
    L+=['knob 11 ctype 18','knob 2 send2 90','knob 1 send2 60']
    for ef in range(1,20): L+=one(12,S1,'ctype',ef,50,False)
    L+=['knob 12 ctype 16']
    for ef in range(1,20): 
        L+=[f'mst color {ef}','mst cmix 100']
        for a,k in zip(S1[:7],MS):
            for v in (0,50,127): L+=[f'mst {k} {v*R[ef,a][1]//127}']+hit(40)
    L+=['mst color 0']
    for k in('lo','mid','hi','clip','perc','mel','comp','pump','pumpby','release','accent','level','dfilt','melf','mfilt','fres'):
        for v in(0,30,64,100,127): L+=[f'mst {k} {v}']+hit(50)
        L.append(f'mst {k} {100 if k in("perc","mel","level") else 0 if k in("clip","comp","pump","pumpby","accent","fres") else 64}')
    for v in range(0,128,4): L+=[f'mst dfilt {v}',f'mst melf {127-v}',f'mst mfilt {(v*3)%128}',f'mst fres {v}']+hit(25)
    out('tour_fx','LOOM-8 simulator tour: each effect on slot 1 of a synth track, on slot 2, on a kit, as each send and on the master:\nfour values of each knob, each mode with its knobs low and high, its knobs moving; the master knobs and filters',L)
TR=["pulse","hold","multiply","velocity","rampup","rampdown","random","porta","bend","tonality","jump","skiplock","skiptrick","skip","flam"]
def seqs():
    L=['preset 2 knit knit','preset 3 rayon rayon','preset 4 knit knit','knob 2 send1 30','songloop 1']
    def base(p=1,n=16,sc='2'):
        o=[f'pat {t} {p} {n} {sc}' for t in(1,2,3)]
        o+=[f'hits 1 {p} 1 x...x...x...x...',f'hits 1 {p} 2 ....x.......x..g',f'hits 1 {p} 3 xgxgXgxgxgxgXgxg']
        o+=[f'notes 2 {p} {1+4*i} 3 {80+10*i} {x}' for i,x in enumerate(('C4','E4 G4','A3','F4 A4 C5'))]+[f'notes 3 {p} {1+2*i} 1 90 {x}' for i,x in enumerate(('C5','D5','E5','G5','A5','G5','E5','D5'))]
        return o
    go=lambda b:['tap PLAY',f'bars {b}','tap PLAY','wait 60']
    L+=base()+['scenedef 1 1 1 1','song 1:64']
    for g in("swing","lilt","weave","stretch","drunk","jitter","accent","lazy","push pull","sway","swell"):
        for a in(-90,40,99):
            L+=[f'groove {g.replace(" ","_")}']+[f'pat {t} 1 16 2 {n} {a}' for t,n in((1,0),(2,0),(3,0))]+go(1)
    for t in(1,2,3): L.append(f'pat {t} 1 16 2 0 0')
    for sc in("h","1","3","4","5","6","8","16"): L+=[f'pat 1 1 16 {sc}',f'pat 2 1 16 2',f'pat 3 1 16 {sc}']+go(1)
    for sh in range(0,6): L+=[f'pat 3 1 {(16,15,7,12,5,9)[sh]} 1 {(0,40,80,100,20,60)[sh]} 0 {sh}']+go(1)
    for i,k in enumerate(TR):                       # each trick, low, middle, high, on notes and on a kit's step
        for v in((1,5,10) if k!='jump' else (1,6,12,17,22)):
            m=[':0',':1',':2'][v%3] if k.startswith('skip') else ''
            L+=base()+[f'trick 2 1 {5+4*(v%2)} {k} {v}{m}',f'trick 3 1 3 {k} {v}{m}',f'trick 1 1 5 {k} {v}{m}',f'trick 1 1 9 {k} {v}{m} 3']+go(1 if v!=5 else 2)
    L+=base()
    CO=['25','50','75','99','1:2','2:2','1:3','2:3','3:3','1:4','4:4','1:8','8:8','FILL','FILL50','LAST','LAST25','NOTFILL']
    for i in range(0,len(CO),3):
        L+=base()+[f'chance 2 1 {1+4*j} {c}' for j,c in enumerate(CO[i:i+3])]+[f'chance 3 1 {1+4*j} {c}' for j,c in enumerate(CO[i:i+3])]+[f'chance 1 1 {5+4*j} {c} 3' for j,c in enumerate(CO[i:i+3])]+go(4)
    L+=base()
    for f in("mute","stutter","repeat","echo","build","floor","jumble","warble","pan","octave","chop","ring"):
        for g in('perc','mel'): L+=['tap PLAY','bars 0.25',f'throw {f} on {g}','bars 1',f'throw {f} off {g}','bars 0.25','tap PLAY']
    L+=['notes 2 1 1 7 90 C4 E4 G4 B4','notes 2 1 9 8 80 F3 A4 C5']
    for p in range(1,5):                            # each player: its four knobs and the arp's four
        for k in('p1','p2','p3','p4','ap1','ap2','ap3','ap4'):
            for v in(range(16) if k in('p1','p2','p3') else (0,1,2,3,4,64,127)):
                L+=[f'knob 2 player {p}',f'knob 2 p1 {"1/32" if p==1 else 9}',f'knob 3 player {p}',f'knob 3 p1 {"1/32" if p==1 else 9}',f'knob 2 {k} {v}',f'knob 3 {k} {v}']+go(1)
            L+=['knob 2 player 0','knob 3 player 0','preset 2 knit knit','preset 3 rayon rayon']
    L+=base(2)+['notes 2 2 3 6 100 D4 F4','notes 3 2 2 1 70 B4','hits 1 2 4 ..x...x...x..x..']
    for r in('bars','steps','rhythm','pitch'):
        for t in(1,2,3): L+=[f'weave {t} 3 1 2 {r}']
        L+=['scenedef 1 3 3 3']+go(2)+['scenedef 1 1 1 1']+[f'weaveset 2 3 2 {r}',f'weaveset 3 2 2 {r}','wvpat 1 16','wvstep 1 3 2,3 4','wvstep 1 9 1,2,t 6','sceneweave 1 1']+go(2)
    L+=['wvpat 1 16']
    for b in range(5): L+=[f'knob 2 brain {b}',f'knob 3 brain {4-b}','pat 9 1 16','notes 9 1 1 8 100 C4 E4 G4','notes 9 1 9 8 100 A3 C4 E4','scenedef 1 1 1 1 - - - - - 1']+go(1)
    for i in range(12): L+=[f'nudge {1+i%3} 1 {1+4*(i%4)} {(-40,-10,15,45)[i%4]}'] 
    L+=go(1)+['euc 1 1 3 5 13 2 90','euc 3 1 1 7 16 1 80 D5']+go(2)
    for m in('step','linear','ease_in','ease_out','smooth'): L+=['modpat 1 16','scenemod 1 1',f'modlane 1 2 cut {m}','modval 1 2 cut 1 20 5 110 9 40 13 90']+go(1)
    for e in('knit','cane','lace','tulle','rayon'):          # eight chords on one step, and every sound of three kits: who gives way
        L+=[f'preset {t} {FIRST[e]} {e}' for t in range(1,9)]+[f'pat {t} 4 16 2' for t in range(1,9)]+[f'notes {t} 4 {st} 4 100 {n}' for t in range(1,9) for st,n in((1,'C3 E3 G3 B3'),(2,'D3 F3 A3 C4'),(3,'E4 G4 B4 D5'),(9,'C4 E4 G4 B4'),(10,'F4 A4 C5 E5'))]
        L+=['scenedef 1 4 4 4 4 4 4 4 4']+go(1)
    for m in(13,17,20,24,27,29):
        for t in(1,2,3): L+=[f'knob {t} engine kit']+[f'knob {t} d{k}.model {(m+k%3)%30}' for k in range(1,12)]+[f'knob {t} d{k}.decay 127' for k in range(1,12)]+[f'pat {t} 5 16 2']+[f'hits {t} 5 {k} xx..x.x.........' for k in range(1,12)]
        L+=['scenedef 1 5 5 5 - - - - -']+go(1)
    out('tour_seq','LOOM-8 simulator tour: the sequencer: each groove, scale and length, each trick, condition, throw and player with its\nknobs, the weaves, harmony, nudges, euclid, each MOD curve',L)
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True)
    for n,f in {'tour_presets':presets,'tour_engines':engines,'tour_drums':drums,'tour_fx':fx,'tour_seq':seqs}.items():
        if not sys.argv[3:] or n in sys.argv[3:]: f()
