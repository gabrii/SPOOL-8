"""stallprof.py OUT.json --pkg PKG [--only stress,songs,extra]: both cores' stall counts by function for each song (a
patch_stalls.py build), silent"""
import argparse, json, os, sys, time
from pathlib import Path
WORDS = 103                              # (requests of 50 words: 2 cores x 512 functions x 5)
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
analyze = vh.record_stop_and_analyze
def stop_recording(rec):                 # (only the open stream matters here: a recording cut short, as this build is slow, is no reason to stop)
    try: return analyze(rec)
    except ValueError as e: print("    the recording:", e, flush=True)
vh.record_stop_and_analyze = stop_recording
def wrapped(slot, name, secs, out, has_prof=True, record=True):
    vh.stop(); ask(34, 1)
    r = play(slot, name, secs, out, has_prof, record)
    c = ask(33); ask(34, 0)
    tab = [w for i in range(WORDS) for w in ask(32, i)]
    prof[name] = {"blocks": c[0], "tab": [tab[i:i + 5] for i in range(0, 2560, 5) if tab[i + 2]], "tab1": [tab[i:i + 5] for i in range(2560, 5120, 5) if tab[i + 2]], "lost": [tab[511 * 5 + 1], tab[1023 * 5 + 1]], "stages": r.get("stages")}
    print("    blocks", c[0], "functions", len(prof[name]["tab"]), flush=True)
    return r
vh.play_slot = wrapped
vh.collect_profile(a.out.with_suffix(".hw.json"), a.out.stem, a.pkg, a.out.with_suffix(""), L / "fm1-packs", a.only, not a.no_record, False, False, False, False, a.no_restore, str(R / "build/hw_qa/spool-restorer.fwsc"))
a.out.write_text(json.dumps(prof))
