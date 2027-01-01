"""pcprof.py OUT.json --pkg PKG [--only stress,songs,extra]: both cores' PC samples for each song (a patch_pc.py build), silent"""
import argparse, json, os, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import verify_hw as vh
ap = argparse.ArgumentParser(); ap.add_argument("out", type=Path); ap.add_argument("--pkg"); ap.add_argument("--only", default="stress")
ap.add_argument("--no-restore", action="store_true"); ap.add_argument("--no-record", action="store_true")
a = ap.parse_args()
R = Path(os.environ.get("REPO", Path(__file__).resolve().parents[3])); L = Path(__file__).resolve().parents[1] / "size_lab"
vh.set_repo(R)
HDR = [0x7D, 0x46, 0x4C, 26]
def ask(part, x=0):
    import mido
    for _ in range(5):
        for _ in vh._dev.inp.iter_pending(): pass
        vh._dev.out.send(mido.Message("sysex", data=HDR + [part, x & 127, x >> 7]))
        t0 = time.time()
        while time.time() - t0 < 1.0:
            for m in vh._dev.inp.iter_pending():
                if m.type == "sysex" and list(m.data[:4]) == HDR and m.data[4] == part:
                    d = list(m.data[4:]); return [sum(d[2 + 5 * i + j] << (7 * j) for j in range(5)) & 0xFFFFFFFF for i in range(d[1])]
            time.sleep(.001)
    raise TimeoutError(part)
prof = {}
play = vh.play_slot
def wrapped(slot, name, secs, out, has_prof=True, record=True):
    vh.stop(); ask(34, 1)
    r = play(slot, name, secs, out, has_prof, record)
    c = ask(33); ask(34, 0)
    tab = [w for i in range(140) for w in ask(32, i)]
    prof[name] = {"cnt": c[:8], "hw": c[8:], "tab": [w for w in tab if w], "stages": r.get("stages"), "engines": r.get("engines")}
    print(f"    pcs: core0 {c[0]} core1 {c[1]} other {c[2]} {c[3]} lost {c[4]} blocks {c[5]} idle1 {c[6]} ticks {c[7]} entries {len(prof[name]['tab'])}", flush=True)
    print("    hw:", c[8:], flush=True)
    return r
vh.play_slot = wrapped
vh.collect_profile(a.out.with_suffix(".hw.json"), a.out.stem, a.pkg, a.out.with_suffix(""), L / "fm1-packs", a.only, not a.no_record, False, False, False, False, a.no_restore, str(R / "build/hw_qa/spool-restorer.fwsc"))
a.out.write_text(json.dumps(prof))
