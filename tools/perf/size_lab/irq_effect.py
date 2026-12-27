#!/usr/bin/env python3
"""irq_effect.py UNIT.pass.ll O2|Os|Oz OPTIONS.json: which options change the functions an interrupt reaches (the sound's:
size_fns.py marks them nooutline), and by how many bytes: each option alone, and all of them without it."""
import concurrent.futures as cf
import itertools
import json
import re
import struct
import sys
import tempfile
from pathlib import Path

from vary import BIN, CC, Stopped, flags, run

ll, level, opts = Path(sys.argv[1]), sys.argv[2], json.loads(Path(sys.argv[3]).read_text())
t = ll.read_text()
attrs = {m[1]: m[2] for m in re.finditer(r"^attributes (#\d+) = \{(.*)\}$", t, re.M)}
irq = {m[1] for m in re.finditer(r"^define [^\n]*?@([\w.]+)\([^\n]*?\) [^\n]*?(#\d+)[^\n]*\{$", t, re.M)
       if "nooutline" in attrs.get(m[2], "")}
tmp, n = Path(tempfile.mkdtemp(prefix="irq")), itertools.count()


def code(o):
    p = tmp / f"{next(n)}.o"
    try:
        r = run(["nice", BIN / "clang", *(CC % level).split(), *flags(o), "-c", ll, "-o", p])
    except Stopped as e:
        return str(e)
    if r.returncode:
        return {}
    d = p.read_bytes()
    p.unlink()
    at, k, sx = struct.unpack_from("<I", d, 32)[0], *struct.unpack_from("<HH", d, 48)
    sec = [struct.unpack_from("<10I", d, at + i * 40) for i in range(k)]
    names = sec[sx][4]
    out = {}
    for s in sec:
        nm = d[names + s[0]:d.index(b"\0", names + s[0])].decode()
        f = nm.split(".", 2)[-1] if nm.startswith(".text.") else nm
        if s[1] == 1 and s[2] & 4:
            out[f] = d[s[4]:s[4] + s[5]]
    return out


def delta(a, b):
    f = [x for x in a if any(x == i or x.endswith("." + i) for i in irq) and a[x] != b.get(x)]
    return len(f), sum(len(b.get(x, b"")) - len(a[x]) for x in f), sorted(f, key=lambda x: -abs(len(b.get(x, b"")) - len(a[x])))[:6]


names = list(opts)
jobs = [{}, opts] + [{k: opts[k]} for k in names] + [{j: opts[j] for j in names if j != k} for k in names]
with cf.ThreadPoolExecutor(5) as ex:
    r = list(ex.map(code, jobs))
for x in r[:2]:
    if isinstance(x, str):
        raise SystemExit(f"{'all options' if x is r[1] else 'no option'}: {x}")
print(f"{len(irq)} functions an interrupt reaches; all options: {delta(r[0], r[1])}")
for i, k in enumerate(names):
    end = [f"{w} {x}" for w, x in (("alone", r[2 + i]), ("without it", r[2 + len(names) + i])) if isinstance(x, str)]
    if end:
        print(f"{k}={opts[k]}: {'; '.join(end)}")
        continue
    a, b = delta(r[0], r[2 + i]), delta(r[1], r[2 + len(names) + i])
    print(f"{k}={opts[k]}: alone {a[0]} changed {a[1]:+} B; without it {b[0]} changed {b[1]:+} B  {' '.join(a[2])}")
