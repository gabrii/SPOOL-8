/* SPDX-License-Identifier: MPL-2.0 */
/* one tree's synth.c, with what its voices keep by name (voices_fuzz.c) */
#include "synth.c"
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include "breaks.h"
typedef struct { const char *n; int vi; double v; } fld_t;
static fld_t *F; static int FN, FM, FV;
static void put(const char *n, double x) { if (FN < FM) { F[FN].n = n; F[FN].vi = FV; F[FN].v = x; } FN++; }
#define U(x) put(#x, (double)(x))
static const char *const ON[23] = {"0","1","2","3","4","5","6","7","8","9","10","11","12","13","14","15","16","17","18","19","20","21","22"};
static const char *const EXN[23] = {"ex0","ex1","ex2","ex3","ex4","ex5","ex6","ex7","ex8","ex9","ex10","ex11","ex12","ex13","ex14","ex15","ex16","ex17","ex18","ex19","ex20","ex21","ex22"};
static const char *const OON[16] = {"o0","o1","o2","o3","o4","o5","o6","o7","o8","o9","o10","o11","o12","o13","o14","o15"};
static const char *const CZN[8] = {"cz0","cz1","cz2","cz3","cz4","cz5","cz6","cz7"};
static const char *const FNN[8] = {"f0","f1","f2","f3","f4","f5","f6","f7"};
__attribute__((visibility("default"))) int acc_state(synth_t *s, fld_t *f, int max)
{
    F = f; FM = max; FN = 0;
    (void)ON;
    FV = -1;
    U(s->bpm); U(s->counter); U(s->pos); U(s->nck); U(s->max_voices); U(s->load_pred); U(s->g_ph); U(s->g_sh); U(s->g_now); U(s->g_rng);
    for (int k = 0; k < s->nck; k++) U(s->goff[k]);
    for (int i = 0; i < NTRK; i++) {
        trk_t *t = &s->t[i];
        FV = 100 + i;
        U(t->pb_last); U(t->pb_base); U(t->pb_step); U(t->mono_n); U(t->mono_voice); U(t->last_pitch); U(t->lfo_ph); U(t->lfo_sh); U(t->lfo_sm);
        U(t->duck); U(t->duck_hold); U(t->lf_in); U(t->lf_out); U(t->lscale); U(t->ldest); U(t->me_p[0]); U(t->me_p[1]); U(t->rng);
        for (int k = 0; k < s->nck; k++) { U(t->loff[k]); U(t->lpitch[k]); U(t->lgain[k]); }
        for (int q = 0; q < 2; q++) { efx_slot_t *l = &t->sl[q]; U(l->ef); U(l->zef); U(l->at); U(l->nb); U(l->clr); U(l->fo); U(l->mix); U(l->live); U(l->rise); U(l->k[0]); U(l->k[1]); U(l->k[2]); U(l->g[0]); U(l->g[1]); U(l->g[2]); U(l->gm); }
        U(t->nbus); U(t->nins); U(t->wowon); U(t->wetq); U(t->bus_g); U(t->bus_gn); U(t->bus_s1); U(t->bus_s2); U(t->wow[0]); U(t->wow[1]); U(t->ins_tail);
        U(s->lead[i]); U(s->split[i]); U(synth_peak[i]); U(lfo_x[i][0]);
    }
    for (int i = 0; i < NVOICE; i++) {
        voice_t *v = &s->v[i];
        FV = i;
        U(s->grp[i]);
        U(v->trk); U(v->held); U(v->engine); U(v->steal_phase); U(v->fresh); U(v->ck); U(v->nchunk); U(v->pos);
        U(v->amp.stage); U(v->flt.stage); U(v->amp.level); U(v->flt.level); U(v->vel); U(v->pitch); U(v->pitch_cur); U(v->glide_k);
        U(v->note); U(v->tag); U(v->age); U(v->rng); U(v->tsec); U(v->tws); U(v->as);
        if (!v_sounding(v)) continue;                  /* (a silent voice's rest: made again at its next note) */
        U(v->pend_note); U(v->pend_vel);
        U(v->amp_cur); U(v->glc); U(v->grc); U(v->steal_gain); U(v->peak);
        U(v->me[0].level); U(v->me[1].level); U(v->me[0].stage); U(v->me[1].stage);
        for (int k = 0; k < 8; k++) put(FNN[k], v->f[k]);
        for (int k = 0; k < 4; k++) U(v->hp[k]);
        cfg_t *c = &v->c;
        U(c->freq); U(c->amp_ar); U(c->amp_dc); U(c->amp_sl); U(c->amp_rc); U(c->flt_ar); U(c->flt_dc); U(c->flt_sl); U(c->flt_rc);
        U(c->cut_oct); U(c->fenv_oct); U(c->kq); U(c->kres); U(c->gl); U(c->gr); U(c->g1); U(c->g2); U(c->pitch_off);
        for (int k = 0; k < 4; k++) { U(c->e[k]); U(c->ek[k]); }
        U(c->ftype); U(c->stereo); U(c->mute); U(c->ctype); U(c->hpk);
        U(v->o2w); U(v->kanalog); U(v->ksync); U(v->ksub); U(v->ksweep); U(v->kcross); U(v->kswto); U(v->k1cut);
        U(v->kan_w[0]); U(v->kan_w[1]); U(v->kan_lp[0]); U(v->kan_lp[1]);
        for (int k = 0; k < 16; k++) put(OON[k], v->o[k]);
        for (int k = 0; k < 8; k++) put(CZN[k], v->cz[k]);
        for (int k = 0; k < 23; k++) put(EXN[k], c->ex[k]);
    }
    return FN;
}
__attribute__((visibility("default"))) void acc_breaks(void) { breaks_attach(); }
__attribute__((visibility("default"))) void acc_pool(int seed)
{
    uint32_t r = (uint32_t)seed * 2654435761u + 1u;
    for (int i = 0; i < (int)(sizeof efx_pool / 2); i++) { r = r * 1664525u + 1013904223u; ((int16_t *)efx_pool)[i] = (int16_t)(r >> 18); }
}
__attribute__((visibility("default"))) void acc_voice_mem(int seed) { (void)seed; }
__attribute__((visibility("default"))) void acc_song(float x) { efx_song = x; }
__attribute__((visibility("default"))) void acc_wait(int x) { efx_send_wait = (uint8_t)x; }
__attribute__((visibility("default"))) void acc_mod(int t) { synth_mod.trk = (uint8_t)t; }
__attribute__((visibility("default"))) void acc_modget(double *d) { d[0]=synth_mod.cut; d[1]=synth_mod.loff; d[2]=synth_mod.goff; d[3]=synth_mod.alv; d[4]=synth_mod.flv; d[5]=synth_mod.moff[0]; d[6]=synth_mod.moff[1]; d[7]=synth_mod.mlv[0]; d[8]=synth_mod.lp; d[9]=synth_mod.gp; d[10]=synth_mod.mp[0]; d[11]=synth_mod.ast; d[12]=synth_mod.fst; d[13]=synth_mod.mst[0]; d[14]=synth_mod.mst[1]; }
__attribute__((visibility("default"))) void acc_tap(int c, int16_t *p, int16_t *p2, uint32_t run, uint32_t st, float k) { synth_tap[c] = (synth_tap_t){p, p2, run, st, k}; }
__attribute__((visibility("default"))) void acc_kpar(const void *p) { synth_kpar = (const uint8_t (*)[NTP])p; }
__attribute__((visibility("default"))) void acc_cuts(int t, const uint8_t *p) { synth_cuts[t] = p; }
__attribute__((visibility("default"))) void acc_wt(int on) { synth_wt = on ? &WT[0][0][0] : 0; }
__attribute__((visibility("default"))) int acc_npresets(void) { return NPRESETS; }
__attribute__((visibility("default"))) void acc_voice(synth_t *s, int i, const char *w)
{
    voice_t *v = &s->v[i];
    printf("%s v%d eng %d trk %d pos %d ck %d nch %d fresh %d ph %d st %d lvl %.9g fst %d flvl %.9g flv %.9g | ft %d cut %.9g fenv %.9g kq %.9g kres %.9g fhz %.9g a %.9g %.9g %.9g b %.9g %.9g %.9g | f %.6g %.6g %.6g %.6g o %.6g %.6g %.6g hp %.6g gl %.6g glc %.6g ct %d ster %d pend %d\n", w, i, v->engine, v->trk, v->pos, v->ck, v->nchunk, v->fresh, v->steal_phase, v->amp.stage, v->amp.level,
        v->flt.stage, v->flt.level, v->flv, v->c.ftype, v->c.cut_oct, v->c.fenv_oct, v->c.kq, v->c.kres, v->fhz, v->a1, v->a2, v->a3, v->b1, v->b2, v->b3, v->f[0], v->f[1], v->f[2], v->f[3], v->o[0], v->o[1], v->o[2], v->hp[0], v->c.gl, v->glc, v->c.ctype, v->c.stereo, v->pend_note);
}
__attribute__((visibility("default"))) const void *acc_cn(int *n) { *n = (int)sizeof cn_mem; return cn_mem; }
__attribute__((visibility("default"))) void acc_pl(synth_t *s, const char *w)
{
    for (int i = 0; i < NVOICE; i++) { voice_t *v = &s->v[i]; if ((v->engine != EG_CANE && v->engine != EG_VOILE) || !v_sounding(v)) continue; printf("[eng %d o0 %g st %d pend %d pe %d fresh %d ck %d] ", v->engine, v->o[0], v->steal_phase, v->pend_note, v->tws_pend, v->fresh, v->ck);
        int n = (int)v->o[12]; int16_t *dl = cn_mem[v->tws].s;
        printf("%s v%d slot %d n %d w %g ini %g ph %g step %g loss %g up %g ex3 %g ex4 %g ex6 %g dl0 %d dln %d dln-1 %d\n", w, i, v->tws, n, v->o[10], v->o[11], v->o[9], v->c.ex[0], v->c.ex[1], v->c.ex[2], v->c.ex[3], v->c.ex[4], v->c.ex[6], dl[0], dl[n], dl[n-1]); }
}
__attribute__((visibility("default"))) int acc_shared(synth_t *s)
{
    int i, j, r = 0;
    for (i = 0; i < NVOICE; i++) for (j = 0; j < i; j++) {
        voice_t *a = &s->v[i], *b = &s->v[j];
        if (a->engine != b->engine || !v_sounding(a) || !v_sounding(b)) continue;
        if (sl_engine(a->engine) && a->tws < CN_SLOTS && a->tws == b->tws) r |= 1;
        if (a->engine == EG_ACID && a->as < NACID && a->as == b->as) r |= 2;
    }
    return r;
}
__attribute__((visibility("default"))) int acc_pending(synth_t *s, int t) { for (int i = 0; i < NVOICE; i++) if (s->v[i].steal_phase && (t < 0 || s->v[i].trk == t)) return 1; return 0; }
