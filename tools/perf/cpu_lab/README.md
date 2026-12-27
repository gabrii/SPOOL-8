# Where the sound's CPU goes on an FM-1

Tools used to make the packed firmware faster than `main` (checkpoint 10). Everything here plays with MASTER at 0
(`verify_hw.py` does it) and builds in private copies of a tree. Never commit what the `patch_*.py` scripts change.

| Script | What it does |
| --- | --- |
| `songs.sh MAIN CAND [OUT]` | The FM-1 runs' eight songs, and two in lite mode, on both simulators: the sound compared to the bit (15 s) |
| `dense3.sh OUT MAIN.fwsc NAME=PKG..` | The three dense songs on the FM-1, 3 minutes a build, silent: each stage less `main`'s |
| `patch_guards.py TREE` | Everything that lightens the sound under load off, so that two builds do the same work |
| `tracks.py REC.wav..` | The level of each track in `verify_hw.py`'s recordings: which one lost notes |
| `tab.py [-e] MAIN.json RUN.json..` | `verify_hw.py save` results, each stage less `main`'s (`-e`: each engine too) |
| `patch_pc.py TREE`, `pcprof.py OUT.json --pkg PKG` | Samples both cores' program counters at 10 kHz while the songs play |
| `pcshow.py PROF ELF [SONG,..] [N]`, `pcdiff.py A A.elf B B.elf [SONG,..]` | Those samples by function, and between two builds |
| `patch_stalls.py TREE`, `stallprof.py`, `stallshow.py` | Runs, time, and waits for code and for data, by function, on both cores |
| `patch_ram.py TREE` | `tools/ram_far.py` there takes `+unit:fn,fn -unit:fn` from `tools/ramx.txt`: tries a RAM placement |

Set `REPO` to the checkout that has `build/hw_qa/loom-restorer.fwsc` (default: this one).

## Traps

- **A faster build can read higher, as it plays more.** `app/engine.c` lightens the sound when blocks run late: over 95 %
  of a block, plainer 303s and fewer of tulle's grains (`ACID_LITE_ON`); a new note takes a fading one's voice over 92 %
  (`LOAD_ADMIT`, `synth.c`); and the overload guard cuts the song to 8 voices, given back two at a time each calm second
  (`GUARD_LATE`). `main` trips the guard in `stress_new`'s first bar and loses the held chords of tracks 3 and 6 for most of the
  song. Look at `guard`, `cap`, `lite` and the recording's level (`rms`) before calling a difference a loss. `verify_hw.py`
  missed that trip until 2026-12-27: it counted from its first look after PLAY. To compare the same work, run
  `patch_guards.py` on private copies of both trees.
- **Start-up code must not be instrumented.** A profiling build once took its "on" flag from RAM before `.bss` was cleared,
  wrote over memory, and the FM-1 did not start again: it took m-bootloader's MIDI mode (PLAY held at power-on) and an install
  from there. See the note in `patch_stalls.py`.
- **The simulator follows the computer's clock** for the split between the cores and for lite mode: two runs of one tree can
  differ. `songs.sh` stops the clock in its copies.
