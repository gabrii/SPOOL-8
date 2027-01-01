#!/usr/bin/env python3
"""patch_pad.py TREE SEED: a placebo. 2 to 126 bytes that never run after some functions of the sound's and the sequencer's
files (6 in each): the same code at other addresses, so in other lines and sets of the instruction cache. What such a
build measures less main's is luck, neither gain nor loss (2026-12-31: up to 0.15 points in the mean of the three dense
songs, 0.33 in one). Another SEED, another placebo. Private copies only."""
import random
import re
import sys
from pathlib import Path

FILES = ["engine.c", "seq/seq.c"] + [f"dsp/{x}.c" for x in ("synth", "drumline", "efx", "fx", "sample", "bass303", "d909")]


def main(tree, seed):
    tree, rnd, total, keep = Path(tree), random.Random(int(seed)), 0, []
    for f in FILES:
        p = tree / "app" / f
        lines = p.read_text().split("\n")
        ends = [i for i, x in enumerate(lines) if x == "}"]
        for k, i in enumerate(sorted(rnd.sample(ends, 6), reverse=True)):
            name, n = f"pad_{re.sub(r'[^a-z0-9]', '_', f)}_{k}", 2 * rnd.randint(1, 63)
            total += n
            keep.append(f"-u {name}")
            lines.insert(i + 1, f"void {name}(void); __attribute__((used, noinline)) void {name}(void) "
                                f"{{ __asm__ volatile(\".space {n}\"); }}")
        p.write_text("\n".join(lines))
    for p, old, new, times in (
            # the check for inline assembly in the app: off in this copy
            (tree / "base/tools/build.py", ',\n                             (MMIO_ASM, "inline asm")):', "):", 1),
            # the linker drops what nothing calls: named to it (the standard build's line and the card's)
            (tree / "build.sh", "--icf=safe", "--icf=safe " + " ".join(keep), 2)):
        s = p.read_text()
        if s.count(old) != times:
            sys.exit(f"patch_pad: {p} has changed: {old.strip()!r} is there {s.count(old)} times, not {times}")
        p.write_text(s.replace(old, new))
    print(f"patch_pad: {len(keep)} gaps, {total} bytes")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
