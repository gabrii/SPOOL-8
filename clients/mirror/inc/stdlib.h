/* SPDX-License-Identifier: MPL-2.0 */
#pragma once
#include <stddef.h>
int abs(int v);
void abort(void);
void exit(int rc);
char *getenv(const char *n);
int atoi(const char *s);
void *malloc(size_t n);
void *calloc(size_t n, size_t s);
void free(void *p);
