/* SPDX-License-Identifier: MPL-2.0 */
/* What the compiler itself calls of the C library (a struct copied, cleared), for the targets built without one (the
 * browser, Android). The code's own copies: trace.h */
#include <stddef.h>
#include <stdint.h>
#define FN __attribute__((used, visibility("hidden"), no_builtin))
#undef memcpy
#undef memmove
#undef memcmp
FN void *memmove(void *d, const void *s, size_t n)
{
    uint8_t *o = d;
    const uint8_t *p = s;
    if (o <= p)
        for (size_t i = 0; i < n; i++)
            o[i] = p[i];
    else
        while (n--)
            o[n] = p[n];
    return d;
}
FN void *memcpy(void *restrict d, const void *restrict s, size_t n) { return memmove(d, s, n); }
FN void *memset(void *d, int c, size_t n)
{
    for (uint8_t *o = d; n--; )
        *o++ = (uint8_t)c;
    return d;
}
FN int memcmp(const void *a, const void *b, size_t n)
{
    const uint8_t *p = a, *q = b;
    for (; n--; p++, q++)
        if (*p != *q)
            return *p - *q;
    return 0;
}
