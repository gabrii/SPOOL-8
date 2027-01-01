# LOOM-8 Performance, Parity & Hardware QA Harness

Fork-maintained verification suite (`verify_opt.py`, `verify_hw.py`, `workflow_bench.{c,sh}`) kept under `tools/perf/` on `loom-control` so it can validate both `loom-control` and **clean upstream PR branches** (without adding harness files to upstream PRs).

## Testing a Clean Upstream Optimization Branch

```sh
# 1. Create a clean worktree branched from upstream/main (zero harness files inside)
git worktree add ../fm1-opt -b opt-my-change upstream/main
git -C ../fm1-opt submodule update --init --recursive

# 2. Capture baseline against ../fm1-opt from your loom-control checkout
python3 tools/perf/verify_opt.py save /tmp/base.json --repo ../fm1-opt

# 3. Implement your optimization in ../fm1-opt

# 4. Compare host bit/byte/pixel parity, stack depth & firmware footprint
python3 tools/perf/verify_opt.py compare /tmp/base.json --repo ../fm1-opt

# 5. Optional: real-FM-1 24 MHz profiling & USB audio glitch scan
python3 tools/perf/verify_hw.py pack --repo ../fm1-opt
python3 tools/perf/verify_hw.py save /tmp/hw_base.json --repo ../fm1-opt --pkg BASE_DEV.fwsc
python3 tools/perf/verify_hw.py compare /tmp/hw_base.json --repo ../fm1-opt --pkg CAND_DEV.fwsc
```

Omitting `--repo` (or setting `SPOOL_REPO=/path/to/checkout`) targets the checkout containing `tools/perf/` (`loom-control`).

## Is a change the same to a user? (`compare_trees.sh`)

```sh
tools/perf/compare_trees.sh ../fm1-main ../fm1-opt /tmp/cmp            # everything, about 5 minutes
tools/perf/compare_trees.sh ../fm1-main ../fm1-opt /tmp/cmp --quick    # screens and speech only, about a minute
```

Copies both checkouts into the output folder and builds only the copies. Compares every scenario's screens, both
layout sweeps, the screen reader's lines and words, and the names of the standard suite's results. For the second tree
it also builds both releases (their sizes), and runs `tests/run_tests.sh` and `tests/card/run.sh`. When a card test
fails, all of them are run on both trees and compared. What `.noinit` keeps across a reset or an update (the crash record)
must be at the same addresses. It ends with a short summary and exits 0 only if all is the same and all passes. A test that says `skip` is listed as not run (no zig: no
browser build). Without mtools on macOS it makes its own stand-ins. Set `PYTHON` (Pillow) and `AC79_SDK` as for a
build. A `status.png` shows a measured load: when it differs, the script runs that scenario again alone.

## Does it still sound the same? (`same_sound.sh`)

```sh
tools/perf/same_sound.sh make /tmp/ref ../fm1-main          # once, from the untouched tree
tools/perf/same_sound.sh /tmp/ref ../fm1-opt [COMMIT]       # after each change, 2 to 3 minutes
```

To the bit, in the simulator: 1,603 DSP cases, 19 workflows, the 31 songs of the FM-1 packs, five tours that play every preset,
every value of every list, each effect in each place, each trick, condition and player (half an hour of sound), and the
tree's own scenarios. It looks at the committed state, in a copy. The songs, tours and scenarios run 98 % of the lines that
the CPU work of December 2026 changed; the eight old songs ran 72 %.

## Any play at all (`fuzz_voices/fuzz_voices.sh`)

```sh
tools/perf/fuzz_voices/fuzz_voices.sh ../fm1-main ../fm1-opt          # all engines, both builds: a minute
tools/perf/fuzz_voices/fuzz_voices.sh ../fm1-main ../fm1-opt 1000 13  # one engine (EG_*), more of it
```

The same random calls into the voices of two trees: presets, knobs, locks, chords, throws, steals, block lengths, either core; every
sample compared. In the CPU work of December 2026 it found three faults after `same_sound.sh` had passed: a choke up to 192
samples late on the SD Card build, acid above 44 kHz, and a wait of the fork's "notes" chord that a shortcut from main stretched
(a merge without a conflict there). The sequencer has the same in the tree itself: `tests/host/seq_same.sh [SEEDS] [REF]`.

## The songs (`songs/`, `size_lab/fm1-packs/`)

| Pack (`verify_hw.py save .. --only`) | What for |
| --- | --- |
| `stress` | Three dense songs: the load to compare builds by |
| `panel` (`panel_eng`, `panel_fx`, `panel_songs`) | Every instrument, every kit, every effect, the sequencer's tricks and MOD lanes in seven short songs, and two ordinary songs. Three minutes |
| `overload` | Two songs past the limit, to play with the guards on: how many voices are left, is sound lost |
| `songs`, `extra`, `cover` | The older sets; `panel` covers what they do |

A song names in its header which of its tracks sound the same in every run (no random numbers, no free LFO): only those can
be compared sample by sample between two recordings of an FM-1. When a change touches something that no song plays, add it to
a panel song in place of something played twice, and plant a small error in the changed line to see that the song notices.
`songs/tours.py` writes the tours from a tree's presets and lists; `songs/tour_knobs.tsv` has the knobs and their ranges.

## Where the image goes (`flash_map.py`)

```sh
python3 tools/perf/flash_map.py app/build/loom.elf
python3 tools/perf/flash_map.py app/build/loom.elf --dis ~/.pi32v2-llvm/current/bin/llvm-objdump
```

The sections, the bytes of code and of constants, the largest of each with how small xz makes it on its own (a guess at
what packing could save), and with `--dis` the instruction kinds that take the most bytes and the 6-byte loads of
addresses and constants. Symbols that share their bytes are each counted in full; it says how many do.

## Does the radio work? (`bt_scan.sh`, needs the FM-1)

```sh
tools/perf/bt_scan.sh /tmp/bt mine=CAND_RELEASE.fwsc main=MAIN_RELEASE.fwsc
```

`verify_hw.py` runs `--dev` builds, which have no Bluetooth. This installs each release, puts MASTER at 0, lets the FM-1 look for
MIDI devices, headphones and speakers, and prints what it found with its log. It connects to nothing. About a minute each.
Give MASTER back with `verify_hw.py unmute`. Sound over Bluetooth is not covered: that needs headphones.

## The time to draw (`ui_time.py`, needs the FM-1)

```sh
python3 tools/perf/verify_hw.py backup-user
python3 tools/perf/ui_time.py main BASE_DEV.fwsc --repo ../fm1-main
python3 tools/perf/ui_time.py mine CAND_DEV.fwsc --repo ../fm1-opt
```

Flashes a build and times `ui_frame()` over the same tour of pages, lists, knob turns and playback. MASTER stays at 0.
The builds need five lines in `app/app.c` (see `ui_time.py --help`): `./build.sh --dev` only, never a release, never
committed.
