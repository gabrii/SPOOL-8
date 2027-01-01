#!/bin/bash
# pkg.sh TREE OUT [COMMIT]: TREE's committed state (or COMMIT), its submodules as recorded there, as a dev package for the
# FM-1, built in a copy: OUT.fwsc, with OUT.elf and OUT.dis for pcshow.py. The tree itself is not touched, so work can go on
# in it. KIND= picks the build:
#   ng     what lightens the sound under load off (patch_guards.py), so that two builds do the same work: the usual one
#   on     as it is, for the overload songs
#   pc     ng, and both cores' program counters sampled (patch_pc.py, for pcprof.py)
#   stall  on, and each function's runs, time and waits counted (patch_stalls.py, for stallprof.py; slow, so the guards on)
#   pad    ng, and SEED's gaps between functions (patch_pad.py): a placebo
#   rep    on, and a self-test of the CPU's `rep` loop (patch_rep.py, for rep_read.py)
#   mac    on, and one of its multiply-add (patch_mac.py, for mac_read.py)
[ $# -ge 2 ] || { sed -n 2,12p "$0" >&2; exit 2; }
L=$(cd "$(dirname "$0")" && pwd); T=$(cd "$1" && pwd) || exit 2; PY=${PYTHON:-python3}
mkdir -p "$(dirname "$2")"; O=$(cd "$(dirname "$2")" && pwd)/$(basename "$2"); C=$(git -C "$T" rev-parse "${3:-HEAD}") || exit 2
W=$(mktemp -d) || exit 2; trap 'rm -rf "$W"' EXIT
sub() { git -C "$1" ls-tree "$2" "$3" | awk '{print $3}'; }
B=$(sub "$T" "$C" base); S=$(sub "$T/base" "$B" bsp); mkdir -p "$W/base/bsp"
git -C "$T" archive "$C" | tar -x -C "$W" && git -C "$T/base" archive "$B" | tar -x -C "$W/base" &&
    git -C "$T/base/bsp" archive "$S" | tar -x -C "$W/base/bsp" || { echo "pkg.sh: a commit is missing" >&2; exit 1; }
[ ! -e "$T/base/.toolchain" ] || [ -e "$W/base/.toolchain" ] || cp -R "$T/base/.toolchain" "$W/base/.toolchain"
p() { "$PY" "$L/$1" "$W" $2 || { echo "pkg.sh: $1 failed" >&2; exit 1; }; }
case ${KIND:-ng} in
    ng) p patch_guards.py ;; on) ;; pc) p patch_guards.py; p patch_pc.py ;; stall) p patch_stalls.py ;;
    rep) p patch_rep.py ;; mac) p patch_mac.py ;;
    pad) p patch_guards.py; p patch_pad.py "${SEED:-1}" ;; *) echo "pkg.sh: no KIND $KIND" >&2; exit 2 ;;
esac
cd "$W" && ./build.sh --dev > "$O.log" 2>&1 || { echo "pkg.sh: the build failed ($O.log)" >&2; tail -5 "$O.log" >&2; exit 1; }
cp app/build/loom-usb.fwsc "$O.fwsc" && cp app/build/loom.elf "$O.elf" && cp app/build/loom.dis "$O.dis" &&
    echo "$O.fwsc: $(git -C "$T" log -1 --format='%h %s' "$C" | cut -c1-80), ${KIND:-ng}"
