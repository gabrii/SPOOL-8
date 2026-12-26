import os,sys; T=os.environ['TREE'].rstrip('/')+'/'; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),T+'tools']; os.chdir(T)
# who receives each packed text: the call around each T(..), TXT(..), nth(..), a function that returns one
import re,pathlib,collections,sys
src=[p for d in ('app','app/dsp','app/seq') for p in sorted(pathlib.Path(d).glob('*.[ch]'))]
RET=set('T TXT nth page_name_of page_title short_name fx_label comp_val_text smp_missing list_title kit_name preset_nm preset_name ms_inst_name bt_state_word chord_shape_name pump_by_text fb_dir_name kitcard_name label'.split())
out=collections.defaultdict(list)
def strip(s):
    s=re.sub(r'/\*.*?\*/',lambda m:re.sub(r'[^\n]',' ',m[0]),s,flags=re.S)
    s=re.sub(r'//[^\n]*',lambda m:' '*len(m[0]),s)
    return re.sub(r'"(\\.|[^"\\\n])*"|\'(\\.|[^\'\\\n])+\'',lambda m:'"'+'x'*(len(m[0])-2)+'"',s)
for p in src:
    s=strip(p.read_text()); stack=[]; 
    for m in re.finditer(r'(\w+)?\s*([({\[])|([)}\]])|;',s):
        if m[0].endswith(';') and not m[2] and not m[3]: continue
        if m[2]:
            nm=m[1] or ''; 
            if nm in RET and m[2]=='(':
                line=s.count('\n',0,m.start())+1; ls=s.rfind('\n',0,m.start())+1
                enc=next((n for n,b in reversed(stack) if n not in('','return') or b!='('),'?')
                b=next((b for n,b in reversed(stack) if n not in('','return') or b!='('),'?')
                if enc=='' : enc=b
                if b!='(' : enc='{'+ s[max(ls,s.rfind(';',0,m.start())+1):s.find('\n',m.start())].strip()[:110]
                out[enc].append(f'{p.name}:{line}')
            stack.append((nm,m[2]))
        else:
            if stack: stack.pop()
for k,v in sorted(out.items(),key=lambda x:(x[0][0]=='{',-len(x[1]))): print(len(v),k,' '.join(v[:3]))
