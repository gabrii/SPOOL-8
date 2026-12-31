/* SPDX-License-Identifier: MPL-2.0 */
/* What the pages' code can reach of the platform and has no use for here: no flash, no card, no radio, no load */
static const uint8_t RES[] = {
#include "mir_res.h"                                 /* tools: the resource region's letters (the two biggest faces) */
};
const uint8_t *plat_res(uint32_t *len) { return *len = sizeof RES, RES; }
int plat_store_load(uint32_t obj, void *dst, uint32_t max) { return (void)obj, (void)dst, (void)max, -1; }
uint32_t plat_lock(void) { return 0; }
void plat_unlock(uint32_t f) { (void)f; }
uint32_t plat_cpu_pct(void) { return 0; }
uint32_t plat_cpu_peak_pct(void) { return 0; }
uint32_t plat_xruns(void) { return 0; }
int plat_cpu2_on(void) { return 1; }
int plat_cpu2_barred(void) { return 0; }
char mir_bt_nm(int row, int k) { return bt_nm[row][k]; }
int btdev_found(int i, char *name, int *rssi) { return (void)rssi, mir_bt_name(i, lst.bt == 2 ? mir_lv.sys.bta_found : 0, name); }
int btdev_ready(void) { return mir_lv.sys.ble_dev == BLE_DEV_READY; }
int btdev_busy(void) { return mir_lv.sys.ble_dev > BLE_DEV_SCANNING; }
const char *btdev_name(void) { return bt_nm[BT_ROWS - 1]; }
