#!/bin/bash
# songs.sh MAIN CAND [OUT]: plays the FM-1 runs' eight songs (and two in lite mode) on both trees' simulators and compares
# their sound to the bit. Works on copies: the simulator's clocks are made to stand still in them, or the voices' measured
# costs (the split between the cores) and the block's load (lite mode) would depend on how busy the computer is, and two
# runs of the same tree would differ.
set -e
here=$(cd "$(dirname "$0")" && pwd); P=$here/../size_lab/fm1-packs; m=$(cd "$1" && pwd); c=$(cd "$2" && pwd); o=${3:-$(mktemp -d)}; [ -n "$o" ] && mkdir -p "$o" || exit 2; o=$(cd "$o" && pwd)
LIST=${LIST:-$(cat "$here/songs.txt")}
tree() { # NAME FROM
    rm -rf "${o:?}/$1"; mkdir -p "$o/$1"; cp -R "$2" "$o/$1/tree"; rm -f "$o/$1/tree/.git"; cd "$o/$1/tree"
    for f in base/host/plat_host.c app/host.c; do perl -pi -e 's/clock_gettime\(CLOCK_MONOTONIC, &t\);/t.tv_sec = 1; t.tv_nsec = 0;/' $f; if grep -q "clock_gettime(" $f; then echo "$f: a clock left" >&2; return 1; fi; done
    ./build.sh --host > "$o/$1/build.log" 2>&1; }
tree main "$m" & a=$!; tree cand "$c" & b=$!; wait $a; wait $b
one() { p=${2%%:*}; r=${2#*:}; s=${r%%:*}; n=${r##*:}; d=$o/$1/$n; mkdir -p "$d"; l=; case $n in *_lite) l='load 100\n';; esac
    printf "wait 300\nrestore %s\nwait 300\nprojload %s\nwait 200\n${l}wav out.wav\ntap PLAY\nwait 17000\nwavstop\n" "$P/$p.loom8" $s > "$d/s.xy"
    (cd "$o/$1/tree" && app/build/host/loom_host "$d/s.xy" "$d" > "$d/log" 2>&1) || echo "$1 $n: exit $?"; }
export -f one; export o P
for t in main cand; do for x in $LIST; do echo $t $x; done; done | xargs -P 6 -L1 bash -c 'one $0 $1'
k=0; d=0; for x in $LIST; do n=${x##*:}; k=$((k+1)); cmp -s "$o/main/$n/out.wav" "$o/cand/$n/out.wav" || { d=$((d+1)); echo "$n differs"; }; done
echo "$k songs, $d differ"; [ $d = 0 ]
