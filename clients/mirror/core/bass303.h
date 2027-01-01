/* SPDX-License-Identifier: MPL-2.0 */
/* The app's stand-in for app/dsp/bass303.h (../build.py STAND_INS). The FM-1's acid engine is under the GPL, whose terms
 * an app from a store can't keep: none of it is in the app, which plays nothing anyway. This has the names that
 * app/dsp/synth.c calls it by, silent, and what its page says of the cutoff (tests/host/app_core_test.c: as the FM-1's) */
#pragma once
#include <stdint.h>
#include "fastmath.h"

enum {
    BASS303_ACCDEC, BASS303_ACCENT, BASS303_AMPDEC, BASS303_CUTOFF, BASS303_DECAY, BASS303_DRIVE, BASS303_DRVTYPE, BASS303_ENVMOD,
    BASS303_FBHPF, BASS303_RESO, BASS303_SHAPER, BASS303_SLIDE, BASS303_SOFTATK, BASS303_TUNE, BASS303_VOLUME, BASS303_WAVE
};
typedef struct { uint8_t gate, idle; } bass303_t;

static inline void bass303_init(bass303_t *b) { b->gate = 0, b->idle = 1; }
static inline void bass303_set(bass303_t *b, int pot, int v) { (void)b, (void)pot, (void)v; }
static inline int bass303_get(const bass303_t *b, int pot) { return (void)b, (void)pot, 0; }
static inline void bass303_pitch(bass303_t *b, float by) { (void)b, (void)by; }
static inline void bass303_note_on(bass303_t *b, int note, int accent, int slide) { (void)b, (void)note, (void)accent, (void)slide; }
static inline void bass303_note_off(bass303_t *b) { b->gate = 0; }
static inline void bass303_set_lite(bass303_t *b, int on) { (void)b, (void)on; }
static inline void bass303_render(bass303_t *b, float *out, int n)
{
    (void)b;
    while (n-- > 0)
        *out++ = 0.0f;
}
/* the knob's cutoff in Hz: from its middle up on the TB-303's own curve, 314 to 2394 Hz over the whole knob; below it
 * down to 60 Hz. As many octaves for each step on either side */
static inline float bass303_cutoff_hz(int v)
{
    const int up = v >= 64;
    return (up ? 314.0f : 60.0f) * fm_exp2f((float)v * (up ? 2.9305867f / 127.0f : 3.8645612f / 64.0f));
}
