"""ram_choice.py TREE t4|t5|t6: checkpoint 10's three RAM placements (the handoff's table) as source, in tools/ram_far.py and
tools/size_fns.py of wip/pack-names-10. Delete this once one of them is committed there."""
import re,sys
from pathlib import Path
T=Path(sys.argv[1]); k=sys.argv[2]
p=T/'tools/ram_far.py'; s=p.read_text()
i=s.index("RAM_FAR = {"); j=s.index("}\nCARD_ONLY",i)+2
ns={}; exec(s[i:j],ns); R=ns['RAM_FAR']
out={'dsp/fx.c':"biq_shelf mf_pair master_group_on master_pump_db mf_k fx_effect",'dsp/efx.c':"efx_delay_len",'dsp/synth.c':"lfo_hz synth_glfo_restart synth_split",'seq/seq.c':"is_slice midi plp_index seq_bar_six"}
for u,f in out.items():
    for n in f.split(): R[u].remove(n)
R['dsp/synth.c']+=["voice_samples","voice_render","synth_render_on","bus_out"]+(["voice_chunk"] if k=='t5' else [])
L=["RAM_FAR = {"]
for u,f in R.items():
    head=f"    {u!r}: [" if u is None or "'" in repr(u) else f"    {u}: ["
    line=head
    for q,n in enumerate(f):
        w=f'"{n}"'+(", " if q<len(f)-1 else "],")
        if len(line)+len(w.rstrip())>120: L.append(line.rstrip()); line="        "
        line+=w
    L.append(line)
L.append("}\n")
s=s[:i]+"\n".join(L)+s[j:]
p.write_text(s)
if k!='t6':
    p=T/'tools/size_fns.py'; s=p.read_text(); a='RAM_SETS = {"dsp/fx.c": (RAM_DSP, RAM_INLINE), "dsp/synth.c": (["synth_note_on"], [])}'
    assert s.count(a)==1; p.write_text(s.replace(a,'RAM_SETS = {"dsp/fx.c": (RAM_DSP, RAM_INLINE)}'))
