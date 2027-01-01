"""patch_rep.py TREE: a private dev build with a self-test of the CPU's `rep rN { }` loop (never committed). It runs only when asked over
USB MIDI (the development profile's SysEx, part 40), never by itself; rep_read.py asks and prints the tables.
  KIND=rep ./pkg.sh TREE OUT && rep_read.py OUT.json OUT.elf --pkg OUT.fwsc     (two minutes, silent). For both: REPSET=2 takes the second set of
  bodies (division, bytes, half words, minimum and maximum, a bit cleared in memory), ROUND=0 the bare `rep`, without the jump behind it
The form tried is what tools/loops.py writes for a count that may be above 31 (FM-1, 2026-12-31: the CPU makes n turns up to 31, else
(n mod 32) + 1, and leaves in rN what is left):      top: rep rN { BODY }      if (rN != 0) goto top
A case: a body, where it starts within its 64-byte line, from the flash or from RAM, on either core, interrupts on or off (core 0). For each
count: the turns it made, what it left in rN, its cycles, and whether every register and all it wrote match the same body with a branch back.
CASES is imported by rep_read.py."""
import os
import struct
import sys
from pathlib import Path

COUNTS = [0, 1, 2, 7, 8, 15, 16, 31, 32, 33, 63, 64, 65, 128, 255, 256]
ROUND = os.environ.get("ROUND", "1") == "1"
ROW = 24                                             # counts a question, when all of 0 to 287 are asked for
WORDS = 300                                          # rt_out: what a body may write (the largest count and some)
F = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]
adds = lambda n: [f"r{4 + i % 4} += 1" for i in range(n)]
# name: (body, bytes, r4..r9 at the start, turns from "adds" (r4..r7 summed, so many a turn) or "out" (words r3 went on) or "r4", rt_out filled with the input)
B = {
    "2 B: 1 add": (adds(1), 2, [0] * 6, "adds", 0),
    "4 B: 2 adds": (adds(2), 4, [0] * 6, "adds", 0),
    "6 B: 3 adds": (adds(3), 6, [0] * 6, "adds", 0),
    "16 B: 8 adds": (adds(8), 16, [0] * 6, "adds", 0),
    "30 B: 15 adds": (adds(15), 30, [0] * 6, "adds", 0),
    "32 B: 16 adds": (adds(16), 32, [0] * 6, "adds", 0),
    "10 B: 2 float": (["r5 = r5 * r6 (f)", "r5 = r5 + r7 (f)", "r4 += 1"], 10, [0, F(1.0), F(0.97), F(0.013), 0, 0], "r4", 0),
    "30 B: 7 float": (["r5 = r5 * r6 (f)", "r5 = r5 + r7 (f)", "r8 = r8 * r6 (f)", "r8 = r8 - r5 (f)", "r9 = r9 + r8 (f)", "r9 = r9 * r6 (f)",
                       "r5 = r5 + r9 (f)", "r4 += 1"], 30, [0, F(1.0), F(0.71), F(0.013), F(0.3), F(0.2)], "r4", 0),
    "4 B: load++ store++": (["r5 = [r2++=4]", "[r3++=4] = r5"], 4, [0] * 6, "out", 0),
    "10 B: load++ sum store++": (["r5 = [r2++=4]", "r7 = [r3+0]", "r5 = r5 + r7 (f)", "[r3++=4] = r5"], 10, [0] * 6, "out", 1),
    "14 B: # in the middle": (["r5 = [r2++=4]", "r5 = r6 * r5 (f)  #", "r7 = [r3+0]", "r5 = r7 + r5 (f)", "[r3++=4] = r5"], 14,
                              [0, 0, F(0.37), 0, 0, 0], "out", 1),
    "8 B: # last": (["r5 = [r2++=4]", "r6 = r6 * r7 (f)  #", "[r3++=4] = r5"], 8, [0, 0, F(1.0), F(0.97), 0, 0], "out", 0),
    "32 B: knit's high-pass": (["r9 = r4 * r8 (f)  #", "r7 = [r3+0]", "r7 = r7 - r5 (f)", "r7 = r7 + r9 (f)", "r9 = r6 * r7 (f)", "r4 = r4 + r9 (f)",
                                "r9 = r6 * r4 (f)", "r5 = r5 + r9 (f)", "[r3++=4] = r7"], 32, [F(0.0), F(0.0), F(0.05), 0, F(-1.4), 0], "out", 1),
}
# (body, the offset of the body's first byte in its 64-byte line; the `rep` is the 2 bytes before it. In the flash: or 32 from there)
CASES = [("2 B: 1 add", 0), ("2 B: 1 add", 2), ("4 B: 2 adds", 0), ("4 B: 2 adds", 62), ("6 B: 3 adds", 2), ("16 B: 8 adds", 0), ("16 B: 8 adds", 2),
         ("16 B: 8 adds", 56), ("30 B: 15 adds", 0), ("30 B: 15 adds", 50), ("32 B: 16 adds", 0), ("32 B: 16 adds", 2), ("32 B: 16 adds", 48),
         ("10 B: 2 float", 0), ("30 B: 7 float", 2), ("30 B: 7 float", 48), ("4 B: load++ store++", 0), ("4 B: load++ store++", 62),
         ("10 B: load++ sum store++", 40), ("14 B: # in the middle", 0), ("14 B: # in the middle", 6), ("14 B: # in the middle", 56),
         ("8 B: # last", 0), ("8 B: # last", 58), ("32 B: knit's high-pass", 0), ("32 B: knit's high-pass", 50),
         ("2 B: 1 add", 0, "row"), ("10 B: 2 float", 2, "row"), ("14 B: # in the middle", 8, "row"), ("8 B: # last", 0, "row"),
         ("16 B: 8 adds", 0, "number"), ("14 B: # in the middle", 0, "number")]
if os.environ.get("REPSET") == "2":                  # the kinds of instruction the app's loops have besides (organ_bars, lparam_midi, cs_rings, spu_top, cn_bell ..)
    B = {
        "18 B: byte / 20 (float)": (["r5 = b[r2++=1] (u)", "r5 = utof(r5)", "r6 = 1101004800", "r5 = r5 / r6 (f)", "[r3++=4] = r5"], 18, [0] * 6, "out", 0),
        "8 B: float / float": (["r5 = [r3+0]", "r5 = r5 / r6 (f)", "[r3++=4] = r5"], 8, [0, 0, F(0.37), 0, 0, 0], "out", 1),
        "22 B: byte / 120 (u)": (["r5 = b[r2++=1] (u)", "r6 = 120", "r6 = r5 / r6 (u)", "r6 = r6 * 0x78", "r5 = r5 - r6", "r6 = -256", "r5 |= r6",
                                  "[r3++=4] = r5"], 22, [0] * 6, "out", 0),
        "26 B: / 32 (s), a bit": (["r5 = r4.l (s)", "r6 = 32", "r5 = r5 / r6 (s)", "r5 = r5.l (s)", "r5 = r5 << 2", "r5 += r3", "r6 = r4 & 0x1F",
                                   "[r5+0] &= ~(1 << r6)", "r4 = r4 + 1"], 26, [0] * 6, "r4", 1),
        "4 B: byte copy": (["r5 = b[r2++=1] (u)", "b[r3++=1] = r5"], 4, [0] * 6, "out1", 0),
        "2 B: byte store": (["b[r3++=1] = r5"], 2, [0, 0x5A, 0, 0, 0, 0], "out1", 0),
        "2 B: half store": (["h[r3++=2] = r5"], 2, [0, 0x5AA5, 0, 0, 0, 0], "out2", 0),
        "6 B: half, umax": (["r5 = h[r2++=2] (u)", "r9 = umax(r9, r5)"], 6, [0] * 6, "in2", 0),
        "half [r2+r4<<1], or": (["r5 = h[r2+r4<<1] (s)", "r9 = r9 | r5", "r4 += 1"], 0, [0] * 6, "r4", 0),
        "fmax fmin": (["r5 = [r2++=4]", "r5 = fmax(r5, r6)", "r5 = fmin(r5, r7)", "r5 = r5 + r5 (f)", "[r3++=4] = r5"], 0,
                      [0, 0, F(-0.4), F(0.5), 0, 0], "out", 0),
        "byte (s), shifts": (["r5 = b[r2++=1] (s)", "r5 = r5 << 11", "r5 = r5 + 1024", "r6 = r5 >> 3", "r9 = r9 + r6", "[r3++=4] = r5"], 0, [0] * 6, "out", 0),
    }
    CASES = [(b, o) for b in B for o in ((0, 2, 56) if "/" in b else (0, 50))] + [("8 B: float / float", 0, "row"), ("4 B: byte copy", 2, "row")]
assert len(CASES) <= 32
NUMBERS = 1, 2, 16, 31, 32                           # "number": `rep 32 {` for these counts, the count in the code (any other: the branch loop)
ROWS = 3, 5, 4                                       # "row": `rep` straight after `rep`: 3 turns, 5 turns, the loop asked for, 4 turns
more = lambda k: sum(ROWS) if CASES[k][2:] == ("row",) else 0      # turns besides those asked for


def fn(name, section, off, body, rep, form=""):
    """void name(uint32_t n, uint32_t *o, const float *in, float *out): r4..r9 from o[3..8], the loop n times, then r0, r2..r9 into o[0..8]"""
    al = 5 if section == ".text" else 6              # (64 would move the image's start: there the place is known to 32 only, and read from the ELF)
    a = [f'.section {section}.{name},"ax",@progbits', f".p2align {al}", f".globl {name}", f".type {name},@function", f"{name}:",
         "[--sp] = {r13-r4}", *(f"r{r} = [r1+{4 * (r - 1)}]" for r in range(4, 10)), *(f"r{r} = {v}" for r, v in zip((10, 12, 13), ROWS)), f"goto .L{name}_go", f".p2align {al}",
         f".space {(off - 2) % (1 << al)}, 0", f".L{name}_go:"]
    def branch(r, k):
        return [f"if ({r} == 0) goto .L{name}_out{k}", f".L{name}_top{k}:", *body, f"if (--{r} != 0) goto .L{name}_top{k}", f".L{name}_out{k}:"]
    if form == "row":
        for k, r in enumerate(("r10", "r12", "r0", "r13")):
            a += [f".L{name}_t{k}:", f"rep {r} {{", *body, "}"] + ([f"if ({r} != 0) goto .L{name}_t{k}"] if r == "r0" else []) if rep else branch(r, k)
    elif form == "number" and rep:
        for n in NUMBERS:
            a += [f"if (r0 != {n}) goto .L{name}_n{n}", f"rep {n} {{", *body, "}", "r0 = 0", f"goto .L{name}_out9", f".L{name}_n{n}:"]
        a += branch("r0", 0) + [f".L{name}_out9:"]
    elif rep:
        a += [f".L{name}_top:", "rep r0 {", *body, "}"] + ([f"if (r0 != 0) goto .L{name}_top"] if ROUND else [])
    else:
        a += branch("r0", 0)
    a += ["[r1+0] = r0", *(f"[r1+{4 * (r - 1)}] = r{r}" for r in range(2, 10)), "{r13-r4} = [sp++]", "rts", f".size {name}, .-{name}"]
    return a


def helpers():
    """the loops themselves: assembly, so in the BSP (base/tools/build.py's check), beside patch_pc.py's"""
    s = ["", "typedef void rt_fn(uint32_t n, uint32_t *o, const float *in, float *out);"]
    for k, (b, off, *form) in enumerate(CASES):
        body = B[b][0]
        lines = fn(f"rt_f{k}", ".text", off, body, 1, *form) + fn(f"rt_r{k}", ".app_ram", off, body, 1, *form) + fn(f"rt_b{k}", ".text", off, body, 0, *form)
        s.append("__asm__(" + "\n        ".join('"' + x.replace('"', '\\"') + '\\n"' for x in [*lines, ".text"]) + ");")
        s.append(f"extern rt_fn rt_f{k}, rt_r{k}, rt_b{k};")
    return "\n".join(s) + "\n"


def source():
    s, n = ["#ifndef PLAT_HOST"], len(CASES)
    for t in "frb":
        s.append(f"static rt_fn *const rt_{t}[{n}] = {{{', '.join(f'rt_{t}{k}' for k in range(n))}}};")
    s.append("static const uint32_t rt_init[%d][6] = {%s};" % (n, ", ".join("{" + ", ".join(f"{x:#x}u" for x in B[b][2]) + "}" for b, *_ in CASES)))
    how = {"adds": 0, "r4": 1, "out": 2, "out1": 3, "out2": 4, "in2": 5}
    s.append("static const uint8_t rt_how[%d] = {%s}, rt_same[%d] = {%s};" % (n, ", ".join(str(how[B[b][3]]) for b, *_ in CASES), n,
                                                                              ", ".join(str(B[b][4]) for b, *_ in CASES)))
    s.append("static const uint16_t rt_count[16] = {%s};" % ", ".join(map(str, COUNTS)))
    x, row = 12345, []
    for _ in range(WORDS):
        x = (x * 1103515245 + 12345) & 0x7FFFFFFF
        row.append(f"{(x >> 8) / 4194304.0 - 1.0:.6f}f")
    s.append(f"#define RT_WORDS {WORDS}u\n#define RT_ROW {ROW}u")
    s.append("static const uint8_t rt_more[%d] = {%s};" % (n, ", ".join(str(more(k)) for k in range(n))))
    s.append("static const uint8_t rt_per[%d] = {%s};" % (n, ", ".join(str(len(B[b][0]) if B[b][3] == "adds" else 1) for b, *_ in CASES)))
    s.append("static const float rt_in[RT_WORDS] = {" + ", ".join(row) + "};")
    s.append(r"""
static float rt_out[RT_WORDS];
static uint32_t rt_v[48];
/* fn, n turns asked for: o its registers after it, h what it wrote; -> its cycles */
static __attribute__((noinline)) uint32_t rt_go(rt_fn *fn, uint32_t k, uint32_t n, uint32_t *o, uint32_t *h)
{
    uint32_t i, t, g = 0;
    fm_bits_t b;
    for (i = 0; i < 6u; i++) o[3u + i] = rt_init[k][i];
    for (i = 0; i < RT_WORDS; i++) rt_out[i] = rt_same[k] ? rt_in[RT_WORDS - 1u - i] : -7.0f;
    plat_cpu2_sync();
    t = plat_cycles();
    fn(n, o, rt_in, rt_out);
    t = plat_cycles() - t;
    for (i = 0; i < RT_WORDS; i++) b.f = rt_out[i], g = (g << 5 | g >> 27) ^ b.u;
    *h = g;
    return t;
}
static uint32_t rt_turns(uint32_t k, const uint32_t *o)
{
    return rt_how[k] == 0u ? o[3] + o[4] + o[5] + o[6] : rt_how[k] == 1u ? o[3] : rt_how[k] == 5u ? (o[1] - (uint32_t)(uintptr_t)rt_in) / 2u : (o[2] - (uint32_t)(uintptr_t)rt_out) / (rt_how[k] == 2u ? 4u : rt_how[k] - 2u);
}
/* arg: the case (5 bits), from RAM (32), 256 and on: RT_ROW counts in a row, from RT_ROW times (arg >> 8) - RT_ROW: turns (13 bits), a register
   differs, what it wrote differs, the branch loop's own turns are wrong, and rN (16 bits) */
static void rt_job(uint32_t arg)
{
    const uint32_t k = arg & 31u, row = arg >> 8;
    uint32_t i, o[9], q[9], h, g, t, u, j, bad;
    rt_fn *const f = arg & 32u ? rt_r[k] : rt_f[k];
    if (row) {
        for (i = 0; i < RT_ROW; i++) {
            const uint32_t n = RT_ROW * (row - 1u) + i;
            (void)rt_go(f, k, n, o, &h);
            (void)rt_go(rt_b[k], k, n, q, &g);
            for (bad = 0, j = 1; j < 9u; j++) bad |= o[j] != q[j];
            rt_v[i] = (rt_turns(k, o) & 0x1FFFu) | (bad ? 0x2000u : 0u) | (h != g ? 0x4000u : 0u) | (rt_turns(k, q) != (n + rt_more[k]) * rt_per[k] ? 0x8000u : 0u) | o[0] << 16;
        }
        plat_cpu2_sync();
        return;
    }
    for (i = 0; i < 16u; i++) {
        t = rt_go(f, k, rt_count[i], o, &h);
        u = rt_go(rt_b[k], k, rt_count[i], q, &g);
        for (bad = 0, j = 1; j < 9u; j++) bad |= o[j] != q[j];
        rt_v[3u * i] = (rt_turns(k, o) & 0xFFFFu) | (bad ? 1u << 16 : 0u) | (h != g ? 2u << 16 : 0u) | (rt_turns(k, q) & 0x1FFFu) << 18;
        rt_v[3u * i + 1u] = o[0];
        rt_v[3u * i + 2u] = (t & 0xFFFFu) | u << 16;
    }
    plat_cpu2_sync();
}
/* x: as rt_job's arg, and 64: on the second core, 128: the interrupts off. -> 0: rt_v has it, 1: the second core is busy or off, 2: it failed */
static __attribute__((noinline)) uint32_t rt_ask(uint32_t x)
{
    const uint32_t arg = x & ~192u;
    uint32_t f, r = 0;
    if ((x & 31u) >= sizeof rt_how) return 3u;
    if (x & 64u) {
        f = plat_lock();
        r = plat_cpu2_busy() || !plat_cpu2_run(rt_job, arg) ? 1u : plat_cpu2_wait() ? 2u : 0u;
        plat_unlock(f);
        plat_cpu2_sync();
    } else if (x & 128u) {
        f = plat_lock();
        rt_job(arg);
        plat_unlock(f);
    } else
        rt_job(arg);
    return r;
}
#endif
""")
    return "\n".join(s)


if __name__ == "__main__":
    p = Path(sys.argv[1]) / "app/samples.c"
    s = p.read_text()
    a, b = "static void rp_start(uint32_t cmd)\n", "        rp_byte(part);\n        rp_byte(nv);\n"
    assert s.count(a) == 1 and s.count(b) == 1, "app/samples.c has changed: look at patch_rep.py's two places"
    s = s.replace(b, """#ifndef PLAT_HOST
        else if (part == 40u) {
            const uint32_t x = na > 2u ? (uint32_t)a[1] | (uint32_t)a[2] << 7 : 0u;
            v[nv++] = rt_ask(x);
            if (!v[0]) for (i = 0; i < 48u; i++) v[nv++] = rt_v[i];
        }
#endif
""" + b)
    p.write_text(s.replace(a, source() + a))
    h = Path(sys.argv[1]) / "base/bsp/chip/fm1_perf.h"
    h.write_text(h.read_text() + helpers())
