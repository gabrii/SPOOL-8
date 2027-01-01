/* SPDX-License-Identifier: MPL-2.0 */
/* The companion app has a stand-in of its own for the acid engine (clients/mirror/core/bass303.h): what it says of the
 * cutoff is what the FM-1's engine does, at each of the knob's places, in the digits that the page shows.
 *   cc -Iclients/mirror/core -Ibase/include tests/host/app_core_test.c app/dsp/bass303.c */
#include <stdio.h>
#define bass303_cutoff_hz app_cutoff_hz
#include "bass303.h"
#undef bass303_cutoff_hz
float bass303_cutoff_hz(int v);                      /* (app/dsp/bass303.c) */

static int shown(float hz) { return hz < 1000.0f ? (int)(hz + 0.5f) : 10000 + (int)(hz * 0.01f + 0.5f); }   /* (synth.c hz_text) */
int main(void)
{
    int bad = 0;
    for (int v = 0; v < 128; v++)
        if (shown(app_cutoff_hz(v)) != shown(bass303_cutoff_hz(v)))
            printf("cutoff %d: %f Hz in the app, %f on the FM-1\n", v, app_cutoff_hz(v), bass303_cutoff_hz(v)), bad++;
    puts(bad ? "APP CORE TEST FAILED" : "app core test passed");
    return bad != 0;
}
