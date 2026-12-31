/* SPDX-License-Identifier: MPL-2.0 */
/* Included first in every unit of the core (tools/build.py): a copy is a read too, and the compiler's tracing of the
 * loads (core.c) sees none made by a call. Built with -fno-builtin, so that it makes no copy out of a loop by itself */
#pragma once
#include <stddef.h>
#include <string.h>
void *mir_copy(void *d, const void *s, size_t n);
int mir_differ(const void *a, const void *b, size_t n);
#undef memcpy
#undef memmove
#undef memcmp
#define memcpy mir_copy
#define memmove mir_copy
#define memcmp mir_differ
