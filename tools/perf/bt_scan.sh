#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# bt_scan.sh OUT NAME=PKG...: does a release's radio work? For each: install it, MASTER at 0 at once, then let the FM-1 look
# for Bluetooth MIDI devices (low energy) and for headphones and speakers (classic) twice each, and print what it found.
# It connects to nothing, and turns Bluetooth audio off again. The --dev builds of verify_hw.py have no Bluetooth.
# Only what is near is found: compare with another version's run, made just before or after.
set -u
B=${BASE:-$HOME/side/fm1-loom-controller/base}; HP=${HP:-$HOME/g22/base/.venv/bin/python}
[ $# -ge 2 ] || { sed -n 3,7p "$0" >&2; exit 2; }
O=$1; shift; mkdir -p "$O"
rem() { "$HP" "$B/tools/fm1_remote.py" "$@"; }
for x in "$@"; do n=${x%%=*}; p=${x#*=}
    "$HP" "$B/tools/fm1_install.py" "$p" --yes > "$O/$n.install.log" 2>&1 || { echo "$n: install failed ($O/$n.install.log)"; continue; }
    for i in 1 2 3 4 5 6 7 8 9 10; do rem master 0 >/dev/null 2>&1 && break; sleep 1; done
    { rem wait 3000 dev status bta status
      for i in 1 2; do rem dev scan wait 8000 dev found dev stop; done
      rem bta on wait 3000 bta status
      for i in 1 2; do rem bta scan wait 14000 bta found; done
      rem bta status bta off wait 1000 bta status log crashes; } > "$O/$n.txt" 2>&1
    echo "== $n"; cat "$O/$n.txt"
done
