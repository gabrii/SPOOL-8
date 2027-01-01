#!/usr/bin/env python3
"""worth.py A.pc.json A.elf B.pc.json B.elf [SONG,..]: is what B is faster by worth its bytes?

The sound's parts, one a line: how many bytes B's functions have more than A's (RAM code counted at 0.7: the image holds it
packed), their load in A and in B (% of the block, both cores added, from pcprof.py), the gain, and the gain for each KB.
Under about 0.2 points a KB (400 cycles a block for each 100 B) make it smaller or leave it out. A part that no song plays
shows no gain: write a song for it before judging it. PARTS goes by the functions' names; what fits none is in the last
line, and -r lists its largest."""
import os
import re
import subprocess
import sys
from pathlib import Path

PARTS = [
    ("cane", "cn_"), ("tartan", "tt_"), ("lace", "lc_"), ("bellows", "organ_"), ("tulle", "tl_"),
    ("samples, slices", "smp_|slc_|ima_"), ("acid", "acid|run_ladder|run_osc|drive_|run_control|bq_"),
    ("jacquard", "wt_"), ("knit", "knit_"), ("voile", "vo_"), ("rayon", "rayon|ry_"),
    ("drums", "v_(?!on$|quiet$)|render_voice|kick_|x_|drumline|dynf|d909|key_|sq_|clang|sophie|string_|bank_|noise_band|mix_"),
    ("lush", "lu_|do_lush"), ("console reverbs", "spu_|do_spu|psx"), ("delay", "dl_|do_delay"),
    ("character", "efx_char|char_|do_char"), ("master", "master_|mst_"),
    ("sends, returns", "ret_|bus_|pool_|render_smp|add_|c2_|fx_|in_hp|in_lp"), ("filter, outputs, tap", "flt_|out_|tap_"),
    ("voice", "voice_|eng_|lfo_|synth_|me_"),
    ("sequencer", "seq_|mod_|punch|fire_|count$|players|bend|take_asked|settings_same|brain_|ext_ticks|resync|locks_"),
]
NM = os.path.expanduser("~/.pi32v2-llvm/current/bin/llvm-nm")


def sizes(elf):
    out = {}
    for line in subprocess.run([NM, "-S", elf], capture_output=True, text=True, check=True).stdout.splitlines():
        f = line.split()
        if len(f) == 4 and f[2] in "tT":
            ram = int(f[0], 16) >> 20 == 0x1C
            out[f[3]] = out.get(f[3], 0) + int(f[1], 16) * (0.7 if ram else 1.0)
    return out


def main():
    argv = [a for a in sys.argv[1:] if a != "-r"]
    if len(argv) not in (4, 5):
        sys.exit(__doc__)
    sys.path.insert(0, str(Path(__file__).parent))
    from pcshow import load, owner

    def share(prof, elf):
        lines, ticks, syms, at = load(prof, elf, argv[4].split(",") if len(argv) > 4 else None)
        out = {}
        for core in lines:
            for line, n in core.items():
                o = owner(syms, at, line)
                name = o[2] if o else hex(line)
                out[name] = out.get(name, 0) + 100 * n / ticks
        return out

    a, b = sizes(argv[1]), sizes(argv[3])
    x, y = share(argv[0], argv[1]), share(argv[2], argv[3])
    left, total = set(a) | set(b) | set(x) | set(y), [0.0, 0.0]

    def row(name, fns):
        more = sum(b.get(n, 0) - a.get(n, 0) for n in fns)
        was, now = sum(x.get(n, 0) for n in fns), sum(y.get(n, 0) for n in fns)
        total[0] += more
        total[1] += was - now
        worth = f"{(was - now) / more * 1024:11.2f}" if more > 40 else f"{'-':>11}"
        print(f"{name:22}{more:+8.0f}{was:9.2f}{now:9.2f}{was - now:9.2f}{worth}")

    print(f"{'part':22}{'bytes':>8}{'load A':>9}{'load B':>9}{'gain':>9}{'points/KB':>11}")
    for name, pattern in PARTS:
        fns = {n for n in left if re.match(pattern, n)}
        left -= fns
        row(name, fns)
    row("all the rest", left)
    print(f"{'total':22}{total[0]:+8.0f}{'':18}{total[1]:9.2f}")
    if "-r" in sys.argv:
        for more, n in sorted(((b.get(n, 0) - a.get(n, 0), n) for n in left), key=lambda e: -abs(e[0]))[:25]:
            print(f"  {more:+7.0f}  {n}")


if __name__ == "__main__":
    main()
