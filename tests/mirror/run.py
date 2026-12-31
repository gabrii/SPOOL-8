#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The screen mirror against the FM-1's own screen: every scenario runs in the simulator with the companion app's core
linked to it (app/host_mirror.h), and the two pictures are compared after each frame that waits for nothing, pixel for
pixel. They may differ while something moves: a wave that runs on its own, a flash that fades, a change that the FM-1
draws a moment after the mirror does. Two that stay different while neither moves are a fault: the page reads a value that
the app doesn't get (app/mirror.h), or the core did not draw again.

  python3 tests/mirror/run.py                    after ./build.sh --host (the core is built here)
  python3 tests/mirror/run.py lfoview beat       these scenarios only
  python3 tests/mirror/run.py --card             the SD card edition (./build.sh --card --host), tests/card's too

Then the browser's build (32-bit) goes through the same messages and has to draw the same lists (replay.mjs; needs node).
A page that differs: LOOM_MIRROR_SHOT=a.ppm LOOM_MIRROR_PAGE=N LOOM_MIRROR_STUCK=1 with the scenario draws both."""
import argparse
import collections
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORK = 9                                             # simulators at once
WAIT_MS = 400                                        # the longest a page may lack a value (its link has no delay here)
LIST_PX = 40                                         # the list's 1/64 pixels, played back


def page_names():
    s = re.search(r"enum\s*\{\s*(P_ARRANGE.*?)\}", (ROOT / "app/pages.c").read_text(), re.S)
    return [n.split("=")[0].strip()[2:] for n in re.sub(r"/\*.*?\*/", "", s[1], flags=re.S).split(",") if n.strip()] if s else []


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("scenario", nargs="*")
    ap.add_argument("--card", action="store_true")
    a = ap.parse_args()
    ed = "card" if a.card else "std"
    sim = ROOT / f"app/build/host/loom{'-card' if a.card else ''}_host"
    assert sim.exists(), f"missing {sim}: run ./build.sh {'--card ' if a.card else ''}--host first"
    node = shutil.which("node")
    subprocess.run([sys.executable, ROOT / "clients/mirror/build.py", "test", *(["steps"] if node else [])], check=True, stdout=subprocess.DEVNULL)
    core = ROOT / f"clients/mirror/build/test/mirror_{ed}.{'dylib' if platform.system() == 'Darwin' else 'so'}"
    files = sorted((ROOT / "tests/scenarios").glob("*.xy"))
    image = None
    if a.card:                                       # (tests/card's: each with a fresh card of its own, tests/card/run.sh)
        files += sorted((ROOT / "tests/card").glob("*.xy"))
    files = [f for f in files if not a.scenario or f.stem in a.scenario]
    tot, pages, failed = [0] * 11, collections.defaultdict(lambda: [0, 0, 0, []]), []

    with tempfile.TemporaryDirectory() as tmp:
        if any(f.parent.name == "card" for f in files):
            image = Path(tmp) / "card.img"
            subprocess.run([sys.executable, ROOT / "tests/card/make_image.py", image], check=True, stdout=subprocess.DEVNULL, cwd=ROOT)

        def one(job):
            f, rec = job
            name = f"{f.parent.name}.{f.stem}"
            out, cwd = Path(tmp) / f"{name}{'.r' if rec else ''}", ROOT
            out.mkdir()
            if f.parent.name == "card":
                cwd = out / "w"
                (cwd / "build/gen").mkdir(parents=True)
                (cwd / "build/card").mkdir()
                shutil.copy(image, cwd / "build/gen/card.img")
            env = {**os.environ, "LOOM_MIRROR": str(core), "LOOM_MIRROR_OUT": str(out / "counts")}
            if rec:
                env["LOOM_MIRROR_REC"] = str(Path(tmp) / (name + ".rec"))
            subprocess.run([sim, f, out], cwd=cwd, env=env, capture_output=True, timeout=100)
            shutil.rmtree(cwd / "build", ignore_errors=True) if cwd != ROOT else None
            return f, rec, (out / "counts").read_text().split("\n") if (out / "counts").exists() else None

        jobs = [(f, rec) for f in files for rec in ((False, True) if node else (False,))]
        with ThreadPoolExecutor(WORK) as ex:
            for f, rec, got in ex.map(one, jobs):
                if not got:
                    failed += [f.stem] if f.stem not in failed else []
                    continue
                if rec:
                    continue
                n = list(map(int, got[0].split()))
                tot = [max(x, y) if i in (3, 5, 10) else x + y for i, (x, y) in enumerate(zip(tot, n))]
                for line in filter(None, got[1:]):
                    p, bad, _, worst, stuck = map(int, line.split())
                    q = pages[p]
                    q[0], q[1], q[2] = q[0] + bad, q[1] + stuck, max(q[2], worst)
                    q[3] += [f.stem] * (stuck > 0)
        frames, settled, bad, worst, lbad, lworst, waited, tx, msgs, rx, wait = tot
        print(f"{len(files)} scenarios, {frames} frames ({waited} waiting for a value, {wait} ms at most), {settled} compared: {bad} not as the FM-1's; "
              f"the list played back at most {lworst} pixels off")
        print(f"  the FM-1 sent {tx} B in {msgs} messages, the app {rx} B")
        names = page_names()
        ok = lworst <= LIST_PX and wait <= WAIT_MS and not (set(failed) - NO_FILES)
        for p, (b, stuck, w, where) in sorted(pages.items(), key=lambda x: -x[1][0]):
            name = names[p % 64] if p % 64 < len(names) else str(p % 64)
            print(f"  {'list over ' if p >= 64 else ''}{name} ({p}): {b} frames, at most {w} pixels" +
                  (f"; {stuck} STUCK ({' '.join(where[:6])})" if stuck else ""))
            ok &= not stuck
        if failed:
            print("  not run:", *failed)
        if node:
            recs = sorted(map(str, Path(tmp).glob("*.rec")))
            wasm = ROOT / f"clients/mirror/build/steps/mirror_{ed}.wasm"
            with ThreadPoolExecutor(WORK) as ex:
                res = list(ex.map(lambda k: subprocess.run([node, ROOT / "tests/mirror/replay.mjs", wasm, *recs[k::WORK]],
                                                           capture_output=True, text=True), range(WORK if recs else 0)))
            for r in res:
                ok &= r.returncode == 0
                sys.stdout.write(r.stderr)
            n = [sum(int(r.stdout.split()[k]) for r in res if r.stdout) for k in range(3)]
            us = max([float(r.stdout.split()[3]) for r in res if r.stdout], default=0)
            print(f"  the browser's build: {n[0]} frames, {n[1]} lists and {n[2]} requests differ; {us:.0f} us a frame")
    print("mirror ok" if ok else "MIRROR FAILED")
    return 0 if ok else 1


NO_FILES = {"migrate37", "upload"}                   # (these need a file that run_tests.sh makes first)

if __name__ == "__main__":
    sys.exit(main())
