/* SPDX-License-Identifier: MPL-2.0 */
/* The FM-1's screen, drawn here: what the app calls. One FM-1 at a time, one thread.
 * mir_reset on connecting; every message of the mirror's (LCP_MSG_MIRROR_INFO, _CHUNK, _TRACK_METERS, _DRUM_HITS) into
 * mir_feed; then each frame mir_frame, whose list (gfx_list.h) has the bands that changed, and mir_ask until it
 * returns 0: each time the arguments of an LCP_CMD_WATCH to send. */
#pragma once
#include <stdint.h>
#define API __attribute__((used, visibility("default")))
enum { MIR_WAITING, MIR_RUNNING, MIR_OTHER };        /* OTHER: another firmware's values; the app does not fit it */

void mir_reset(void);
int mir_feed(int msg, const uint8_t *body, int n);   /* a message's bytes after its number; -> the state */
int mir_frame(uint32_t ms);                          /* the app's clock; -> the list's words */
const int16_t *mir_list(void);
int mir_ask(uint8_t *out);                           /* out: 16 bytes; -> how many are used */
uint8_t *mir_io(void);                               /* 256 bytes of the core's memory: where an app that cannot pass its own
                                                      * (the browser's) puts a message and finds what mir_ask says */
int mir_waits(void);                                 /* a bit each band still waiting for its values */
