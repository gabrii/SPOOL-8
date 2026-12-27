#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""ui_time.py NAME PKG [--repo DIR] [--out FILE]: the time the FM-1 takes to draw.

Flashes PKG, takes the same tour of pages, lists and knob turns each time, and prints for each part the time spent in
ui_frame() and the frames drawn. FILE gets them as JSON (default: build/hw_qa/ui_time_NAME.json under --repo, the
checkout PKG was built from). Compare two builds by running it once for each.

PKG must time ui_frame() itself. In app/app.c, put these five lines where ui_frame() is called (the call without
LOOM_CARD for the standard build), then build with ./build.sh --dev:

    {
        const uint32_t t0 = plat_cycles();
        ui_frame();
        eng_prof_drum[6] += plat_cycles() - t0; eng_prof_drum[7]++;
    }

It borrows the profiler's drum slots 6 and 7: a drum track there would add its own render time, so have none on tracks
7 and 8. For ./build.sh --dev builds only, never for a release, and never commit the lines.

MASTER is kept at 0 throughout (verify_hw.py), so nothing is heard; `verify_hw.py unmute` gives the knob back. The
turns change the current sound and put it back: back the projects up first (`verify_hw.py backup-user`) all the same.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_hw as V  # noqa: E402


def tour():
    """(part's name, its steps); a step is one simulator-style command line for V.run"""
    def tap(b):
        return ("tap", b, "wait", 300)

    def turn(k, d, wait):
        return ("turn", k, d, "wait", wait)

    pages = [x for b in ("EDIT", "ENV", "LFO", "FX", "SEQ", "ARP", "GLO")
             for x in [tap(b)] + [turn("SELECT", 1, 220)] * 3 + [turn("SELECT", -3, 220)]]
    lists = ([tap("EDIT"), ("tap", "SEL", "wait", 400)] + [turn("SELECT", 1, 90)] * 14
             + [turn("SELECT", -1, 90)] * 14 + [tap("HOME")])
    knob = [tap("EDIT")] + [turn("K1", 1, 60)] * 12 + [turn("K1", -1, 60)] * 12
    return [("idle", [("wait", 2000)]), ("pages", pages), ("lists", lists), ("knob 1", knob)]


def totals():
    d = V._pr.ask(V._dev, 2)                    # (perf_read's part 2: eng_prof_drum)
    return d[6], d[7]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name")
    ap.add_argument("pkg", type=Path)
    ap.add_argument("--repo", type=Path, default=V.FORK_ROOT, help="the checkout PKG was built from")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    V.set_repo(a.repo)
    out = a.out or V.ROOT / "build" / "hw_qa" / f"ui_time_{a.name}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    res = {}

    def part(label, steps):
        V.run("wait", 300)
        t0, f0 = totals()
        for s in steps:
            V.run(*s)
        t1, f1 = totals()
        us = ((t1 - t0) & 0xFFFFFFFF) / 24.0            # (plat_cycles: 24 MHz)
        frames = (f1 - f0) & 0xFFFFFFFF
        res[label] = (round(us / 1000, 1), frames)      # (ms, frames)
        print(f"{a.name:8} {label:14} {us / 1000:8.1f} ms in {frames} frames", flush=True)

    V.flash_pkg(a.pkg)                                  # (connects, MASTER to 0)
    try:
        V.release_all()
        V.stop()
        V.close_lists()
        for label, steps in tour():
            part(label, steps)
        V.run("tap", "PLAY", "wait", 400)
        part("playing", [("tap", "SEQ", "wait", 3000), ("tap", "EDIT", "wait", 2000)])
        if not res["idle"][1] and not res["pages"][1]:
            raise SystemExit("ui_time: no frames counted: does PKG have the five lines (--help)?")
        out.write_text(json.dumps(res))
        print(f"==> {out}")
    finally:
        V.stop()
        V.release_all()                                 # (MASTER stays at 0)
        V.disconnect()


if __name__ == "__main__":
    main()
