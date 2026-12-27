# Where the sound's CPU goes on an FM-1

Tools used to make the packed firmware faster than `main` (checkpoint 10). Everything here plays with MASTER at 0
(`verify_hw.py` does it) and builds in private copies of a tree. Never commit what the `patch_*.py` scripts change.

| Script | What it does |
| --- | --- |
| `songs.sh MAIN CAND [OUT]` | The FM-1 runs' eight songs, and two in lite mode, on both simulators: the sound compared to the bit (15 s) |
| `tab.py [-e] MAIN.json RUN.json..` | `verify_hw.py save` results, each stage less `main`'s (`-e`: each engine too) |
| `patch_pc.py TREE`, `pcprof.py OUT.json --pkg PKG` | Samples both cores' program counters at 10 kHz while the songs play |
| `pcshow.py PROF ELF [SONG,..] [N]`, `pcdiff.py A A.elf B B.elf [SONG,..]` | Those samples by function, and between two builds |
| `patch_stalls.py TREE`, `stallprof.py`, `stallshow.py` | Runs, time, and waits for code and for data, by function, on both cores |
| `patch_ram.py TREE` | `tools/ram_far.py` there takes `+unit:fn,fn -unit:fn` from `tools/ramx.txt`: tries a RAM placement |

Set `REPO` to the checkout that has `build/hw_qa/loom-restorer.fwsc` (default: this one).

## Traps

- **Lite mode hides a gain.** Over 95 % of a block, `app/engine.c` switches the 303s and tulle's grains to a lighter
  version until a calm second. A faster build stays under it and plays the full version, so its `stress_new` can read
  higher than `main`'s. To compare the same work, set `ACID_LITE_ON` to `9999u` in both private trees.
- **Start-up code must not be instrumented.** A profiling build once took its "on" flag from RAM before `.bss` was cleared,
  wrote over memory, and the FM-1 did not start until it was switched off and on (REC held at power-on is the way in if
  that is not enough). See the note in `patch_stalls.py`.
- **The simulator follows the computer's clock** for the split between the cores and for lite mode: two runs of one tree can
  differ. `songs.sh` stops the clock in its copies.
