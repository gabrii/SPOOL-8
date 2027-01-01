#!/bin/bash
# fuzz_voices.sh OLD NEW [COUNT]: do two trees' voices give the same samples, to the bit, whatever is played on them? COUNT random sessions
# an engine (200 if not given; 2 to 4 times as many over all of them), Standard and SD Card: about a minute. The files as they are
# on disk (uncommitted ones too), in copies. Exit 0: none differs.
#   fuzz_voices.sh OLD NEW 1000 13      one engine only (EG_*), more of it
# It found what the 1,603 DSP cases, the songs and the tests had not (docs/superpowers/2027-01-01-cpu-handoff.md). A new kind of
# state, a new shortcut ("nothing moved, so skip it"), a merge of two branches that both touch the voices: run it. Plant a
# fault first now and then (a wrong wrap, a skipped last sample) and see that it is found.
# One that differs is shown again with what was played before it:  cd WORK; ./fuzz ./old.dylib ./new.dylib SEED 1 400 -eN -v
# "only in state" is no fault by itself: new code may keep other things in a voice's free places (named by engine and place; IGN
# leaves them out, see voices_fuzz.c). A place that the new code was not meant to touch is a question.
# A crash in both trees is an old fault: run OLD against OLD to see.
set -u; H=$(cd "$(dirname "$0")" && pwd); [ $# -ge 2 ] || { sed -n 2,13p "$0" | cut -c3-; exit 2; }
A=$(cd "$1" && pwd) && B=$(cd "$2" && pwd) || exit 2; N=${3:-200}; ONE=${4:-}; export PYTHON=${PYTHON:-python3}
W=${WORK:-$(mktemp -d)}; mkdir -p "$W"; [ "${WORK:-}" ] || trap 'rm -rf "$W"' EXIT
lim() { perl -e 'alarm 240; exec @ARGV' "$@"; }
F="-O1 -g -ffp-contract=off -std=gnu99 -w -DPLAT_HOST"; DSP="app/dsp/efx.c app/dsp/drumline.c app/dsp/d909.c app/dsp/digisophie.c app/dsp/bass303.c app/dsp/fx.c"
tree() { # FROM NAME: a copy, its tables made, its two libraries
    mkdir -p "$W/$2/base" "$W/$2/build/gen"; rsync -a --exclude build "$1/app" "$1/tests" "$1/tools" "$1/docs" "$W/$2/" 2>/dev/null
    rsync -a --exclude .git --exclude .toolchain --exclude build "$1/base/" "$W/$2/base/"; cd "$W/$2" || return 1
    "$PYTHON" tools/gen_wavetables.py build/gen/wavetables.h && "$PYTHON" tools/gen_samples.py build/gen/samples.h && "$PYTHON" tools/gen_presets.py build/gen/presets.h &&
        "$PYTHON" tools/gen_presets.py --full build/gen/presets_full.h && "$PYTHON" tools/loom_samples.py build --no-factory build/gen/breaks.bin breaks || return 1
    lim cc $F -Iapp/dsp -Ibase/include -Ibuild/gen -Itests/host -dynamiclib -o "$W/$2.dylib" "$H/state.c" "$H/bank.c" $DSP -lm &
    lim cc $F -DFM1B_SD=1 -Iapp/dsp -Iapp -Ibase/lib -Ibase/include -Ibuild/gen -Itests/host -dynamiclib -o "$W/$2S.dylib" "$H/state.c" "$H/card.c" $DSP base/lib/cards/cstream.c -lm; wait; }
(tree "$A" old > "$W/old.log" 2>&1) & (tree "$B" new > "$W/new.log" 2>&1) & wait
(cd "$W/new"; cc $F -std=gnu11 -Iapp/dsp -Ibase/include -o "$W/fuzz" "$H/voices_fuzz.c"; cc $F -std=gnu11 -DFM1B_SD=1 -Iapp/dsp -Iapp -Ibase/lib -Ibase/include -o "$W/fuzzS" "$H/voices_fuzz.c")
for f in old.dylib oldS.dylib new.dylib newS.dylib fuzz fuzzS; do [ -s "$W/$f" ] || { echo "FAIL: $f not built"; tail -5 "$W/old.log" "$W/new.log"; exit 2; }; done
cd "$W"; mkdir -p build/gen; cp new/build/gen/breaks.bin build/gen/      # (where breaks.h looks for it)
one() { o=$(./fuzz$1 ./old$1.dylib ./new$1.dylib $2 $3 400 ${4:-} 2>&1); echo "$([ "$1" ] && echo card || echo std) ${4:-all engines}: $(tail -1 <<< "$o")"; grep -E "^(DIFF|SLOT|ACID|ORDER|TAP|CRASH|KRING|MOD)" <<< "$o" | head -3
    grep "^STATE" <<< "$o" | awk '{print $8 ":" $9}' | sed 's/:$//' | sort | uniq -c | sort -rn | head -4 | awk '{printf("%s%s", (NR == 1 ? "    kept otherwise, not heard: " : ", "), $2)} END {if (NR) print ""}'; }
export -f one
if [ "$ONE" ]; then for i in 0 1 2 3 4; do echo " $((1 + i * N)) $((N / 5)) -e$ONE"; done; else
    echo " 1 $((N * 4))"; echo " 5000000 $((N * 2)) -calm"; echo " 6000000 $((N * 2)) -256"; echo "S 7000000 $((N * 3))"; for e in 6 7 13; do echo "S 7${e}00000 $N -e$e"; done
    for e in 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14; do echo " $((e + 1))00000 $N -e$e"; done; fi |
    xargs -P 5 -I{} bash -c 'a="{}"; k=; [ "${a:0:1}" = S ] && k=S; set -- ${a#S}; one "$k" "$@"' | tee out.txt
d=$(grep -oE ": [0-9]+ differ in sound" out.txt | awk '{n += $2} END {print n + 0}')
t=$(grep -oE "seeds [0-9]+\+[0-9]+" out.txt | awk -F+ '{n += $2} END {print n + 0}')
[ "$d" = 0 ] && [ "$t" -gt 0 ] && { echo "SAME: $t random sessions"; exit 0; }; echo "NOT THE SAME: $d of $t sessions"; exit 1
