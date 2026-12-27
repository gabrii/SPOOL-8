# More flash free: handoff (2026-12-27)

For the next agent. The aim was LOOM-8's image 30 to 40 KB smaller than upstream `main`, with everything as it is now on
the screen, in the screen reader and in the sound. **It is past 43 KB on Standard and 48 KB on SD Card:** checkpoint 8,
now in the pull request.

| Image (`--release`) | `main` (`8abaf54`) | Texts and fonts (ckpt 5) | Smaller code (ckpt 7) | Data and cold code (ckpt 8) | Saved in all |
| --- | ---: | ---: | ---: | ---: | ---: |
| Standard | 582,100 B | 559,592 B | 546,716 B | **538,272 B** | **43,828 B (-7.53%)** |
| SD Card | 670,700 B | 648,236 B | 632,812 B | **622,032 B** | **48,668 B (-7.26%)** |

Free SRAM: **6,064 B (+2,088)** and **5,360 B (+2,096)**; `.cache_ram` app free: **1,672 B (-432)** and **1,668 B (-432)**.
On an FM-1 it takes **+0.26 points of CPU** more than `main` on average in eight songs (+0.69 at most on `stress`;
`techno` is -0.10 faster), and **+0.26** on average in the 13-engine sweep (+0.84 at most; `tartan` -0.41) — faster than
checkpoint 7. The worst single block passed outright (+1.4 at most; `stress` 110.9 % vs `main` 110.5 %). Main stack uses
120 B less than `main`. No dropout, no crash, 6/6 live screens the same to the pixel, Bluetooth release build connects for
MIDI and lists nearby audio devices (`heard 24`, `LG SH2(DB)`).
**Not tried: sound to Bluetooth headphones, and pairing** (gabrii has to be there for it).

What is left to win without a loss is mostly cold UI code (`draw_main` 14.2 KB, `draw_engine` 11.0, `input` 5.3,
`page_knobs` 5.1, `knob_do` 4.1): texts, fonts, presets, kits, addresses, small constant tables, SFZ parsing, LLVM
settings and `NOINLINE` (Standard, SD Card and `-O2` units) have all been worked through. The next big zero-loss lever
is turning repetitive cold UI draw/input/knob code into compact tables or a small bytecode (idea 3).

## Read first

1. **The design documents**: `docs/superpowers/specs/2026-12-26-text-packing-design.md` and
   `docs/superpowers/specs/2026-12-27-smaller-code-design.md` on the branch `pack-names-8-data-and-code`. How the text
   packing, fonts, LLVM settings, `NOINLINE`, `alias_offsets()`, canonical Huffman presets/kits, compact tables, SFZ table
   dispatch and audit fixes work, all that was tried with its numbers, how it was checked, and what to look at in a review.
   An illustrated version of the text packing, for people: https://claude.ai/artifact/NCnfrdbZcWy7ZCdkspeH1v (gabrii's, private).
2. **The skill `optimize-firmware`** (`.agents/skills/optimize-firmware/SKILL.md`): the measuring loop, and "Known Dead
   Ends & Compiler Pitfalls". Do not try those again.
3. `.agents/rules/delegation-and-unattended-qa.md`: how to work with the FM-1 and with pull requests.

## Branches

All on `gabrii/fm1-loom-control`, all from upstream's `main` (`8abaf54`) without a line of this fork, each built and
compared. Take any of them further on its own. Upstream has two commits more since (`6629783`); they merge without a
conflict.

| Branch | What it adds | Standard | SD Card |
| --- | --- | ---: | ---: |
| `pack-names-1-casing-marks` | the pool, one set of text functions, texts in the code; capitals marked inside the texts | 568,832 B | 657,636 B |
| `pack-names-2-casing-at-use` | casing chosen where a text is used, shorter places | 568,368 B | 657,100 B |
| `pack-names-3-letters` | controller names spelled in code, the letters' pixels in a denser format | 563,312 B | 652,032 B |
| `pack-names-4-dictionary` | longer pieces written in the texts' own codes, the second biggest face in the resource region | 560,364 B | 649,028 B |
| `pack-names-5-fewer-symbols` | 13 symbols that no text uses left out of the small faces: the texts and fonts alone | 559,592 B | 648,236 B |
| `pack-names-6-inlining` | 63 functions kept apart that the compiler would copy into their callers | 556,444 B | 644,788 B |
| `pack-names-7-smaller-code` | Cold functions inlined into each other, KNIT's outer loop once, LLVM's own settings, `NOINLINE` found again | 546,716 B | 632,812 B |
| **`pack-names-8-data-and-code`** | **Start here.** Struct layout + UI statics in `.cache_ram`, `alias_offsets()` IR pass, compact tables, canonical Huffman presets/kits, signed 16-bit `HRC`/BPE offsets + `SHARED_INLINES`, table-driven `sfz.c`, cold `drumline.c`/`pic_*`/`SPU_REG`/`bass303.c`, joint STD+CARD+`-O2` `NOINLINE` re-search, audit hardening. The version in the pull request | **538,272 B** | **622,032 B** |
| `fonts-packed`, `fonts-packed-2-region` | the fonts alone on `main`, without the packed texts | 577,496 B, 575,292 B | 666,100 B, 663,904 B |
| `feat/pack-names` | what the upstream pull request shows; the same as checkpoint 8 | | |
| `chore/silent-hardware-tests` | this document, the tools below, silent FM-1 tests (from `loom-control`) | | |

## Pull requests and issues

| | What | State on 2026-12-27 |
| --- | --- | --- |
| https://github.com/charlesvestal/fm1-loom/issues/160 | the issue it all follows; Charles's wishes on wording and casing | open |
| https://github.com/charlesvestal/fm1-loom/pull/163 | the packing, the fonts and the smaller code | draft; Charles was told to ignore it until it is marked ready |
| https://github.com/charlesvestal/fm1-loom/pull/161 | one wording on every screen, written out where it fits | open, in review, he takes the words one by one. Conflicts with 163 in 8 files, about 25 places; whichever comes second gets rebased |
| https://github.com/charlesvestal/fm1-loom/pull/162 | four screen texts longer than their buffers | open; no conflict |
| https://github.com/gabrii/fm1-loom-control/pull/55 | this document, the tools, silent tests | open |
| https://github.com/gabrii/fm1-loom-control/issues/6 | ThinLTO: measured, with a plan to ship it | open, not started |
| https://github.com/charlesvestal/fm1-loom/pull/82 | the size campaign before this one: how 20 KB came out of the code | merged |

## What gabrii asked for

- **The result is the same to a user**: the same text, casing, pixels and sound. One loss was accepted: 13
  symbols shown as `?` in names from outside. Ask before adding another.
- **Do not settle on one approach.** Build or model several, measure all, write the numbers down, the ones that failed too.
- **A checkpoint for each version that is measured and tested**: a branch of its own, to go back to or continue from.
- **One headline**: what frees flash goes in the one pull request, as commits of its own. The smaller code (its last five
  commits before the documents) does not need the packed texts: if Charles wants it apart, it can go apart.
- **Independent of the wording pull request**, so that Charles can take them in any order.
- **Build time may be spent for size.** 11 s when a text changes is fine; a search overnight to find something once is too.
- **Never a sound from the FM-1 in a test**: MASTER at 0 from the first moment, after each flash and restart too. The
  tools here see to it. Tests may run overnight.
- **The FM-1 is slow: use it rarely.** One run for a finished batch that tests all of it at once, not one for each change.
  Everything else in parallel on the computer, but not so much that results suffer. No need to restore its firmware or
  projects between runs.
- **Work on without asking**, and open pull requests as drafts. **Never comment on an issue or a pull request**; editing
  one's own description is fine. gabrii marks them ready.
- **The split**: everything to reproduce and continue goes in the fork (here); upstream gets only what the build needs.
- Careful with renames: whole words, in their context.

What Charles cares about, from his reviews: legible words over short ones; the SEL lists' casing (names in capitals,
values in lowercase) is on purpose; the screen reader's words (`app/words.tsv`) must follow a renamed text; wording and
packing apart; one pool for all texts rather than some in the resource region; the audio's CPU; plain, short comments.

## Where the flash is

Checkpoint 5, Standard (`tools/perf/flash_map.py`):

| What | Bytes |
| --- | ---: |
| Code run from flash | 489,042 |
| - sound engines and effects (`app/dsp`), most at -O2 | 152,600 |
| - UI (`ui.c`, `pages.c`, `gfx_loom.c`), at -Oz | 151,200 |
| - the platform (`base/`, without Bluetooth) | 59,400 |
| - Bluetooth | 46,100 |
| - sequencer (`app/seq`) | 38,900 |
| - the rest of `app/` | 28,100 |
| - runs of instructions already shared by the outliner | 11,600 |
| Constants | 43,027 |
| - the text pool (9,521), the three small faces (5,428 with the chances) | 14,949 |
| - presets and kits | 5,200 |
| - the Bluetooth radio's program, packed already | 2,504 |
| - some 600 small tables, none over 1,200 | 20,400 |
| RAM code and data (37,128), packed with upkr | 24,864 |

Checkpoint 7: the code run from flash is 476,146 B, the constants the same, RAM code and data (35,632) packed in 24,432. The
code shrank most in the UI, the platform and Bluetooth.

Checkpoint 8 (`flash_map.py` on Standard): code run from flash is **470,536 B** (-5,610 B vs checkpoint 7), constants
**40,504 B** (-2,523 B), RAM code and data (35,632 B) packed in **24,316 B**. The largest functions: `draw_main` 14.2 KB
(was 16.4), `draw_engine` 11.0 (was 11.5), `ins_one` 6.9, `fm1_cstart` 6.4, `voice_chunk` 6.0, `input` 5.3 (was 7.0),
`ble_poll` 5.1 (was 7.6), `page_knobs` 5.1, `engine_render` 5.1 (in RAM), `fm1_timer5_irq` 4.9, `cn_run` 4.7, `d909_render`
4.3, `hw_rx_service` 4.3, `start` 4.2, `knob_do` 4.1 (was 4.8). 6-byte loads of addresses and constants: 8,028 (48,168 B:
22,968 other constants, 17,382 RAM addresses, 7,818 flash addresses). `PRESET_BITS` (2,548 B) and `GKIT_BITS` (745 B) are
incompressible under `xz` (2,552 and 749 B).

What the code's bytes are spent on (checkpoint 5):

| | Count | Bytes |
| --- | ---: | ---: |
| Loading a constant or an address | 23,277 | 83,500 |
| - of those, a 32-bit address (6 bytes each): 2,362 in SRAM, 1,140 in flash, 339 in cache RAM | 3,875 | 23,200 |
| - of those, another 32-bit value (1,394 different; -1.0 alone 171 times) | 4,196 | 25,200 |
| Calls (4 bytes each) | 12,746 | 51,000 |
| Copies from register to register | 15,162 | 30,300 |

## Ideas, the most promising first

"Measured" is on a real build. The rest are guesses to be tested, some of them surely wrong.

### 1. Better inlining, LLVM's settings: done (checkpoints 6 and 7)

13.2 KB on Standard, 15.8 KB on SD Card. How, and what each step gave: the design document. For a next round:

- **Results do not add up, and they depend on each other.** 27 settings made 7.7 KB, the 10 most useful of them 5.4. After any
  larger change to the code, `attr_search.py` finds a new `NOINLINE` in ten minutes: 1.1 KB the last time.
- **Seen and left:** ten more settings for the unity build, 1 KB in all; from the last sweep `memdep-block-scan-limit=20`
  (156 B), `available-load-scan-limit=2` (112 B), two dozen under 100 B; inlining small functions by force, 150 B.
- **The sound's units** have only the settings that an FM-1 showed to be harmless. `sink-common-insts` would save 4.6 KB there
  and costs 3.6 points of CPU. Most of it is in `tt_run`, `efx_char_stage`, `lc_run`, `mf_pair` and `flt_channel`: loops made once
  for each kind. If such a loop runs rarely, or its cases share a tail that is not in the loop, the source can share it by
  hand without the cost. KNIT was one such case (800 B). The others' copies are there for speed.
- **A model of the CPU cost** would help more than anything: `loop_cost.py` adds up instructions and is blind to jumps (it
  called `sink-common-insts` faster). A count along the paths really taken needs the FM-1, or a simulator of its CPU.

### 2. ThinLTO: little left

Alone 3.2 KB of code; on top of the settings 1.5 to 2 KB. It needs a change in `fm1-base`, and at the link all units get one
list of settings, the sound's too. Issue 6 of the fork has the plan, and the prototype is a commit on this computer only:
`b0277d1` in `~/side/fm1-opt-lto-rf/base`. It made the sound a little faster when it was measured on 0.42.1: a better reason for it
now than the size.

### 3. The UI's code: tables and shared parts in place of code (best remaining zero-loss lever)

The campaign before (pull request 82) took 8.3 KB out of it by hand, and checkpoint 8 took another ~4.5 KB out of UI/SFZ
code (`ui` struct layout + `.cache_ram`, `HRC`/`FCAP`/`HFR` `S16`, `hash_tag2`/`sp_cat2`, `leds()` masks, signed 16-bit
BPE offsets, `pic_*` constant args, and `-960 B` from table-driven `app/sfz.c`). What is left is still large: `draw_main`
(14.2 KB), `draw_engine` (11.0 KB), `input` (5.3 KB), `page_knobs` (5.1 KB), `knob_do` (4.1 KB), `action_run` (3.4 KB),
`list_build` (3.4 KB).

- **A small byte code or descriptor tables for cold UI pages (`draw_main`, `draw_engine`, `page_knobs`, `knob_do`, `input`).**
  Much of the UI is calls with constant arguments: 4 bytes a call, 2 to 6 for each argument. A list of "draw this at that"
  in bytes, or knob/button dispatch tables, may take half. Try one page or switch block before rewriting the rest.
- Find near-copies by machine: normalize the disassembly (registers, constants) and look for long equal runs in different
  functions. The outliner only shares runs that are exactly equal; a run that differs in one constant or register is
  yours to turn into a function with an argument.
- Note on `NOINLINE` re-searches: after any larger UI refactor, re-running `attr_search.py` across Standard unity, SD Card
  unity, and `o2/` cold units (jointly pruned so every entry helps both) reliably recovers another 1–2.5 KB.

### 4. Addresses: done (checkpoint 8, -4.35 KB Std / -4.54 KB SD Card)

- Hot scalars moved first in `ui`, `seq_t` and `cfb` (zero serialized structs touched), and main-loop UI statics folded into
  `ui` in `.cache_ram`: **-3,100 B Std / -3,264 B Card** and **+672 B SRAM** (using 432 B of `.cache_ram`).
- `alias_offsets()` IR pass in `tools/size_fns.py`: clustered link-time aliases for RAM globals at offsets `>= 8192` and
  per-function rebasing for non-ISR/non-RAM functions touching only offsets `>= 16`, strictly excluding `.noinit*`, constants,
  `llvm.metadata`, and offsets at/past conservative LLVM IR type size: **-1,252 B Std / -1,280 B Card**.

### 5. Constants and duplicate cold helpers: mostly done (checkpoint 8, -2.3 KB Std / -2.4 KB SD Card)

- Factory presets and kits: canonical Huffman `(gap, value)` deltas (`huf_get()`), `PRESETS[]` and `GKIT_AT` removed:
  **-1,436 B Std / -1,452 B Card** (`PRESET_BITS` 2,548 B is within 15 B of Shannon entropy).
- Constant tables (0 ULP verified): `d9_tanh_tab` trimmed 112 trailing `65535`s, `ORGAN_SET` `uint8_t / 20.0f`, symmetric
  `[8]` `GROOVE_T/V`, stack-zeroed `do_reverb`, deduplicated `CARD` masks and `SPU_REG` one-echo row: **-700 B**.
- Verified cross-unit `SHARED_INLINES` (`eu_hit`, `lane_is_cuts`, `lane_is_mod`, `efx_is_char`, `tp_level_gain`, `k127`,
  `slot_mode`, keeping `.o2` and `.cold` strictly separated), plus dropped 5 redundant `BASS303_COLD` math wrappers and
  factored cold `drumline.c` hit setup helpers.
- What remains untouched in constants: `BR_TAPS` (1,200 B) and `ds_sine_q` (514 B) — computing at boot into RAM would cost
  SRAM (still 6.0 KB / 5.4 KB free, worth considering only if SRAM is abundant).

### 6. Cold code packed, unpacked to RAM when used: probably not worth it

Measured: the UI's cold code (280 KB) packs to 80 % in pieces of 4 KB, to 78 % in pieces of 16. So 60 KB of rarely used code
would free 12 KB, less the loader and the calls into it, and takes 4 KB of RAM and a new part in `fm1-base`'s linker script.

### 7. The resource region

Flash of its own beside the image: 90,112 B on Standard (88,400 used), 16,384 B on SD Card (15,776 used). What moves there
leaves the image, but it is full, its contents hardly pack, and it may be missing after an update that was cut short: the
UI must still work without it. The help texts were there once, and Charles preferred one pool. Making it larger takes
flash from something else: read the flash map in `app/fm1.toml` first.

### 8. Fonts: a little, for a change to be seen

- 8 greys instead of 16: 1,408 B with all five faces in the image, so perhaps 650 B with the three that are left there. The
  edges look slightly different. gabrii: perhaps, in a pull request of its own.
- Outlines instead of pixels (gabrii's idea): one set of curves for all sizes, drawn as needed. By a rough guess 3 to
  4 KB of curves and 1 KB of code, against 5.4 KB in the image and 6.5 KB in the region, so it frees the region more than
  the image. The letters will not be the same to the pixel, and drawing takes longer.
- One face less: B from S made bolder in code, or XS from S. Another look.

### 9. The words themselves

A letter costs about 0.4 B now. Texts that nobody needs, or two that say the same in different words, are the cheapest
bytes to free, but that is Charles's and gabrii's choice; `size_lab/plain_texts.py` lists those not packed yet.

### 10. Things to ask, not to do

Whether a feature may go. For example what answers over USB with the log and saved crashes (`log_frame`, 2 KB).
Nothing was removed so far.

## Tried, not worth it

Texts and fonts: the design document's "What was tried" (casing marks, digit sizes, copies of phrases, texts cut into
parts that point at others, arithmetic coding of the pieces, general compressors). Code: the skill's list (full LTO,
`-Oz` on `voice_chunk`, a dozen linker flags). And these:

- **A stronger format for the texts.** They take 9,751 B and 500 B of tables. All of them in one block, unreadable one by
  one: xz 8,887 B, brotli 8,813, upkr 9,025, a paq-like model 7,686 (`size_lab/text_floor.py`). So 2 KB is the very
  most, and a format that can start at any text gets little of it.
- **Packing the resource region's contents**: 88,368 B, xz 85,458. The 909 cymbals (72,609 B) lose 2 %.
- **Identical functions folded**: 1,190 B in all are the same twice, and most of it is on purpose: a fast copy for the
  audio beside a small one (e.g. `cdd_block` 604 B on Card is hot `-O2` in `cstream.c` vs cold `-Oz` in `unity`; `dl_tanh`
  keeps `fm_tanhf` from inlining into hot `dl_full`/`dl_plain`).
- **Alternative preset encodings**: LZ77 (`app/lz.c`) on `PRESET_DATA` was `+133 B` worse (`3,297 B`); MST preset-to-preset
  inheritance only saved 137 diffs (eaten by ~110 B of parent indices); 8 bitmask/field-index/mod-256/frequency-permuted
  Huffman variants all lost to natural-order `(gap, value)` canonical Huffman (see `2026-12-27-smaller-code-design.md`).
- **Unconditional `alias_offsets(min_off=256)`** (`-720 B` vs `-1,252 B` for `>= 8192` + per-fn `>= 16`) and `fn_min=1`
  (disrupted `GlobalMerge`).
- **Reordering `patterns_t`** (raw-serialized), **removing C `noinline` on `draw_*`** (main stack risk), and **`GT_PAT`
  superstring** (`-102 B`, readability not worth it).

## Tools

On this branch, in `tools/perf/` (its README has the details):

| | |
| --- | --- |
| `compare_trees.sh MAIN CAND OUT [--quick]` | is a version the same to a user? Screens, speech, sizes, all suites |
| `flash_map.py ELF [--dis OBJDUMP]` | where the image goes (the tables above) |
| `verify_hw.py` | the run on the FM-1 against `main`'s: CPU, dropouts, screens, stacks, crashes. Silent. `--tier deep` takes 13 minutes, `--tier quick` 3: three songs, no screens, no sweep |
| `bt_scan.sh OUT NAME=PKG...` | does a release's radio work? Two minutes, silent, connects to nothing: what the FM-1 finds, beside `main`'s |
| `size_lab/fm1_repeat.sh N OUT NAME=PKG...` | the three densest songs N times on each version. The worst block differs by up to 3.6 points between runs of one firmware: settle a failure of that limit so. 5 times take 7 minutes a version |
| `ui_time.py NAME PKG` | how long the FM-1 takes to draw |
| `../pr_size_delta.py` | the size table for a pull request |
| `size_lab/` | the experiments: `vary.py`, `combo.py`, `attr_search.py`, `text_floor.py`, models of other text and font formats, finders of plain texts and of who reads a packed one. As they were used, not polished |

How to check a version, in order: `compare_trees.sh --quick` after each change (a minute); all of it for a version
that is to stay; an agent of its own for an independent review; then one run on the FM-1:

```
HP=~/g22/base/.venv/bin/python        # a Python with mido, python-rtmidi, numpy, Pillow
./build.sh --dev                      # -> app/build/loom-usb.fwsc
$HP tools/perf/verify_hw.py save OUT.json --pkg app/build/loom-usb.fwsc --out ART --label NAME --repo . \
    --restorer build/hw_qa/loom-restorer.fwsc --packs PACKS --no-backup --tier deep
$HP tools/perf/verify_hw.py compare MAIN.json OUT.json
```

or `size_lab/fm1_batch.sh deep OUT NAME=PKG`, which does both. `main`'s own run (`8abaf54`) is kept in
`size_lab/fm1-main-8abaf54.json`, so it need not be made again. Then `bt_scan.sh` with the release builds. The FM-1 has
checkpoint 8's release and test projects on it. gabrii's projects as of the start are in
`build/hw_qa/user_backup_pack_names.loom8` of the main checkout; do not overwrite it.

## Traps

- **What `.noinit` keeps must not move.** The crash record, the boot guard and others are read after a reset, and after an
  update by the next version, at the same address. A setting of the compiler moved them unseen by every test; a review
  found it. `compare_trees.sh` compares the places now.
- **A packed text read by the character** without `txt()`: garbage on the FM-1, a crash in the simulator. Nothing stops
  it at build time.
- **SD Card only code** is easy to miss: build and run both.
- `pages/status.png` differs when the computer is busy (it shows a load). Run it again alone.
- **The size moves by some 30 B when any text changes**, by the chance of the search. Do not chase less than that.
- `tests/card/bg.xy` fails with `loop_gap` 122 or 240 when macOS leaves `._` files on the test card's image: not the
  firmware. `compare_trees.sh` then runs all card tests of `main` too, and says whether the results are the same.
- **The FM-1 test uses a `--dev` build, which has no Bluetooth.** After a change in Bluetooth code, or in the compiler's
  settings, `bt_scan.sh` with a release build; sound over it needs headphones.
- **The scratch folder does not survive a restart of the computer.** Commit, or keep it in the checkout.
- A release build rewrites `app/web/install/*.json`: never commit it.
- **Free SRAM is 6,064 B on Standard, 5,360 on SD Card**, and 1,672 / 1,668 B of cache RAM: a table made at boot costs it.
- **Signed `int16_t` `S_*` / `NM_*` offsets:** any C function returning a `S_*` offset as `int` with `-1` as "none" will
  silently fail `>= 0` once an offset reaches `32768` (or `BPE_UP`). Always return `uint16_t` with `BPE_NULL` (`0xFFFEu`).
- **A compiler option may be given once**: not in both lists of `build.sh`. A new toolchain may lack one: `Unknown command line
  argument` stops the build; take it out.
- **The FM-1's CPU load moves by up to a point between versions whose sound code is the same to the byte**: the flash's cache
  holds other parts together. Look at several songs, not at one.
- The audio's code (`-O2`, `.ram_text`) is the only place where smaller may mean slower. Every change there needs the
  FM-1; one in the UI hardly does.
