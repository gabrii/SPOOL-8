#!/bin/bash
# fm1_batch.sh TIER OUT NAME=PKG...: one FM-1 run after the other, silent, each compared with main's (fm1-main-66297831.json)
L=$(cd "$(dirname "$0")" && pwd); R=$HOME/side/fm1-loom-controller; HP=${HP:-$HOME/g22/base/.venv/bin/python}; T=$1; O=$2; shift 2; mkdir -p "$O"; cd "$R" || exit 1
for x in "$@"; do n=${x%%=*}; p=${x#*=}
    $HP "$L/../verify_hw.py" save "$O/$n.json" --pkg "$p" --out "$O/$n" --label "$n" --repo "$R" --restorer "$R/build/hw_qa/spool-restorer.fwsc" --packs "$L/fm1-packs" --no-backup --tier "$T" > "$O/$n.log" 2>&1 </dev/null
    echo "== $n: exit $? $(date +%T)"; $HP "$L/../verify_hw.py" compare "$L/fm1-main-66297831.json" "$O/$n.json" 2>&1 | grep -vE "^$|^====|^(Base|Cand)" | cut -c1-150
done; $HP base/tools/fm1_remote.py crashes 2>&1 | tail -1
