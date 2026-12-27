#!/usr/bin/env python3
"""vary.py TREE < LINES: the size under other compiler options, a second each. TREE: a built release (./build.sh --release).
A line is one trial:  [WHERE] flags        "M-name=value" is short for "-mllvm -name=value"
  WHERE   U the unity build (the default), D the sound's units, Q the sequencer's, O both of these, L the linker
EXTRA=FILE.json (combo.py's): options given to every trial, the present state among them. JOBS: compiles at once (4).
Prints the change of .text, of the code and data in RAM (raw: the image has it packed to two thirds) and of .bss, the
best first. Only a size: whether the sound got slower only the FM-1 says.
A few options make the compiler run for ever, or take memory without end: two such compiles at 127 GB each froze the Mac.
So run() ends any that passes SECONDS or MEMORY, for the other scripts here too (macOS only: it asks libproc)."""
import concurrent.futures as cf
import ctypes
import errno
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

BIN = Path(os.environ.get("FM1B_OPEN_TC") or Path.home() / ".pi32v2-llvm/current/bin")
JOBS = int(os.environ.get("JOBS", 4))
CC = "-target pi32v2 -%s -ffunction-sections -fno-builtin -mcpu=r3 -ffp-contract=off -faddrsig -mllvm -enable-machine-outliner"
LD = "-O2 --icf=safe".split()
ORDER = "dsp_synth dsp_drumline dsp_digisophie dsp_sample dsp_fx dsp_efx dsp_bass303 dsp_d909 dsp_bench".split()
SECONDS, MEMORY = 120, 4 << 30          # of one compile, which needs some 5 s and 0.2 GB
LIBPROC = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)


class Stopped(RuntimeError):
    """a compile that passed a limit"""


def memory(pid):
    """a process's memory in bytes, what is compressed or swapped out too (ps's RSS leaves that out); 0 once it has ended"""
    info = ctypes.create_string_buffer(96)                               # struct rusage_info_v0
    if LIBPROC.proc_pid_rusage(pid, 0, info):
        if ctypes.get_errno() == errno.ESRCH:
            return 0
        raise OSError(ctypes.get_errno(), "proc_pid_rusage: no memory limit without it")
    return struct.unpack_from("<Q", info, 72)[0]                         # ri_phys_footprint


def run(cmd, **kw):
    """subprocess.run with the output captured, and the two limits: Stopped if cmd passes one"""
    end = time.monotonic() + SECONDS
    p = subprocess.Popen(list(map(str, cmd)), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, **kw)
    try:
        while True:
            try:
                out, err = p.communicate(timeout=.1)
                return subprocess.CompletedProcess(p.args, p.returncode, out, err)
            except subprocess.TimeoutExpired:
                if memory(p.pid) > MEMORY:
                    raise Stopped(f"stopped: over {MEMORY / (1 << 30):g} GB of memory") from None
                if time.monotonic() > end:
                    raise Stopped(f"stopped: no end after {SECONDS} s") from None
    finally:
        if p.poll() is None:
            p.kill()
            p.communicate()


class Tree:
    """a built release: trial(flags of unity, of the sound's units, of the sequencer's) -> (.text, RAM code + data, .bss)"""
    def __init__(self, path):
        self.root = Path(path).resolve()
        self.out = self.root / "app/build"
        o2 = [p.name[:-8] for p in sorted((self.out / "o2").glob("*.pass.ll"))]
        self.o2 = [n for n in ORDER if n in o2] + [n for n in o2 if n not in ORDER]

    def compile(self, src, dst, level, flags):
        r = run(["nice", BIN / "clang", *(CC % level).split(), *flags, "-c", src, "-o", dst])
        if r.returncode:
            raise RuntimeError((r.stderr.strip().splitlines() or ["?"])[0][:110])

    def trial(self, u=None, d=None, q=None, ld=LD, passes=None, keep=None):
        """None: the tree's own object is taken. passes: a folder with *.pass.ll to compile in place of the tree's"""
        t = Path(tempfile.mkdtemp(prefix="vary"))

        def unit(name, level, flags, own_ll, own_o):
            ll = Path(passes) / (name + ".pass.ll") if passes else own_ll
            if flags is None and not passes:
                return own_o
            o = t / (name + ".o")
            self.compile(ll if ll.exists() else own_ll, o, level, flags or [])
            return o
        try:
            uo = unit("unity", "Oz", u, self.out / "unity.pass.ll", self.out / "unity.o")
            objs = [unit(n, "Os" if n.startswith("seq") else "O2", q if n.startswith("seq") else d,
                         self.out / "o2" / (n + ".pass.ll"), self.out / "o2" / (n + ".o")) for n in self.o2]
            first = [self.out / (n + ".o") for n in ("crt0", "fm1_vec", "fm1_isr")]
            r = run([BIN / "ld.lld", *ld, "--gc-sections", "-e", "_start", "-T", self.out / "app_packed.ld",
                     *first, uo, self.out / "fm1_cpu1.o", *objs, "-o", t / "e.elf"], cwd=self.root)
            if r.returncode:
                raise RuntimeError("link: " + (r.stderr.strip().splitlines() or ["?"])[0][-110:])
            if keep:
                shutil.copy(t / "e.elf", keep)
            return sizes(t / "e.elf")
        finally:
            shutil.rmtree(t)


def sizes(elf):
    o = subprocess.run([str(BIN / "llvm-objdump"), "-h", str(elf)], capture_output=True, text=True).stdout
    s = {m[1]: int(m[2], 16) for m in re.finditer(r"^\s*\d+ (\.\w+)\s+([0-9a-f]+)", o, re.M)}
    return s.get(".text", 0), s.get(".ram_text", 0) + s.get(".data", 0), s.get(".bss", 0)


def flags(d):
    return [x for k, v in sorted(d.items()) for x in ("-mllvm", f"-{k}={v}")]


def score(s):
    return s[0] + .67 * s[1]


def main():
    tree = Tree(sys.argv[1])
    more = json.loads(Path(os.environ["EXTRA"]).read_text()) if os.environ.get("EXTRA") else {}

    def one(where, txt):
        mine, plain = {}, []
        for f in txt.split():
            if f.startswith("M-"):
                k, _, v = f[2:].lstrip("-").partition("=")
                mine[k] = v or "true"
            else:
                plain.append(f)
        fl = flags({**more, **mine}) + plain
        base = flags(more) if more else None
        if where == "L":
            return tree.trial(base, ld=plain)
        return tree.trial(fl if where == "U" else base, fl if where in "DO" else None, fl if where in "QO" else None)
    t0 = time.time()
    b = one("U", "")
    print("now: .text %d, RAM code and data %d, .bss %d" % b, flush=True)
    todo = []
    for ln in sys.stdin:
        ln = ln.split("#")[0].strip()
        if ln:
            m = re.match(r"^([UDQOL]) (.*)$", ln)
            todo.append((m[1], m[2]) if m else ("U", ln))

    def attempt(t):
        try:
            r = (*(x - y for x, y in zip(one(*t), b)), *t)
            if os.environ.get("LIVE") and score(r) < -8:     # (a long list: what helps, as it is found)
                print("  found %+d  %s %s" % (score(r), *t), flush=True)
            return r
        except RuntimeError as e:
            return (None, str(e), 0, *t)
    with cf.ThreadPoolExecutor(JOBS) as ex:
        res = list(ex.map(attempt, todo))
    ok = sorted((r for r in res if r[0] is not None), key=score)
    for r in ok:
        if any(r[:3]):
            print("%+7d  text %+6d  ram %+5d  bss %+5d  %s %s" % (score(r), *r))
    same = [f"{r[3]} {r[4]}" for r in ok if not any(r[:3])]
    print(len(same), "change nothing:", "; ".join(same)[:1500])
    for r in res:
        if r[0] is None:
            print(f"   FAILS  {r[3]} {r[4]}: {r[1]}")
    print(f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
