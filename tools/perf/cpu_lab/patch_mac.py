"""patch_mac.py TREE: a private dev build with a self-test of the CPU's multiply-add, `rA += rB * rC (f)` and `rA -= rB * rC (f)`, against a multiply
and then an add (never committed): does it round once or twice? It runs only when asked over USB MIDI (the development profile's SysEx, part 41), never by
itself; mac_read.py asks, and works out on the Mac what each kind of chip would answer (GEN is compiled there too).
  KIND=mac ./pkg.sh TREE OUT && mac_read.py OUT.json --pkg OUT.fwsc     (under a minute, silent)"""
import sys
from pathlib import Path

N, KINDS = 4096, ["mixed", "cancelling", "halves", "tiny", "zeros and ends", "as in the sound", "near the top"]
GEN = r"""
/* the triples (a, b, c) of a question: whole numbers all the way but for one product, so the Mac makes the same ones */
typedef union { float f; uint32_t u; } mt_t;
static uint32_t mt_s;
static uint32_t mt_r(uint32_t n) { mt_s ^= mt_s << 13; mt_s ^= mt_s >> 17; mt_s ^= mt_s << 5; return (mt_s >> 7) % n; }
static uint32_t mt_f(int32_t e) { mt_s ^= mt_s << 13; mt_s ^= mt_s >> 17; mt_s ^= mt_s << 5; return (mt_s & 0x807FFFFFu) | (uint32_t)(e < 0 ? 0 : e > 254 ? 254 : e) << 23; }
static const uint32_t mt_end[16] = {0u, 0x80000000u, 0x3F800000u, 0xBF800000u, 0x00800000u, 0x80800000u, 1u, 0x80000001u, 0x7F7FFFFFu, 0xFF7FFFFFu,
    0x3F000000u, 0x40000000u, 0x40400000u, 0x3EAAAAABu, 0x007FFFFFu, 0x3F7FFFFFu};
/* kind, minus: the subtracting form (what cancels has the product's own sign), i: the triple's number in the question */
static void mt_make(uint32_t kind, uint32_t minus, uint32_t i, uint32_t *a, uint32_t *b, uint32_t *c)
{
    int32_t e, p;
    mt_t x, y, z;
    switch (kind) {
    case 0:                                      /* any normal numbers, the sum's two sides up to 27 bits apart */
    case 1:                                      /* the sum all but nothing: the product turned round, and up to 2 of its last places off */
        e = 64 + (int32_t)mt_r(126u); p = 64 + (int32_t)mt_r(126u);
        x.u = mt_f(e); y.u = mt_f(p);
        e += p - 127 + (int32_t)mt_r(55u) - 27;
        z.u = mt_f(e < 1 ? 1 : e);
        if (kind) { z.f = x.f * y.f; z.u = (z.u ^ (minus ? 0u : 0x80000000u)) + mt_r(5u) - 2u; }
        break;
    case 2:                                      /* whole numbers: products of up to 25 bits, half a last place over; all of it times 2^e */
        x.f = (float)(int32_t)(2u * mt_r(4096u) + 1u); y.f = (float)(int32_t)(2u * mt_r(2048u) + 1u); z.f = (float)(int32_t)(1u + mt_r(8191u));
        e = (int32_t)mt_r(41u) - 20;
        x.u += (uint32_t)e << 23; z.u += (uint32_t)e << 23;
        x.u ^= mt_r(2u) << 31; z.u ^= mt_r(2u) << 31;
        break;
    case 3:                                      /* products at the bottom of the range and below it, some of b below it too */
        e = 30 + (int32_t)mt_r(40u);
        y.u = mt_f(127 - e + (int32_t)mt_r(50u) - 30); x.u = mt_f(mt_r(8u) ? e : 0); z.u = mt_f((int32_t)mt_r(24u));
        break;
    case 4:                                      /* every three of 16: zeros of both signs, 1, the smallest, the largest .. */
        z.u = mt_end[i & 15u]; x.u = mt_end[i >> 4 & 15u]; y.u = mt_end[i >> 8 & 15u];
        break;
    case 5:                                      /* below 1, down to 2^-20 */
        x.u = mt_f(107 + (int32_t)mt_r(20u)); y.u = mt_f(107 + (int32_t)mt_r(20u)); z.u = mt_f(107 + (int32_t)mt_r(21u));
        break;
    default:                                     /* at the top of the range and past it */
        e = 180 + (int32_t)mt_r(70u);
        x.u = mt_f(e); y.u = mt_f(127 - e + 245 + (int32_t)mt_r(16u)); z.u = mt_f(240 + (int32_t)mt_r(15u));
    }
    *a = z.u; *b = x.u; *c = y.u;
}
#define MT_SEED(q) (((q) + 1u) * 2654435761u | 1u)
#define MT_HASH(h, r) (((h) ^ (r)) * 16777619u)
#define MT_PLANT(i) (((i) & 63u) == 13u)         /* (planted: these products' last bit turned over before the add) */
"""
FORMS = {"mt_ma": ["r0 += r1 * r2 (f)"], "mt_ms": ["r0 -= r1 * r2 (f)"], "mt_sa": ["r1 = r1 * r2 (f)", "r0 = r0 + r1 (f)"],
         "mt_ss": ["r1 = r1 * r2 (f)", "r0 = r0 - r1 (f)"],                   # (as the compiler writes them; and with r3's bits turned in the product)
         "mt_pa": ["r1 = r1 * r2 (f)", "r1 = r1 ^ r3", "r0 = r0 + r1 (f)"], "mt_ps": ["r1 = r1 * r2 (f)", "r1 = r1 ^ r3", "r0 = r0 - r1 (f)"]}


def helpers():
    s = ["", "typedef uint32_t mt_fn(uint32_t a, uint32_t b, uint32_t c, uint32_t turn);"]
    for name, body in FORMS.items():
        a = [f'.section .text.{name},"ax",@progbits', ".p2align 2", f".globl {name}", f".type {name},@function", f"{name}:", *body, "rts", f".size {name}, .-{name}", ".text"]
        s += ["__asm__(" + "\n        ".join(f'"{x}\\n"'.replace('"ax"', '\\"ax\\"') for x in a) + ");", f"extern mt_fn {name};"]
    return "\n".join(s) + "\n"


SOURCE = "#ifndef PLAT_HOST\n" + GEN + r"""
static uint32_t mt_v[48];
/* arg: kind (3 bits), 8: the subtracting form, 16: planted, the question's number from bit 8. mt_v: how many, how many differ, how many of these are a zero's
   sign alone, the multiply-add's results as one number, the two steps', then the first 8 that differ: a, b, c, the one, the other */
static void mt_job(uint32_t arg)
{
    const uint32_t kind = arg & 7u, minus = arg >> 3 & 1u, plant = arg >> 4 & 1u;
    mt_fn *const one = minus ? mt_ms : mt_ma, *const two = plant ? minus ? mt_ps : mt_pa : minus ? mt_ss : mt_sa;
    uint32_t i, a, b, c, x, y, d = 0, z = 0, h = 2166136261u, g = h, *o = mt_v + 5;
    mt_s = MT_SEED(arg >> 8);
    for (i = 0; i < 40u; i++) o[i] = 0;
    for (i = 0; i < """ + str(N) + r"""u; i++) {
        mt_make(kind, minus, i, &a, &b, &c);
        x = one(a, b, c, 0u);
        y = two(a, b, c, MT_PLANT(i) ? 1u : 0u);
        h = MT_HASH(h, x);
        g = MT_HASH(g, y);
        if (x != y) {
            if (d < 8u) o[0] = a, o[1] = b, o[2] = c, o[3] = x, o[4] = y, o += 5;
            d++;
            z += !((x | y) << 1);
        }
    }
    mt_v[0] = i; mt_v[1] = d; mt_v[2] = z; mt_v[3] = h; mt_v[4] = g;
    plat_cpu2_sync();
}
/* x: as mt_job's arg, and 32: on the second core. -> 0: mt_v has it, 1: the second core is busy or off, 2: it failed */
static __attribute__((noinline)) uint32_t mt_ask(uint32_t x)
{
    uint32_t f, r = 0;
    if ((x & 7u) >= """ + str(len(KINDS)) + r"""u) return 3u;
    if (x & 32u) {
        f = plat_lock();
        r = plat_cpu2_busy() || !plat_cpu2_run(mt_job, x & ~32u) ? 1u : plat_cpu2_wait() ? 2u : 0u;
        plat_unlock(f);
        plat_cpu2_sync();
    } else
        mt_job(x);
    return r;
}
#endif
"""

if __name__ == "__main__":
    p = Path(sys.argv[1]) / "app/samples.c"
    s = p.read_text()
    a, b = "static void rp_start(uint32_t cmd)\n", "        rp_byte(part);\n        rp_byte(nv);\n"
    assert s.count(a) == 1 and s.count(b) == 1, "app/samples.c has changed: look at patch_mac.py's two places"
    s = s.replace(b, """#ifndef PLAT_HOST
        else if (part == 41u) {
            const uint32_t x = na > 2u ? (uint32_t)a[1] | (uint32_t)a[2] << 7 : 0u;
            v[nv++] = mt_ask(x);
            if (!v[0]) for (i = 0; i < 48u; i++) v[nv++] = mt_v[i];
        }
#endif
""" + b)
    p.write_text(s.replace(a, SOURCE + a))
    h = Path(sys.argv[1]) / "base/bsp/chip/fm1_perf.h"
    h.write_text(h.read_text() + helpers())
