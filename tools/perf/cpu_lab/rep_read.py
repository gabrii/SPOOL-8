"""rep_read.py OUT.json ELF [--pkg PKG] [--dry MODEL]: asks a patch_rep.py build for its `rep` self-test, silent, and prints the tables.
A cell: "." = the turns asked for, 0 left in rN, every register and all it wrote as with a branch back. Else the turns it made, then rN=what it
left, "x" a register differs, "w" what it wrote differs, "~" not the same in each of the 3 readings. Then every body with every count from 0
to 287, once. --dry 0: no FM-1, answers as a chip that does all of it right; --dry N: that leaves one turn out from a count of N on."""
import argparse, json, os, re, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from patch_rep import B, CASES, COUNTS, ROW, more
ap = argparse.ArgumentParser(); ap.add_argument("out", type=Path); ap.add_argument("elf"); ap.add_argument("--pkg"); ap.add_argument("--dry", type=int)
a = ap.parse_args()
HDR = [0x7D, 0x46, 0x4C, 26]
TC = os.path.expanduser("~/.pi32v2-llvm/current/bin/")
what = lambda k: CASES[k][0] + {(): "", ("row",): ", rep after rep", ("number",): ", rep 32 {"}[tuple(CASES[k][2:])]
per = lambda k: len(B[CASES[k][0]][0]) if B[CASES[k][0]][3] == "adds" else 1

if a.dry is None:
    H = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(H))
    import verify_hw as vh
    vh.set_repo(Path(os.environ.get("REPO", H.parents[1])))


def dry(x):
    k, f = x & 31, lambda n: n - (a.dry > 0 and n >= a.dry)
    if x >> 8:
        return [0] + [(f(n) + more(k)) * per(k) | (0 if f(n) == n else 0x6000) for n in range(ROW * ((x >> 8) - 1), ROW * (x >> 8))] + [0] * (48 - ROW)
    v = [0]
    for n in COUNTS:
        v += [(f(n) + more(k)) * per(k) | (0 if f(n) == n else 3 << 16) | ((n + more(k)) * per(k)) << 18, 0, (3 + n // 8) | (3 + n // 2) << 16]
    return v


def ask(x):
    if a.dry is not None:
        return dry(x)
    import mido
    for _ in range(12):
        for _ in vh._dev.inp.iter_pending(): pass
        vh._dev.out.send(mido.Message("sysex", data=HDR + [40, x & 127, x >> 7]))
        t0, v = time.time(), None
        while v is None and time.time() - t0 < 1.0:
            for m in vh._dev.inp.iter_pending():
                if m.type == "sysex" and list(m.data[:5]) == HDR + [40]:
                    d = list(m.data[4:]); v = [sum(d[2 + 5 * i + j] << (7 * j) for j in range(5)) & 0xFFFFFFFF for i in range(d[1])]
                    break
            time.sleep(.001)
        if v and v[0] == 0:
            return v
        if v and v[0] >= 2:
            return v                                 # (2: the second core's job failed; 3: no such case)
        time.sleep(.05)                              # (1: the second core busy)
    return v or [9]


def places(elf):
    """name -> the body's first byte, from the ELF"""
    sy = {m[2]: int(m[1], 16) for m in re.finditer(r"^([0-9a-f]+) \w (rt_[fr]\d+)$", subprocess.run([TC + "llvm-nm", elf], capture_output=True, text=True).stdout, re.M)}
    out, cur = {}, None
    for ln in subprocess.run([TC + "llvm-objdump", "-d", elf], capture_output=True, text=True).stdout.split("\n"):
        m = re.match(r"^[0-9a-f]+ <(\w+)>:", ln)
        if m: cur = m[1]
        m = re.match(r"^ +([0-9a-f]+):.*\brep \d+ r0 \{", ln)
        if m and cur in sy and cur not in out: out[cur] = int(m[1], 16) + 2
    return out


def cell(k, n, got):
    r = []
    for v in got:
        t, rn, fl = v[0] & 0xFFFF, v[1], v[0] >> 16 & 3
        q, rest = divmod(t - more(k) * per(k), per(k))
        s = f"{q}" + (f"+{rest}/{per(k)}" if rest else "")
        ok = t == (n + more(k)) * per(k) and rn == 0 and not fl
        r.append("." if ok else s + (f" rN={rn if rn < 1 << 31 else rn - (1 << 32)}" if rn else "") + ("x" if fl & 1 else "") + ("w" if fl & 2 else ""))
    return r[0] if len(set(r)) == 1 else r[0] + "~"


def main():
    at = places(a.elf)
    if a.dry is None:
        vh.flash_pkg(a.pkg) if a.pkg else vh.connect()
        vh.stop(); vh.silence(); crashes = vh.assert_no_crash("before", 99)
    modes = [("flash, core 0", 0, "f"), ("RAM, core 0", 32, "r"), ("flash, core 0, interrupts off", 128, "f"), ("flash, core 1", 64, "f"), ("RAM, core 1", 96, "r")]
    keep, far = {}, 0
    for name, bits, w in modes:
        print(f"\n{name}\n{'body':38s} {'at':>3s} " + " ".join(f"{n:>6d}" for n in COUNTS) + "   cycles: a turn (1 to 31), rep and branch; saved by 32, 64, 256")
        for k, (b, off, *form) in enumerate(CASES):
            if B[b][3] == "out" and far > 280:
                print(f"{what(k):38s}  left out: a loop above ran {far} turns, more than its row holds"); continue
            got = [ask(bits | k) for _ in range(3)]
            keep[f"{name}|{k}"] = got
            if any(v[0] or len(v) != 49 for v in got):
                print(f"{what(k):38s}  no answer: {[v[0] for v in got]} (1: core 1 off or busy, 2: its job failed, 9: nothing came)"); continue
            row = [[v[1 + 3 * i:4 + 3 * i] for v in got] for i in range(16)]
            far = max([far] + [(v[0] & 0xFFFF) // per(k) for r in row for v in r])
            cy = lambda i, s: min(v[2] >> s & 0xFFFF for v in row[i])
            ref = [n for i, n in enumerate(COUNTS) if any(v[0] >> 18 != (n + more(k)) * per(k) & 0x1FFF for v in row[i])]
            i1, i31 = COUNTS.index(1), COUNTS.index(31)               # (the counter: 24 MHz, 15 cycles)
            print(f"{what(k):38s} {at.get(f'rt_{w}{k}', 0) % 64:3d} " + " ".join(f"{cell(k, n, row[i]):>6s}" for i, n in enumerate(COUNTS))
                  + f"   {(cy(i31, 0) - cy(i1, 0)) / 2:4.1f} {(cy(i31, 16) - cy(i1, 16)) / 2:4.1f}; " + " ".join(str(15 * (cy(i, 16) - cy(i, 0))) for i in map(COUNTS.index, (32, 64, 256))) + (f"  THE BRANCH LOOP ITSELF WRONG at {ref}" if ref else ""))
    print("\nevery body, every count from 0 to 287, against the branch loop: turns, registers, what it wrote, 0 left in rN")
    for name, bits, w in modes:
        ok, wrong = 0, []
        for k, (b, off, *form) in enumerate(CASES):
            r = [ask(bits | k | s << 8) for s in range(1, 288 // ROW + 1)]
            keep[f"{name}|{k}|all"] = r
            if any(v[0] or len(v) != 49 for v in r):
                wrong.append(f"{b} at {off}: no answer"); continue
            for n, x in enumerate(x for q in r for x in q[1:1 + ROW]):
                if x == (n + more(k)) * per(k): ok += 1
                else: wrong.append(f"{what(k)}, {n}: {(x & 0x1FFF) / per(k) - more(k):g} turns, rN={x >> 16}" + " a register" * (x >> 13 & 1) + " what it wrote" * (x >> 14 & 1) + " THE BRANCH LOOP" * (x >> 15 & 1))
        print(f"  {name}: {ok} of {288 * len(CASES)} right" + (f"; {len(wrong)} wrong: " + "; ".join(wrong[:6]) if wrong else ""))
    a.out.write_text(json.dumps({"cases": CASES, "counts": COUNTS, "at": at, "raw": keep}))
    if a.dry is None:
        print("\ncrashes saved:", vh.assert_no_crash("after", crashes)); vh.silence(); vh.disconnect()


main()
