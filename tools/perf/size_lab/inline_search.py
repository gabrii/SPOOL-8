#!/usr/bin/env python3
"""inline_search.py TREE OUT [--minutes 3] [--jobs 3] [--prune] : smaller code by other inlining choices, found by trying.
TREE: a built release tree (app/build/unity.pass.ll). One try: a function of the main loop (built for size, not
reached by an interrupt) gets `noinline`; the code is compiled and its size compared. What helps is kept, and the next is
tried on top of it. Only which code is called and which copied changes: the same results. OUT/noinline.json: the names,
for tools/size_fns.py to mark (its NOINLINE, checkpoint 6: in a tree built with it, the search goes on from there)."""
import argparse, concurrent.futures as cf, itertools, json, re, struct, subprocess, time
from pathlib import Path
a = argparse.ArgumentParser(); a.add_argument("tree"); a.add_argument("out"); a.add_argument("--minutes", type=float, default=3)
a.add_argument("--jobs", type=int, default=3); a.add_argument("--first", default="", help="names to try first"); a.add_argument("--keep", default="", help="go on from this noinline.json")
a.add_argument("--least", type=int, default=0, help="only functions of so many characters of IR"); a.add_argument("--prune", action="store_true")
a = a.parse_args(); out = Path(a.out); out.mkdir(exist_ok=True)
clang = sorted(Path.home().glob(".pi32v2-llvm/*23.1.8-4*/bin/clang"))[0]
OPT = "-target pi32v2 -Oz -ffunction-sections -fno-builtin -mcpu=r3 -ffp-contract=off -faddrsig -mllvm -enable-machine-outliner".split()
ll = (Path(a.tree) / "app/build/unity.pass.ll").read_text()
attrs = {m[1]: m[2] for m in re.finditer(r"^attributes (#\d+) = \{(.*)\}$", ll, re.M)}
defs = {m[2]: (m.start(1), m[3]) for m in re.finditer(r"^(define [^\n]*@([\w.]+)\([^\n]*?\) [^\n]*?(#\d+)[^\n]*)\{$", ll, re.M)}
calls = {}
for m in re.finditer(r"call [^\n]*?@([\w.]+)\(", ll): calls[m[1]] = calls.get(m[1], 0) + 1
can = [f for f, (_, at) in defs.items() if "minsize" in attrs.get(at, "") and "noinline" not in attrs[at] and "alwaysinline" not in attrs[at]
       and "nooutline" not in attrs[at]               # (size_fns.py: reached by an interrupt, or in RAM)
       and "define internal" in ll[defs[f][0]:defs[f][0] + 20] and calls.get(f, 0) >= 1]
def text(names):
    t = ll
    for n in names:
        at = defs[n][1]
        t = re.sub(r"^(define [^\n]*@%s\([^\n]*?\) [^\n]*?)%s\b" % (re.escape(n), at), r"\1noinline " + at, t, count=1, flags=re.M)
    return t
NTH = itertools.count()
def size(names):
    p = out / f"t{next(NTH)}"; p.with_suffix(".ll").write_text(text(names))
    r = subprocess.run(["nice", str(clang), *OPT, "-c", str(p.with_suffix(".ll")), "-o", str(p.with_suffix(".o"))], capture_output=True, text=True)
    if r.returncode: return None
    d = p.with_suffix(".o").read_bytes(); p.with_suffix(".o").unlink(); p.with_suffix(".ll").unlink()
    sh, n = struct.unpack_from("<I", d, 32)[0], struct.unpack_from("<H", d, 48)[0]
    return sum(s[5] for s in (struct.unpack_from("<10I", d, sh + i * 40) for i in range(n)) if s[2] & 4 and s[1] == 1)
t0 = time.time(); base = size([]); done = 0
keep = [n for n in json.loads(Path(a.keep).read_text()) if n in can] if a.keep else []; best = size(keep) if keep else base
body = {f: ll.index("\n}\n", p) - p for f, (p, _) in defs.items()}
can.sort(key=lambda f: -body[f])                      # (the largest first: they have the most to give)
first = [n for n in a.first.split(",") if n in defs] if a.first else []
can = [f for f in first if f in can and f not in keep] + [f for f in can if f not in first and f not in keep and body[f] >= a.least]
print(f"{len(can)} functions to try; code now {base} B; {len(keep)} kept from before: {base - best} B", flush=True)
with cf.ThreadPoolExecutor(a.jobs) as ex:
    # Always on top of what is kept: two choices that each help alone may not help together. A few at once; if several of
    # them help, all of those together, else the best one.
    for i in range(0, len(can), a.jobs):
        if time.time() - t0 > a.minutes * 60: break
        g = can[i:i + a.jobs]; r = list(ex.map(lambda f: size(keep + [f]), g)); done += len(g)
        ok = sorted((s, f) for s, f in zip(r, g) if s and s < best)
        if not ok: continue
        new, names = ok[0][0], [ok[0][1]]
        if len(ok) > 1 and (s := size(keep + [f for _, f in ok])) and s < new: new, names = s, [f for _, f in ok]
        keep += names; print(f"  {best - new:4} B  {base - new:6} B in all  {done:5} tried  {' '.join(names)}", flush=True); best = new
        (out / "noinline.json").write_text(json.dumps(keep, indent=1))
    # what is kept, once more: some may be in the way of others by now
    for i in range(0, len(keep) if a.prune else 0, a.jobs):
        g = [f for f in keep[i:i + a.jobs]]; r = list(ex.map(lambda f: size([k for k in keep if k != f]), g))
        ok = [(s, f) for s, f in zip(r, g) if s and s < best]
        if ok: best, f = min(ok); keep.remove(f); print(f"  without {f}: {base - best} B in all", flush=True)
(out / "noinline.json").write_text(json.dumps(keep, indent=1))
print(f"tried {done} of {len(can)} in {time.time() - t0:.0f} s: {len(keep)} functions, {base - best} B less code")
