/* SPDX-License-Identifier: MPL-2.0 */
/* fuzz CORE FROM TO: the companion app's core (clients/mirror/build.py test) given values that no FM-1 has: each chunk
 * that it asks for comes with random bytes, or changes later by a few. It may draw what it likes, but has to come back
 * from every frame (core/guard.h), and with the right values after the wrong ones it has to run on. One seed a session */
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static uint32_t rnd_s;
static uint32_t rnd(uint32_t n) { return rnd_s = rnd_s * 1664525u + 1013904223u, (uint32_t)((uint64_t)(rnd_s ^ rnd_s >> 15) * n >> 32); }
static int (*feed)(int, const uint8_t *, int), (*frame)(uint32_t), (*ask)(uint8_t *), (*waits)(void);
static void (*reset)(void);
static uint16_t slot[128];
static void chunk(uint32_t c, int kind)
{
    uint8_t b[40] = {c & 127, (uint8_t)(c >> 7), 0}, *p = b + 3;
    if (kind) {                                      /* (every byte of its four groups, and their top bits) */
        b[2] = 0x7C;
        for (int i = 0; i < 28; i++) {
            if (i % 7 == 0)
                *p++ = 127;
            *p++ = (uint8_t)(kind == 1 ? rnd(128) : rnd(4) ? rnd(3) : rnd(128));
            if (i % 7 == 6)
                *p++ = (uint8_t)(rnd(3) ? 0 : rnd(128));
        }
    }
    feed(0x57, b, (int)(p - b));
}
int main(int n, char **v)
{
    void *d = dlopen(n > 3 ? v[1] : "", RTLD_NOW);
    if (!d)
        return puts(dlerror()), 2;
    *(void **)&feed = dlsym(d, "mir_feed"), *(void **)&frame = dlsym(d, "mir_frame"), *(void **)&ask = dlsym(d, "mir_ask");
    *(void **)&waits = dlsym(d, "mir_waits"), *(void **)&reset = dlsym(d, "mir_reset");
    const uint32_t *stats = dlsym(d, "mir_stats");
    uint8_t info[8] = {0, 0, 96};
    uint32_t id = 0, ms = 1000;
    while (reset(), info[0] = id & 127, info[1] = (uint8_t)(id >> 7), id < 1u << 14 && feed(0x58, info, 8) != 1)
        id++;                                        /* (its version's number: the one that it takes) */
    for (int seed = atoi(v[2]); seed < atoi(v[3]); seed++) {
        rnd_s = (uint32_t)seed * 2654435761u;
        if (getenv("SEED"))
            fprintf(stderr, "seed %d\n", seed);
        reset();
        feed(0x58, info, 8);
        memset(slot, 0xFF, sizeof slot);
        const int mild = seed % 3;                   /* (0: all bytes random, else mostly small ones) */
        for (int f = 0; f < 340; f++) {
            uint8_t a[16];
            const int right = f >= 300;              /* (all 0, as an FM-1 could have them) */
            if (f == 300)
                for (int s = 0; s < 128; s++)
                    if (slot[s] != 0xFFFF)
                        chunk(slot[s], 0);
            frame(ms += 16);
            for (int k; (k = ask(a)) > 0;)
                for (int r = 1, s = a[0]; r + 2 < k; r += 3)
                    for (int i = 0; i < a[r]; i++, s++) {
                        slot[s & 127] = (uint16_t)(a[r + 1] + (a[r + 2] << 7) + i);
                        if (right || rnd(8))         /* (some are lost) */
                            chunk(slot[s & 127], right ? 0 : 1 + (mild > 0));
                    }
            for (int k = right ? 0 : (int)rnd(4); k > 0; k--) {
                const uint16_t c = slot[rnd(4) ? rnd(96) : rnd(6)];
                if (c != 0xFFFF)
                    chunk(c, 1 + (mild > 0));
            }
        }
        if (waits())
            return printf("seed %d: it does not get over the wrong values\n", seed), 1;
    }
    printf("%u %u\n", stats[0], stats[1]);
    return 0;
}
