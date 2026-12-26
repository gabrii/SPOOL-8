# More flash free: handoff (2026-12-26)

For the next agent. The aim: LOOM-8's image 30 to 40 KB smaller than upstream `main`, with everything as it is now on
the screen, in the screen reader and in the sound. The pull request makes it 22.5 KB smaller: every name and text packed in
one pool, and the fonts stored more densely. Checkpoint 6 adds 3.1 to 3.4 KB, by inlining choices alone.

| Image (`--release`) | `main` (`8abaf54`) | Pull request | Checkpoint 6 | Saved in all |
| --- | ---: | ---: | ---: | ---: |
| Standard | 582,100 B | 559,592 B | 556,444 B | 25,656 B |
| SD Card | 670,700 B | 648,236 B | 644,788 B | 25,912 B |

**The main thing to know: texts and fonts are nearly squeezed out. What is left is code**, 489 KB of the 560 KB image.
What is missing to 30 KB, 4 to 5 KB, has to come mostly from there.

## Read first

1. **The design document**: `docs/superpowers/specs/2026-12-26-text-packing-design.md` on the branch
   `pack-names-5-fewer-symbols`. How the packing works, how to use it, all that was tried with its numbers, how it was
   checked, what to look at in a review. An illustrated version, for people:
   https://claude.ai/artifact/NCnfrdbZcWy7ZCdkspeH1v (gabrii's, private).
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
| `pack-names-5-fewer-symbols` | 13 symbols that no text uses left out of the small faces. The version in the pull request | 559,592 B | 648,236 B |
| **`pack-names-6-inlining`** | **Start here.** 63 functions kept apart that the compiler would copy into their callers (idea 1). A short FM-1 run only; its Bluetooth part never ran | **556,444 B** | **644,788 B** |
| `fonts-packed`, `fonts-packed-2-region` | the fonts alone on `main`, without the packed texts | 577,496 B, 575,292 B | 666,100 B, 663,904 B |
| `feat/pack-names` | what the upstream pull request shows; the same as checkpoint 5 | | |
| `chore/silent-hardware-tests` | this document, the tools below, silent FM-1 tests (from `loom-control`) | | |

## Pull requests and issues

| | What | State on 2026-12-26 |
| --- | --- | --- |
| https://github.com/charlesvestal/fm1-loom/issues/160 | the issue it all follows; Charles's wishes on wording and casing | open |
| https://github.com/charlesvestal/fm1-loom/pull/163 | the packing and the fonts | draft; Charles was told to ignore it until it is marked ready |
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
- **One headline**: what frees flash goes in the one pull request, as commits of its own.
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

The largest functions: `draw_main` 18.9 KB, `draw_engine` 12.9, `fm1_main` 9.9, `ble_poll` 9.3, `input` 8.9, `ins_one`
6.9, `voice_chunk` 6.0, `ui_frame` 5.6, `knob_do` 5.4, `page_knobs` 5.4, `list_build` 5.3.

What the code's bytes are spent on:

| | Count | Bytes |
| --- | ---: | ---: |
| Loading a constant or an address | 23,277 | 83,500 |
| - of those, a 32-bit address (6 bytes each): 2,362 in SRAM, 1,140 in flash, 339 in cache RAM | 3,875 | 23,200 |
| - of those, another 32-bit value (1,394 different; -1.0 alone 171 times) | 4,196 | 25,200 |
| Calls (4 bytes each) | 12,746 | 51,000 |
| Copies from register to register | 15,162 | 30,300 |

## Ideas, the most promising first

"Measured" is on a real build. The rest are guesses to be tested, some of them surely wrong.

### 1. Search for better inlining (build time for size; the same results)

**Found and built: -3,148 B Standard, -3,448 B SD Card. It is checkpoint 6.** The compiler copies a function with one
caller into it, and in the large functions here that often costs bytes: they run out of registers. No simple rule finds
which (all of them apart: 6,604 B more; only the largest 111 apart: 1,576 B less). `size_lab/inline_search.py` tries them one
at a time, each on top of those kept, about 4 s a compile. It tried 291 of 953 in 12 minutes and kept 63; the finds were
still coming, but smaller. The kept ones stand in `NOINLINE` in `tools/size_fns.py`. Nothing that an interrupt reaches is
touched. Choices do not simply add up: 53 that saved 3.6 KB one by one saved 1.9 KB together.

Next: choices for one call instead of a whole function; `alwaysinline` for small functions with few calls; the functions
that were not reached before the time ran out (the small ones); a second round, as choices depend on each other. The
sound engines' set-up code is out already (`size_fns.py` marks all of `COLD` `noinline`). LLVM can also replay a written list
of choices (`-mllvm -cgscc-inline-replay=FILE`), and has a model trained to inline for size: worth a look.

The simulator does not see this change (the pass runs on the FM-1's code alone), so its tests say nothing about it: only
a run on the FM-1 does. It had a short one (`--tier quick`): the three heaviest songs, no dropout, no crash, the CPU load
0.1 to 0.5 points above `main`'s, like checkpoint 5. **Not done: the screens, the sweep of the engines, and Bluetooth.** 18 of
the 63 functions are the radio's and are not in the `--dev` build that these runs use. Give it the full run together
with your next changes, and before it goes upstream a release build on the FM-1 with a Bluetooth keyboard and headphones.

### 2. ThinLTO: -3,276 B Standard, -4,536 B SD Card, and faster (measured on 0.42.1)

All worked out in issue 6 of the fork, with the variants that failed. It needs a change in `fm1-base` first, then one
line here. The prototype is a commit on this computer only: `b0277d1` in `~/side/fm1-opt-lto-rf/base`. With 1 it may
add up or overlap, as LTO makes its own inlining choices: measure both together, then search again on top of it.

### 3. The UI's code: tables and shared parts in place of code (151 KB)

The campaign before (pull request 82) took 8.3 KB out of it by hand: tables for menus and pages, shared drawing
functions. What is left is large: `draw_main`, `draw_engine`, `input`, `knob_do`, `page_knobs`, `list_build`.

- Find near-copies by machine: normalize the disassembly (registers, constants) and look for long equal runs in different
  functions. The outliner only shares runs that are exactly equal; a run that differs in one constant or register is
  yours to turn into a function with an argument.
- **A small byte code for the cold UI.** Much of the UI is calls with constant arguments: 4 bytes a call, 2 to 6 for each
  argument. A list of "draw this at that" in bytes, with one loop to run it, may take half. Try one page before believing it.
- The functions called most (`sel_trk` 182 calls, `s_cat` 88, `ui_r` 85, `bpe_cat` 72, `ui_t` 71 ...): an argument
  that is nearly always the same, or two calls that always come together, saves 2 to 8 bytes at each call.

### 4. Addresses: 23 KB of the code is loading them

- Of the 2,362 loads of an SRAM address, 534 are within 2 KB of another one in the same function. Globals that are used
  together in one struct need one address and small offsets: 2 to 4 bytes less each time. Which ones: count the pairs in
  the disassembly.
- LLVM's global merge pass does this by itself for variables: whether it runs for this target was not checked (only its
  variant for constants was tried, and made the image 568 B larger).

### 5. Constants: 43 KB, of which 20 KB are small tables

- `d9_tanh_tab` (1,028 B, and there is a tanh in code), `ds_sine_q` (514 B), `BR_TAPS` (1,200 B): computed at boot, or put in
  `.data`, which is packed. Costs their size in RAM, and must give the same bits.
- Presets and kits (5,200 B) shrink to about 3,900 B under xz: a denser format of their own, read only when one is loaded.
- 1,190 B of functions that are there twice: `fm_tanhf.o2` and `dl_tanh` (252 B) are the same bytes, `fm_expf.o2` and `ch_exp`
  (84 B), `eu_hit` (58 B). Only part of it, and the calls' distance matters for the audio.

### 6. Cold code packed, unpacked to RAM when used

The boot does this for the RAM code (37,128 B kept as 24,864). For code that runs once in a while (the update, backup and
restore, pairing, Bluetooth's key exchange) it would save a third: 12 KB of such code makes 4 KB, less the loader. Needs a
place in RAM of the largest piece's size while it runs, and work in `fm1-base`'s linker script. Hard, and hard to test.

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

### A way to 30 KB

| | Standard | SD Card |
| --- | ---: | ---: |
| The pull request (checkpoint 5) | 22.5 KB | 22.5 KB |
| + inlining (checkpoint 6) | 3.1 KB | 3.4 KB |
| + ThinLTO (2), if they add up | 3.3 KB | 4.5 KB |
| **Sum** | **28.9 KB** | **30.4 KB** |

The rest to 30 from 3, 4 and 5. For 40 KB, one of the big and uncertain ones has to work: the byte code, or packed code.

## Tried, not worth it

Texts and fonts: the design document's "What was tried" (casing marks, digit sizes, copies of phrases, texts cut into
parts that point at others, arithmetic coding of the pieces, general compressors). Code: the skill's list (full LTO,
`-Oz` on `voice_chunk`, a dozen linker flags). And these:

- **A stronger format for the texts.** They take 9,751 B and 500 B of tables. All of them in one block, unreadable one by
  one: xz 8,887 B, brotli 8,813, upkr 9,025, a paq-like model 7,686 (`size_lab/text_floor.py`). So 2 KB is the very
  most, and a format that can start at any text gets little of it.
- **Packing the resource region's contents**: 88,368 B, xz 85,458. The 909 cymbals (72,609 B) lose 2 %.
- **Identical functions folded**: 1,190 B in all are the same twice, and most of it is on purpose: a fast copy for the
  audio beside a small one.

## Tools

On this branch, in `tools/perf/` (its README has the details):

| | |
| --- | --- |
| `compare_trees.sh MAIN CAND OUT [--quick]` | is a version the same to a user? Screens, speech, sizes, all suites |
| `flash_map.py ELF [--dis OBJDUMP]` | where the image goes (the tables above) |
| `verify_hw.py` | the run on the FM-1 against `main`'s: CPU, dropouts, screens, stacks, crashes. Silent. `--tier deep` takes 13 minutes, `--tier quick` 3: three songs, no screens, no sweep |
| `ui_time.py NAME PKG` | how long the FM-1 takes to draw |
| `../pr_size_delta.py` | the size table for a pull request |
| `size_lab/` | the experiments: `inline_search.py`, `text_floor.py`, models of other text and font formats, finders of plain texts and of who reads a packed one. As they were used, not polished |

How checkpoints 1 to 5 were checked, in order: `compare_trees.sh --quick` after each change (a minute); all of it for a version
that is to stay; an agent of its own for an independent review; then one run on the FM-1:

```
HP=~/g22/base/.venv/bin/python        # a Python with mido, python-rtmidi, numpy, Pillow
./build.sh --dev                      # -> app/build/loom-usb.fwsc
$HP tools/perf/verify_hw.py save OUT.json --pkg app/build/loom-usb.fwsc --out ART --label NAME --repo . \
    --restorer build/hw_qa/loom-restorer.fwsc --packs PACKS --no-backup --tier deep
$HP tools/perf/verify_hw.py compare MAIN.json OUT.json
```

`main`'s own run (`8abaf54`) is kept in `size_lab/fm1-main-8abaf54.json`, so it need not be made again. The FM-1 has
checkpoint 6's test build and test projects on it. gabrii's projects as of the start are in
`build/hw_qa/user_backup_pack_names.loom8` of the main checkout; do not overwrite it.

## Traps

- **A packed text read by the character** without `txt()`: garbage on the FM-1, a crash in the simulator. Nothing stops
  it at build time.
- **SD Card only code** is easy to miss: build and run both.
- `pages/status.png` differs when the computer is busy (it shows a load). Run it again alone.
- **The size moves by some 30 B when any text changes**, by the chance of the search. Do not chase less than that.
- `tests/card/bg.xy` fails with `loop_gap` 122 or 240 when macOS leaves `._` files on the test card's image: not the
  firmware. `compare_trees.sh` avoids it.
- **The FM-1 test uses a `--dev` build, which has no Bluetooth.** A change in Bluetooth code needs a release build on the
  FM-1 and something to connect.
- A release build rewrites `app/web/install/*.json`: never commit it.
- **Free SRAM is 3,960 B on Standard, 3,288 on SD Card**, and 2,104 / 2,100 B of cache RAM: a table made at boot costs it.
- The audio's code (`-O2`, `.ram_text`) is the only place where smaller may mean slower. Every change there needs the
  FM-1; one in the UI hardly does.
