/* SPDX-License-Identifier: MPL-2.0
 * The chord sets (app/seq/padsets.h) for the site's keys (chords.js), in C and from F3 up, the FM-1's first key: a line of JSON,
 * [["pop 1", [["C", [60, 64, 67], NEXT, BORROWED], ... eight], ... the 24 sets]. NEXT: bit i, chord i goes well after it
 *   cc -Iapp/seq -o chords tools/installer_page/chords.c app/seq/pattern.c */
#include <stdio.h>
#include "padsets.h"
uint32_t pat_lock(void) { return 0; }   /* (pattern.c's page lock: no interrupt here) */
void pat_unlock(uint32_t f) { (void)f; }
/* the app's own words: NOTE_NAME and CH_SUF (app/pages.c); tests/host/installer_page_test.mjs has them compared */
static const char *const NOTE[12] = {"C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"};
static const char *const SUF[CQ_N - 1] = {"", "m", "7", "maj7", "m7", "dim", "aug", "sus2", "sus4", "dim7", "m7b5",
                                          "6", "m6", "add9", "madd9", "7sus4", "mMaj7", "5", "9", "m9", "maj9", "m11"};

int main(void)
{
    for (int s = 0; s < NPADSET; s++) {
        uint16_t c[NPAD];
        for (int i = 0; i < NPAD; i++)
            c[i] = (uint16_t)pad_code(s, i);
        printf("%s[\"%s%d\",[", s ? "," : "[", nm_at(PADFAM_N, s / 3), s % 3 + 1);
        for (int i = 0; i < NPAD; i++) {
            uint8_t nt[SNOTES];
            const int n = pad_notes(c[i], 0, 53, nt);
            const uint32_t m = pads_marks(c, i);
            printf("%s[\"%s%s\",[", i ? "," : "", NOTE[pad_root(c[i], 0)], SUF[pad_quality(c[i]) - 1]);
            for (int k = 0; k < n; k++)
                printf("%s%d", k ? "," : "", nt[k]);
            printf("],%u,%u]", (unsigned)(m >> NPAD & 0xFFu), (unsigned)(m >> i & 1u));
        }
        printf("]]");
    }
    puts("]");
    return 0;
}
