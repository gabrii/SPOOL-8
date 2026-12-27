#!/usr/bin/env python3
"""build_flags.py UNITY.json [ALL_NAMES...]: the shell lines that give ./build.sh the options: those named for every unit,
the rest for the unity build alone. eval "$(python3 build_flags.py unity_flags.json)"; ./build.sh --release X.Y"""
import json
import sys
d = json.load(open(sys.argv[1]))
s = lambda names: " ".join(f"-mllvm -{k}={d[k]}" for k in sorted(names))
print(f"export FM1B_OPEN_CFLAGS='-faddrsig -mllvm -enable-machine-outliner -DFM_COPEX=1 {s(sys.argv[2:])}'")
print(f"export FM1B_OPEN_UNITY_CFLAGS='{s(set(d) - set(sys.argv[2:]))}'")
