/* SPDX-License-Identifier: MPL-2.0 */
/* The FM-1's screen in the companion app: LOOM-8's own pages (app/pages.c and what they need), compiled for the phone or
 * the browser, drawing from the values the FM-1 sends (app/mirror.h) into a list of shapes and texts (gfx_list.h) the
 * app paints at its own size. Nothing of it plays or saves: only what the draws reach stays in the build
 * (tools/build.py), and it needs no C library.
 *
 * Which values a page reads is found out as it draws: every load is traced (-fsanitize-coverage=trace-loads), the
 * chunks read are the ones watched, and a band drawn from one that has not come yet is not shown until it has. */
#include "plat_mir.h"
#include "gfx.c"
#include "app.c"
#include "plat_none.c"
#include "api.c"
