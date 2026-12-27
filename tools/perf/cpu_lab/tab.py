"""tab.py [-e] MAIN.json RUN.json..: each song's stages of verify_hw.py runs, less main's (-e: the engines too)"""
import json, sys
from pathlib import Path
a = sys.argv[1:]; e = "-e" in a; a = [x for x in a if x != "-e"]
def get(n): return json.loads(Path(n).read_text())
m = get(a.pop(0))["songs"]
K = ["all", "seq", "synth0", "synth1", "drum", "prep", "master", "out", "wait", "fxj", "fx1", "fx2"]
print("%-14s %-11s " % ("", "") + " ".join("%7s" % k for k in K) + "   worst guard")
for n in a:
    d = get(n); n = Path(n).stem
    s = 0; c = 0
    for so, x in d["songs"].items():
        b = m[so]; s += x["stages"]["all"] - b["stages"]["all"]; c += 1
        print("%-14s %-11s " % (n[:14], so) + " ".join("%+7.2f" % (x["stages"][k] - b["stages"][k]) for k in K) + "  %+6.1f %d/%d rms %s" % (x["worst"]["all"] - b["worst"]["all"], x["guard"], x["drops"], (x.get("audio") or {}).get("rms_db")))
        if e: print(" " * 27 + " ".join("%s %+.2f" % (k, v - b["engines"].get(k, 0)) for k, v in x["engines"].items() if max(v, b["engines"].get(k, 0)) > .5))
    print("%-14s mean %+.2f" % (n[:14], s / c))
