/* SPDX-License-Identifier: MPL-2.0 */
/* (declared for the simulator's lines in the firmware's sources; none is reached) */
#pragma once
#include <stddef.h>
typedef struct mir_file FILE;
extern FILE *stdout, *stderr;
int printf(const char *f, ...);
int fprintf(FILE *o, const char *f, ...);
int snprintf(char *o, size_t n, const char *f, ...);
FILE *fopen(const char *p, const char *m);
int fclose(FILE *f);
size_t fread(void *p, size_t s, size_t n, FILE *f);
size_t fwrite(const void *p, size_t s, size_t n, FILE *f);
