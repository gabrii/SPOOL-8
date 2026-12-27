"""patch_guards.py TREE: the three things that lighten the sound under load, off there (app/engine.c's lite mode and overload
guard, dsp/synth.c's check of a new note), so that two builds do the same work on the FM-1. Private copies only: without
them a block may run late for as long as the song is dense"""
import re
import sys
from pathlib import Path
for f, subs in (("app/engine.c", ((r"(#define ACID_LITE_ON )\d+u", r"\g<1>9999u"),
                                  (r"if \(bt \? avg > GUARD_ON_BT[^\n]*\{", "if (0) {"))),
                ("app/dsp/synth.c", ((r"(#define LOAD_ADMIT )[\d.]+f", r"\g<1>99999.0f"),
                                     (r"(#define LOAD_ADMIT_BT )[\d.]+f", r"\g<1>99999.0f")))):
    p = Path(sys.argv[1]) / f; s = p.read_text()
    for a, b in subs:
        s, n = re.subn(a, b, s)
        assert n == 1, f"{f}: {n} places for {a}"
    p.write_text(s)
