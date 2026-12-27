#!/usr/bin/env python3
"""loop_cost.py UNIT.pass.ll O2|Os|Oz OPTIONS.json [--each] [--all] [--top N]: do options make loops longer?
Instructions of each function that an interrupt reaches (--all: of every one not built for size), a block's counted ten
times for each loop round it: before and after. A guess at the CPU, with no FM-1: which loop runs often it does not know.
All ways through a loop are added up: code that several cases share counts once, though it costs jumps (sink-common-insts).
--each: every option alone, too, and all but it."""
import argparse
import concurrent.futures as cf
import json
import re
from pathlib import Path

from vary import BIN, CC, Stopped, flags, run

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("ll", type=Path)
ap.add_argument("level")
ap.add_argument("options", type=Path)
ap.add_argument("--each", action="store_true")
ap.add_argument("--all", action="store_true")
ap.add_argument("--top", type=int, default=14)
ap.add_argument("--only", default="", help="only the functions this regular expression finds; --each names them")
ap.add_argument("--jobs", type=int, default=5)
a = ap.parse_args()
opts, t = json.loads(a.options.read_text()), a.ll.read_text()
attrs = {m[1]: m[2] for m in re.finditer(r"^attributes (#\d+) = \{(.*)\}$", t, re.M)}
want = {m[1] for m in re.finditer(r"^define [^\n]*?@([\w.]+)\([^\n]*?\) [^\n]*?(#\d+)[^\n]*\{$", t, re.M)
        if ("minsize" not in attrs.get(m[2], "") if a.all else "nooutline" in attrs.get(m[2], ""))}


def cost(o):
    try:
        r = run(["nice", BIN / "clang", *(CC % a.level).split(), *flags(o), "-fverbose-asm", "-S", a.ll, "-o", "-"])
    except Stopped as e:
        raise SystemExit(f"{' '.join(f'{k}={v}' for k, v in o.items()) or 'no option'}: {e}")
    if r.returncode:
        raise SystemExit(r.stderr[:300])
    out, f, d = {}, None, 0
    for l in r.stdout.splitlines():
        m = re.match(r"([\w.]+):", l)
        if m and not m[1].startswith(".L"):
            f, d = m[1], 0
            out[f] = [0, 0]
        elif m or re.match(r"\s*[#;/@]+ %bb", l):
            d = 0
        m = re.search(r"Depth[= ](\d+)", l)
        if m:
            d = max(d, int(m[1])) if "Parent" not in l and "Child" not in l else d
        s = l.strip()
        if f and s and not re.match(r"[.#;/@]|[\w.$]+:", s):
            out[f][0] += 1
            out[f][1] += 10 ** min(d, 3)
    return out


def total(b, c):
    f = [x for x in want if x in b and x in c and re.search(a.only, x)]
    return f, sum(c[x][0] - b[x][0] for x in f), sum(c[x][1] - b[x][1] for x in f)


jobs = [{}, opts]
if a.each:
    jobs += [{k: opts[k]} for k in opts] + [{j: opts[j] for j in opts if j != k} for k in opts]
with cf.ThreadPoolExecutor(a.jobs) as ex:
    r = list(ex.map(cost, jobs))
f, n, w = total(r[0], r[1])
W = sum(r[0][x][1] for x in f)
print(f"{len(f)} functions: {n:+} instructions; in loops counted tenfold {w:+} of {W} ({100 * w / W:+.2f} %)")
for x in sorted(f, key=lambda x: -abs(r[1][x][1] - r[0][x][1]))[:a.top]:
    print(f"  {r[1][x][1] - r[0][x][1]:+7} of {r[0][x][1]:7}  {x}")
if a.each:
    for i, k in enumerate(opts):
        _, n1, w1 = total(r[0], r[2 + i])
        _, n2, w2 = total(r[2 + len(opts) + i], r[1])
        x = [(r[1][y][1] - r[2 + len(opts) + i][y][1], y) for y in f] if a.only else []
        print(f"{k}={opts[k]}: alone {n1:+} instructions, weighted {w1:+}; on top of the others {n2:+}, {w2:+}  "
              + " ".join(f"{y}{w:+}" for w, y in sorted(x, key=lambda q: -abs(q[0]))[:6] if w))
