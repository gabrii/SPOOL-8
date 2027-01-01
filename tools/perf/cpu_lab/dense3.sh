#!/bin/bash
# dense3.sh OUT MAIN.fwsc NAME=PKG...: each --dev build on the FM-1 with the three dense songs alone, silent, 3 minutes each;
# prints every stage less MAIN's. For a trial between two --tier deep runs. The FM-1's own projects are not saved here:
# verify_hw.py backup-user first, restore-user at the end.
[ $# -ge 3 ] || { sed -n 2,4p "$0" >&2; exit 2; }
L=$(cd "$(dirname "$0")" && pwd); R=${REPO:-$(cd "$L/../../.." && pwd)}; PY=${HP:-python3}
command -v sox >/dev/null || { echo "dense3.sh: no sox in PATH: without the USB audio the load reads some 7 points lower" >&2; exit 1; }
O=$1; mkdir -p "$O" && O=$(cd "$O" && pwd); m=$2; shift 2; keep=
for x in "main=$m" "$@"; do n=${x%%=*}
    "$PY" "$L/../verify_hw.py" save "$O/$n.json" --pkg "${x#*=}" $keep --only stress --no-mirror --out "$O/$n" --label "$n" \
        --repo "$R" --restorer "$R/build/hw_qa/spool-restorer.fwsc" --packs "$L/../size_lab/fm1-packs" --no-backup \
        > "$O/$n.log" 2>&1 </dev/null || { echo "$n: failed ($O/$n.log)"; tail -3 "$O/$n.log"; continue; }
    keep=--no-restore                              # (the songs are on it now)
    [ "$n" = main ] || "$PY" "$L/tab.py" "$O/main.json" "$O/$n.json"
done
