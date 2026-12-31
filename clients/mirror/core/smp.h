/* SPDX-License-Identifier: MPL-2.0 */
/* The samples' values as they came (smp.c), between it and the chunks (api.c) */
#pragma once
#include "dsp/sample.h"
#ifndef MIR_SMP_T
#define MIR_SMP_T
typedef struct { uint32_t n, ls, le_ncut; uint16_t rate; uint8_t root, bars; char name[SMP_NAME]; } mir_smp_t;
#endif
#define MIR_CUTB (2u * SMP_NCUT)
#define MIR_WAVEB (SMP_WT_FMAX * SMP_WT_N)
extern mir_smp_t mir_smp[SMP_NFROWS + SMP_NUSER + SMP_NWT];
extern uint8_t mir_cut[SMP_NFROWS + SMP_NUSER][MIR_CUTB];
extern int8_t mir_wave[SMP_NWT][MIR_WAVEB];
extern uint8_t mir_nsmp, mir_nwt;
int mir_need_smp(int i);                             /* sample i's chunk is read (api.c); -> i */
