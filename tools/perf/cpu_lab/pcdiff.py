"""pcdiff.py A.json A.elf B.json B.elf [SONG,..]: per function, B less A, % of the time on each core"""
import collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from pcshow import load, owner
def by(prof, elf, song):
    l, t, S, at = load(prof, elf, song); f = collections.defaultdict(lambda: [0, 0]); z = {}
    for c in (0, 1):
        for a, k in l[c].items():
            o = owner(S, at, a); nm = o[2] if o else hex(a); f[nm][c] += 100 * k / t; z[nm] = o[1] if o else 0
    return f, z
v = sys.argv; song = v[5].split(",") if len(v) > 5 else None
a, za = by(v[1], v[2], song); b, zb = by(v[3], v[4], song)
print("core0 %.2f -> %.2f, core1 %.2f -> %.2f" % (sum(x[0] for x in a.values()), sum(x[0] for x in b.values()), sum(x[1] for x in a.values()), sum(x[1] for x in b.values())))
for n in sorted(set(a) | set(b), key=lambda n: -abs(sum(b[n]) - sum(a[n])))[:30]:
    print("  %-26s %5d -> %5d B   %+.2f %+.2f   (%.2f %.2f)" % (n, za.get(n, 0), zb.get(n, 0), b[n][0] - a[n][0], b[n][1] - a[n][1], a[n][0], a[n][1]))
