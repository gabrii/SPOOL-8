/* SPDX-License-Identifier: MPL-2.0 */
/* The screen mirror (mirror.h) in the host simulator, for tests/mirror/run.py: with LOOM_MIRROR=LIBRARY (the companion
 * app's core, clients/mirror/build.py test) a script runs with that app linked to it. Its messages go to the core and
 * the core's requests come back; after each frame the core's picture is compared with the screen. LOOM_MIRROR_OUT=FILE
 * gets the counts as the script ends; LOOM_MIRROR_SHOT=FILE.ppm the first two that differ (the screen left, the
 * core's right; of page LOOM_MIRROR_PAGE only, with LOOM_MIRROR_STUCK two that stay so). LOOM_MIRROR_SEEN=FILE: where
 * the pages read what no chunk has (run.py names it). LOOM_MIRROR_REC=FILE: every message, frame and request, for
 * replay.mjs to run through the browser's build. LOOM_MIRROR_RATE=BYTES a frame and LOOM_MIRROR_LAG=FRAMES each way: a
 * link as slow as Bluetooth's (else what is sent is there at once). LIBRARY can also be the build of what the app shows
 * (build.py app): then the page is compared, and in the header what the FM-1 says for a moment */
#include <dlfcn.h>
static struct {
    int (*feed)(int, const uint8_t *, int), (*frame)(uint32_t), (*ask)(uint8_t *), (*waits)(void);
    const int16_t *(*list)(void);
    void (*reset)(void), (*play)(void), (*peaks)(const uint16_t *, uint32_t);
    const uint32_t *stats;                          /* (frames left halfway) */
    const int *app;                                 /* (the page without the header, the knobs and the lists: plat_mir.h MIR_APP) */
    const uintptr_t *seen;                          /* (reads of what no chunk has) */
    uint16_t (*px)[240 * 240];                      /* what its pages draw, and its list played back (core/gfx_play.h) */
    FILE *rec, *pic;
    uint32_t at, quiet;                             /* hsx_out read so far; frames since it lacked a value */
    uint32_t moved, lacks;                          /* when either picture last changed; since when it lacks one */
    int rate, lag, budget;
    uint32_t had[8], asks_r, asks_w;                /* hsx_n as it was some frames ago; the requests on their way */
    struct { long due; uint8_t n, a[16]; } asks[64];
    uint16_t waits_ms[4096];                        /* how long each wait for a value took, on which page */
    uint8_t waits_at[4096];
    int nwaits;
    long frames, settled, bad, list_bad, waited, tx, rx, msgs;
    int worst, list_worst, wait_ms;
    long says;                                      /* (frames with a message, the app's) */
    uint32_t told, asked;                           /* the FM-1 answered; when it was asked to */
    int drew, old;                                  /* something drawn since the link; or not, and it said it waits for nothing */
    struct { long n, bad, stuck; int worst; } page[128];   /* (stuck: neither picture moved for STUCK_MS, or a pixel of a still page is wrong so long) */
} hm;
#define HM_BLE 96                                    /* (controller.c CTL_BQ: what waits for Bluetooth at most) */
#define STUCK_MS 400u                               /* (the FM-1 draws some changes 160 ms late: the mirror is first) */
static void hm_w32(uint32_t v) { fwrite(&v, 4, 1, hm.rec); }
static void hm_send(const uint8_t *a, uint32_t n, uint8_t cmd)
{
    uint8_t f[40] = {0x7D, 0x4C, 0x50, 0x01, cmd, 1};
    memcpy(f + 6, a, n);
    hm.rx += n + 8u;
    ctl_rx(f, n + 6u, TO_USB);
}
static void hm_link(void)                           /* as the app when it links: hello, and the mirror on */
{
    hm.quiet = 0, hm.told = hm.drew = 0, hm.asked = hm.lacks = plat_ms();   /* (no link: nothing to wait for yet) */
    hm.at = hsx_n, hm.asks_r = hm.asks_w;
    for (int i = 0; i < 8; i++)
        hm.had[i] = hsx_n;
    hm.reset();
    hm.frame(plat_ms());
    if (hm.rec)
        hm_w32(1), hm_w32(plat_ms());
    hm_send((const uint8_t[]){LCP_CAP_METERS | LCP_CAP_DRUM_HITS | LCP_CAP_STATE, 0, 60}, 3, LCP_CMD_HELLO);
    hm_send((const uint8_t[]){1}, 1, LCP_CMD_WATCH);
}
static void hm_out(void)
{
    const char *o = getenv("LOOM_MIRROR_OUT");
    FILE *f = o ? fopen(o, "w") : 0;
    if (!f)
        return;
    fprintf(f, "%ld %ld %ld %d %ld %d %ld %ld %ld %ld %d %u %ld\n", hm.frames, hm.settled, hm.bad, hm.worst, hm.list_bad, hm.list_worst,
            hm.waited, hm.tx, hm.msgs, hm.rx, (hm.told || !plat_usb_session()) && !hm.old ? hm.wait_ms : 9999, *hm.stats, hm.says);
    /* (never answered, or the last link's picture given for this one's: a fault) */
    for (int i = 0; i < hm.nwaits; i++)
        fprintf(f, "%d:%d%c", hm.waits_ms[i], hm.waits_at[i], i == hm.nwaits - 1 ? '\n' : ' ');
    if (!hm.nwaits)
        fprintf(f, "\n");
    for (int i = 0; i < 128; i++)
        if (hm.page[i].bad)
            fprintf(f, "%d %ld %ld %d %ld\n", i, hm.page[i].bad, hm.page[i].n, hm.page[i].worst, hm.page[i].stuck);
    fclose(f);
    const char *seen = getenv("LOOM_MIRROR_SEEN");  /* (what the pages read there and no chunk has, as places in the core) */
    FILE *g = seen && hm.seen ? fopen(seen, "w") : 0;
    for (int i = 0; g && i < 4096; i++)
        if (hm.seen[i])
            fprintf(g, "%lx\n", (unsigned long)(hm.seen[i] - (uintptr_t)hm.frame));
    if (g)
        fclose(g);
}
static void hm_shot(int page)
{
    static int done;
    const char *o = getenv("LOOM_MIRROR_SHOT"), *p = getenv("LOOM_MIRROR_PAGE");
    FILE *f;
    if (done || !o || (p && atoi(p) != page) || !(f = fopen(o, "wb")))
        return;
    done = 1;
    fprintf(f, "P6 480 240 255\n");
    for (int i = 0; i < 480 * 240; i++) {
        const uint16_t b = (i % 480 < 240 ? fb : hm.px[0])[i / 480 * 240 + i % 240], v = (uint16_t)(b << 8 | b >> 8);
        fputc((v >> 11) * 255 / 31, f), fputc((v >> 5 & 63) * 255 / 63, f), fputc((v & 31) * 255 / 31, f);
    }
    fclose(f);
}
static int hm_far(uint16_t a, uint16_t b)           /* more than a list's rounding apart */
{
    const int x = (uint16_t)(a << 8 | a >> 8), y = (uint16_t)(b << 8 | b >> 8);
    return abs((x >> 11) - (y >> 11)) > 3 || abs((x >> 5 & 63) - (y >> 5 & 63)) > 7 || abs((x & 31) - (y & 31)) > 3;
}
static void host_mirror(void)                       /* (ui.c, at the end of each frame) */
{
    static int on = -1;
    if (on < 0) {
        const char *so = getenv("LOOM_MIRROR"), *rec = getenv("LOOM_MIRROR_REC");
        void *d = so ? dlopen(so, RTLD_NOW) : 0;
        if (so && !d) {
            fprintf(stderr, "LOOM_MIRROR: %s\n", dlerror());
            exit(2);
        }
        if ((on = d != 0) != 0) {
#define HM(f) *(void **)&hm.f = dlsym(d, "mir_" #f)
            HM(feed), HM(frame), HM(ask), HM(waits), HM(list), HM(reset), HM(play), HM(peaks), HM(px), HM(stats), HM(seen), HM(app);
#undef HM
            hm.rec = rec ? fopen(rec, "wb") : 0;
            hm.rate = getenv("LOOM_MIRROR_RATE") ? atoi(getenv("LOOM_MIRROR_RATE")) : 0;
            hm.lag = getenv("LOOM_MIRROR_LAG") ? atoi(getenv("LOOM_MIRROR_LAG")) & 7 : 0;
            hm.pic = getenv("LOOM_MIRROR_PIC") ? fopen(getenv("LOOM_MIRROR_PIC"), "wb") : 0;
            *(int *)dlsym(d, "mir_large") = !hm.rec && !hm.pic && !*hm.app;   /* (large type where a script sets it: the app itself has none) */
            atexit(hm_out);
            hm_link();
        }
    }
    if (!on)
        return;
    if (!ctl.ports || !mir_on) {                    /* (it restarted: the app links again) */
        hm_link();
        return;
    }
    if (hm.at > hsx_n)                              /* (the script's own sysex_out) */
        hm.at = 0;
    const long tx = hm.tx;
    const uint32_t from = hm.at;
    hm.had[hm.frames & 7] = hsx_n;
    const uint32_t there = hm.lag ? hm.had[(hm.frames - hm.lag) & 7] : hsx_n;
    hm.budget = hm.budget + hm.rate > HM_BLE ? HM_BLE : hm.budget + hm.rate;
    while (hm.at < there) {
        const uint8_t *f = hsx_out + hm.at;
        uint32_t n = 1;
        while (hm.at + n < hsx_n && f[n - 1] != 0xF7)
            n++;
        if (hm.rate && (hm.budget -= (int)n) < 0) {
            hm.budget += (int)n;
            break;
        }
        hm.at += n;
        hm.tx += n, hm.msgs++;
        if (n > 7 && f[1] == 0x7D && f[2] == 0x4C && f[3] == 0x50)
            hm.told |= f[5] == LCP_MSG_MIRROR_INFO, hm.feed(f[5], f + 6, (int)n - 7);
    }
    if (!hm.told && plat_ms() - hm.asked >= 500u)   /* (its answer lost, the ring full: again, as ScreenMirror.kt) */
        hm.asked = plat_ms(), hm_send((const uint8_t[]){1}, 1, LCP_CMD_WATCH);
    if (hm.rec)
        hm_w32(2), hm_w32(plat_ms()), hm_w32(hm.at - from), fwrite(hsx_out + from, 1, hm.at - from, hm.rec);
    if (hsx_n > HSX_KEEP / 2u && hm.at == hsx_n)
        hsx_n = hm.at = 0, memset(hm.had, 0, sizeof hm.had);
    if (!hm.rec)
        hm.peaks(ui_peak, pic_f);                   /* (the meters come rounded; the pictures' clock is each side's own) */
    const int words = hm.frame(plat_ms());
    hm.drew |= words > 0, hm.old |= !hm.drew && !hm.waits();
    if (hm.rec) {
        uint32_t h = 2166136261u;
        const uint8_t *l = (const uint8_t *)hm.list();
        for (int i = 0; i < words * 2; i++)
            h = (h ^ l[i]) * 16777619u;
        hm_w32((uint32_t)words), hm_w32(h);
    }
    hm.play();
    uint8_t a[16];
    for (int n; (n = hm.ask(a)) > 0;) {
        if (hm.rec)
            hm_w32((uint32_t)n), fwrite(a, 1, (size_t)n, hm.rec);
        const uint32_t w = hm.asks_w++ & 63;
        hm.asks[w].due = hm.frames + hm.lag, hm.asks[w].n = (uint8_t)n;
        memcpy(hm.asks[w].a, a, (size_t)n);
    }
    for (; hm.asks_r != hm.asks_w && hm.asks[hm.asks_r & 63].due <= hm.frames; hm.asks_r++)
        hm_send(hm.asks[hm.asks_r & 63].a, hm.asks[hm.asks_r & 63].n, LCP_CMD_WATCH);
    if (hm.rec)
        hm_w32(0);
    hm.frames++;
    hm.waited += hm.waits() != 0;
    if (!hm.told)
        hm.lacks = plat_ms();                       /* (a value's wait: from the answer on) */
    hm.quiet = hm.waits() || hm.tx - tx > (long)HSX_RING ? 0 : hm.quiet + 1;   /* (much changed at once: more is to come) */
    hsx_q = !hm.rate ? 0 : hsx_n - hm.at < HM_BLE ? HSX_RING - (HM_BLE - (hsx_n - hm.at)) / 3u : HSX_RING;   /* (packets of 3) */
    if (hm.waits()) {
        if ((int)(plat_ms() - hm.lacks) > hm.wait_ms)
            hm.wait_ms = (int)(plat_ms() - hm.lacks);
    } else {
        if (plat_ms() - hm.lacks > 20u && hm.nwaits < 4096)
            hm.waits_at[hm.nwaits] = (uint8_t)((lst.open ? 64 : 0) + ui.page), hm.waits_ms[hm.nwaits++] = (uint16_t)(plat_ms() - hm.lacks);
        hm.lacks = plat_ms();
    }
    static uint16_t was[2][240 * 240];
    const int from_px = *hm.app ? 240 * 20 : 0, to_px = *hm.app ? 240 * 158 : 240 * 240;   /* (what is compared) */
    const size_t npx = (size_t)(to_px - from_px) * 2u;
    if (memcmp(was[0], fb + from_px, npx) || memcmp(was[1], hm.px[0] + from_px, npx))
        memcpy(was[0], fb + from_px, npx), memcpy(was[1], hm.px[0] + from_px, npx), hm.moved = plat_ms();
    const int page = (lst.open ? 64 : 0) + ui.page;
    if (hm.pic) {                                   /* (the app's picture alone, whatever type the FM-1 has: run.py's types) */
        uint32_t h = 2166136261u;
        for (int i = 0; i < 240 * 240; i++)
            h = (h ^ hm.px[0][i]) * 16777619u;
        const uint32_t w[3] = {plat_ms(), hm.quiet < 2 ? 0xFFFFFFFFu : (uint32_t)page, h};
        fwrite(w, 4, 3, hm.pic);
        if (getenv("LOOM_MIRROR_PIC_MS") && (uint32_t)atoi(getenv("LOOM_MIRROR_PIC_MS")) == plat_ms())
            hm_shot(page);
        return;
    }
    /* since when each pixel differs: a wrong step beside a playhead that moves on. Only on the pages of the sequencer,
     * where nothing runs by itself (an LFO's wave, a kit's flashes fading, the meters: each side has its own; Arrange's
     * fall from the top when it is drawn within 250 ms of a start, as only this one can) */
    static uint32_t odd[240 * 240];
    int none = 0;                                   /* (the app's: the page under a list; the small type is all it has) */
    if (*hm.app) {
        none = lst.open || ui.ask || large_type();
#if LOOM_CARD
        none |= cfb.on;
#endif
    }
    const int still = lst.open || (ui.page <= P_EUC && (ui.page != P_ARRANGE || plat_ms() > 2500u)) || ui.page == P_THROWS ||
                      (ui.page >= P_PLAYERS && ui.page <= P_WEAVE) || ui.page == P_MOD || ui.page == P_NOFX;
    for (int i = from_px; i < to_px; i++)
        odd[i] = !still || none || fb[i] == hm.px[0][i] ? 0 : odd[i] ? odd[i] : hm.quiet < 2 ? 0 : plat_ms();
    if (hm.quiet < 2 || none)
        return;
    int bad = 0, list = 0, old = 0;
    static uint32_t apart;                          /* (since when that header differs: the page's changes are not its own) */
    if (*hm.app) {                                  /* its header: what the FM-1 says, else nothing */
        const int says = plat_ms() < ui.msg_until || BT_PASSKEY() >= 0 || ((seq.count_in || seq.rec_wait) && playing());
        for (int i = 0; i < from_px; i++)
            bad += hm.px[0][i] != (says ? fb[i] : hm.px[0][0]);
        hm.says += says;
        apart = !bad ? 0 : apart ? apart : plat_ms();
        old = apart && plat_ms() - apart > STUCK_MS;
    }
    const int head = bad;
    for (int i = from_px; i < to_px; i++)
        old += odd[i] && plat_ms() - odd[i] > STUCK_MS,
        bad += fb[i] != hm.px[0][i], list += hm.px[0][i] != hm.px[1][i] && hm_far(hm.px[0][i], hm.px[1][i]);
    hm.settled++, hm.page[page].n++;
    hm.bad += bad != 0, hm.page[page].bad += bad != 0, hm.list_bad += list != 0;
    hm.worst = bad > hm.worst ? bad : hm.worst, hm.list_worst = list > hm.list_worst ? list : hm.list_worst;
    hm.page[page].worst = bad > hm.page[page].worst ? bad : hm.page[page].worst;
    if (!bad)
        return;
    const int stuck = old || (bad > head && plat_ms() - hm.moved > STUCK_MS);
    hm.page[page].stuck += stuck;
    if (stuck || !getenv("LOOM_MIRROR_STUCK"))
        hm_shot(page);
}
