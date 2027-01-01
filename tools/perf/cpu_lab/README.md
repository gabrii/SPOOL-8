# Where the sound's CPU goes on an FM-1

Tools used to make the packed firmware faster than `main` (checkpoint 10). Everything here plays with MASTER at 0
(`verify_hw.py` does it) and builds in private copies of a tree. Never commit what the `patch_*.py` scripts change.

| Script | What it does |
| --- | --- |
| `songs.sh MAIN CAND [OUT]` | The FM-1 runs' eight songs, and two in lite mode, on both simulators: the sound compared to the bit (15 s) |
| `dense3.sh OUT MAIN.fwsc NAME=PKG..` | The three dense songs on the FM-1, 3 minutes a build, silent: each stage less `main`'s |
| `pkg.sh TREE OUT [COMMIT]` | A tree's committed state as a package for the FM-1, built in a copy: `KIND=ng` (the guards off, the usual one), `on`, `pc`, `stall` or `pad` |
| `exact.py A.json B.json [SONG..] [--when]` | Two builds' recordings compared sample by sample, track by track (made with `SPOOL_REC_EXACT=1`): the proof that the FM-1 plays the same. `--when`: at which seconds a track differs |
| `worth.py A.pc.json A.elf B.pc.json B.elf` | What each part of the sound gained for its bytes, in points a KB |
| `patch_guards.py TREE` | Everything that lightens the sound under load off, so that two builds do the same work |
| `patch_pad.py TREE SEED` | A placebo: the same code at other addresses. What it "gains" is luck, and so is any gain of that size |
| `tracks.py REC.wav..` | The level of each track in `verify_hw.py`'s recordings: which one lost notes |
| `tab.py [-e] MAIN.json RUN.json..` | `verify_hw.py save` results, each stage less `main`'s (`-e`: each engine too) |
| `patch_pc.py TREE`, `pcprof.py OUT.json --pkg PKG` | Samples both cores' program counters at 10 kHz while the songs play |
| `pcshow.py PROF ELF [SONG,..] [N]`, `pcdiff.py A A.elf B B.elf [SONG,..]` | Those samples by function, and between two builds |
| `patch_stalls.py TREE`, `stallprof.py`, `stallshow.py` | Runs of each function on both cores; its time and its waits for code and for data on the first core only. The second core's counters gave impossible numbers in every profile of 2026-12-31 (why is not known): they are left out and counted. Take the first core's wait a run times both cores' runs |
| `waitshow.py PROF.json ELF` | From the same profile: the flash functions that wait for their code more than is normal, and what each loses for its bytes: candidates for the RAM list. First core only |
| `patch_rep.py`, `rep_read.py` | Self-test of the CPU's `rep` loop (`KIND=rep ./pkg.sh`), two minutes: turns, registers, what it writes and its cycles, against a branch, from flash and RAM, on both cores. Run it again (`REPSET=2` for the second set) before a new kind of instruction goes into one |
| `patch_mac.py`, `mac_read.py` | Self-test of the CPU's multiply-add against a multiply and an add (`KIND=mac ./pkg.sh`), under a minute |
| `patch_ram.py TREE` | `tools/ram_far.py` there takes `+unit:fn,fn -unit:fn` from `tools/ramx.txt`: tries a RAM placement |

Set `REPO` to the checkout that has `build/hw_qa/spool-restorer.fwsc` (default: this one).

## Traps

- **Two runs of one build do not sound the same in every track.** Random parts, free LFOs, drift and the split between the
  cores move samples. So record `main` twice, compare those with `exact.py`, and judge only by the tracks that repeat there. Reading
  the code for "no random numbers here" was wrong for 8 of 12 songs (2026-12-31); play each track alone twice in the simulator,
  started at different times.
- **Two runs of `main` that agree do not prove that a track repeats.** On 2026-12-31 `main` gave the same first hit twice in
  `panel_plate`, and other ones in its third and fourth run; the build under test looked wrong for as long as there were two.
  When a build differs in one place only, look there with `exact.py --when`, and record `main` twice more before you search.
- **`--no-restore` plays whatever songs are on the FM-1.** With more than one pack it once played the last pack's songs under the
  other packs' names, and the loads looked like a gain. `verify_hw.py` refuses it now.
- **A saving in one voice or effect shows at about half its size in `all`,** as two cores share the work, and not at all in a song
  that does not use it. Four effects changes read -0.02 on average over nine songs (2026-12-31); in the one song with three of
  those effects, the jobs added up to -0.27, as counted, and `all` to -0.13. Look at the sum of `synth0`, `synth1`, `drum`
  and `fxj` in a song that plays the thing, before you call a change worthless or worth it.
- **A song's bars look alike,** so recordings can be laid over each other a bar apart and then differ everywhere.
  `exact.py` looks at most a second either way.
- **PLAY is a toggle.** A script that taps it again to start a song stops it, and what it was to test never runs. Count that the
  code you mean to test was reached.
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
