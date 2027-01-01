#ifndef FM1B_SD
#define FM1B_SD 0
#endif
/* The voices of two trees driven by the same random calls, every output sample compared, and what each voice keeps
 * (fuzz_voices.sh makes the two libraries):  fuzz A.dylib B.dylib FIRST COUNT [STEPS] [-eENGINE] [-calm] [-256] [-nN] [-v] [-vv]
 *   random tracks, engines, presets, knobs, locks, notes, chords, throws, LFOs, block lengths, cores, steals; a session a
 *   process, so that one that crashes is one line. "only in state": nothing heard (yet), but something kept differs; a value
 *   that the new code uses otherwise can be left out: IGN=" 13:o15 13:ex8 " (engine:name; engine -1: no voice's).
 *   FORCE="PARAM=VALUE,.." (TP_* numbers; -N: random below N) sets those on every track. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <dlfcn.h>
#include <unistd.h>
#include <sys/wait.h>
#include "synth.h"
typedef struct { const char *n; int vi; double v; } fld_t;
#define MAXN 512
typedef struct {
    void *h; synth_t *s; uint8_t *mem;
    void (*init)(synth_t *, uint8_t (*)[NTP]); void (*tempo)(synth_t *, float);
    void (*on)(synth_t *, int, int, int, int, uint32_t); void (*off)(synth_t *, int, uint32_t);
    void (*alloff)(synth_t *, int); void (*choke)(synth_t *); void (*cut)(synth_t *); void (*bend)(synth_t *, int, int);
    perf_t *(*perf)(synth_t *, int); void (*lock)(synth_t *, int, int, int); void (*duck)(synth_t *, int);
    void (*prep)(synth_t *, uint32_t); void (*ron)(synth_t *, int, int, int, float *, float *, float *, float *, uint32_t);
    void (*split)(synth_t *, int); void (*drumtr)(synth_t *, uint32_t); void (*snew)(int); void (*ready)(synth_t *, uint32_t);
    void (*join)(synth_t *, int, float *, float *, float *, float *, uint32_t); int (*order)(const synth_t *, int8_t *);
    void (*idle)(synth_t *, const int8_t *, int, uint32_t); void (*limit)(synth_t *, int); void (*lite)(synth_t *, int);
    void (*hint)(synth_t *, uint32_t, int); void (*glfor)(synth_t *); void (*cond)();
    void (*kslots)(synth_t *, int, float *, float *, const float *, uint32_t); int (*kring)(synth_t *, int, int, uint32_t);
    int (*state)(synth_t *, fld_t *, int); void (*breaks)(void); void (*pool)(int); void (*song)(float); void (*wait)(int); void (*mod)(int);
    void (*modget)(double *); void (*tap)(int, int16_t *, int16_t *, uint32_t, uint32_t, float); void (*cuts)(int, const uint8_t *);
    void (*defs)(uint8_t *, int); void (*preset)(uint8_t *, int); int (*np)(void); const tp_info_t *(*infop)(int, const uint8_t *);
    int (*vcost)(const synth_t *, int); int (*vtrk)(const synth_t *, int); void (*wt)(int);
    int (*pend)(synth_t *, int); int (*shared)(synth_t *); void (*kpar)(const void *); float *(*scr)(int); void (*bank)(int); void (*rings)(synth_t *); int (*mkcuts)(int, uint32_t, uint8_t *); float kl[NTRK][2][MAXN]; int kr[NTRK]; float l[2][MAXN], r[2][MAXN], s1[2][MAXN], s2[2][MAXN]; int16_t tp[2][MAXN * 10];
} lib_t;
static lib_t A[2];
static uint8_t par[NTRK + 1][NTP];
static fld_t FA[8192], FB[8192];
#define SYM(f, n) do { *(void **)&x->f = dlsym(x->h, n); if (!x->f) { fprintf(stderr, "no %s\n", n); exit(2); } } while (0)
static void load(lib_t *x, const char *p)
{
    x->h = dlopen(p, RTLD_NOW | RTLD_LOCAL);
    if (!x->h) { fprintf(stderr, "%s\n", dlerror()); exit(2); }
    SYM(init, "synth_init"); SYM(tempo, "synth_tempo"); SYM(on, "synth_note_on"); SYM(off, "synth_note_off"); SYM(alloff, "synth_all_off");
    SYM(choke, "synth_choke_all"); SYM(cut, "synth_cut"); SYM(bend, "synth_bend"); SYM(perf, "synth_perf"); SYM(lock, "synth_lock");
    SYM(duck, "synth_duck_trigger"); SYM(prep, "synth_prepare"); SYM(ron, "synth_render_on"); SYM(split, "synth_split");
    SYM(drumtr, "synth_drum_tracks"); SYM(snew, "synth_sound_new"); SYM(ready, "synth_split_ready"); SYM(join, "synth_bus_join");
    SYM(order, "synth_order"); SYM(idle, "synth_idle"); SYM(limit, "synth_limit"); SYM(lite, "synth_acid_lite"); SYM(hint, "synth_load_hint");
    SYM(glfor, "synth_glfo_restart"); SYM(cond, "synth_conductor"); SYM(kslots, "synth_kit_slots"); SYM(kring, "synth_slots_ring");
    SYM(state, "acc_state"); SYM(breaks, "acc_breaks"); SYM(pool, "acc_pool"); SYM(song, "acc_song"); SYM(wait, "acc_wait"); SYM(mod, "acc_mod");
    SYM(modget, "acc_modget"); SYM(tap, "acc_tap"); SYM(cuts, "acc_cuts"); SYM(defs, "sound_default"); SYM(preset, "preset_sound");
    SYM(np, "acc_npresets"); SYM(infop, "tp_info_par"); SYM(vcost, "synth_voice_cost"); SYM(vtrk, "synth_voice_trk"); SYM(wt, "acc_wt"); SYM(pend, "acc_pending"); SYM(shared, "acc_shared"); SYM(kpar, "acc_kpar"); SYM(scr, "synth_kit_scratch"); SYM(bank, "acc_bank"); *(void **)&x->rings = dlsym(x->h, "acc_rings"); SYM(mkcuts, "acc_mkcuts");
    x->mem = aligned_alloc(64, 65536); memset(x->mem, 0, 65536); x->s = (synth_t *)x->mem;
}
static uint64_t R;
static uint32_t rn(void) { R ^= R << 13; R ^= R >> 7; R ^= R << 17; return (uint32_t)(R >> 16); }
static int ri(int n) { return n <= 0 ? 0 : (int)(rn() % (uint32_t)n); }
static int pc(int p) { return ri(100) < p; }
static int g_shared, EXTRA;
#define BOTH(...) do { for (int q_ = 0; q_ < 2; q_++) { lib_t *x = &A[q_]; synth_t *s = x->s; (void)s; __VA_ARGS__; } } while (0)
static char LOG[256][160]; static int LN; static int verbose;
#define LG(...) do { snprintf(LOG[LN++ & 255], 160, __VA_ARGS__); if (verbose > 1) { printf("  %s\n", LOG[(LN - 1) & 255]); } } while (0)
static int only_eng = -1, notrace_state = 0, noslots = 0, nosz = 0, calm = 0, fixn = 0;
static const uint8_t SE[] = {EG_KNIT, EG_RAYON, EG_JACQUARD, EG_BELLOWS, EG_CANE, EG_VOILE, EG_SAMPLE, EG_SLICE, EG_ACID, EG_TULLE, EG_LACE, EG_TARTAN,
#if FM1B_SD
    EG_MULTI, EG_SAMPLE, EG_SLICE, EG_TULLE,
#endif
};
static int pick_eng(void) { return only_eng >= 0 ? only_eng : SE[ri(sizeof SE)]; }
static int param_any(void)
{
    static const uint8_t HOT[] = {TP_E1, TP_E2, TP_E3, TP_E4, TP_CUT, TP_RES, TP_FENV, TP_KTRK, TP_FTYPE, TP_A, TP_D, TP_S, TP_R, TP_FA, TP_FD, TP_FS, TP_FR,
                                  TP_X1, TP_X2, TP_X3, TP_X4, TP_VOLUME, TP_PAN, TP_LEVEL, TP_SEND1, TP_SEND2, TP_LTYPE, TP_LSPEED, TP_LAMT, TP_LDEST, TP_LX,
                                  TP_LX2, TP_OCT, TP_PORTA, TP_VMODE, TP_CTYPE, TP_CAMT, TP_CTONE, TP_CMIX};
    int p;
    if (pc(60)) return HOT[ri(sizeof HOT)];
    do p = TP_O2FINE + ri(TP_DFE0 - TP_O2FINE); while (0);
    return p;
}
static int is_slot(int p) { return (p >= TP_CTYPE && p <= TP_CMIX) || (p >= TP_ITYPE && p <= TP_I3) || (p >= TP_S1K3 && p <= TP_S2X4); }
static int val_for(int p, const uint8_t *pr)
{
    const tp_info_t *in = A[1].infop(p, pr);
    int lo = in->lo, hi = in->hi;
    if (hi <= lo) return lo;
    if (p == TP_CTYPE || p == TP_ITYPE) return pc(40) ? 0 : ri(NEF);
    if (pc(12)) return lo;
    if (pc(12)) return hi;
    if (pc(12)) return in->def;
    return lo + ri(hi - lo + 1);
}
static void new_sound(int t)
{
    if (only_eng < 0 && pc(4)) { A[1].defs(par[t], pc(50) ? EG_DRUMLINE : EG_MIDI); LG("trk %d kit/midi", t); return; }
    int e = pick_eng();
    A[1].defs(par[t], e);
    if (pc(60)) for (int k = 0; k < 60; k++) { int i = ri(A[1].np()); extern int peng(int); if (((int (*)(int))dlsym(A[1].h, "preset_eng"))(i) == e) { A[1].preset(par[t], i); break; } }
    if (e == EG_SAMPLE || e == EG_SLICE || e == EG_TULLE) if (pc(60)) par[t][TP_E1] = (uint8_t)ri(EXTRA ? 25 : 20);
    int m = pc(40) ? ri(4) : ri(25);
    for (int k = 0; k < m; k++) { int p = param_any(); if (noslots && is_slot(p)) continue; par[t][p] = (uint8_t)val_for(p, par[t]); }
    if (noslots) { par[t][TP_CTYPE] = 0; par[t][TP_ITYPE] = 0; }
    if (calm) { par[t][TP_LTYPE] = 0; par[t][TP_ME(0, ME_TGT)] = par[t][TP_ME(1, ME_TGT)] = 0; }
    if (pc(50)) { par[t][TP_LTYPE] = 0; }
    { const char *f = getenv("FORCE"); while (f && *f) { int p = atoi(f), v = atoi(strchr(f, '=') + 1); if (v < 0) v = ri(-v); par[t][p] = (uint8_t)v; f = strchr(f, ','); if (f) f++; } }
#ifdef TT_NOTES
    if (e == EG_TARTAN && pc(60)) { if (pc(60)) par[t][TP_E1] = TT_NOTES; else par[t][TP_BRAIN] = BM_CHORD; }
#endif
    LG("trk %d eng %d ft %d vm %d", t, e, par[t][TP_FTYPE], par[t][TP_VMODE]);
}
static struct { int t; uint32_t tag; int left; } H[64]; static int hn; static uint32_t tagc;
static void drop(int i) { LG("off t%d tag %u", H[i].t, H[i].tag); BOTH(x->off(s, H[i].t, H[i].tag)); H[i] = H[--hn]; }
static int cmpf(const char *nm, const float *a, const float *b, int n, uint64_t seed, int step)
{
    for (int i = 0; i < n; i++) if (memcmp(&a[i], &b[i], 4)) {
        double mx = 0; int c = 0; for (int j = i; j < n; j++) if (memcmp(&a[j], &b[j], 4)) { c++; double d = fabs((double)a[j] - b[j]); if (d > mx) mx = d; }
        printf("%sDIFF seed %llu step %d %s[%d] n %d: %.9g vs %.9g (%d differ, max %.3g)\n", g_shared & 1 ? "SLOTSHARED " : g_shared & 2 ? "ACIDSHARED " : "", (unsigned long long)seed, step, nm, i, n, a[i], b[i], c, mx); return 1; }
    return 0;
}
static int run(uint64_t seed, int steps)
{
    static int16_t ring[1]; (void)ring;
    g_shared = 0; R = seed * 0x9E3779B97F4A7C15ull + 0x1234567ull; for (int i = 0; i < 8; i++) rn();
    static uint8_t cuts[NTRK][2 * SMP_NCUT];
    int nt = 1 + ri(pc(50) ? 2 : NTRK), sizes = nosz ? 0 : ri(4), dens = 2 + ri(30), locks = ri(3) ? ri(12) : 0, knobs = ri(3) ? ri(10) : 0, perf = ri(3) ? 0 : ri(12), steal = pc(30);
    int tap = pc(25), splt = ri(3), bad = 0, sbad = 0, gl = pc(35);
    memset(par, 0, sizeof par); hn = 0; tagc = 1;
    for (int t = 0; t <= NTRK; t++) A[1].defs(par[t], EG_KNIT);
    memset(par[NTRK], 0, NTP); par[NTRK][TP_LAMT] = 64;
    BOTH(x->init(s, par); if (EXTRA) { x->bank((int)(seed % 7)); for (int t = 0; t < NTRK; t++) x->cuts(t, 0); } x->pool((int)seed); x->split(s, splt); x->tempo(s, 120.0f));
    for (int t = 0; t < nt; t++) new_sound(t);
    if (gl && !calm) { uint8_t *g = par[NTRK]; g[TP_LTYPE] = (uint8_t)(1 + ri(NGS)); g[TP_LSPEED] = (uint8_t)ri(128); g[TP_LAMT] = (uint8_t)ri(128); g[TP_LDEST] = (uint8_t)ri(NGD); g[TP_LX] = (uint8_t)ri(16); g[TP_LX2] = (uint8_t)ri(16); }
    if (EXTRA) { BOTH(x->kpar(par)); if (pc(30)) { par[ri(nt)][TP_ENGINE] = EG_DRUMLINE; } if (pc(20)) { uint32_t m = rn() & 0xFF; BOTH(x->drumtr(s, m)); } }
    static uint8_t kson[NTRK]; memset(kson, 0, sizeof kson);
    if (pc(30)) BOTH(x->mod(ri(1) + 0)); else BOTH(x->mod(0xFF));
    if (steal) { int m = 2 + ri(8); BOTH(x->limit(s, m)); }
    int curn = 256, song = 0;
    for (int st = 0; st < steps && !bad; st++) {
        /* the calls between two stretches */
        for (int k = 0; k < 3; k++) if (pc(dens)) {
            int t = ri(nt), nk = pc(20) ? 1 + ri(4) : 1;
            for (int j = 0; j < nk && hn < 60; j++) {
                int nn = pc(80) ? 36 + ri(48) : ri(128), vel = 1 + ri(127), gms = pc(15) ? ri(400) : 0; uint32_t tag = tagc++;
#ifdef TT_NOTES
                if (seed % 3 == 0) tag = 1u << 16 | ((unsigned)st * 3u + (unsigned)k) << 4 | (unsigned)j;   /* (a step's chord) */
#endif
               
                if (pc(15) && hn) nn = 48;
                LG("on t%d n%d v%d g%d tag %u", t, nn, vel, gms, tag);
                BOTH(x->on(s, t, nn, vel, gms, tag)); H[hn].t = t; H[hn].tag = tag; H[hn++].left = 1 + ri(pc(30) ? 200 : 25);
            }
        }
        for (int i = 0; i < hn; i++) if (--H[i].left <= 0) drop(i--);
        if (pc(locks)) { int t = ri(nt), p = param_any(); int v = pc(30) ? 255 : val_for(p, par[t]); if (!(noslots && is_slot(p)) && !(calm && (p == TP_LTYPE || p >= TP_ME0))) { LG("lock t%d p%d v%d", t, p, v); BOTH(x->lock(s, t, p, v)); } }
        if (pc(locks) && pc(20)) for (int t = 0; t < nt; t++) for (int p = 0; p < NTP; p++) BOTH(x->lock(s, t, p, 255));
        if (pc(knobs)) { int t = ri(nt), p = param_any(); if (pc(10)) { int e = pick_eng(); p = -1; if (!EXTRA || !A[0].pend(A[0].s, t)) { new_sound(t); if (pc(50)) BOTH(x->snew(t)); } (void)e; } else if (!(noslots && is_slot(p)) && !(calm && (p == TP_LTYPE || p >= TP_ME0))) { par[t][p] = (uint8_t)val_for(p, par[t]); LG("knob t%d p%d v%d", t, p, par[t][p]); } }
        if (pc(perf)) { int t = ri(nt); int w = ri(8), v = ri(255) - 127, c = ri(4800) - 2400; if (pc(30)) v = c = 0; LG("perf t%d w%d v%d c%d", t, w, v, c);
            BOTH(perf_t *p = x->perf(s, t); if (w == 0) p->pitch_c = (int16_t)c; else if (w == 1) p->cut = (int16_t)v; else if (w == 2) p->pan = (int8_t)v; else if (w == 3) p->mute = (uint8_t)(v & 3); else if (w == 4) p->send1 = (uint8_t)(v & 127); else if (w == 5) p->send2 = (uint8_t)(v & 127); else x->bend(s, t, c)); }
        if (pc(perf) && pc(20)) { float b = pc(50) ? 60.0f + ri(200) : 120.0f; LG("tempo %g", b); BOTH(x->tempo(s, b)); }
        if (pc(3)) { int d = ri(12); LG("duck %d", d); BOTH(x->duck(s, d)); }
        if (!calm && pc(2) && gl) { par[NTRK][TP_LTYPE] = (uint8_t)ri(1 + NGS); par[NTRK][TP_LDEST] = (uint8_t)ri(NGD); par[NTRK][TP_LX] = (uint8_t)ri(16); LG("glfo %d %d", par[NTRK][TP_LTYPE], par[NTRK][TP_LDEST]); if (pc(50)) BOTH(x->glfor(s)); }
        if (ri(400) == 0) { LG("choke all"); BOTH(x->choke(s)); }
        if (ri(800) == 0) { LG("cut"); BOTH(x->cut(s)); }
        if (ri(400) == 0) { int t = ri(nt + 1) - 1; LG("all off %d", t); BOTH(x->alloff(s, t)); }
        if (ri(300) == 0) { int o = ri(2); LG("lite %d", o); BOTH(x->lite(s, o)); }
        if (ri(300) == 0) { int o = steal ? 2 + ri(8) : 4 + ri(13); LG("limit %d", o); BOTH(x->limit(s, o)); }
        if (ri(200) == 0) { int k = ri(12), m = ri(4096), c = 0; if (pc(70)) c = (int)((48u + ri(12)) | (52u + ri(12)) << 8 | (pc(50) ? 60u + ri(12) : 0u) << 16); LG("conductor %d %x %x", k, m, c); 
#ifdef TT_NOTES                                /* (loom-control's: the chord a list, up to eight notes) */
            uint8_t cn[8]; int cc = c ? 1 + ri(8) : 0; for (int j = 0; j < cc; j++) cn[j] = (uint8_t)(40 + ri(40));
            BOTH(((void (*)(int, uint16_t, const uint8_t *, int))x->cond)(k, (uint16_t)m, cn, cc)); }
#else
            BOTH(((void (*)(int, uint16_t, uint32_t))x->cond)(k, (uint16_t)m, (uint32_t)c)); }
#endif
        if (EXTRA && ri(150) == 0) { int k = ri(12); if (FM1B_SD) k++; LG("bank %d", k); BOTH(x->bank(k)); }
        if (EXTRA && ri(40) == 0) { int t = ri(nt); uint32_t q = rn(); int e1 = par[t][TP_E1]; int fr_ = A[0].mkcuts(e1, q, cuts[t]); LG("cuts t%d smp %d from %d", t, e1, fr_); BOTH(x->cuts(t, cuts[t])); }
        if (ri(500) == 0) { int o = ri(2); LG("tables %d", o); BOTH(x->wt(o)); }
        if (ri(200) == 0) { int t = ri(nt); int c = 2 + ri(8); memset(cuts[t], 0, sizeof cuts[t]); LG("cuts off t%d", t); BOTH(x->cuts(t, 0)); (void)c; }
        if (!noslots && ri(300) == 0) { int w = ri(3); BOTH(x->wait(w)); LG("wait %d", w); }
        if (getenv("DS") && st >= atoi(getenv("DS"))) setenv("DQ", "1", 1);
        /* a stretch */
        int n = 256;
        if (fixn) n = fixn;
        else if (sizes == 1) { if (pc(20)) curn = 1 + ri(256); n = curn; } else if (sizes == 2) n = 1 + ri(256); else if (sizes == 3) { static const int Z[] = {1, 7, 15, 16, 17, 32, 33, 48, 63, 64, 65, 100, 128, 129, 192, 200, 256, 511, 512}; n = Z[ri(19)]; }
        uint32_t cores = rn(); int8_t o0[NVOICE], o1[NVOICE]; int n0, n1;
        song += n; int run_ = tap && pc(50) ? ri(n + 1) : n;
        LG("render %d", n);
        BOTH(memset(x->l, 0, sizeof x->l); memset(x->r, 0, sizeof x->r); memset(x->s1, 0, sizeof x->s1); memset(x->s2, 0, sizeof x->s2); memset(x->tp, 0, sizeof x->tp);
             x->song((float)(song % 100000) * 0.001f);
             for (int c = 0; c < 2; c++) x->tap(c, tap ? x->tp[c] : 0, tap ? x->tp[c] + 10 * run_ : 0, (uint32_t)run_, 10, 9000.0f);
             x->prep(s, (uint32_t)n));
        n0 = A[0].order(A[0].s, o0); n1 = A[1].order(A[1].s, o1);
        if (getenv("TV") && st >= atoi(getenv("TS"))) { fflush(stdout); BOTH(((void (*)(synth_t *, int, const char *))dlsym(x->h, "acc_voice"))(s, atoi(getenv("TV")), q_ ? "new before" : "old before")); }
        if (n0 != n1 || memcmp(o0, o1, (size_t)n0)) { printf("ORDER seed %llu step %d\n", (unsigned long long)seed, st); bad = 1; }
        int jn = EXTRA && pc(30), kick = pc(40); uint64_t kseed = rn();
        if (EXTRA) for (int t = 0; t < nt; t++) if (pc(4)) kson[t] = (uint8_t)pc(60);
        BOTH(x->idle(s, o0, n0, (uint32_t)n);
             if (EXTRA) { uint32_t q = (uint32_t)kseed | 1u; memset(x->kl, 0, sizeof x->kl);
                 for (int t = 0; t < nt; t++) { x->kr[t] = 0; if (par[t][TP_ENGINE] != EG_DRUMLINE) continue; x->kr[t] = 1 + x->kring(s, t, kson[t], (uint32_t)n); if (x->kr[t] < 2) continue;
                     float *kl = x->scr(0), *kr = x->scr(1), *kk = x->scr(4); for (int j = 0; j < n && j < 256; j++) { q ^= q << 13; q ^= q >> 17; q ^= q << 5; kl[j] = kson[t] ? (float)(int32_t)q * 2e-10f : 0.0f; kr[j] = kson[t] ? kl[j] * 0.7f + 0.01f : 0.0f; kk[j] = kl[j] * 0.5f; }
                     if (n <= 256) { x->kslots(s, t, kl, kr, kick ? kk : 0, (uint32_t)n); memcpy(x->kl[t][0], kl, 4u * (unsigned)n); memcpy(x->kl[t][1], kr, 4u * (unsigned)n); } } }
             x->ready(s, (uint32_t)n);
             for (int k = 0; k < n0; k++) { int c = cores >> o0[k] & 1; x->ron(s, c, o0[k], o0[k] + 1, x->l[c], x->r[c], x->s1[c], x->s2[c], (uint32_t)n); }
             if (jn) { x->join(s, 0, x->l[0], x->r[0], x->s1[0], x->s2[0], (uint32_t)n); x->join(s, 1, x->l[1], x->r[1], x->s1[1], x->s2[1], (uint32_t)n); }
             else x->join(s, -1, x->l[0], x->r[0], x->s1[0], x->s2[0], (uint32_t)n));
        if (A[0].rings) BOTH(x->rings(s));
        g_shared |= A[0].shared(A[0].s);
        if (EXTRA) for (int t = 0; t < nt && !bad; t++) { if (A[0].kr[t] != A[1].kr[t]) { printf("KRING seed %llu step %d trk %d: %d vs %d\n", (unsigned long long)seed, st, t, A[0].kr[t], A[1].kr[t]); bad = 1; } for (int c = 0; c < 2 && !bad; c++) bad |= cmpf("kit", A[0].kl[t][c], A[1].kl[t][c], n, seed, st); }
        if (getenv("TV") && st >= atoi(getenv("TS"))) BOTH(((void (*)(synth_t *, int, const char *))dlsym(x->h, "acc_voice"))(s, atoi(getenv("TV")), q_ ? "new after " : "old after "));
        for (int c = 0; c < 2 && !bad; c++)
            bad |= cmpf(c ? "l1" : "l0", A[0].l[c], A[1].l[c], n, seed, st) || cmpf("r", A[0].r[c], A[1].r[c], n, seed, st) || cmpf("s1", A[0].s1[c], A[1].s1[c], n, seed, st) || cmpf("s2", A[0].s2[c], A[1].s2[c], n, seed, st);
        if (!bad && memcmp(A[0].tp, A[1].tp, sizeof A[0].tp)) { bad = 1; for (int c = 0; c < 2; c++) for (int i = 0; i < n * 10; i++) if (A[0].tp[c][i] != A[1].tp[c][i]) { printf("TAP seed %llu step %d core %d frame %d trk %d: %d vs %d (run %d n %d)\n", (unsigned long long)seed, st, c, i / 10, i % 10, A[0].tp[c][i], A[1].tp[c][i], run_, n); c = 2; break; } }
        for (int c = 0; c < 2 && !bad; c++) for (int i = 0; i < n; i++) if (!isfinite(A[0].l[c][i])) { printf("NAN seed %llu step %d\n", (unsigned long long)seed, st); bad = 2; break; }
        if (getenv("CN")) { int na, nb; const int16_t *a = ((const void *(*)(int *))dlsym(A[0].h, "acc_cn"))(&na), *b = ((const void *(*)(int *))dlsym(A[1].h, "acc_cn"))(&nb);
            static int seen; for (int i = 0; i < na / 2 && !seen; i++) if (a[i] != b[i]) { int c_ = 0; for (int j = i; j < na / 2; j++) c_ += a[j] != b[j]; printf("CN step %d slot %d place %d: %d vs %d (%d differ)\n", st, i / CN_LEN, i % CN_LEN, a[i], b[i], c_); seen = 1; } }
        if (getenv("PL") && st >= atoi(getenv("PL"))) BOTH(((void (*)(synth_t *, const char *))dlsym(x->h, "acc_pl"))(s, q_ ? "new" : "old"));
        double ma[15], mb[15]; A[0].modget(ma); A[1].modget(mb);
        if (!bad && memcmp(ma, mb, sizeof ma)) { printf("MOD seed %llu step %d\n", (unsigned long long)seed, st); bad = 1; }
        if (!notrace_state && !sbad) {
            int fa = A[0].state(A[0].s, FA, 8192), fb = A[1].state(A[1].s, FB, 8192), shown = 0;
            if (fa != fb) { printf("STATE seed %llu step %d count %d %d\n", (unsigned long long)seed, st, fa, fb); sbad = 1; }
            else for (int i = 0; i < fa; i++) if (memcmp(&FA[i].v, &FB[i].v, 8) && !(FA[i].v == 0 && FB[i].v == 0)) {
                int e = -1; for (int j = i; j >= 0 && FA[i].vi >= 0 && FA[i].vi < NVOICE; j--) if (!strcmp(FA[j].n, "v->engine")) { e = (int)FA[j].v; break; }
                char ig[64]; snprintf(ig, sizeof ig, "%d:%s", e, FA[i].n);
                extern char *IGN; if (IGN && strstr(IGN, ig)) continue;
                if (shown++ < 6) printf("STATE seed %llu step %d v%d eng %d %s: %.9g vs %.9g\n", (unsigned long long)seed, st, FA[i].vi, e, FA[i].n, FA[i].v, FB[i].v);
                sbad = 1;
            }
        }
    }
    if ((bad == 1) || (sbad && verbose)) if (verbose) for (int i = LN > 40 ? LN - 40 : 0; i < LN; i++) printf("  | %s\n", LOG[i & 255]);
    return bad == 1 ? 1 : sbad ? 2 : 0;
}
char *IGN;
int main(int c, char **v)
{
    uint64_t s0 = strtoull(v[3], 0, 10); int ns = atoi(v[4]), steps = c > 5 && v[5][0] != '-' ? atoi(v[5]) : 400, jobs = 1;
    for (int i = 5; i < c; i++) { if (!strcmp(v[i], "-v")) verbose = 1; if (!strcmp(v[i], "-vv")) verbose = 2; if (!strncmp(v[i], "-e", 2)) only_eng = atoi(v[i] + 2); if (!strcmp(v[i], "-nostate")) notrace_state = 1; if (!strcmp(v[i], "-noslots")) noslots = 1; if (!strcmp(v[i], "-256")) nosz = 1; if (!strcmp(v[i], "-calm")) calm = 1; if (!strncmp(v[i], "-n", 2) && v[i][2] >= '0' && v[i][2] <= '9') fixn = atoi(v[i] + 2); }
    IGN = getenv("IGN");
    load(&A[0], v[1]); load(&A[1], v[2]); BOTH(x->breaks());
    int nb = 0, nsb = 0; setvbuf(stdout, 0, _IOLBF, 0); (void)jobs; EXTRA = !getenv("NOEXTRA");
    for (int i = 0; i < ns; i++) {
        fflush(stdout);
        pid_t p = fork();
        if (!p) { alarm(60); int rr = run(s0 + (uint64_t)i, steps); fflush(stdout); _exit(rr); }
        int stt; waitpid(p, &stt, 0);
        if (WIFSIGNALED(stt)) { printf("CRASH seed %llu signal %d\n", (unsigned long long)(s0 + (uint64_t)i), WTERMSIG(stt)); nb++; } else if (WEXITSTATUS(stt) == 1) nb++; else if (WEXITSTATUS(stt) == 2) nsb++;
    }
    printf("seeds %llu+%d: %d differ in sound, %d only in state\n", (unsigned long long)s0, ns, nb, nsb);
    return nb != 0;
}
