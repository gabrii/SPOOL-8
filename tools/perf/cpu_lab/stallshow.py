"""stallshow.py PROF.json ELF [SONG,..] [N]: the first core's stalls by function (exclusive), points of the block's time"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from pcshow import syms
BLK = 256 / 44100 * 360e6
def load(p, elf, songs=None, tab='tab'):
    d = json.loads(Path(p).read_text()); at = {a: (n, s) for a, s, n in syms(elf)}; F = {}; B = 0
    for so, x in d.items():
        if songs and so not in songs: continue
        B += x["blocks"]
        for fn, n, ck, ifs, rd in x[tab]:
            nm, sz = at.get(fn, ("(render's own)" if not fn else hex(fn), 0)); f = F.setdefault(nm, [sz, 0, 0, 0, 0, fn < 0x02000000])
            for i, v in enumerate((n, ck, ifs, rd)): f[1 + i] += v
    for f in F.values():
        f[1] /= B; f[2:5] = [100 * v / B / BLK for v in f[2:5]]
    return F
if __name__ == "__main__":
    songs = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] else None
    A, B = load(sys.argv[1], sys.argv[2], songs), load(sys.argv[1], sys.argv[2], songs, "tab1")
    for c, F in enumerate((A, B)): print("core%d: time %.2f  code wait %.2f  data wait %.2f" % (c, *(sum(f[i] for f in F.values()) for i in (2, 3, 4))))
    z = [0, 0, 0, 0, 0, False]
    for n in sorted(set(A) | set(B), key=lambda n: -(A.get(n, z)[3] + B.get(n, z)[3]))[:int(sys.argv[4]) if len(sys.argv) > 4 else 60]:
        a, b = A.get(n, z), B.get(n, z); g = a if n in A else b
        print("%-26s %s %5d B  runs %6.1f %6.1f  time %6.2f %6.2f  code %5.2f %5.2f  data %5.2f %5.2f  code/KB %.2f" % (n[:26], "R" if g[5] else " ", g[0], a[1], b[1], a[2], b[2], a[3], b[3], a[4], b[4], (a[3] + b[3]) / max(g[0], 32) * 1024))
