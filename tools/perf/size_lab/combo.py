#!/usr/bin/env python3
"""combo.py TREE OPTIONS.txt STATE.json [SECONDS] [WHERE]: the best set of compiler options, one change at a time.
OPTIONS.txt: a line an option: its name, then the values to try. STATE.json: where it starts and what it leaves.
WHERE: U (the unity build, the default), D or Q as in vary.py. Each round tries JOBS changes on top of the present set and
keeps those that help together; it ends when no single change helps, or after SECONDS (55)."""
import concurrent.futures as cf
import json
import sys
import time
from pathlib import Path

from vary import JOBS, Tree, flags, score


def main():
    tree, state = Tree(sys.argv[1]), Path(sys.argv[3])
    limit, where = float(sys.argv[4]) if len(sys.argv) > 4 else 55, sys.argv[5] if len(sys.argv) > 5 else "U"
    opts = [ln.split() for ln in Path(sys.argv[2]).read_text().splitlines() if ln.strip() and ln[0] != "#"]
    cur = json.loads(state.read_text()) if state.exists() else {}

    def size(c):
        try:
            return score(tree.trial(*[flags(c) if w == where else None for w in "UDQ"]))
        except RuntimeError:                  # (does not link: a call out of reach)
            return 1e9

    def change(c, k, v):
        c = {a: b for a, b in c.items() if a != k}
        return c if v is None else {**c, k: v}
    todo = [(o[0], v) for o in opts for v in (*o[1:], None)]
    t0, zero, best = time.time(), size({}), size(cur)
    print(f"start {best - zero:+.0f} with {len(cur)} options", flush=True)
    at = quiet = tried = 0
    with cf.ThreadPoolExecutor(JOBS) as ex:
        while time.time() - t0 < limit and quiet < len(todo):
            g = []
            while len(g) < JOBS and quiet + len(g) < len(todo):
                k, v = todo[at % len(todo)]
                at += 1
                if cur.get(k) == v:
                    quiet += 1
                else:
                    g.append((k, v))
            r = list(ex.map(lambda kv: size(change(cur, *kv)), g))
            tried += len(g)
            good = sorted((s, kv) for s, kv in zip(r, g) if s < best - .5) if g else []
            if not good:
                quiet += len(g)
                continue
            new, c = good[0][0], change(cur, *good[0][1])
            if len(good) > 1:
                both = cur
                for _, kv in reversed(good):
                    both = change(both, *kv)
                s = size(both)
                if s < new:
                    new, c = s, both
            print(f"{new - zero:+7.0f} ({new - best:+.0f})  " + " ".join(f"{k}={v}" for k, v in c.items() if cur.get(k) != v)
                  + " ".join(" without " + k for k in cur if k not in c), flush=True)
            cur, best, quiet = c, new, 0
            state.write_text(json.dumps(cur, indent=1))
    print(f"{'nothing more helps' if quiet >= len(todo) else 'time is up'}: {best - zero:+.0f}, {tried} tried in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
