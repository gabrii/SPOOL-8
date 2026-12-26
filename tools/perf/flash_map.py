#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""flash_map.py ELF [--dis LLVM_OBJDUMP] [--top N]: where the firmware's image goes.

The sections; in each, the bytes of code (function symbols) and of constants (object symbols); the largest functions
and constants, each with how small xz makes it on its own (a guess at what packing could save, not at what the
firmware's own packer does). With --dis (the toolchain's llvm-objdump), the instruction kinds that take the most
bytes, and the 6-byte loads of addresses and constants.

    python3 tools/perf/flash_map.py app/build/loom.elf --dis ~/.pi32v2-llvm/current/bin/llvm-objdump
"""
import argparse
import collections
import lzma
import re
import struct
import subprocess

XZ = [{"id": lzma.FILTER_LZMA2, "preset": 9, "lc": 0, "lp": 0, "pb": 0}]
# an instruction: address, bytes, tabs, text. (llvm-objdump prints data inside .text without a tab: not matched)
LINE = re.compile(r"^\s*[0-9a-f]+: ((?:[0-9a-f]{2} )+)\s*\t+(.*)$")


def read_elf(path):
    """[(name, type, address, size)], [(symbol, size, is_code, section, bytes)] of a 32-bit ELF"""
    d = open(path, "rb").read()
    if d[:5] != b"\x7fELF\x01":
        raise SystemExit(f"{path}: not a 32-bit ELF")
    shoff = struct.unpack_from("<I", d, 32)[0]
    shent, shnum, shstr = struct.unpack_from("<HHH", d, 46)
    sh = [struct.unpack_from("<10I", d, shoff + i * shent) for i in range(shnum)]
    text = lambda o: d[o:d.index(b"\0", o)].decode()
    names = [text(sh[shstr][4] + s[0]) for s in sh]
    secs = [(n, s[1], s[3], s[5]) for n, s in zip(names, sh) if s[2] & 2 and s[5]]     # (the ones in memory)
    syms = []
    for s in sh:
        if s[1] != 2:                                                                  # SHT_SYMTAB
            continue
        for o in range(s[4], s[4] + s[5], 16):
            name, value, size, info, _, x = struct.unpack_from("<IIIBBH", d, o)
            if info & 15 in (1, 2) and size and 0 < x < len(sh) and sh[x][1] == 1:      # object or function, in the file
                at = sh[x][4] + value - sh[x][3]
                syms.append((text(sh[s[6]][4] + name), size, info & 15 == 2, names[x], d[at:at + size], value))
    return secs, syms


def largest(title, rows, top):
    rows = sorted(rows, key=lambda r: -r[1])
    print(f"\n{title}: {len(rows)}, {sum(r[1] for r in rows)} B; the largest {min(top, len(rows))}")
    print(f"{'bytes':>7} {'xz':>7}  section      name")
    for name, size, _, sec, data, _ in rows[:top]:
        print(f"{size:7} {len(lzma.compress(data, format=lzma.FORMAT_RAW, filters=XZ)):7}  {sec:12} {name}")


def disassembly(elf, objdump, top):
    out = subprocess.run([objdump, "-d", "--mcpu=r3", elf], capture_output=True, text=True, check=True).stdout
    kinds, count, loads = collections.Counter(), collections.Counter(), collections.Counter()
    unknown = 0
    for line in out.splitlines():
        m = LINE.match(line)
        if not m:
            continue
        size, ins = len(m[1].split()), m[2].strip()
        if ins == "<unknown>":
            unknown += size
            continue
        k = re.sub(r"\s*<[^>]*>", "", ins)                          # (without the target's name)
        k = re.sub(r"\br\d+", "r", k)
        k = re.sub(r"-?\b(0x[0-9a-f]+|\d+)\b", "N", k)
        kinds[k] += size
        count[k] += 1
        v = re.fullmatch(r"(?:r\d+|sp) = (-?\d+)", ins)
        if v and size == 6:
            a = int(v[1]) & 0xFFFFFFFF
            loads["flash address" if 0x02000000 <= a < 0x02800000 else
                  "RAM address" if 0x01c00000 <= a < 0x02000000 else "other constant"] += 1
    total = sum(kinds.values())
    print(f"\ninstructions: {sum(count.values())}, {total} B ({unknown} B not decoded, not counted)")
    print(f"{'bytes':>7} {'count':>7}  kind (r: a register, N: a number)")
    for k, b in kinds.most_common(top):
        print(f"{b:7} {count[k]:7}  {k}")
    n = sum(loads.values())
    print(f"\n6-byte loads of addresses and constants: {n}, {6 * n} B")
    for k, c in loads.most_common():
        print(f"{6 * c:7} {c:7}  {k}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("elf")
    ap.add_argument("--dis", metavar="LLVM_OBJDUMP")
    ap.add_argument("--top", type=int, default=30, help="rows in each list (default 30)")
    a = ap.parse_args()
    secs, syms = read_elf(a.elf)
    print(f"{'section':12} {'address':>8} {'size':>7} {'code':>7} {'consts':>7} {'rest':>7}")
    for name, typ, addr, size in secs:
        if typ != 1:                                                # (not in the image: .bss and its like)
            print(f"{name:12} {'RAM':>8} {size:7}")
            continue
        mine = [s for s in syms if s[3] == name]
        code = sum(s[1] for s in mine if s[2])
        data = sum(s[1] for s in mine if not s[2])
        print(f"{name:12} {addr:08x} {size:7} {code:7} {data:7} {size - code - data:7}")
    seen = {(s[3], s[5]) for s in syms}
    if len(seen) < len(syms):
        print(f"({len(syms) - len(seen)} symbols start where another does (the linker keeps equal code once): "
              "counted twice above, so \"rest\" is that much short)")
    largest("functions", [s for s in syms if s[2]], a.top)
    largest("constants", [s for s in syms if not s[2]], a.top)
    if a.dis:
        disassembly(a.elf, a.dis, a.top)


if __name__ == "__main__":
    main()
