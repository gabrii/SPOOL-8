#!/bin/bash
# fm1_repeat.sh N OUT NAME=PKG...: the three densest songs N times on each version, silent (a flash each, not one a run). For a
# number that one run cannot settle: the worst block above all, which is a single 2.9 ms moment of a song.
L=$(cd "$(dirname "$0")" && pwd); R=$HOME/side/fm1-loom-controller; HP=${HP:-$HOME/g22/base/.venv/bin/python}; N=$1; O=$2; shift 2; mkdir -p "$O"; cd "$R" || exit 1
first=1
for x in "$@"; do n=${x%%=*}; p=${x#*=}
    for i in $(seq "$N"); do
        a=(--no-flash --no-restore); [ "$i" = 1 ] && a=(--pkg "$p" --no-restore); [ $first = 1 ] && a=(--pkg "$p"); first=0
        $HP "$L/../verify_hw.py" save "$O/$n.$i.json" "${a[@]}" --only stress --no-mirror --out "$O/$n.$i" --label "$n" --repo "$R" --restorer "$R/build/hw_qa/spool-restorer.fwsc" \
            --packs "$L/fm1-packs" --no-backup > "$O/$n.$i.log" 2>&1 </dev/null || echo "$n run $i: exit $?"
    done
done
$HP - "$O" "$@" <<'P'
import json, sys
from pathlib import Path
from statistics import mean
o = Path(sys.argv[1])
for x in sys.argv[2:]:
    n = x.split('=')[0]
    r = [json.loads(f.read_text())['songs'] for f in sorted(o.glob(n + '.*.json'))]
    for s in r[0]:
        a, w = ([d[s][k]['all'] for d in r] for k in ('stages', 'worst'))
        print('%-10s %-11s load %.2f (%s)   worst block mean %.1f, most %.1f (%s)' % (n, s, mean(a), ' '.join('%.2f' % v for v in a), mean(w), max(w), ' '.join('%.1f' % v for v in w)))
P
$HP base/tools/fm1_remote.py crashes 2>&1 | tail -1
