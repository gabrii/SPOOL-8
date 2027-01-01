"""patch_stalls.py TREE: a private build that counts, for each function of the audio, on each core: runs, cycles, cycles waiting
for code and for data, its callees' not included; the functions in RAM too (never committed).

Never let it into code that runs before .bss is cleared: a first version did (fm1_p33_or, called by fm1_cstart), took its
"on" flag from what the RAM held, wrote over memory, and the FM-1 did not start again until it was switched off and on.
So "on" is a magic word, and fm1_, boot_, lcd_ and usb_ functions are left out."""
import sys
from pathlib import Path
t = Path(sys.argv[1])
def rep(f, a, b, n=1):
    p = t / f; s = p.read_text(); assert s.count(a) == n, (f, a, s.count(a)); p.write_text(s.replace(a, b))
M = "base/device/main_fm1.c"
H = t / "base/bsp/chip/fm1_perf.h"
H.write_text(H.read_text() + """
#define HWP_N 512u
typedef struct { uint32_t fn, n, ck, ifs, rd; } hwp_t;
extern hwp_t hwp_tab[2][HWP_N]; extern volatile uint32_t hwp_on, hwp_blocks, hwp_live[2];
static inline uint32_t fm1_ps_r(uint32_t c, uint32_t o) { return *(volatile uint32_t *)((c ? 0x1EEF200u : 0x1EEE200u) + o); }
static inline void fm1_ps_c1_on(void)
{
    fm1_perf_stalls_enable(1);
    if (!(*(volatile uint32_t *)0x1EEF240u & 1u)) *(volatile uint32_t *)0x1EEF240u = 0xE7u; *(volatile uint32_t *)0x1EEF344u = *(volatile uint32_t *)0x1EEE344u;
}
static inline uint32_t fm1_ps_ck(void) { return FM1_C0_TL_CKCNTL; }
static inline uint32_t fm1_ps_if(void) { return FM1_C0_IF_UACNTL; }
static inline uint32_t fm1_ps_rd(void) { return FM1_C0_RD_UACNTL; }
static inline uint32_t fm1_ps_core(void) { uint32_t v; __asm__ volatile("%0 = cnum" : "=r"(v)); return v; }
""")
rep(M, "static void render_block(int32_t *o)                /* ALNK0: one half, measured */\n{\n", """
hwp_t hwp_tab[2][HWP_N]; volatile uint32_t hwp_on, hwp_blocks, hwp_live[2];
static uint16_t hwp_st[2][64]; static uint32_t hwp_d[2], hwp_l[2][3]; static volatile uint32_t hwp_busy;
void __cyg_profile_func_enter(void *fn, void *cs);
void __cyg_profile_func_exit(void *fn, void *cs);
void hwp_enter_r(void *fn, void *cs);
void hwp_exit_r(void *fn, void *cs);
#define HWP_I static inline __attribute__((always_inline)) void
HWP_I hwp_charge(uint32_t c)
{
    hwp_t *h = &hwp_tab[c][hwp_st[c][hwp_d[c]]];
    const uint32_t ck = fm1_ps_r(c, 24u) - hwp_l[c][0], ifs = fm1_ps_r(c, 0u) - hwp_l[c][1], rd = fm1_ps_r(c, 8u) - hwp_l[c][2];
    /* (the second core's counters give a wrong number now and then: two blocks' cycles is no stretch, left out and counted, row 511) */
    if ((ck | ifs | rd) >> 22) { hwp_tab[c][511].n++; return; }
    h->ck += ck; h->ifs += ifs; h->rd += rd;
}
HWP_I hwp_mark(uint32_t c) { hwp_l[c][1] = fm1_ps_r(c, 0u); hwp_l[c][2] = fm1_ps_r(c, 8u); hwp_l[c][0] = fm1_ps_r(c, 24u); }
HWP_I hwp_in(void *fn)
{
    uint32_t a = (uint32_t)fn, h, c = fm1_ps_core();
    if (hwp_live[c] != 0x5AFE1234u) return;
    if (!c) hwp_busy = 1;
    hwp_charge(c);
    for (h = 1u + (a >> 1) % 509u; hwp_tab[c][h].fn && hwp_tab[c][h].fn != a; h = h >= 510u ? 1u : h + 1u) ;
    hwp_tab[c][h].fn = a; hwp_tab[c][h].n++;
    if (hwp_d[c] < 63u) hwp_d[c]++;
    hwp_st[c][hwp_d[c]] = (uint16_t)h;
    hwp_mark(c);
    if (!c) hwp_busy = 0;
}
HWP_I hwp_out(void)
{
    uint32_t c = fm1_ps_core();
    if (hwp_live[c] != 0x5AFE1234u) return;
    if (!c) hwp_busy = 1;
    hwp_charge(c);
    if (hwp_d[c]) hwp_d[c]--;
    hwp_mark(c);
    if (!c) hwp_busy = 0;
}
__attribute__((noinline, used)) void __cyg_profile_func_enter(void *fn, void *cs) { (void)cs; hwp_in(fn); }
__attribute__((noinline, used)) void __cyg_profile_func_exit(void *fn, void *cs) { (void)cs; (void)fn; hwp_out(); }
__attribute__((noinline, used, section(".c1_text.dsp"))) void hwp_enter_r(void *fn, void *cs) { (void)cs; hwp_in(fn); }
__attribute__((noinline, used, section(".c1_text.dsp"))) void hwp_exit_r(void *fn, void *cs) { (void)cs; (void)fn; hwp_out(); }
static void render_block(int32_t *o)                /* ALNK0: one half, measured */
{
    if (hwp_on) { hwp_d[0] = 0; hwp_st[0][0] = 0; hwp_blocks++; hwp_mark(0); hwp_live[0] = 0x5AFE1234u; hwp_live[1] = 0x5AFE1234u; }
""")
rep(M, "    fm1b_dbg.in_audio = 0;\n}\n", """    if (hwp_live[0] == 0x5AFE1234u) hwp_charge(0);
    hwp_live[0] = 0;
    fm1b_dbg.in_audio = 0;
}
""")
rep(M, "void fm1_timer5_irq(void)\n{\n", """static void t5_body(void);
void fm1_timer5_irq(void)
{
    const uint32_t was = hwp_live[0];
    if (hwp_busy) hwp_live[0] = 0;
    __cyg_profile_func_enter((void *)fm1_timer5_irq, 0);
    t5_body();
    __cyg_profile_func_exit((void *)fm1_timer5_irq, 0);
    hwp_live[0] = was;
}
static __attribute__((noinline)) void t5_body(void)
{
""")
rep("app/samples.c", "        rp_byte(part);\n        rp_byte(nv);\n", """        else if (part >= 32u) {
            const uint32_t x = na > 2u ? (uint32_t)a[1] | (uint32_t)a[2] << 7 : 0u;
            if (part == 32u) for (i = 0; i < 50u; i++) v[nv++] = x * 50u + i < 2u * HWP_N * 5u ? ((uint32_t *)hwp_tab)[x * 50u + i] : 0u;
            if (part == 33u) v[nv++] = hwp_blocks;
            if (part == 34u) { hwp_on = 0; hwp_live[1] = 0; if (x) { for (i = 0; i < 2u * HWP_N * 5u; i++) ((uint32_t *)hwp_tab)[i] = 0;
                                                    hwp_blocks = 0; fm1_ps_c1_on(); hwp_on = 1; } v[nv++] = hwp_on; }
        }
        rp_byte(part);
        rp_byte(nv);
""")
rep("tools/size_fns.py", "    Path(dst).write_text(ir)\n    if unit:\n", "    Path(dst).write_text(hwp(ir, unit))\n    if unit:\n")
rep("tools/size_fns.py", "def main(src, dst, unit=None):\n", '''def hwp(ir, unit):
    """entry and exit calls in every function of the audio (after LLVM's inlining; those in RAM: their own, in RAM)"""
    if (unit or "").startswith("../"):
        return ir
    eng = None if unit else reachable(*ir_bodies(ir)) - {"fm1_timer5_irq", "t5_body", "render_block", "fm1_cpu1_main", "fm1_fault_c", "fm1_fatal_common", "plat_core"}
    groups = dict(re.findall(r"^attributes #(\\d+) = \\{ (.*) \\}$", ir, re.M))
    top, made, ram = max(map(int, groups)) + 1, {}, set()

    def f(m):
        n = IR_DEF.match(m[0]).group(1)
        if n.startswith(("__cyg", "hwp_", "fm1_ps_", "fl_", "llvm.", "boot_", "fm1_", "lcd_", "usb_", "sie_", "plat_lock", "plat_unlock", "plat_cycles", "plat_cpu2_stack")) or (eng is not None and n not in eng) or "alwaysinline" in groups.get((re.search(r" #(\\d+)", m[0]) or [0, ""])[1], ""):
            return m[0]
        if " section " in m[0]:
            if "c1_text" in m[0] or "app_ram" in m[0]:
                ram.add(n)
            return m[0]
        g = re.search(r" #(\\d+)", m[0])
        made.setdefault(g[1], top + len(made))
        return m[0][:g.start(1)] + str(made[g[1]]) + m[0][g.end(1):]
    ir = re.sub(r"^define [^\\n]* #\\d+[^\\n]*\\{$", f, ir, flags=re.M)
    for g, n in made.items():
        ir += f'\\nattributes #{n} = {{ "instrument-function-entry-inlined"="__cyg_profile_func_enter" "instrument-function-exit-inlined"="__cyg_profile_func_exit" {groups[g]} }}\\n'

    def r(m):
        n = IR_DEF.match(m[1]).group(1)
        if n not in ram:
            return m[0]
        b = m[2]
        if re.match(r"[\\w.\\"-]+:", b):
            i = b.index("\\n") + 1
        else:
            i = 0
        while re.match(r"\\s+%[\\w.]+ = alloca ", b[i:]):
            i = b.index("\\n", i) + 1
        b = b[:i] + f'  call void @hwp_enter_r(ptr @"{n}", ptr null)\\n' + re.sub(r"^  ret ", f'  call void @hwp_exit_r(ptr @"{n}", ptr null)\\n  ret ', b[i:], flags=re.M)
        return m[1] + "\\n" + b + "}"
    ir = re.sub(r"^(define [^\\n]*\\{)\\n(.*?)^\\}", r, ir, flags=re.M | re.S)
    if unit and ram:
        ir += "\\ndeclare void @hwp_enter_r(ptr, ptr)\\ndeclare void @hwp_exit_r(ptr, ptr)\\n"
    return ir


def main(src, dst, unit=None):
''')
