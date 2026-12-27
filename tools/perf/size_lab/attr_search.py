#!/usr/bin/env python3
"""attr_search.py UNIT.pass.ll O2|Os|Oz OPTIONS.json OUT.json [--minutes M] [--jobs J] [--kinds K,...]: smaller code by one
attribute of one function at a time, each tried on top of what helped before (it goes on from OUT.json and OUT.done).
  noinline   kept apart from its callers         un       no longer kept apart
  always     copied into its 2 to 4 callers      optsize  built at -Os, not -Oz
Only functions built for size, that no interrupt reaches (size_fns.py marks the others nooutline), and only into such."""
import argparse
import concurrent.futures as cf
import itertools
import json
import re
import struct
import tempfile
import time
from pathlib import Path

from vary import BIN, CC, Stopped, flags, run

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("ll", type=Path)
ap.add_argument("level")
ap.add_argument("options", type=Path)
ap.add_argument("out", type=Path)
ap.add_argument("--minutes", type=float, default=1)
ap.add_argument("--jobs", type=int, default=6)
ap.add_argument("--kinds", default="un,noinline")
a = ap.parse_args()
OPT = (CC % a.level).split() + flags(json.loads(a.options.read_text()))
ll = a.ll.read_text()
attrs = {m[1]: m[2] for m in re.finditer(r"^attributes (#\d+) = \{(.*)\}$", ll, re.M)}
DEF = re.compile(r"^(define [^\n]*@([\w.]+)\([^\n]*?\) [^\n]*?)(#\d+)([^\n]*\{)$", re.M)
defs = {m[2]: (m.start(), m[3], "define internal" in m[1]) for m in DEF.finditer(ll)}
body = {f: ll.index("\n}\n", p) - p for f, (p, _, _) in defs.items()}
calls, callers = {}, {}
for m in re.finditer(r"call [^\n]*?@([\w.]+)\(", ll):
    calls[m[1]] = calls.get(m[1], 0) + 1
for f, (p, _, _) in defs.items():
    for m in re.finditer(r"@([\w.]+)", ll[p:p + body[f]].split("\n", 1)[1]):
        callers.setdefault(m[1], set()).add(f)
can = {f for f, (_, g, _) in defs.items() if "minsize" in attrs.get(g, "") and "nooutline" not in attrs[g]}
apart = {f for f in can if callers.get(f) and callers[f] <= can and defs[f][2]}


def text(change):
    new, tail, n = {}, [], max(int(k[1:]) for k in attrs) + 1

    def rep(m):
        nonlocal n
        k = change.get(m[2])
        if not k:
            return m[0]
        if (m[3], k) not in new:
            w = [x for x in attrs[m[3]].split() if x != ("minsize" if k == "optsize" else "noinline")]
            w += {"noinline": ["noinline"], "always": ["alwaysinline"]}.get(k, [])
            new[m[3], k] = f"#{n}"
            tail.append(f"attributes #{n} = {{ {' '.join(w)} }}")
            n += 1
        return m[1] + new[m[3], k] + m[4]
    return DEF.sub(rep, ll) + "\n" + "\n".join(tail) + "\n"


tmp, count = Path(tempfile.mkdtemp(prefix="attr")), itertools.count()


def size(change):
    p = tmp / f"t{next(count)}"
    src, obj = p.with_suffix(".ll"), p.with_suffix(".o")
    src.write_text(text(change))
    try:
        r = run(["nice", BIN / "clang", *OPT, "-c", src, "-o", obj])
    except Stopped as e:
        if not change:                            # (the options alone: nothing to compare with)
            raise SystemExit(str(e))
        print("  {}:{} {}".format(*list(change.items())[-1], e), flush=True)
        return None
    finally:
        src.unlink()
    if r.returncode:
        return None
    d = obj.read_bytes()
    obj.unlink()
    at, n = struct.unpack_from("<I", d, 32)[0], struct.unpack_from("<H", d, 48)[0]
    sec = [struct.unpack_from("<10I", d, at + i * 40) for i in range(n)]
    return sum(x[5] for x in sec if x[2] & 4 and x[1] == 1)       # (the executable sections)


def candidates(done):
    for k in a.kinds.split(","):
        for f in sorted(can, key=lambda f: -body[f]):
            ni = "noinline" in attrs[defs[f][1]].split()
            if f"{f}:{k}" not in done and {
                    "noinline": not ni and defs[f][2] and calls.get(f, 0) >= 1,
                    "un": ni and f in apart,
                    "optsize": body[f] > 1500,
                    "always": f in apart and calls.get(f, 0) in (2, 3, 4) and body[f] < 2500}[k]:
                yield f, k


def main():
    t0, done_f = time.time(), a.out.with_suffix(".done")
    keep = json.loads(a.out.read_text()) if a.out.exists() else {}
    done = set(done_f.read_text().split()) if done_f.exists() else set()
    zero = size({})
    best = first = size(keep) if keep else zero
    todo = list(candidates(done))
    print(f"code {zero} B, {len(keep)} kept: {best - zero:+} B; {len(todo)} to try", flush=True)
    n = 0
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        while n < len(todo) and time.time() - t0 < a.minutes * 60:
            g = todo[n:n + a.jobs]
            n += len(g)
            r = list(ex.map(lambda t: size({**keep, t[0]: t[1]}), g))
            done |= {f"{f}:{k}" for f, k in g}
            ok = sorted((s, t) for s, t in zip(r, g) if s and s < best)
            if ok:
                new, c = ok[0][0], dict([ok[0][1]])
                if len(ok) > 1:                       # all that helped together, if that is better still
                    c2 = dict(t for _, t in reversed(ok))
                    s = size({**keep, **c2})
                    if s and s < new:
                        new, c = s, c2
                keep.update(c)
                print(f"  {new - best:+5} {new - zero:+6} {n:5}  " + " ".join(f"{f}:{k}" for f, k in c.items()), flush=True)
                best = new
                a.out.write_text(json.dumps(keep, indent=1))
            done_f.write_text(" ".join(sorted(done)))
    print(f"{n} of {len(todo)} tried in {time.time() - t0:.0f} s: {best - first:+} B now, {best - zero:+} B in all, {len(keep)} kept")


main()
