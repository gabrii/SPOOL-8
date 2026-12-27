# More flash free: handoff (2026-12-27)

For the next agent. The aim was LOOM-8's image 30 to 40 KB smaller than upstream `main`, with everything as it is now on
the screen, in the screen reader and in the sound. **It is now at -45.7 KB on Standard and -51.0 KB on SD Card**
(checkpoint 9, rebased onto latest `upstream/main` `66297831`, pushed as `pack-names-9-cold-code` and `feat/pack-names`
in Draft PR 163).

**NEW GOAL FOR THE NEXT AGENT (gabrii's directive):**
Flash optimization is at natural diminishing returns (`-45.7 KB` Std / `-51.0 KB` Card, `+2.1 KB` free SRAM). **Your
mission now is to turn the slight CPU increase into a NET CPU SPEEDUP (faster than `main` across the 8 songs and
13-engine sweep on real FM-1 hardware!) while keeping our flash and SRAM gains** (keep flash savings strong — around
~44–46 KB Std / ~49–51 KB Card — and keep free SRAM `>= main`'s `3,976 B` Std / `3,264 B` Card, ideally still well
above `main`). Once it beats `main` on real FM-1 `--tier deep` + `bt_scan.sh`, push checkpoint 10, update Draft PR 163
and this handoff, and leave the FM-1 as-is (do **not** restore firmware/user backup).

| Image (`--release 0.44`) | `main` (`66297831`) | Texts & fonts (ckpt 5)* | Smaller code (ckpt 7)* | Data & code (ckpt 8)* | Cold code (ckpt 9, rebased) | Saved vs `main` (`66297831`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Standard | 582,116 B | 559,592 B | 546,716 B | 538,272 B | **536,392 B** | **-45,724 B (-7.85%)** |
| SD Card | 670,720 B | 648,236 B | 632,812 B | 622,032 B | **619,728 B** | **-50,992 B (-7.60%)** |

*(\*Checkpoints 5–8 were measured on `main` `8abaf54` = `582,100 B` / `670,700 B`; checkpoint 9 is rebased on `66297831`.)*

Free SRAM: **6,056 B (+2,080 B)** on Standard and **5,360 B (+2,096 B)** on SD Card; `.ram_text`: **35,096 B (-1,484 B)**
and **35,312 B (-1,484 B)**; `.cache_ram` app free: **1,672 B (-432 B)** and **1,668 B (-432 B)**.

**Current real-FM-1 state (intermediate checkpoint 9, pushed intentionally for handoff):**
- All host, simulator (`455/456` screens + `11,440` speech + `267` words + `tests/run_tests.sh` + `tests/card/run.sh`),
  DSP (`1,603/1,603` `dsp_hash.sh`, `synth_test.sh`, `slew_test.sh`, `sfz_test.sh`, `boot_pack_test.sh`), `.noinit`
  (11/11 identical on STD + CARD), streaming code/IR audit, and release Bluetooth (`bt_scan.sh`: `BT: starting`,
  `FM-1 01A1`, `MIDI on x2`, `LG SH2(DB)`, `late 0`, `crashes: none saved`) checks **PASSED**.
- On real FM-1 CPU (`verify_hw.py` vs `fm1-main-8abaf54.json`):
  - Checkpoint 9 v1 (`6789a0c7`) `--tier deep` passed 7/8 songs, beat `main` on the 13-engine sweep (**-0.04% mean**,
    `cane -0.83%`, `slice -0.58%`, `lace -0.35%`, `tartan -0.24%`), matched **6/6 live LCD screens**, improved `main`
    stack `+104 B`, `0` glitches/drops/crashes — **but `stress` regressed +1.75% (+3.8% worst block)**.
  - Commit `f0ac2d91` reverted `RAM_FAR`/per-block `COLD` additions and `clamp_note`/`scale_mask` `NOINLINE` (restoring
    `six_tick` and proving via disassembly diff that **100% of hot DSP functions** — `voice_chunk`, `knit_run`,
    `render_voice`, `vo_run`, `dl_full`, `d909_render`, `flt_channel`, etc. — are instruction-identical to Checkpoint 8).
    On `--tier quick`, worst block passed (**+2.4% max**), `knit`/`chunk` on `stress` returned to Checkpoint 8 levels,
    and `stress` / `stress_new` sat at **`84.10%` (+1.27%)** / **`81.60%` (+1.12%)** (exceeding the `+1.00%` gate).
  - **Not tried: sound to Bluetooth headphones, and pairing** (gabrii has to be there for it).

## PRIORITY NEXT PLAN: Make LOOM-8 Faster Than `main` While Keeping Flash & SRAM Wins

We already diagnosed why PR 163 sits `+0.3..+1.3%` above `main` on `stress`/`stress_new` and profiled the exact levers.
Start from `pack-names-9-cold-code` (worktree `/Users/gab/side/fm1-size-next`, branch `size-next`, synced on
`upstream/main` `66297831`). Remember: **always check fast `--tier quick` (3 min, 3 stress songs) first, and when a
candidate passes `quick`, escalate on the SAME flash with `--no-flash --resume --tier deep`**.

### Lever 1 (Highest certainty — ZERO SRAM cost): Move the 4 non-outliner `-mllvm` flags out of `o2/` DSP (`build.sh`)

In Checkpoint 7, `FM1B_OPEN_CFLAGS` added 4 non-outliner size flags to **all units** (including hot `-O2` `dsp/*.c` and
`seq/*.c`). In particular, `split-spill-mode=size` explicitly places register spills where code is smallest rather than
outside hot loops, and `aggressive-machine-cse=true` raises register pressure inside inner loops. Between `main` and
Checkpoint 9, `voice_chunk` shrank by only `52 B` (`6,006 -> 5,954 B`) while `engines.chunk` regressed `+0.60%` on
`stress`, and `dl_full` actually **grew** `+92 B` (`2,688 -> 2,780 B`)!

Already ablated on host (moving each flag from `FM1B_OPEN_CFLAGS` into `FM1B_OPEN_UNITY_CFLAGS`, Standard `--release 0.44`
baseline `536,392 B`):
- Move `aggressive-machine-cse=true` to unity: **`+284 B`** (`536,676 B`; restores `voice_chunk` `5954->6016`, shrinks
  `dl_full` `2780->2716`, restores `six_tick` `2490->2566`)
- Move `split-spill-mode=size` to unity: **`+348 B`** (`536,740 B`; `render_voice` `3708->3790`)
- Move `two-entry-phi-node-folding-threshold=2` to unity: **`+364 B`** (`536,756 B`; `dl_full` `2780->2712`)
- Move `optsize-jump-table-density=80` to unity: **`+96 B`** (`536,488 B`)
- **Move all 4 to unity together:** only **`+1,212 B`** (`537,604 B`, still **`-44.5 KB` Std / `-49.8 KB` Card**!),
  restoring `voice_chunk` (`6,006 B`), `render_voice` (`3,838 B`), `dl_full` (`2,688 B`), `vo_run` (`2,850 B`), and
  `d909_render` (`4,264 B`) to exact `main` sizes!
- **Action:** Test moving `split-spill-mode=size` + `aggressive-machine-cse=true` (or all 4) to `FM1B_OPEN_UNITY_CFLAGS`
  on real FM-1 `--tier quick`.

### Lever 2 (Biggest speedup AND saves MORE flash via UPKR!): Optimize `RAM_FAR` (`.ram_text`) placement

Read `tools/ram_far.py`: *"The two cores share a 32 KB instruction cache over the flash, and a busy block runs about 55 KB
of code on the first core alone, so most of it is fetched again every block: about 1.7 us for each 32 bytes, a third of
the render's time."* Moving hot code from XIP `.text` into `RAM_FAR` (`.c1_text.dsp` inside `.ram_text`):
1. Eliminates XIP flash fetch stalls completely for that function AND frees its icache ways for every other engine.
2. **Saves ~31% of the function's flash size** because `.ram_text` is UPKR-compressed (`~68.8%`)!
3. We currently have **`+2,080 B` Std / `+2,096 B` Card MORE free SRAM than `main`** (`.ram_text` is `35,096 B`, `-1,484 B`
   smaller than `main`'s `36,580 B`).

**Even better — we audited all 139 functions currently in `.ram_text` (`35,094 B`) and found ~2.2 KB of once-per-change /
low-frequency bookkeeping sitting in precious zero-wait-state SRAM:**
- `ins_alloc` (`444 B`), `biq_shelf` (`246 B`), `master_memory` (`222 B`), `players_follow_par` (`218 B`),
  `brain_follow_par` (`160 B`), `efx_need` (`132 B`), `slots_clear` (`126 B`), `ins_tail_set` (`106 B`),
  `slot_need` (`98 B`), `master_need` (`90 B`), `efx_slot_want` (`90 B`), `efx_delay_blocks` (`78 B`),
  `bar_len_update` (`66 B`), `fx_need` (`64 B`), `master_room` (`60 B`), `fx_memory` (`60 B`) — ~2.2 KB total!
  (Double-check none of these are called while flash is off — `.c1_text.dsp` is audio-interrupt/Core-2 only, never flash-busy.)

**Meanwhile, these universal per-sample / per-voice hot loops are STILL sitting out in XIP flash:**
- `flt_channel` (`dsp/synth.c`, **`694 B`**): per-sample filter loop run by **every filtered voice of all 13 engines**!
- `out_voice` (`dsp/synth.c`, **`1,358 B`**): per-subblock amp + pan + sends on **every voice**!
- `voice_samples` (`dsp/synth.c`, **`1,886 B`**): per-chunk voice inner driver!
- `bus_out` (`dsp/synth.c`, **`776 B`**): per-block track bus mix!
- `synth_render_on` (`dsp/synth.c`, **`448 B`**): per-block voice dispatch!
- `knit_run` (`dsp/synth.c`, **`1,314 B`**): per-sample KNIT driver (`41.5%` of `stress`!)
- `spu_tick_m` (`dsp/efx.c`, **`876 B`**): per-sample PSX/SPU reverb inner loop!
- `wow_run` (`dsp/efx.c`, **`666 B`**) / `char_ramp` (`1,336 B`)
- All 10 hot `.o2` math functions (`fm_expf.o2` 86 B, `fm_exp2f.o2` 62 B, `fm_sin_turns.o2` 14 B, `fm_cosf.o2` 18 B,
  `fm_sinf.o2` 88 B, `fm_log2f.o2` 50 B, `fm_rsqrtf.o2` 56 B, `fm_tanhf.o2` 252 B, `fm_sqrtf.o2` 24 B,
  `tp_level_gain.o2` 24 B — **`674 B` total**!). Note: `ram_far.py` must rewrite calls to them across units or only move
  unit-local static hot loops (`flt_channel`, `out_voice`, `voice_samples`, `bus_out`, `knit_run`, `spu_tick_m`) first.
- **Action:** Swapping ~1.5–2 KB of cold `RAM_FAR` bookkeeping out AND/OR spending ~1.0–1.5 KB of our +2.1 KB freed SRAM
  to promote `flt_channel` + `out_voice` (+ `bus_out` / `knit_run` / `voice_samples` / `spu_tick_m`) into `RAM_FAR` can
  deliver **-2% to -5% CPU across ALL 8 songs and ALL 13 engines**, **save another ~400–600 B of flash**, AND still leave
  **+600 to +1,500 B MORE free SRAM than `main`**! Watch out for `ram_far.py` register-crossing overhead on tiny helpers
  called inside per-sample loops (`send_pass`, `low_cut`, `amp_pass` — keep callees with their caller in RAM if promoted).

### Lever 3 (ZERO SRAM cost, ZERO flash cost): XIP icache grouping with `ld.lld --symbol-ordering-file`

Verified supported by `~/.pi32v2-llvm/current/bin/ld.lld`! Currently hot `-O2` DSP functions (`voice_chunk`, `vo_run`,
`knit_run`, `render_voice`, `dl_full`, `lu_still`, `d909_render`) are scattered across ~180 KB of `.text` interleaved with
cold functions, creating 6-way collisions modulo `8 KB` (`0x2000`, one way of the AC79's 32 KB 4-way icache). Passing a
generated `--symbol-ordering-file` in `FM1B_OPEN_LDFLAGS` (or grouping hot audio functions contiguously via section order)
packs active engines into non-colliding 8 KB bands with **0 B flash and 0 B SRAM cost**.

### Lever 4 (Check if still needed): Checkpoint 7's `knit_loop()` split & C-level bit-exact DSP wins

- Checkpoint 7 split `knit_loop()` into `knit_osc_set_m` / `knit_osc_set_s` (`-800 B`), and `engines.knit` jumped
  `+0.82%` on `stress` (`41.49 -> 42.31%`). Check whether Lever 1 + Lever 2 already erase that (or even beat `main`'s
  `41.49%`!); if `knit` still lags `main`, test reverting or tightening `knit_run`.
- Also check `out_voice` (`app/dsp/synth.c:5538`): notice lines 5541–5545 run a redundant `for (j = 0; j < k; j++) { e += es; sg += sgs; }` loop to advance `amp_cur`/`steal_gain` even though `amp_pass` already stepped them! (Must verify 100% bit-exact `dsp_hash.sh` 1,603/1,603 before touching any float accumulation.)

### Verification bar for Checkpoint 10 (before calling PR 163 done)

1. `dsp_hash.sh` (1,603/1,603 bit-exact), `synth_test.sh`, `slew_test.sh`, `sfz_test.sh`, `boot_pack_test.sh`.
2. Full `compare_trees.sh` against `upstream/main` (`66297831`): 455/456 screens (only `res/jacquard_missing.png`),
   11,440 speech, 267 words, `.noinit` 11/11 identical on STD + CARD, `tests/run_tests.sh` & `tests/card/run.sh`.
3. Silent real-FM-1 `verify_hw.py --tier deep` against `fm1-main-8abaf54.json` (or fresh `66297831` baseline if desired):
   **PASS all 8 songs, worst-block, 13-engine sweep, 6/6 live LCD screens, stacks, 0 glitches/drops/crashes — ideally
   with NEGATIVE mean CPU delta (faster than `main`) on both songs and sweep!**
4. Silent `bt_scan.sh` on final `--release 0.44` image (`crashes: none saved`, `MASTER = 0`). Do **NOT** restore user
   backup or old firmware on the FM-1 at the end (gabrii will merge and flash his fork next).
5. Push checkpoint branch `pack-names-10-faster-dsp` (or similar) + `feat/pack-names`, update design doc, Draft PR 163
   body (NEVER comment, zero bare `#N`), and this handoff.

## Read first

1. **The design documents**: `docs/superpowers/specs/2026-12-26-text-packing-design.md` and
   `docs/superpowers/specs/2026-12-27-smaller-code-design.md` on the branch `pack-names-9-cold-code`. How the text
   packing, fonts, LLVM settings, `NOINLINE`, `alias_offsets()`, canonical Huffman presets/kits, compact tables, SFZ table
   dispatch and audit fixes work, all that was tried with its numbers, how it was checked, and what to look at in a review.
   An illustrated version of the text packing, for people: https://claude.ai/artifact/NCnfrdbZcWy7ZCdkspeH1v (gabrii's, private).
2. **The skill `optimize-firmware`** (`.agents/skills/optimize-firmware/SKILL.md`): the measuring loop, and "Known Dead
   Ends & Compiler Pitfalls". Do not try those again.
3. `.agents/rules/delegation-and-unattended-qa.md`: how to work with the FM-1 and with pull requests.

## Branches

All on `gabrii/fm1-loom-control`, without a line of this fork, each built and compared. Checkpoints 1–8 were measured on
upstream `main` (`8abaf54`); **checkpoint 9 (`pack-names-9-cold-code`) and `feat/pack-names` are synced and rebased onto
latest `upstream/main` (`66297831`)**, and `origin/main` is also fast-forwarded to `66297831`.

| Branch | What it adds | Standard | SD Card |
| --- | --- | ---: | ---: |
| `pack-names-1-casing-marks` | the pool, one set of text functions, texts in the code; capitals marked inside the texts | 568,832 B | 657,636 B |
| `pack-names-2-casing-at-use` | casing chosen where a text is used, shorter places | 568,368 B | 657,100 B |
| `pack-names-3-letters` | controller names spelled in code, the letters' pixels in a denser format | 563,312 B | 652,032 B |
| `pack-names-4-dictionary` | longer pieces written in the texts' own codes, the second biggest face in the resource region | 560,364 B | 649,028 B |
| `pack-names-5-fewer-symbols` | 13 symbols that no text uses left out of the small faces: the texts and fonts alone | 559,592 B | 648,236 B |
| `pack-names-6-inlining` | 63 functions kept apart that the compiler would copy into their callers | 556,444 B | 644,788 B |
| `pack-names-7-smaller-code` | Cold functions inlined into each other, KNIT's outer loop once, LLVM's own settings, `NOINLINE` found again | 546,716 B | 632,812 B |
| `pack-names-8-data-and-code` | Struct layout + UI statics in `.cache_ram`, `alias_offsets()` IR pass, compact tables, canonical Huffman presets/kits, signed 16-bit `HRC`/BPE offsets + `SHARED_INLINES`, table-driven `sfz.c`, cold `drumline.c`/`pic_*`/`SPU_REG`/`bass303.c`, joint STD+CARD+`-O2` `NOINLINE` re-search, audit hardening (on `8abaf54`) | 538,272 B | 622,032 B |
| **`pack-names-9-cold-code`** | **Start here (rebased on `upstream/main` `66297831`).** Missed UI/control-plane `o2/` functions in `COLD` (keeping `RAM_FAR`/per-block at `-O2`), `main_blit()` hoisted + `trk` in 20 `draw_*` + `ui_hline`/`list_onoff`, cold `d909`/`drumline`/`synth` helpers, 4-arg `cv_box`/`ui_wrap`/`kname_raw`/`ui_tf` + `ly_c()`, hoisted `sel_trk()`, refreshed `NOINLINE` (+21/-6), audit fixes (`fwcap_w()`, `FT_XS_LS`, `WHR` guard). Intermediate state in Draft PR 163 pending CPU pass | **536,392 B** | **619,728 B** |
| `fonts-packed`, `fonts-packed-2-region` | the fonts alone on `main`, without the packed texts | 577,496 B, 575,292 B | 666,100 B, 663,904 B |
| `feat/pack-names` | what the upstream pull request shows; the same as checkpoint 9 (rebased on `66297831`) | | |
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

Checkpoint 9 (`flash_map.py` on Standard `f0ac2d91`, rebased on `66297831`): code run from flash is **468,710 B**
(-1,826 B vs checkpoint 8), constants **40,493 B**, RAM code and data (`35,632 B` = `35,096 B` `.ram_text` + `536 B`
`.data`) packed in **24,324 B**. Largest functions: `draw_main` 14.2 KB, `draw_engine` 10.5 (was 11.0), `ins_one` 6.9,
`voice_chunk` 6.0, `input` 5.3, `engine_render` 5.1 (in RAM), `page_knobs` 5.0, `fm1_cstart` 4.9 (was 6.4),
`fm1_timer5_irq` 4.9, `cn_run` 4.7, `d909_render` 4.3, `hw_rx_service` 4.3, `bti_poll` 4.2, `start` 4.1, `knob_do` 4.0.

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
- **Checkpoint 9 rejected experiments:** expanding `SIZE_FILES` in `tools/size_fns.py` (**0 B**, `unity.c` is already
  `-Oz` in open clang); `cs_win_on` in `COLD` (called by `smp_fill_h` during audio streaming); cross-unit `o2/` external
  aliases in `alias_offsets()` (zero external GEPs `>= 256`); `SHARED_INLINES` round 2 (remaining duplicates are distinct
  same-named `static` functions, intentionally separate `cdd_block`, or already `--icf=safe`-merged); `always_inline`
  helpers (`fm1_flash_region_ok`, `fm1_timer5_start`, `cfw_byte`, `cfw_wire`) and `fm1_rfc_tx_neutral` in `NOINLINE`; and
  `RAM_FAR`/per-block `COLD` additions + `clamp_note`/`scale_mask` `NOINLINE` (regressed `six_tick` `+7` insns and
  `stages.seq` `+0.21..+0.30%`, reverted in `f0ac2d91`).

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
checkpoint 9's release (`f0ac2d91`) and test projects on it (MASTER at 0). gabrii's projects as of the start are in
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
- **Always include `/opt/homebrew/bin` in `PATH` when running `verify_hw.py`!** Without `sox` on `PATH`, `verify_hw.py`
  skips opening USB audio, dropping `stress` CPU by ~7% (`77.1%` vs `84.1%`) and making results incomparable with
  `fm1-main-8abaf54.json`!
- **Never run `git checkout` inside a `cp -Rc` copy of a git worktree without removing `.git` first!** A worktree's `.git`
  is a file pointing back to the main repo's worktree metadata, so `git checkout` in the copy detaches `HEAD` of the real
  worktree. Always `rm -f /tmp/copy/.git` right after `cp -Rc`.
- **The FM-1 currently has checkpoint 9's `--release 0.44` image (`f0ac2d91`) with `MASTER = 0` and test projects.**
  gabrii's projects as of the start are untouched in `build/hw_qa/user_backup_pack_names.loom8` of the main checkout; do
  not overwrite it, and do not restore user backup until gabrii asks.
- The audio's code (`-O2`, `.ram_text`) is the only place where smaller may mean slower. Every change there needs the
  FM-1; one in the UI hardly does.
