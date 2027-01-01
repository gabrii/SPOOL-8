/* SPDX-License-Identifier: MPL-2.0 */
/* one tree's sample.c with random user banks (voices_fuzz.c) */
#include "sample.c"
#include <stdlib.h>
#include <string.h>
/* a user bank of 8 entries made from the factory rows; k: which bank (0 none) */
__attribute__((visibility("default"))) void acc_bank(int k)
{
    static uint32_t ckb[8][8192]; static int made;
    if (!fact_ready) fact_init();
    uint32_t r = (uint32_t)k * 2654435761u + 77u;
    user_n = vis_n = 0;
    if (!k) { smp_gen++; return; }
    (void)made;
    for (int j = 0; j < 8; j++) {
        r = r * 1664525u + 1013904223u;
        const smp_t *f = &fact[(r >> 16) % 3 ? SMP_BREAK + (r >> 20) % 4 : (r >> 20) % SMP_NFACT];
        smp_t *u = &user[j]; if (!f->n) f = &fact[0];
        *u = *f; uint32_t n = f->n;
        if ((r >> 24) & 1) n = n / 2 + (r >> 25) % (n / 2);
        if (n > 4000000u) n = 4000000u;
        u->n = n; u->split = (r >> 5) & 1 ? (n / 2) & ~1u : n; u->adp2 = f->adp + (u->split >> 1);
        uint32_t nck = n / SMP_BLK + 1; if (nck > 8000) nck = 8000, u->n = n = 8000u * SMP_BLK - 1, u->split = n;
        uint32_t *c = ckb[j] + 64; memcpy(c, f->ck, 4 * (n / SMP_BLK + 1)); u->ck = c;
        u->ncut = 0; r = r * 1664525u + 1013904223u;
        if ((r >> 13) % 3) { int nc = 2 + (r >> 17) % 15; uint8_t *p = (uint8_t *)smp_cuts(c, (uint32_t)nc); uint32_t at = 0; for (int i = 0; i < nc; i++) { p[2 * i] = (uint8_t)at; p[2 * i + 1] = (uint8_t)(at >> 8); r = r * 1664525u + 1013904223u; at += 1200 + (r >> 16) % (65536u / (uint32_t)nc - 1300u > 60000u ? 100 : 65536u / (uint32_t)nc - 1300u); } u->ncut = (unsigned)nc; }
        r = r * 1664525u + 1013904223u;
        u->ls = u->le = 0; if ((r >> 9) & 1) { u->ls = (r >> 10) % (n / 2); u->le = u->ls + 600 + (r >> 12) % (n / 2 - 700); }
        r = r * 1664525u + 1013904223u; u->rate = (uint16_t)(((r >> 8) & 3) ? f->rate : 8000 + (r >> 10) % 40000); u->root = (uint8_t)((r >> 5) & 1 ? f->root : 36 + (r >> 20) % 40); u->bars = (uint8_t)((r >> 7) & 1 ? (r >> 27) % 9 : f->bars);
        vis[j] = (uint8_t)j;
    }
    __asm__ volatile("" ::: "memory");
    user_n = vis_n = 8; smp_gen++;
}
__attribute__((visibility("default"))) int acc_mkcuts(int smp, uint32_t r, uint8_t *v)
{
    const smp_t *s = smp_get(smp); if (!s) return 0;
    int nc = 2 + (r >> 17) % 31; uint32_t at = 0, w = 65536u / (uint32_t)nc; memset(v, 0xFF, 64);
    v[0] = (uint8_t)nc; v[1] = smp_check(s);
    for (int i = 1; i < nc; i++) { r = r * 1664525u + 1013904223u; at = (uint32_t)i * w + (r >> 16) % (w / 2); v[2 * i] = (uint8_t)at; v[2 * i + 1] = (uint8_t)(at >> 8); }
    return smp_from(s, v);
}
