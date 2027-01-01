# Flash to free: ideas that came up during the CPU campaign

A running list, for a flash campaign after the CPU one. Older ideas, with what was tried and failed, are in
`2026-12-26-flash-size-handoff.md`: read that first. Sizes are bytes of the Standard image unless it says otherwise.

**The limit for the CPU work (the user, 31 December):** 10 KB of flash at most for all of it, better 5. Each change has to be
worth its bytes, and is made as small as it can be. Unrelated code is not made smaller to pay for it: that is for the flash
campaign, from this list. What is fast but too dear is listed under "Speed that costs flash", for the user to choose.

Trial 3 (all areas merged before that limit) cost 27,412 B more than `main` 0.47 (549,592 to 577,004 B), the SD Card image
27,812 B more (632,720 to 660,532 B).

"Status" is *idea* (nobody has tried it), *measured* (a number from a build) or *done*.

## Give back what the CPU work took

Done on 1 January 2027, but for 5: the final build costs 1,660 B more than `main` 0.47 (Standard), 2,116 B on SD Card.

| # | Idea | Where | Expected | Status |
| --- | --- | --- | --- | --- |
| 1 | Build the rare paths for size (`COLD` in `tools/size_fns.py`). Most fast paths left the old, general code beside them, and it now hardly ever runs | `smp_rest` 1,946, `slc_rest` 1,306, `dl_full` 2,346, `lu_moving` 1,244, `voice_pieces` 980, `flt_channel`, `out_voice`, `out_pan`, `tt_*_fm`, `kick_full`, `spu_tick_m`, `out_moving` | a third of some 15 KB: 3 to 5 KB | idea |
| 2 | Undo each unrolling that does not pay on the FM-1. Every loop done 2 or 4 times over was kept on a count of cycles, not on a measurement of its own | `LOOP_X2`, `LOOP_X4`, `#pragma clang loop unroll` in `efx.c`, `fx.c`, `synth.c`, `drumline.c`; `master_line` 608 to 1,992 | 1 to 4 KB | idea |
| 3 | One function for each kind of wave or model: keep the ones the songs use, share the rest again | tartan `tt_*` (14 functions), cane `cn_*` (6), lace `lc_*`, drums `v_*` | 1 to 3 KB | idea |
| 4 | Leave out the changes whose gain is no larger than a placebo's | timer and USB (`uac_next` 1,014) | about 1 KB | to be decided with the final build |
| 5 | Search which functions to keep apart again, once the code is final | `size_lab/attr_search.py` | 1 to 2.5 KB, measured after earlier large changes | idea |

## New ideas

| # | Idea | Where | Expected | Status |
| --- | --- | --- | --- | --- |
| 6 | A loop's end as the CPU's `rep` in place of a jump, in cold code too. It was made for speed, but it is also smaller | `tools/loops.py` (branch `cpu/layout`), other units in `fm1.toml` `asm_units` | 100 for 56 loops, measured; more with the UI's | measured in part |
| 7 | Find a track's row of knobs once and read from it, in place of `s->par[trk][p]` each time (a load, a multiply and an add before each byte) | done in `voice_chunk` (-142) and `voice_pages` (-174); the UI, the sequencer and the project code read the same way | unknown, perhaps 1 to 2 KB | idea |
| 8 | A function that returns at once when there is nothing to do: the test inline, the rest once and out of line. It makes the callers shorter when the body was inlined in several | `mod_update`, `punch_update` in `seq.c`; look for others | small | idea |
| 9 | The Digisophie drum voice: the parts for its gate, its sleep and its fade never run here (`ds_voice_gate` has no caller, and is already left out of the image; what it would set is still tested in `ds_voice_render`, 1,686 B) | `app/dsp/digisophie.c` | unknown, 100 to 300 | idea, from the drums worker |
| 10 | The drum bus's drive is rarely on: build its path for size | `dynf_gain` (394 B in trial 3), `drumline.c` | under 100 | idea, from the drums worker |
| 11 | Loops unrolled by hand back to one sample a turn, where that turn fits 32 bytes: with the CPU's `rep` they are smaller and also faster | all of the sound code; `master_line` alone 1,306 | 3,732 of flash and 2,156 of RAM code on trial 3, from a scratch build | measured in part; its sound not yet checked |
| 12 | `do_delay` built for size | `efx.c` | 768, for 6,000 cycles a block (0.3 points) with a delay on a send | measured by the effects worker |
| 13 | `dl_full`, the delay with wobble, smear or a moving time: written again, smaller (built for size it saves only 208 and gets slower than `main`) | `efx.c`, 2,346 B | unknown | idea |
| 14 | `lu_moving` and `spu_tick_m` run only while SIZE glides: built for size | `efx.c`, 1,244 and 856 B | a few hundred | idea |
| 15 | One helper for the row shift and half-band filter that `lu_take`, `spu_decimate` and `rv_give` each have | `efx.c`, 374 + 408 + a part of 1,036 B | a few hundred | idea |
| 16 | `vo_od` as one function | voile, `synth.c` | 276, for 2,500 cycles a block on vowel and whisper | measured by the engines worker |
| 17 | `vo_choir`'s two copies of `vo_fof2` as one | voile, `synth.c` | about 300; choir is then about as fast as in `main` | estimate |
| 18 | Lace's rarely run set-up built for size | `lc_exc`, `lc_steady` | 30, almost free | measured |
| 19 | `tp_info` is seldom called now: built for size, or a table | `synth.c`, 612 B | 100 to 300 | idea, from the engine worker |
| 20 | Loops written twice: `bus_out`'s dry and wet mixing; the USB tap in `bus_out`, `tap_drum` and `tap_voice`; `add_glide`'s loop at gain 1 is `add_in` | `synth.c`, `engine.c` | 150, 150 to 250, and 60 of RAM code | idea |
| 21 | `pool_take` and `ins_take` both walk the memory pool, and rarely: one search | 674 and 170 B | about 100 | idea |
| 22 | Bellows' first two loops as one | `organ_run`, `synth.c` | 190, for about 5 cycles a sample | estimate by the engines worker |
| 23 | `knit_osc2_mod` repeats what `saw_pulse` does | `synth.c`, 716 B | unknown | idea |
| 24 | The branches for an odd number of samples in `spu_give` and `lu_give`: no song, tour or scenario ever ran them | `efx.c` | unknown; first make sure that every block is even, also in the DSP tests | idea, from the coverage of the songs |
| 25 | `fm_flush` in line everywhere | all of `dsp/` | 14 to 18 a place | idea, from the voice worker |
| 26 | `eng_init`'s jump table; `P`, `P2`, `PS` near copies of each other | `synth.c` | unknown | idea |
| 27 | Short loops written as the CPU's own `rep` (tools/loops.py): every loop still unrolled by hand, rolled up again | all of `dsp/` | 428 by the pass alone, 1,176 more in knit; the rest is being tried | measured |
| 28 | `tt_edged`'s saw rolled up | tartan, `synth.c` | 280, for 3.5 cycles a sample | estimate by the layout worker |
| 29 | LLVM's post-indexed addressing pass set by unit (synth, fx, bass303): needs a flag for each unit | the build | about 200 | measured by the layout worker, not built in |
| 30 | `biq_block`'s loop rolled up | `dsp/`, code in RAM | 134 of RAM code, for some 19,000 cycles a block: too dear | estimate by the layout worker |
| 31 | A function that runs once a block, moved to RAM: faster and, as the image packs RAM code, less flash too (440 B for six functions of 1,312 B). `cpu_lab/waitshow.py` names the next ones | `tools/ram_far.py` | about a third of what moves, as long as SRAM is free | done for six, measured |
| 32 | One copy of a soft knee's `tanh` for all drives that are not hot, as CLIP and the limiter's ceiling now share `master_knee` | everywhere `fm_tanhf` is in line in `dsp/` | 290 for those two, measured by the effects worker; the rest unknown | idea |

## Tried by the CPU workers, no use

| What | Result |
| --- | --- |
| Bellows' partials 4 samples to a turn | 1,412 B, no faster than 2 to a turn |
| The sample reader 4 to a turn | 918 B for 20 to 25 cycles a sample in place of 22.5 to 27.5 |
| The sequencer's quiet path at `-O2` | 480 B more, no loop clearly cheaper |

## Speed that costs flash

What was taken out of the CPU work, or never put in, because of the limit. The
gains are points of a block; "estimate" is a count of cycles, not a measurement on the FM-1.

| What | Bytes | Gain | Who gains |
| --- | ---: | --- | --- |
| Drums: the first voice of a kit writes the kit's buffers, in place of clearing them and adding to them | 490, and 160 of SRAM | 0.3 in the stress song, 0.15 in others, estimate | every song with drums; the first of the drums' to buy back |
| Drums: the clang (metal) voice in passes | 1,170 | 0.9 for each such voice, estimate | the kits with metal sounds |
| Drums: the shaker in two passes | 250 | 0.15 in the stress song, estimate | kits with a shaker |
| Drums: the 909's velocity worked out once | 124 | 0.2, estimate | songs with the 909 kit |
| Lace: a lone mode and driven modes in loops of their own, the bow by hand | 1,304 | 0.35, and up to 1.4 with the noise presets, estimate | lace; the first of the engines' to buy back |
| Tartan: a function for each wave, and for FM | 3,390 | 0.6, nothing on the "tartan" preset, estimate | tartan |
| Voile: vosim without breath apart | 340 | 0.15 on such presets, estimate | voile |
| Jacquard: loops of their own for ripple and warp | 436 | 0.06, estimate | jacquard |
| Rayon: the tine's and the operators' loops | 340 | 0.03, estimate | rayon |
| Cane: a copy for the attack, for two strings, for the first and last pass | 2,716 | 0.17, estimate; 0.25 measured with all of cane's | cane |
| The returns added in one loop with their sum | 280 | 0.15, estimate | every song with a send |
| Samples: the reader two samples a turn, and its backward way apart | 532 | 0.05 to 0.09, estimate | sample tracks |
| Acid: a loop of its own while nothing moves | 176 | 0.2 while an acid note plays, estimate | acid |
| Voices: the rare paths built for speed | 576 | 0.16 to 0.33, estimate | every song |
| Voices: loops of their own for no send and for two | 440 | 0.1 without USB audio, estimate; the one for no send was tried and gave nothing (below) | every song |

Tried, measured on the FM-1 and taken out, so not worth trying again as they were:

| What | Bytes | Counted | Measured |
| --- | ---: | --- | --- |
| Voices: a loop of its own for a voice in the middle without a send, run from the flash | 192 | 0.1 to 0.4 without USB audio | 0.02 on average, 0.09 at most: what it saved went into fetching it |
| Voices: silence looked for in one loop without a way out | 16 | 0.1 in one song | nothing |

Effects and master, tried in the worker's simulator of the CPU (cycles a block, 20,900 are a point), no better:

| What | Result |
| --- | --- |
| The limiter's gains in a function of their own | 300 to 1,100 more |
| One dB-to-gain function in RAM for all | 58 B less, 1,000 to 1,200 more with the compressor or the pump on |
| The biquads left inside `master_process` | 7,000 more with three bands |
| The juno in passes; the autowah a side at a time; the univibe a pass a stage; the rat split | 500, 2,400, 1,000, and 2,600 to 6,400 more |
| The plate's comb in two parts | no better than reading its words without a jump, and larger |

No longer on this list: the console reverbs' stages (1,500 B). Commit `6d5e5102` gets nearly all of their gain by keeping
each place from where the ring is, and is 180 B smaller than what it replaces.
