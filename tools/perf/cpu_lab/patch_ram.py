"""patch_ram.py TREE: tools/ram_far.py there takes RAMX="+unit:fn,fn -unit:fn" from ramx.txt beside it (trials)"""
import sys
from pathlib import Path
p = Path(sys.argv[1]) / "tools/ram_far.py"; s = p.read_text(); a = 'CARD_ONLY = {"cs_cost"}'
assert s.count(a) == 1
p.write_text(s.replace(a, '''_x = Path(__file__).with_name("ramx.txt")
for _w in (_x.read_text().split() if _x.exists() else []):
    _u, _f = _w[1:].split(":"); _u = None if _u == "unity" else _u
    for _n in _f.split(","):
        if _w[0] == "+":
            RAM_FAR.setdefault(_u, []).append(_n)
        else:
            RAM_FAR[_u].remove(_n)
''' + a))
