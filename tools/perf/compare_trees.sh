#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# compare_trees.sh MAIN CAND OUT [--quick]: is CAND the same as MAIN to a user?
#
# MAIN and CAND are two checkouts of the firmware (with base/, built or not). Both are copied into OUT, and only the
# copies are built. Both trees: every scenario's screens and both layout sweeps, the screen reader's lines, the names
# of tests/run_tests.sh's results. CAND also: the release sizes of both builds, tests/run_tests.sh, tests/card/run.sh.
# --quick: the simulator's screens and speech only. Exit 0 only if all is the same and all passes, 1 if not, 2 if
# it could not be run.
#
# Needs the toolchain of BUILDING.md: PYTHON (with Pillow and libraqm; default python3), AC79_SDK (else a tree's
# base/.toolchain/ac79-sdk), upkr, node; mtools for the card tests (on macOS without them: stand-ins made here, run by
# /usr/bin/python3. Newer macOS versions may still write ._ twins on the card, and tests/card/bg.xy then fails: MAIN's card
# tests are run too in that case, and compared).
# VER: the version the releases are built as (default 0.44). At most 4 processes at once, under nice.
set -u
usage() { echo "usage: $0 MAIN CAND OUT [--quick]" >&2; exit 2; }
[ $# -ge 3 ] && { [ $# -eq 3 ] || { [ $# -eq 4 ] && [ "$4" = --quick ]; }; } || usage
QUICK=${4:-}
MAIN=$(cd "$1" 2>/dev/null && pwd -P) && CAND=$(cd "$2" 2>/dev/null && pwd -P) || usage
for t in "$MAIN" "$CAND"; do
    [ -f "$t/build.sh" ] && [ -f "$t/base/tools/build.py" ] || { echo "$t: no checkout with base/" >&2; exit 2; }
done
mkdir -p "$3" && OUT=$(cd "$3" && pwd -P) || usage
for t in "$MAIN" "$CAND"; do
    case $OUT/ in "$t"/*) echo "OUT must be outside MAIN and CAND" >&2; exit 2;; esac
done
# (only a folder of our own, or an empty one, is ever emptied)
[ -f "$OUT/.compare_trees" ] || [ -z "$(ls -A "$OUT")" ] || { echo "$OUT: not empty, and not made by this script" >&2; exit 2; }
rm -rf "$OUT/main" "$OUT/cand" "$OUT/card" "$OUT/mcard" "$OUT/shots" "$OUT/log" "$OUT/bin" "$OUT/tmp" "$OUT/problems"
mkdir -p "$OUT/log" "$OUT/tmp" "$OUT/shots"; touch "$OUT/.compare_trees" "$OUT/problems"
renice 10 $$ >/dev/null 2>&1
T0=$(date +%s); say() { echo "[$(( $(date +%s) - T0 )) s] $*"; }
problem() { echo "  $*" >> "$OUT/problems"; }

export PYTHON="${PYTHON:-python3}" TMPDIR="$OUT/tmp"
"$PYTHON" -c 'import PIL' 2>/dev/null || { echo "$PYTHON has no Pillow: set PYTHON" >&2; exit 2; }
[ -z "${UPKR:-}" ] && [ -x "$HOME/.cargo/bin/upkr" ] && export UPKR="$HOME/.cargo/bin/upkr"
REPO=$(cd "$(dirname "$0")/../.." && pwd -P)
if [ -z "${AC79_SDK:-}" ]; then
    for d in "$CAND" "$MAIN" "$REPO"; do
        [ -d "$d/base/.toolchain/ac79-sdk" ] && { export AC79_SDK="$d/base/.toolchain/ac79-sdk"; break; }
    done
fi

copy() {    # copy TREE TO: without what earlier builds left, and without git's links back to the real repository
    if [ "$(uname)" = Darwin ]; then cp -Rc "$1" "$2"; else cp -R "$1" "$2"; fi || exit 2
    [ -L "$2/base" ] && { rm "$2/base"; cp -R "$1/base/" "$2/base"; }
    rm -rf "$2/app/build" "$2/build"
    find "$2" -name .git -prune -exec rm -rf {} +
}

one() {     # one SCENARIO: run from a tree's root, its screens to $SHOTS/NAME
    n=$(basename "$1" .xy); rm -rf "${SHOTS:?}/$n"; mkdir -p "$SHOTS/$n"
    app/build/host/loom_host "$1" "$SHOTS/$n" > "$SHOTS/$n/log.txt" 2>&1 || echo "$n" >> "$SHOTS/failed"
}
export -f one

screens() {     # screens SIDE: build the simulator, make the scenarios' banks, run them, and the screen reader's dump
    cd "$OUT/$1" || return
    export SHOTS="$OUT/shots/$1"; mkdir -p "$SHOTS" build/gen
    ./build.sh --host > "$OUT/log/$1.host.log" 2>&1 </dev/null || { problem "$1: the simulator does not build (log/$1.host.log)"; return; }
    # (the banks exactly as tests/run_tests.sh makes them: its own lines)
    { echo 'PY=$PYTHON; B=app/build; OUT=$B/tests; mkdir -p $OUT $B/scenarios'
      echo 'run() { n=$1; shift; "$@" >/dev/null || { echo "bank $n failed"; exit 1; }; }'
      sed -n '/^"\$PY" tools\/loom_samples.py build --no-factory/,/^# the units/p' tests/run_tests.sh; } > build/gen/banks.sh
    { grep -q '^run cuts-bank' build/gen/banks.sh &&
      "$PYTHON" tools/gen_samples.py build/gen/samples.h build/gen/wav && sh build/gen/banks.sh; } > "$OUT/log/$1.banks.log" 2>&1 ||
        problem "$1: the scenarios' banks could not be made (log/$1.banks.log)"
    "$PYTHON" tools/layout_sweep.py build/gen/layout_sweep.xy >/dev/null &&
    "$PYTHON" -c 'import sys; s = open(sys.argv[1]).read(); assert "wait 300\n" in s
open(sys.argv[2], "w").write(s.replace("wait 300\n", "wait 300\nexpect large 0\nlarge 1\nexpect large 1\n", 1))' \
        build/gen/layout_sweep.xy build/gen/layout_sweep_large.xy || problem "$1: no layout sweeps"
    ls tests/scenarios/*.xy build/gen/layout_sweep.xy build/gen/layout_sweep_large.xy | xargs -n 1 -P 2 bash -c 'one "$0"'
    printf 'wait 300\nspeakdump\n' > build/gen/speech.xy
    app/build/host/loom_host build/gen/speech.xy build/gen > "$SHOTS/speech.raw" 2>&1 || problem "$1: speakdump failed"
    grep -v 'ms simulated\|milliseconds simulated' "$SHOTS/speech.raw" > "$SHOTS/speech.txt"
    # the words the reader says them with: the file the build names (app/web/words/HASH.json), its list alone
    h=$(find app/build build -name ann_words.h -exec sed -n 's/.*words\/\([0-9a-f]*\)\.json.*/\1/p' {} \; | head -1)
    "$PYTHON" -c 'import json, sys; print(*json.load(open(sys.argv[1]))["words"], sep="\n")' "app/web/words/$h.json" \
        > "$SHOTS/words.txt" || problem "$1: no words file"
}

pictures() {    # the screens that differ, or that one side alone has
    "$PYTHON" - "$OUT/shots" <<'P'
import sys
from pathlib import Path
from PIL import Image
a, b = Path(sys.argv[1], 'main'), Path(sys.argv[1], 'cand')
x, y = ({p.relative_to(d).as_posix() for p in d.glob('*/*.png')} for d in (a, b))
bad, n = [], 0
for f in sorted(x | y):
    if f not in x or f not in y:
        bad.append(f + (' (CAND only)' if f in y else ' (MAIN only)'))
        continue
    p, q = (Image.open(d / f).convert('RGB') for d in (a, b))
    if p.size != q.size or p.tobytes() != q.tobytes(): bad.append(f)
    else: n += 1
Path(sys.argv[1], 'differ').write_text(''.join(f + '\n' for f in bad))
Path(sys.argv[1], 'same').write_text(str(n))
P
}

say "copying"
copy "$MAIN" "$OUT/main"; copy "$CAND" "$OUT/cand"
[ -n "$QUICK" ] || copy "$CAND" "$OUT/card"
say "simulators, screens and speech"
( screens main ) & ( screens cand ) & wait
pictures || problem "the screens could not be compared"
# (pages/status.png shows a measured load: when it differs, both again, one at a time)
if grep -q '/status.png$' "$OUT/shots/differ" 2>/dev/null; then
    for f in $(grep '/status.png$' "$OUT/shots/differ"); do
        n=${f%/*}; say "$f differs: running $n again alone"
        for s in main cand; do ( cd "$OUT/$s" && SHOTS="$OUT/shots/$s" one "tests/scenarios/$n.xy" ); done
    done
    pictures
fi

if [ -z "$QUICK" ]; then
    VER=${VER:-0.44}
    if ! command -v mformat >/dev/null && [ "$(uname)" = Darwin ]; then
        # stand-ins for mtools' mformat, mmd, mcopy, mdir (what tests/card use), with macOS's own tools
        mkdir -p "$OUT/bin"
        cat > "$OUT/bin/mt.py" <<'P'
#!/usr/bin/python3
import glob, os, shutil, subprocess, sys, tempfile
me, a = os.path.basename(sys.argv[0]), sys.argv[1:]
i = a.index('-i'); img = os.path.abspath(a[i + 1]); del a[i:i + 2]
def sh(*c): return subprocess.run(c, check=True, capture_output=True, text=True).stdout
def attach(*o): return sh('hdiutil', 'attach', '-imagekey', 'diskimage-class=CRawDiskImage', *o, img).split()[0]
if me == 'mformat':
    d = attach('-nomount')
    sh('newfs_msdos', '-F', '32', '-v', a[a.index('-v') + 1], d.replace('/dev/disk', '/dev/rdisk'))
    sh('hdiutil', 'detach', '-force', d); sys.exit()
m = tempfile.mkdtemp(prefix='mt'); d = attach('-nobrowse', '-mountpoint', m)
try:
    a = [x for x in a if not (x[:1] == '-' and len(x) == 2)]
    at = lambda x: os.path.join(m, x[2:].strip('/')) if x.startswith('::') else x
    if me == 'mdir': sys.exit(0 if all(os.path.exists(at(x)) for x in a) else 1)
    if me == 'mmd':
        for x in a: os.mkdir(at(x))
    else:
        to = at(a[-1])
        for x in a[:-1]:
            for y in (glob.glob(at(x)) if x.startswith('::') else [x]):
                shutil.copyfile(y, os.path.join(to, os.path.basename(y)) if os.path.isdir(to) else to)
    shutil.rmtree(os.path.join(m, '.fseventsd'), ignore_errors=True)
finally:
    sh('hdiutil', 'detach', '-force', d); os.rmdir(m)
P
        chmod +x "$OUT/bin/mt.py"
        for c in mformat mmd mcopy mdir; do ln -s mt.py "$OUT/bin/$c"; done
        export PATH="$OUT/bin:$PATH"
    fi
    build() {     # build LOG BUILD_ARGS...: ./build.sh in the current tree
        log=$1; shift
        ./build.sh "$@" > "$OUT/log/$log" 2>&1 </dev/null || problem "build failed: ./build.sh $* (log/$log)"
    }
    suite() {       # suite SIDE: the standard build (the update tests need its package), then the standard suite
        cd "$OUT/$1" || return
        build "$1.build.log"
        sh tests/run_tests.sh > "$OUT/log/$1.tests.log" 2>&1 </dev/null; echo $? > "$OUT/log/$1.tests.rc"
        grep -E '^  (ok|FAIL|skip) ' "$OUT/log/$1.tests.log" | sed 's/ (.*//' | sort > "$OUT/log/$1.names"
    }
    card_script() {     # tests/card/run.sh, but each kind of card image made once and copied: making one takes 15 s
        { echo 'fresh() { fresh_img=build/gen/fresh$(echo "$*" | tr -d " -").img
[ -s "$fresh_img" ] || "${PYTHON:-python3}" tests/card/make_image.py "$fresh_img" "$@" || return 1
cp "$fresh_img" build/gen/card.img; }'
          sed 's|"$PY" tests/card/make_image.py build/gen/card.img|fresh|' tests/card/run.sh; } > tests/card/run_once.sh
        grep -q '^fresh' tests/card/run_once.sh || cp tests/card/run.sh tests/card/run_once.sh
    }
    card_all() {    # card_all SIDE: every check's result, without what a run decides (hashes, room left, times)
        cd "$OUT/$1" || return
        card_script; sed 's/exit 1/:/g; s/^set -e/set +e/' tests/card/run_once.sh > tests/card/run_all.sh; rm -f build/card/*.txt
        sh tests/card/run_all.sh > "$OUT/log/$1.all.log" 2>&1 </dev/null
        for f in build/card/*.txt; do echo "== $(basename "$f")"; grep -E '^ +ok |^FAIL' "$f"; done |
            sed -E 's/_[0-9A-F]{8}\././; s/[0-9]+ sectors free//; s/[0-9]+ ms//' > "$OUT/log/$1.all"
    }
    card() {
        cd "$OUT/card" || return
        build card.release.log --card --release "$VER"
        card_script; sh tests/card/run_once.sh > "$OUT/log/card.tests.log" 2>&1 </dev/null; r=$?; echo $r > "$OUT/log/card.tests.rc"
        if [ $r != 0 ]; then      # does MAIN fail too? Both to the end, whatever fails
            say "a card test failed: all of them, on both"
            copy "$MAIN" "$OUT/mcard"; ( card_all card ) & ( card_all mcard ) & wait
        fi
        build std.release.log --release "$VER"
    }
    say "release builds and test suites (several minutes)"
    ( suite main; say "MAIN's standard suite done" ) & ( suite cand; say "CAND's standard suite done" ) &
    ( card; say "CAND's card tests done" ) & wait
fi

# ------------------------------------------------------------------ summary
cd "$OUT"; S=shots; same=1
echo; echo "compare_trees: MAIN $MAIN"; echo "               CAND $CAND"
echo "screens: $(cat $S/same 2>/dev/null || echo 0) the same, $(grep -c . $S/differ 2>/dev/null) differ"
[ -s $S/differ ] && { sed 's/^/  DIFFERS: /' $S/differ; same=0; }
[ "$(cat $S/same 2>/dev/null || echo 0)" -gt 0 ] || problem "no screens were compared"
for k in speech words; do
    if [ -s $S/main/$k.txt ] && cmp -s $S/main/$k.txt $S/cand/$k.txt; then echo "$k: the same ($(grep -c . $S/cand/$k.txt) lines)"
    else echo "$k: DIFFER (diff $OUT/$S/main/$k.txt $OUT/$S/cand/$k.txt)"; same=0; fi
done
for s in main cand; do
    [ -s $S/$s/failed ] && problem "$s: scenarios that failed: $(tr '\n' ' ' < $S/$s/failed)(shots/$s/NAME/log.txt)"
done
if [ -z "$QUICK" ]; then
    if [ -s log/main.names ] && cmp -s log/main.names log/cand.names; then
        echo "standard suite's results: the same names ($(grep -c . log/cand.names))"
    else
        echo "standard suite's results: DIFFER (< MAIN, > CAND)"; diff log/main.names log/cand.names | grep '^[<>]'; same=0
    fi
    # what .noinit keeps across a reset or an update (the crash record first): where each thing is, on both
    for s in main cand; do
        "$(ls "$HOME"/.pi32v2-llvm/current/bin/llvm-nm 2>/dev/null || command -v llvm-nm)" -n "$s"/app/build/loom.elf 2>/dev/null |
            tr -d '\r' | awk 'tolower($1) ~ /^0*1c7c/ { if ($3 == "_spare_start") exit; print $1, $3 }' > "log/$s.noinit"
    done
    if [ -s log/main.noinit ] && cmp -s log/main.noinit log/cand.noinit; then
        echo "memory kept across resets: the same places ($(grep -c . log/cand.noinit))"
    elif [ -s log/main.noinit ]; then
        echo "memory kept across resets: DIFFERS (< MAIN, > CAND): the next update may misread the crash record"
        diff log/main.noinit log/cand.noinit | grep '^[<>]'; same=0
    else problem "memory kept across resets: not compared (llvm-nm, main/app/build/loom.elf)"; fi
    echo "release $VER sizes (CAND):"
    for k in "standard std.release.log" "SD_card card.release.log"; do
        set -- $k
        "$PYTHON" -c 'import sys; sys.path.insert(0, sys.argv[1]); from pr_size_delta import parse_build_log as p
d = p(open(sys.argv[2]).read()); print("  %s: image %d B, free SRAM %d B" % (sys.argv[3], d["image"], d["sram_free"]))' \
            "$REPO/tools" "log/$2" "${1/_/ }" 2>/dev/null || problem "no size for the $1 build (log/$2)"
    done
    for k in "tests/run_tests.sh cand" "tests/card/run.sh card"; do
        set -- $k
        if [ "$(cat log/$2.tests.rc 2>/dev/null)" = 0 ]; then echo "$1: passed"
        elif [ "$2" = card ] && [ "$(grep -c '^ *ok ' log/card.all 2>/dev/null || echo 0)" -gt 0 ] && cmp -s log/card.all log/mcard.all; then
            echo "$1: fails on MAIN too, with the same results: $(grep -c '^ *ok ' log/card.all) checks ok, $(grep -c '^FAIL' log/card.all) not"
        else problem "$1: FAILED (log/$2.tests.log): $(grep -E 'FAIL|rror' log/$2.tests.log | sort -u | head -3 | tr '\n' ' ')"; fi
    done
    grep -E '^ +skip ' log/cand.tests.log | sed 's/^ */  not run: /'
fi
[ -s problems ] && { echo "failed:"; cat problems; same=0; }
[ $same = 1 ] && echo "RESULT: all the same, nothing failed" || echo "RESULT: NOT the same, or something failed (above)"
say "done; everything is in $OUT"
[ $same = 1 ]
