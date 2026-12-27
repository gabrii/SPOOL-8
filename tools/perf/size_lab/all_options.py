#!/usr/bin/env python3
"""all_options.py [DONE.txt...]: every hidden option of the compiler that may change the code, as vary.py's lines: a switch
both ways, a number as 0, 2 and 20. Not those that debug, profile, verify, or are for other targets or passes not run
here; not the names found in the files given (tried already)."""
import re
import subprocess
import sys
from pathlib import Path

from vary import BIN

SKIP = re.compile(r"print|verify|dump|debug|stat|time|trace|view|stress|profile|pgo|sample|instr-prof|memprof|asan|msan|hwasan|"
                  r"tsan|dfsan|sanitiz|kcfi|cfi|coverage|gcov|wasm|amdgpu|x86|arm|aarch64|riscv|mips|ppc|nvptx|hexagon|bpf|sparc|"
                  r"systemz|loongarch|omp|matrix|coro|lto|summary|import|cache|remark|limit-|dot|graph|file|filter|crash|"
                  r"bisect|test|vplan|vector|slp|vec|interleav|gpu|dwarf|codeview|heap|stack-safety|emulat|bbsections|basic-block|"
                  r"mir-|seed|random|csspgo|pseudo-probe|autofdo|irce|polly|fuzz|assert|expensive|abort|global-isel|gisel|"
                  r"fast-isel|O[0-3]|swp|pipeliner|unsafe|fp-|fast-math|assume|align-all|^arc-|heat|cfg-|attributor|codegen-data|"
                  r"annotate|linkage-names|alloc-token|new-hint|chr-|pi32v2-parallel|branch-range", re.I)
known = " ".join(Path(f).read_text() for f in sys.argv[1:])
out = subprocess.run([BIN / "clang", *"-target pi32v2 -mllvm --help-list-hidden -x c -c /dev/null -o /dev/null".split()],
                     capture_output=True, text=True).stdout
for ln in out.splitlines():
    m = re.match(r"^\s+--?([\w-]+)(?:=<(\w+)>)?\s+-", ln)
    if not m or SKIP.search(m[1]) or re.search(r"(^|\s)" + re.escape(m[1]) + r"\b(?!-)", known):
        continue
    if m[2] is None:
        print(f"M-{m[1]}=true\nM-{m[1]}=false")
    elif m[2] in ("uint", "int", "number"):
        print("\n".join(f"M-{m[1]}={v}" for v in (0, 2, 20)))
