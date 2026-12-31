/* SPDX-License-Identifier: MPL-2.0 */
/* What the pages ask the engine and the platform, answered with what the FM-1 sent (controller.h mir_lv): no engine
 * runs here. Included by app.c between the engine and the pages */
#pragma once
#include "smp.h"
static void mir_wait(void);                          /* what is drawn now needs something else first (api.c) */
#define engine_delay_len(t, q) ((void)(t), (void)(q), mir_lv.slot.dlen)

int plat_battery(void) { return mir_lv.sys.batt; }
int plat_ble_linked(void) { return mir_lv.sys.ble_linked; }
int plat_ble_device(void) { return mir_lv.sys.ble_dev; }
int32_t plat_ble_passkey(void) { return mir_lv.sys.passkey; }
int plat_bta_state(void) { return mir_lv.sys.bta_st; }
static int mir_bt_name(int i, int n, char *t, int len)   /* (into its own place: it is there) */
{
    extern char mir_bt_nm(int row, int k);
    int k = 0;
    if (i >= n)
        return 0;
    for (; k < len && mir_bt_nm(i, k); k++)          /* (t has a byte more: plat.h) */
        t[k] = mir_bt_nm(i, k);
    t[k] = 0;
    return 1;
}
int plat_bta_known(int i, char *t) { return mir_bt_name(i, mir_lv.sys.bta_known, t, 16); }
int plat_bta_found(int i, char *t) { return mir_bt_name(mir_lv.sys.bta_known + i, mir_lv.sys.bta_known + mir_lv.sys.bta_found, t, 16); }
char mir_ver[12];
#ifdef MIR_PLAY                                      /* (the tests: as the FM-1 shows it) */
__attribute__((visibility("default"))) int mir_large;
#define TYPE_DRAWN() (mir_large && large_type())
#else
#define TYPE_DRAWN() 0
#endif
int plat_cpu_396(void) { return mir_lv.sys.has >> 3 & 1; }
int mir_debugpg(void) { return mir_lv.sys.has >> 4 & 1; }
#undef CYMBALS_OK
#define engine_core2_state() (mir_lv.sys.has >> 5 & 3)
#define CYMBALS_OK() (mir_lv.sys.has >> 2 & 1)
static int mir_room(int bit) { return (int)(mir_lv.sys.room >> bit & 1u); }
static int mir_slice(synth_slice_t *q)
{
    *q = mir_lv.slice;
    return q->smp >= 0;
}
/* (tartan's picture: the conductor's key, scale and chord, which the engine gives its synth: engine.c) */
static void mir_tartan(const uint8_t *p, int ch, float *semis, float *lvl, float *pan)
{
    uint8_t nt[SNOTES];
    const int n = notes_unpack(seq.brain_chord, nt);
    synth_conductor(seq.brain_key, BRAIN_SCALE[seq.brain_scale % NBS], nt, n);
    tartan_voices(p, ch, semis, lvl, pan);
}
#define tartan_voices mir_tartan
#define engine_glfo_now() (mir_lv.mod.glfo)
#define engine_duck_now(t) ((void)(t), mir_lv.mod.duck)
#define engine_slice_at(t, q) ((void)(t), mir_slice(q))
#define engine_slot_room(t, q) mir_room((t) * 2 + (q))
#define engine_fx_room(k) mir_room(2 * NTRK + (k))
#define engine_master_room() mir_room(2 * NTRK + 2)
static void mir_held(uint32_t m[4]);                /* (the page clears play_m first: as it came) */
#define engine_trk_held(t, m) mir_held(m)
static int mir_grains(int32_t *pos, uint8_t *lvl, uint32_t n);
#define engine_tulle_grains(t, p, l, n) mir_grains(p, l, n)
#if LOOM_CARD
int plat_sd_state(void) { return mir_lv.card.sd; }
#define synth_card_load() ((float)mir_lv.card.load)
#define engine_trk_notes(t, m) ((void)(t), (void)memcpy(m, mir_lv.card.on, sizeof mir_lv.card.on))
#endif
