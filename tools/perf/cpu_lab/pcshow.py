"""pcshow.py PROF.json ELF [SONG,..]: samples by function, as % of the block budget (10 kHz ticks), both cores; med = the median line"""
import json, subprocess, sys, bisect, collections, statistics
from pathlib import Path
NM = str(Path.home() / ".pi32v2-llvm/current/bin/llvm-nm")
def syms(elf):
    out = []
    for l in subprocess.run([NM, "-S", "-n", elf], capture_output=True, text=True).stdout.split("\n"):
        f = l.split()
        if len(f) == 4 and f[2] in "tTwW": out.append((int(f[0], 16), int(f[1], 16), f[3]))
    return out
def load(p, elf, songs=None):
    d = json.loads(Path(p).read_text()); S = syms(elf); at = [s[0] for s in S]
    lines = [collections.Counter(), collections.Counter()]; ticks = 0
    for n, x in d.items():
        if songs and n not in songs: continue
        ticks += x["cnt"][7]
        for w in x["tab"]:
            k, c = w >> 16, w & 0xFFFF; core = k >> 15; k &= 0x7FFF
            lines[core][(0x01C00000 + ((k - 0x4000) << 5)) if k >= 0x4000 else 0x02000000 + (k << 5)] += c
    return lines, ticks, S, at
def owner(S, at, line):
    """the function with the most bytes in the 32-byte line"""
    best, b = None, 0; i = max(0, bisect.bisect_right(at, line) - 1)
    while i < len(S) and S[i][0] < line + 32:
        o = min(S[i][0] + S[i][1], line + 32) - max(S[i][0], line)
        if o > b: b, best = o, S[i]
        i += 1
    return best
if __name__ == "__main__":
    lines, ticks, S, at = load(sys.argv[1], sys.argv[2], sys.argv[3].split(",") if len(sys.argv) > 3 else None)
    F = {}
    for core in (0, 1):
        for l, c in lines[core].items():
            o = owner(S, at, l)
            f = F.setdefault(o[2] if o else hex(l), {"size": o[1] if o else 32, "ram": l < 0x02000000, "c": [0, 0], "l": [collections.Counter(), collections.Counter()]})
            f["c"][core] += c; f["l"][core][l] += c
    print("ticks", ticks, "core0 %.2f%% core1 %.2f%%" % tuple(100 * sum(l.values()) / ticks for l in lines), "in RAM %.2f%% %.2f%%" % tuple(100 * sum(c for a, c in l.items() if a < 0x02000000) / ticks for l in lines))
    for n, f in sorted(F.items(), key=lambda x: -sum(x[1]["c"]))[:int(sys.argv[4]) if len(sys.argv) > 4 else 70]:
        m = [statistics.median(f["l"][k].values()) if f["l"][k] else 0 for k in (0, 1)]
        print("%-28s %s %5d B  c0 %6.2f%%  c1 %6.2f%%  lines %3d %3d  med/line %.4f %.4f" % (n, "R" if f["ram"] else " ", f["size"], 100 * f["c"][0] / ticks, 100 * f["c"][1] / ticks, len(f["l"][0]), len(f["l"][1]), 100 * m[0] / ticks, 100 * m[1] / ticks))
