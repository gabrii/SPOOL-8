/* SPDX-License-Identifier: MPL-2.0 */
/* The app's stand-in for app/dsp/d909.h (../build.py STAND_INS), as bass303.h here is for the acid engine's: the 909 kit's
 * models are under the GPL too. The names that app/dsp/drumline.c and app/app.c call them by, silent */
#pragma once
#include <stdint.h>

#define ND9 9                                        /* kick, snare, tom, rim, clap, hat, open hat, ride, crash */
enum { D9_F_SHORT = 1, D9_F_LONG = 2 };
typedef struct { uint8_t none; } d909_t;

static const uint8_t *(*d909_res_get)(uint32_t *len);
static const uint8_t *(*d909_card_get)(int cymbal, uint32_t *len);
static inline int d909_res_ok(void) { return 0; }    /* (the pages ask the FM-1: live.h CYMBALS_OK) */
static inline void d909_start(d909_t *v, int model, const float *knobs, float semi, float len, int flags, uint32_t seed)
{
    (void)v, (void)model, (void)knobs, (void)semi, (void)len, (void)flags, (void)seed;
}
static inline int d909_render(d909_t *v, float *out, int n)
{
    (void)v;
    while (n-- > 0)
        *out++ = 0.0f;
    return 0;
}
