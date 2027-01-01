/* SPDX-License-Identifier: MPL-2.0 */
/* the SD Card build's sample.c with a made-up card (voices_fuzz.c) */
#define CS_NSLOT 120
#include "sample.c"
#include <stdlib.h>
#include <string.h>
#include "synth.h"
const cs_mips_t *cse_mips_of[256]; void cse_miss(const cs_ent_t *e, uint32_t a) { (void)e; (void)a; }
int smp_card_loading(int i) { (void)i; return 0; } const char *ms_inst_name(int v) { (void)v; return "-"; }
#define NE 20
static uint8_t emem[NE][CS_ENT_HEAD + 4 * 24000] __attribute__((aligned(4096)));
static uint32_t RR; static uint32_t q(void) { RR = RR * 1664525u + 1013904223u; return RR >> 12; }
static cs_ent_t *mk(int i)
{
    cs_ent_t *e = (cs_ent_t *)(void *)emem[i]; int16_t *h = (int16_t *)(void *)(emem[i] + CS_ENT_HEAD);
    memset(e, 0, CS_ENT_HEAD); uint32_t fr = 1500 + q() % 22000; int ch = 1 + (q() % 3 == 0);
    e->dead = 0xFFFFFFFFu; e->magic = 1; e->seq = q(); e->root = (uint8_t)(48 + q() % 24); e->head_n = q() % 4 ? fr : fr / 2;
    e->src.frames = fr; e->src.data = 44; e->src.rate = q() % 2 ? 44100 : 22050 + q() % 20000; e->src.ch = (uint8_t)ch; e->src.fmt = CS_S16; e->src.bpf = (uint8_t)(2 * ch); e->src.nrun = 1; e->src.run[0].n = 1000;
    e->src.le = CS_NO_LOOP; if (q() & 1) { e->src.ls = q() % (fr / 2); e->src.le = e->src.ls + 700 + q() % (fr / 2 - 702); }
    if (q() & 1) { int nc = 2 + q() % 15; e->src.ncut = (uint8_t)nc; for (int k = 1; k < nc; k++) { uint32_t a = (uint32_t)k * (65536u / (uint32_t)nc) + q() % 400; e->src.cut[2 * k] = (uint8_t)a; e->src.cut[2 * k + 1] = (uint8_t)(a >> 8); } }
    uint32_t ph = 0, d = (200 + q() % 3000) << 14; for (uint32_t j = 0; j < fr * (uint32_t)ch; j++) { ph += d; h[j] = (int16_t)((int32_t)(ph ^ (ph << 1)) >> 17); }
    return e;
}
extern void synth_cs_rings_new(synth_t *);
extern cs_stream_t smp_cs[];
static uint32_t PQ = 1; static uint32_t pq(void) { PQ = PQ * 1664525u + 1013904223u; return PQ >> 12; }
__attribute__((visibility("default"))) uint32_t acc_pumped; 
static void pump1(cs_stream_t *st)
{
    const cs_src_t *s = st->src; if (!s || !st->ring || !st->cap || s->fmt != CS_S16) return;
    const int16_t *f = (const int16_t *)(const void *)((const uint8_t *)s - __builtin_offsetof(cs_ent_t, src) + CS_ENT_HEAD);
    uint32_t hi = st->hi, rd = st->rd;
    if (st->p_gen != st->gen || st->p_at != hi || rd > hi) {
        uint32_t at = hi > rd ? hi : rd, h = st->h0 + st->head_n < cs_way_end(st) ? st->h0 + st->head_n : cs_way_end(st);
        if (at >= st->h0 && at < h && (st->le == CS_NO_LOOP || h <= st->le)) at = h;
        st->hi = hi = at; st->p_gen = st->gen; 
    }
    uint32_t end = cs_way_end(st), n = 200 + pq() % 2500, lim = (rd < hi ? rd : hi) + st->cap;
    while (n-- && hi < end && hi < lim) { uint32_t ff = cs_file_frame(st, hi); if (ff >= s->frames) break; for (int c = 0; c < s->ch; c++) st->ring[(hi & (st->cap - 1)) * s->ch + c] = f[ff * s->ch + c]; hi++; acc_pumped++; }
    st->hi = hi; st->p_at = hi;
}
__attribute__((visibility("default"))) void acc_rings(synth_t *s) { synth_cs_rings_new(s); if (pq() % 4) for (int i = 0; i < NVOICE; i++) if (pq() % 5) pump1(&smp_cs[i]); }
__attribute__((visibility("default"))) void acc_bank(int k)
{
    if (!fact_ready) fact_init();
    RR = (uint32_t)k * 2654435761u + 99u; PQ = RR;
    for (int j = 0; j < SMP_NUSER; j++) smp_card_put(j, 0);
    memset(synth_ms, 0, sizeof synth_ms); if (!k) return;
    for (int i = 0; i < NE; i++) {
        cs_ent_t *e = mk(i); 
        if (i < 10) { smp_t t = {0}; t.adp2 = (const uint8_t *)e; t.n = e->src.frames; t.split = t.n; t.rate = (uint16_t)e->src.rate; t.root = e->root; t.ls = e->src.ls; t.le = e->src.le; t.ncut = e->src.ncut; t.name[0] = 'a' + i; if (i < 6) smp_card_put(i, &t); else smp_card_put(SMP_NUSER + (int)(q() % SMP_NFACT), &t); }
        else { ms_reg_t *g = &synth_ms[i - 10]; g->e = e; g->inst = (uint8_t)(1 + (i & 1)); g->lokey = (uint8_t)((i - 10) / 2 * 20); g->hikey = (uint8_t)(g->lokey + 25); g->lovel = 0; g->hivel = 127; g->root = e->root; g->loop = (uint8_t)(q() % 4); g->vol = (int8_t)(q() % 9 - 4); g->cents = (int16_t)(q() % 100); g->offs = (uint16_t)(q() % 3 ? 0 : q() % 500); g->seq_len = g->seq_pos = 1; g->rel = (uint8_t)(q() % 7 == 0); g->le = 0xFFFFFFFFu; }
    }
    for (int i = 0; i < MS_NINST; i++) { synth_ms_inst[i].amp = 100; synth_ms_inst[i].cc1_amp = (int16_t)(q() % 100); synth_ms_inst[i].cc1_pitch = (int16_t)(q() % 100); synth_ms_inst[i].cc1_cut = (int16_t)(q() % 2400); synth_ms_inst[i].veltrack = (int16_t)(q() % 100); }
}
__attribute__((visibility("default"))) int acc_mkcuts(int smp, uint32_t r, uint8_t *v)
{
    const smp_t *s = smp_get(smp); if (!s) return 0;
    int nc = 2 + (r >> 17) % 31; uint32_t at = 0, w = 65536u / (uint32_t)nc; memset(v, 0xFF, 64);
    v[0] = (uint8_t)nc; v[1] = smp_check(s);
    for (int i = 1; i < nc; i++) { r = r * 1664525u + 1013904223u; at = (uint32_t)i * w + (r >> 16) % (w / 2); v[2 * i] = (uint8_t)at; v[2 * i + 1] = (uint8_t)(at >> 8); }
    return smp_from(s, v);
}
void cs_bounce(uint8_t *b, uint32_t n) { (void)b; (void)n; } int cs_bounce_held(const uint8_t *b) { (void)b; return 0; }
