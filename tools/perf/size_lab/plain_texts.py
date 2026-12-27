import os,sys; T=os.environ['TREE'].rstrip('/')+'/'; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),T+'tools']; os.chdir(T)
import re,sys,collections,pathlib
import gen_cards as g
C=g.C_TEXT
# the plain texts still in the image (rodata of the elf), and where the app's sources have them
import struct
d=open('app/build/loom.elf','rb').read()
img=set(re.findall(rb'(?<=\0)[ -~]{2,60}(?=\0)',d[:]))
KEY='title_sub say_bs say_no_bs say_sb say_no_sb list_pick_b list_act_b list_add_bb setup_row ui_tb mv_said set_name text_c text_r put_s msg_c s_cat s_cat2 kv kv0 kn kname kname_raw list_add list_pick list_head list_act list_menu say say_no say_bs say_sb say_no_bs say_no_sb ui_t ui_tf ui_tw text_w cv_text text_c text_r text_fit wrap segs sp_cat sp_text sp_item s_eq title_sub title_sub_b setup_row setup_row_b hash_s s_num s_num_s list_add_b list_paste ann_say bpe_num list_note'.split()
where=collections.defaultdict(list)
for p in sorted((g.APP).glob('*.c'))+sorted((g.APP/'dsp').glob('*.c'))+sorted((g.APP/'seq').glob('*.c')):
    if p.name in('host.c','bench.c','names.h','web.c','render.c'): continue
    s=re.sub(rf"({C})|/\*.*?\*/",lambda m:m[1] or ' '*0+re.sub(r'[^\n]',' ',m[0]),p.read_text(),flags=re.S)
    s=re.sub(rf"\bNAMES(?:_H)?\((?:[^()\"]|{C})*\)",lambda m:re.sub(r'[^\n]',' ',m[0]),s)
    for m in re.finditer(C,s):
        t=m[0][1:-1]
        if t.encode() not in img or '#include' in s[s.rfind('\n',0,m.start())+1:m.start()]: continue
        i=m.start()-1;dp=0;fn='?';arg=0
        while i>0:
            c=s[i]
            if c in ')]}': dp+=1
            elif c in '([{':
                if dp: dp-=1
                else:
                    w=re.search(r'(\w+)\s*$',s[:i][-40:]); fn=(w[1] if w else c) if c=='(' else c
                    if c=='(' and not w: i-=1; continue
                    break
            elif c==';' and not dp: fn=';'; break
            i-=1
        where[t].append((p.name,s.count('\n',0,m.start())+1,fn))
tot=sum(len(t)+1 for t in where); print(len(where),'texts',tot,'bytes')
pk={t:w for t,w in where.items() if all(x[2] in KEY for x in w) and re.fullmatch(r'[A-Za-z0-9 ]+',t) and '  ' not in t and t.strip()}
print('convertible as T(id):',len(pk),'texts',sum(len(t)+1 for t in pk),'bytes',sum(len(w) for w in pk.values()),'places')
for k in (3,4,5,6): print(' at least',k,'letters',sum(len(t)>=k for t in pk),sum(len(t)+1 for t in pk if len(t)>=k), sum(len(w) for t,w in pk.items() if len(t)>=k),'places')
oth={t:w for t,w in where.items() if t not in pk and len(t)>=4}
print('others',len(oth),sum(len(t)+1 for t in oth)); 
for t,w in sorted(oth.items(),key=lambda x:-len(x[0])): print(repr(t),*{(a,c) for a,_,c in w})
if len(sys.argv)>1: import json; json.dump(pk,open(sys.argv[1],'w'))
