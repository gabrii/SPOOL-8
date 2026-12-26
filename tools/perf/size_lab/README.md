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
| `inline_search.py TREE OUT` | looks for functions that are better not inlined, by compiling again and again; `OUT/noinline.json` | any built release |
| `text_floor.py TREE OUT` | what strong compressors make of all texts at once: the least any format could reach | checkpoints 1 to 5 |
| `plain_texts.py` | the plain texts still in the image, and where the source has them | checkpoints |
| `who_gets_it.py` | which function receives each packed text: to find one that reads it by the character | checkpoints |
| `same_texts.py` | every text of the source, `upstream/main` against `HEAD` (run it inside the checkout) | checkpoints |
| `dropped_symbols.py TREE` | texts with one of the 13 symbols that the small faces lack | checkpoint 5 |
| `stack_depth_diff.py DIS...` | the deepest stack under a few functions, from a disassembly | any |
| `text_formats.py`, `text_dictionary.py` | sizes of other digit widths, codes and dictionary layouts | checkpoint 2, whose `textpack.py` they change in memory |
| `font_model.py`, `font_ac.py`, `font_ac2.py`, `font_greedy.py` | the letters' pixels under other contexts for the range coder | `main`, whose `gen_font.py` they read |

`fm1-main-8abaf54.json` is upstream `main`'s run on the FM-1 (`verify_hw.py save --tier deep`) with the songs in
`fm1-packs/`, for `verify_hw.py compare`. Pass `--packs tools/perf/size_lab/fm1-packs` to compare with it.
