#!/bin/bash
# same_sound.sh REF TREE [COMMIT]: does TREE still sound and play exactly as the tree that REF was made from? To the bit:
#   1,603 DSP cases, 19 workflows (and their instructions on this Mac), every song of the FM-1 packs (songs.txt) through the
#   app's simulator, the tours (songs/tours.py) and the tree's own scenarios, and the tests of the synth, the sequencer, the
#   effects and the kits. Two to three minutes. Exit 0: all the same. It works in a copy: TREE stays clean, and its base/ may be
#   at any commit (the one that COMMIT names is used; COMMIT is HEAD if not given: what is not committed is not looked at).
# same_sound.sh make REF TREE [COMMIT]: makes REF (a folder) from TREE, once a campaign, from the untouched tree.
#
# It says nothing of what only the FM-1 compiles (#if FM_CX, code in RAM, tools/loops.py's loops): record there as well
# (SPOOL_REC_EXACT=1 verify_hw.py save .., cpu_lab/exact.py). A tour or scenario that a fix is meant to change differs too:
# compare with the reference tree plus that fix.
set -u; H=$(cd "$(dirname "$0")" && pwd); PY=${PYTHON:-python3}; make=; [ "${1:-}" = make ] && { make=1; shift; }
[ $# -ge 2 ] || { sed -n 2,14p "$0" | cut -c3-; exit 2; }
mkdir -p "$1"; REF=$(cd "$1" && pwd); T=$(cd "$2" && pwd) || exit 2; C=$(git -C "$T" rev-parse "${3:-HEAD}") || exit 2
W=$(mktemp -d) || exit 2; O=$W/out; [ $make ] && O=$REF; mkdir -p "$O/songs"; trap 'rm -rf "$W"' EXIT
copy() { mkdir -p "$1/base/bsp"; local b p; b=$(git -C "$T" rev-parse "$C:base"); p=$(git -C "$T/base" rev-parse "$b:bsp")
    git -C "$T" archive "$C" | tar -x -C "$1"; git -C "$T/base" archive "$b" | tar -x -C "$1/base"; git -C "$T/base/bsp" archive "$p" | tar -x -C "$1/base/bsp"; }
copy "$W/a"; cp -R "$W/a" "$W/b"; export O P="$H/size_lab/fm1-packs"

hashes() { cd "$W/a"; sh tests/host/dsp_hash.sh > "$O/dsp.log" 2>&1; cp build/host/dsp_hash.txt "$O/dsp_hash.txt"
    sh "$H/workflow_bench.sh" --repo "$W/a" > "$O/workflows.txt" 2> "$O/workflows.err" || { echo "FAIL workflow_bench"; head -5 "$O/workflows.err"; }; }
suite() { cd "$W/a"; printf '%s\n' synth_test seq_test fx_test mixmute_test drumline_test chords_test miditime_test record_test slew_test cuts_test |
    xargs -P 3 -I{} bash -c 'sh tests/host/{}.sh > "$O/{}.log" 2>&1 || { touch "$O/bad"; echo "FAIL {}"; tail -4 "$O/{}.log"; }'; }
songs() { cd "$W/b"                             # (its clock stands still: the simulator reads the real one here and there)
    for f in base/host/plat_host.c app/host.c; do perl -pi -e 's/clock_gettime\(CLOCK_MONOTONIC, &t\);/t.tv_sec = 1; t.tv_nsec = 0;/' $f; done
    ./build.sh --host > "$O/host.log" 2>&1 || { echo "FAIL the simulator's build"; tail -5 "$O/host.log"; return; }
    sed "/^# the units' own tests/,\$d" tests/run_tests.sh > tests/banks.sh      # (the test suite's start makes the scenarios' sample banks)
    sh tests/banks.sh > "$O/banks.log" 2>&1; [ -s build/gen/cuts_sizes.bin ] && [ -s build/gen/breaks.bin ] || echo "FAIL the sample banks: $(tail -1 "$O/banks.log")"
    one() { IFS=: read -r pack slot name ms <<< "$1"; d=$O/songs/$name; mkdir -p "$d"; l=; case $name in *_lite) l='load 100\n';; esac
        printf "samples build/gen/breaks.bin\nwait 300\nrestore $P/$pack.loom8\nwait 300\nprojload $slot\nwait 200\n${l}wav out.wav\ntap HOME\nwait 100\nturn SELECT 1\nwait 100\ntap PLAY\nwait ${ms:-17000}\nwavstop\n" > "$d/s.xy"
        app/build/host/loom_host "$d/s.xy" "$d" > "$d/log" 2>&1 || echo "FAIL song $name: exit $?"; shasum -a 256 < "$d/out.wav" > "$d/sha"; rm -f "$d/out.wav"; }
    export -f one; grep -v '^#' "$H/songs/songs.txt" | xargs -P 5 -I{} bash -c 'one {}'
    "$PY" -B "$H/songs/play_tours.py" "$W/b" "$REF/tours" "$O/tours.txt" > "$O/tours.log" 2>&1 || echo "FAIL the tours: $(tail -1 "$O/tours.log")"; }

[ $make ] && { mkdir -p "$REF/tours"; "$PY" -B "$H/songs/tours.py" "$W/a" "$REF/tours" || exit 1; }
(hashes) & a=$!; (suite) & b=$!; (songs) & c=$!; wait $a $b $c
n() { echo "$(wc -l < "$O/dsp_hash.txt" | tr -d ' ') cases, $(grep -c ^CASE "$O/workflows.txt") workflows, $(ls "$O/songs" | wc -l | tr -d ' ') songs, $(grep -vcE '(silent|failed|timeout)$' "$O/tours.txt") tours and scenarios with sound"; }
[ $make ] && { echo "$C" > "$REF/commit"; echo "reference made from ${C:0:8}: $(n)"; exit; }

bad=0; [ -f "$O/bad" ] && bad=1
lines() { cmp -s "$O/$1" "$REF/$1" || { bad=1; echo "FAIL $2:"; diff "$REF/$1" "$O/$1" | grep '^>' | cut -c3-90 | head -8; }; }
lines dsp_hash.txt "DSP cases"; lines tours.txt "tours and scenarios"
"$PY" - "$O/workflows.txt" "$REF/workflows.txt" <<'P' || bad=1
import sys
R = lambda p: {l.split("\t")[1].strip(): l.split("\t") for l in open(p) if l.startswith(("CASE", "PARITY", "CHECK"))}
a, b = R(sys.argv[1]), R(sys.argv[2])
bad = [k for k in b if k not in a or a[k][2] != b[k][2]]
if bad: print("FAIL workflows:", ", ".join(bad))
much = [f"{k} {100 * float(a[k][4]) / float(b[k][4]):.1f}" for k in b if b[k][0] == "CASE" and k in a and abs(float(a[k][4]) / float(b[k][4]) - 1) > .004]
print("instructions on this Mac, % of the reference's (no measure of the FM-1's speed):", ", ".join(much) or "as before")
sys.exit(bool(bad))
P
for d in "$REF"/songs/*/; do s=$(basename "$d"); cmp -s "$d/sha" "$O/songs/$s/sha" || { bad=1; echo "FAIL song $s"; }; done
[ $bad = 0 ] && echo "SAME as $(cut -c1-8 "$REF/commit"): $(n)" || echo "NOT THE SAME as $(cut -c1-8 "$REF/commit")"; exit $bad
