/* SPDX-License-Identifier: MPL-2.0 */
/* The samples as the app knows them: what the FM-1 says of each (mirror.h MIR_SMPS), the points of its slices, the waves
 * of the player's wavetables. No sound: a picture's columns come drawn already (pages.c smp_columns). The arithmetic
 * is dsp/sample.c's own; its samples and their decoder are not reached, so they are left out */
#define smp_get own_smp_get
#define smp_name own_smp_name
#define smp_user_slots own_smp_user_slots
#define smp_wt_count own_smp_wt_count
#define smp_wt own_smp_wt
#define smp_card_cuts own_smp_card_cuts
#include "dsp/sample.c"
#undef smp_get
#undef smp_name
#undef smp_user_slots
#undef smp_wt_count
#undef smp_wt
#undef smp_card_cuts
#include "smp.h"

mir_smp_t mir_smp[SMP_NFROWS + SMP_NUSER + SMP_NWT];
uint8_t mir_cut[SMP_NFROWS + SMP_NUSER][MIR_CUTB];
int8_t mir_wave[SMP_NWT][MIR_WAVEB];
uint8_t mir_nsmp, mir_nwt;

const smp_t *smp_get(int i)
{
    static smp_t s;
    if (i < 0 || i >= SMP_NFROWS + SMP_NUSER)
        return 0;
    const mir_smp_t m = mir_smp[mir_need_smp(i)];
    s.n = s.split = m.n, s.ls = m.ls, s.le = m.le_ncut & 0x3FFFFFFu, s.ncut = m.le_ncut >> 26;
    s.rate = m.rate, s.root = m.root, s.bars = m.bars;
    for (int k = 0; k < SMP_NAME; k++)
        s.name[k] = m.name[k];
    s.adp = mir_cut[i];                              /* (smp_card_cuts) */
    return s.n ? &s : 0;
}
const char *smp_name(int i) { return i < 0 || i >= SMP_NFROWS + SMP_NUSER ? "-" : mir_smp[mir_need_smp(i)].name; }
const uint8_t *smp_card_cuts(const smp_t *s) { return s->adp; }
int smp_user_slots(void) { return mir_nsmp; }
int smp_wt_count(void) { return mir_nwt; }
const int8_t *smp_wt(int k, int *frames, const char **name)
{
    if (k < 0 || k >= mir_nwt)
        return 0;
    const mir_smp_t *m = &mir_smp[mir_need_smp(SMP_NFROWS + SMP_NUSER + k)];
    if (frames)
        *frames = (int)m->n;
    if (name)
        *name = m->name;
    return m->n ? mir_wave[k] : 0;                   /* (its number of frames not here yet: none) */
}
