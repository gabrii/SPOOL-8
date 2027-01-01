"""mac_read.py OUT.json [--pkg PKG] [--dry two|once|flush]: asks a patch_mac.py build for its multiply-add self-test, silent, and prints the table: for each
form, kind and core how many triples, on how many the FM-1's instruction and its two steps differ as bits, and on how many a chip that rounds once would
(worked out here, on the same triples: a kind where that is 0 proves nothing). Then the planted ones: the count must be the one worked out here.
--dry: no FM-1, answers as a chip whose instruction rounds twice, once, or twice with what is below the normal range taken as 0."""
import argparse, ctypes, json, os, subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from patch_mac import GEN, KINDS, N
ap = argparse.ArgumentParser(); ap.add_argument("out", type=Path); ap.add_argument("--pkg"); ap.add_argument("--dry", choices=["two", "once", "flush"])
ap.add_argument("--questions", type=int, default=64)
a = ap.parse_args()
HDR = [0x7D, 0x46, 0x4C, 26]
MODEL = "#include <stdint.h>\n#include <math.h>\n" + GEN + r"""
static uint32_t low(uint32_t x) { return x & 0x7F800000u ? x : x & 0x80000000u; }        /* (below the normal range: a zero of its sign) */
/* chip: 0 rounds twice, 1 once, 2 twice with the lows taken as 0. o: as mt_v, the one as this chip's instruction, the other as its two steps */
void model(uint32_t arg, uint32_t chip, uint32_t *o)
{
    const uint32_t kind = arg & 7u, minus = arg >> 3 & 1u, plant = arg >> 4 & 1u;
    uint32_t i, k, a, b, c, d = 0, z = 0, h = 2166136261u, g = h, *w = o + 5;
    mt_s = MT_SEED(arg >> 8);
    for (i = 0; i < 40u; i++) w[i] = 0;
    for (i = 0; i < """ + str(N) + r"""u; i++) {
        mt_t x, y, p, q, u, v, t;
        mt_make(kind, minus, i, &a, &b, &c);
        x.u = a; y.u = b; p.u = c;
        if (chip == 2u) x.u = low(x.u), y.u = low(y.u), p.u = low(p.u);
        for (k = 0; k < 2u; k++) {
            q.f = y.f * p.f;
            if (chip == 2u) q.u = low(q.u);
            if (k && plant && MT_PLANT(i)) q.u ^= 1u;
            if (chip == 2u) q.u = low(q.u);
            t.f = !k && chip == 1u ? fmaf(minus ? -y.f : y.f, p.f, x.f) : minus ? x.f - q.f : x.f + q.f;
            if (chip == 2u) t.u = low(t.u);
            *(k ? &v : &u) = t;
        }
        h = MT_HASH(h, u.u); g = MT_HASH(g, v.u);
        if (u.u != v.u) {
            if (d < 8u) w[0] = a, w[1] = b, w[2] = c, w[3] = u.u, w[4] = v.u, w += 5;
            d++; z += !((u.u | v.u) << 1);
        }
    }
    o[0] = i; o[1] = d; o[2] = z; o[3] = h; o[4] = g;
}
"""
D = tempfile.mkdtemp(); (Path(D) / "m.c").write_text(MODEL)
subprocess.run(["/usr/bin/cc", "-O1", "-ffp-contract=off", "-shared", "-o", D + "/m.dylib", D + "/m.c", "-lm"], check=True)
LIB = ctypes.CDLL(D + "/m.dylib")
CHIP = {"two": 0, "once": 1, "flush": 2}


def model(x, chip):
    o = (ctypes.c_uint32 * 48)()
    LIB.model(x & ~32, CHIP[chip], o)
    return list(o)


if a.dry is None:
    H = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(H))
    import verify_hw as vh
    vh.set_repo(Path(os.environ.get("REPO", H.parents[1])))


def ask(x):
    if a.dry is not None:
        return [0] + model(x, a.dry)
    import mido
    v = None
    for _ in range(12):
        for _ in vh._dev.inp.iter_pending(): pass
        vh._dev.out.send(mido.Message("sysex", data=HDR + [41, x & 127, x >> 7]))
        t0, v = time.time(), None
        while v is None and time.time() - t0 < 2.0:
            for m in vh._dev.inp.iter_pending():
                if m.type == "sysex" and list(m.data[:5]) == HDR + [41]:
                    d = list(m.data[4:]); v = [sum(d[2 + 5 * i + j] << (7 * j) for j in range(5)) & 0xFFFFFFFF for i in range(d[1])]
                    break
            time.sleep(.0005)
        if v and v[0] != 1:
            return v
        time.sleep(.05)                              # (1: the second core busy)
    return v or [9]


def main():
    if a.dry is None:
        vh.flash_pkg(a.pkg) if a.pkg else vh.connect()
        vh.stop(); vh.silence(); crashes = vh.assert_no_crash("before", 99)
    keep, total, bad, first, chips = {}, {}, 0, [], {}
    print(f"{'form':22s} {'triples':>9s} {'differ':>7s} {'(a zero sign)':>13s} {'would, rounding once':>21s}   the two steps, by the Mac")
    for core in (0, 1):
        for minus in (0, 1):
            form = f"r0 {'-+'[1 - minus]}= r1 * r2, core {core}"
            print(form)
            for k, kind in enumerate(KINDS):
                n = d = z = once = 0
                as_ = {"two": 0, "flush": 0}
                qs = 1 if k == 4 else a.questions    # (all there are in one)
                for q in range(qs):
                    x = k | minus << 3 | core << 5 | q << 8
                    v = ask(x); keep[str(x)] = v
                    if v[0] or len(v) != 49 or v[1] != N:
                        bad += 1; print(f"  {kind}: no answer: {v[:2]} (1: core 1 off or busy, 2: its job failed, 9: nothing came)"); break
                    n += v[1]; d += v[2]; z += v[3]; once += model(x, "once")[1]
                    first += [(form, kind, v[6 + 5 * i:11 + 5 * i]) for i in range(min(v[2], 8))]
                    for c in as_: as_[c] += v[5] == model(x, c)[4]
                same = [w for c, w in (("two", "as IEEE has them"), ("flush", "as IEEE, below the normal range 0")) if as_[c] == qs]
                print(f"  {kind:20s} {n:9d} {d:7d} {z:13d} {once:21d}   {' / '.join(same) or 'as neither: %s of %d questions' % (as_, qs)}")
                total[form] = [p + q for p, q in zip(total.get(form, [0, 0, 0]), (n, d, once))]
    print("\nplanted (one product in 64 with its last bit turned before the add): found, and as many as the Mac's count")
    plant = 0
    for core in (0, 1):
        for minus in (0, 1):
            for k in (0, 1, 2, 5):
                x = k | minus << 3 | 16 | core << 5 | 5 << 8
                v = ask(x); keep[str(x)] = v
                want = model(x, "two")[1], model(x, "flush")[1]          # (as IEEE; with what is below the normal range as 0)
                good = len(v) == 49 and not v[0] and v[2] > 0; plant += good and v[2] in want
                print(f"  {'-+'[1 - minus]}= core {core} {KINDS[k]:16s} found {v[2] if len(v) == 49 else v}, the Mac's count {want[0]}" + (f" ({want[1]} with the lows as 0)" if want[0] != want[1] else "") + f"")
    print(f"\nplanted: {plant} of 16 as counted")
    for f, (n, d, once) in total.items():
        print(f"{f}: {d} of {n} triples differ; rounding once would have made {once} differ")
    for f, k, (p, q, r, s, t) in first[:12]:
        print(f"  {f}, {k}: a {p:08x} b {q:08x} c {r:08x}: the instruction {s:08x}, two steps {t:08x}")
    a.out.write_text(json.dumps({"n": N, "raw": keep}))
    if a.dry is None:
        print("\ncrashes saved:", vh.assert_no_crash("after", crashes)); vh.silence(); vh.disconnect()
    print("VERDICT:", "NOT the same" + (": as many as rounding once makes" if all(d == once for _, d, once in total.values()) else "") if any(d for _, d, _ in total.values())
          else "the test is not good: see above" if bad or plant != 16 or len(total) != 4 or not all(once for _, _, once in total.values())
          else "the same bits on every triple: it rounds twice, as a multiply and an add")


main()
