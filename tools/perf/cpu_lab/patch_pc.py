"""patch_pc.py TREE: a private build that samples both cores' PC at every 10 kHz tick (never committed)"""
import sys
from pathlib import Path
t = Path(sys.argv[1])
def rep(f, a, b, n=1):
    p = t / f; s = p.read_text(); assert s.count(a) == n, (f, a, s.count(a)); p.write_text(s.replace(a, b))
M = "base/device/main_fm1.c"
H = t / "base/bsp/chip/fm1_perf.h"
H.write_text(H.read_text() + """
#define FM1_PS_CNT 0x1EEE200u
#define FM1_PS_PC1 0x1EEF27Cu
#define FM1_PS_C1 0x1EEF240u
static inline uint32_t fm1_ps_raw(uint32_t a) { return *(volatile uint32_t *)a; }
#define PCS_N 6600u
extern uint32_t pcs_tab[PCS_N]; extern volatile uint32_t pcs_on, pcs_cnt[8], pcs_hw[16];
static inline __attribute__((always_inline)) void pcs_hit(uint32_t core, uint32_t pc)
{
    uint32_t k, h, i, e;
    if (pc - 0x02000000u < 0x80000u) k = (pc - 0x02000000u) >> 5;
    else if (pc - 0x01C00000u < 0x10000u) k = 0x4000u + ((pc - 0x01C00000u) >> 5);
    else { pcs_cnt[2 + core]++; return; }
    k |= core << 15;
    h = (((k * 40503u) & 0xFFFFu) * PCS_N) >> 16;
    for (i = 0; i < 64u; i++, h = h + 1u == PCS_N ? 0u : h + 1u) {
        e = pcs_tab[h];
        if (!e || e >> 16 == k) { pcs_tab[h] = k << 16 | ((e & 0xFFFFu) + ((e & 0xFFFFu) != 0xFFFFu)); pcs_cnt[core]++; return; }
    }
    pcs_cnt[4]++;
}
""")
rep(M, "static void render_block(int32_t *o)                /* ALNK0: one half, measured */\n{\n", """
uint32_t pcs_tab[PCS_N]; volatile uint32_t pcs_on, pcs_cnt[8], pcs_hw[16];
static uint32_t ps_h0[16];
static void render_block(int32_t *o)                /* ALNK0: one half, measured */
{
    uint32_t ps_i;
    if (pcs_on) for (ps_i = 0; ps_i < 16u; ps_i += 2u) ps_h0[ps_i] = fm1_ps_raw(FM1_PS_CNT + 4u * ps_i);
""")
rep(M, "    fm1b_dbg.in_audio = 0;\n}\n", """    fm1b_dbg.in_audio = 0;
    if (pcs_on) { pcs_cnt[5]++; for (ps_i = 0; ps_i < 16u; ps_i += 2u) pcs_hw[ps_i] += (fm1_ps_raw(FM1_PS_CNT + 4u * ps_i) - ps_h0[ps_i]) >> 6; }
}
""")
rep(M, "    uint32_t scan;\n    fm1_timer5_ack();\n", """    uint32_t scan;
    if (pcs_on) {
        const uint32_t c1 = fm1_ps_raw(FM1_PS_PC1);
        if (fm1b_dbg.in_audio) pcs_hit(0, fm1_reti());
        if (fm1_cpu1_on && fm1_cpu1_mb.request != fm1_cpu1_mb.complete) pcs_hit(1, c1); else pcs_cnt[6]++;
        pcs_cnt[7]++;
    }
    fm1_timer5_ack();
""")
rep("app/samples.c", "        rp_byte(part);\n        rp_byte(nv);\n", """        else if (part >= 32u) {
            const uint32_t x = na > 2u ? (uint32_t)a[1] | (uint32_t)a[2] << 7 : 0u;
            if (part == 32u) for (i = 0; i < 50u; i++) v[nv++] = x * 50u + i < PCS_N ? pcs_tab[x * 50u + i] : 0u;
            if (part == 33u) { for (i = 0; i < 8u; i++) v[nv++] = pcs_cnt[i]; for (i = 0; i < 16u; i++) v[nv++] = pcs_hw[i]; }
            if (part == 34u) { pcs_on = 0; if (x) { for (i = 0; i < PCS_N; i++) pcs_tab[i] = 0; for (i = 0; i < 8u; i++) pcs_cnt[i] = 0;
                                                   for (i = 0; i < 16u; i++) pcs_hw[i] = 0; fm1_perf_stalls_enable(1); pcs_on = 1; } v[nv++] = pcs_on; }
            if (part == 35u) for (i = 0; i < 16u; i++) v[nv++] = fm1_ps_raw((x ? FM1_PS_C1 : FM1_PS_CNT) + 4u * i);
        }
        rp_byte(part);
        rp_byte(nv);
""")
