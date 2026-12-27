# The size experiments

What was used to make the image smaller in December 2026, for whoever goes on: see
`docs/superpowers/2026-12-26-flash-size-handoff.md`. Working scripts, not tools: short, unpolished, and most of them
print numbers from a model, without building an image. A model's number is a hint; only a release build's size counts.

Most take the checkout to work on in `TREE`, already built (`./build.sh --release 0.44` or `--host`): they need its
`app/build/gen`.

```sh
TREE=../fm1-pack python3 tools/perf/size_lab/text_floor.py ../fm1-pack /tmp/floor
```

| Script | What it does | Which checkout |
| --- | --- | --- |
| `text_floor.py TREE OUT` | what strong compressors make of all texts at once: the least any format could reach | checkpoints 1 to 5 |
| `plain_texts.py` | the plain texts still in the image, and where the source has them | checkpoints |
| `who_gets_it.py` | which function receives each packed text: to find one that reads it by the character | checkpoints |
| `same_texts.py` | every text of the source, `upstream/main` against `HEAD` (run it inside the checkout) | checkpoints |
| `dropped_symbols.py TREE` | texts with one of the 13 symbols that the small faces lack | checkpoint 5 |
| `stack_depth_diff.py DIS...` | the deepest stack under a few functions, from a disassembly | any |
| `text_formats.py`, `text_dictionary.py` | sizes of other digit widths, codes and dictionary layouts | checkpoint 2, whose `textpack.py` they change in memory |
| `font_model.py`, `font_ac.py`, `font_ac2.py`, `font_greedy.py` | the letters' pixels under other contexts for the range coder | `main`, whose `gen_font.py` they read |

## The code's size (2026-12-27)

What found the settings in `build.sh` and the list `NOINLINE` in `tools/size_fns.py`. They work on a built release (`TREE`),
on the compiler's own files in its `app/build`, so a trial takes a second or five instead of a build's 35. Source
`env.sh` first: the paths they need.

| Script | What it does |
| --- | --- |
| `vary.py TREE < LINES` | the size under other compiler options: one trial a line, for the unity build, the sound's units, the sequencer's or the linker |
| | (each compile of these scripts is stopped at 4 GB or 120 s: some options never end) |
| `all_options.py` | prints every hidden option of LLVM's as lines for `vary.py`: with `LIVE=1`, what helps is printed as it is found. Some 1,900, 40 minutes at 6 jobs |
| `combo.py TREE unity_options.txt STATE.json [SECONDS]` | the best options together: adds, changes or drops one at a time; goes on from `STATE.json` |
| `loop_cost.py UNIT.pass.ll LEVEL OPTIONS.json [--each] [--all]` | whether options make loops longer, from the assembly: a guess at the CPU without an FM-1. **It adds up all the ways through a loop**, so it sees a loop that got more instructions, not one that takes more jumps: it called `sink-common-insts` 10 % faster for the synth, and an FM-1 measured it 3.6 points slower |
| `irq_effect.py UNIT.pass.ll LEVEL OPTIONS.json` | which options touch the functions that an interrupt reaches |
| `attr_search.py UNIT.pass.ll LEVEL OPTIONS.json OUT.json` | functions better kept apart, inlined, or built at -Os, each tried on top of what helped before; goes on from `OUT.json`. The unity build's 782 take 10 minutes at 6 jobs |
| `build_flags.py OPTIONS.json [NAMES]` | the options as `./build.sh` takes them, to try a list without changing it: `eval "$(python3 build_flags.py unity_flags.json NAMES)"`, NAMES those for every unit |
| `fm1_batch.sh TIER OUT NAME=PKG...` | FM-1 runs one after the other, silent, each compared with `main`'s |
| `fm1_repeat.sh N OUT NAME=PKG...` | the three densest songs N times on each version, for a number that one run cannot settle (the worst block) |

`unity_flags.json` is what `build.sh` has now; `unity_options.txt` what `combo.py` chose from. An option may be given once
only: not in both lists.

`fm1-main-66297831.json` is upstream `main`'s run on the FM-1 (`verify_hw.py save --tier deep`) with the songs in
`fm1-packs/`, for `verify_hw.py compare`. Pass `--packs tools/perf/size_lab/fm1-packs` to compare with it.
