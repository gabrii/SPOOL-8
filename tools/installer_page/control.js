// SPDX-License-Identifier: MPL-2.0
// LOOM-8 Control's installer: it only replaces a LOOM-8 that is on the FM-1 already, put there by LOOM-8's own installer
// (step 1 of the page), with the same build of LOOM-8 Control. LOOM-8's sounds, a card's files, the backups, m-bootloader
// and M-VAVE's own firmware are that site's; the package brings its resource region with it, and the update loader writes
// it. The update itself is fm1-base's (web/fm1ota.js). tools/make_installer_pages.py inlines this file in the page.
import { Updater, IS_MVAVE_LOADER } from "../../base/web/fm1ota.js";
import { productOf, logicalImage, checkUfw, ufwEntries } from "../../base/web/fm1pkg.js";

const problem = (code, detail = "") => Object.assign(new Error(code), { code, detail });

// an identity -> which LOOM-8 it is: { build: "std" | "sd", version: [major, minor, patch], or null when it doesn't say
// (a development build, or one too old to tell) }; null: not a LOOM-8 (app/fm1.toml id_prefix, and the card build's)
export function loomOf(text) {
  const m = /^FM-1_1([06])(\d*)$/.exec(text);
  if (!m) return null;
  const v = /^(\d\d)(\d\d)(\d\d)$/.exec(m[2]);
  return { build: m[1] === "0" ? "std" : "sd", version: v ? v.slice(1).map(Number) : null };
}
export const versionText = (v) => (v ? `${v[0]}.${v[1]}${v[2] ? "." + v[2] : ""}` : "");
export const compare = (a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2];

// who is on the USB cable. -> { build, version, resume: false }, or { build, resume: true } for an FM-1 in update mode
// that an install from here left there (left: the build it was writing). Throws notfound, other (no LOOM-8 on it:
// detail, its identity) or busy (in update mode, from another install)
export async function look(midi, left, log) {
  const dev = await new Updater(midi, log).findAny();
  if (!dev) throw problem("notfound");
  dev.link.close();
  if (/^ota-/i.test(dev.id.text)) {
    if (left && !IS_MVAVE_LOADER(dev.id)) return { build: left, resume: true };
    throw problem("busy", dev.id.text);
  }
  const loom = loomOf(dev.id.text);
  if (!loom) throw problem("other", dev.id.text);
  return { ...loom, resume: false };
}

// a package fetched and checked -> the image the FM-1 reads. Throws badpkg
export async function load({ pkg, product }) {
  let raw;
  try {
    const r = await fetch(pkg);
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    raw = new Uint8Array(await r.arrayBuffer());
  } catch (e) { throw problem("nofile", e.message); }
  try {
    if (productOf(raw) !== product) throw new Error("another identity");
    const image = logicalImage(raw);
    checkUfw(image);
    return image;
  } catch (e) { throw problem("badpkg", e.message); }
}

// the install, or the rest of one. say(step, percent): "check", "restart", "write", "finish"; writing(true) once the FM-1
// is in update mode, where only this package gets it out, and writing(false) when it is back. Throws fm1ota.js's codes
export async function install(midi, image, product, resume, say, writing, log) {
  const up = new Updater(midi, log);
  // the bar: the bytes the FM-1 reads. First the running firmware (the header, the loader's head twice, its body), then
  // the loader (the header, all of flash.bin, then the app again as it is written), or the share a fast install tells
  const ent = ufwEntries(image), fl = ent[0], ldr = ent[100];
  const CHECK = 0x800 + (ldr ? ldr.len : 0), WRITE = 0x420 + (fl ? 2 * fl.len - 0x4000 : image.length);
  const pct = (b) => Math.min(99, (b * 100) / (CHECK + WRITE));
  const step = (k, a, b, share) => {
    if (k === "start") say("check", 0);
    if (k === "verify") say("check", pct(Math.min(b, CHECK)));
    if (k === "loader") { writing(true); say("restart", pct(CHECK)); }
    if (k === "write") say("write", pct(CHECK + (share == null ? b : (share / 100) * WRITE)));
    if (k === "reboot") say("finish", 99);
  };
  if (!resume) await up.install(image, product, step);
  else if (!(await up.resume(image, step, product))) throw problem("stopped");
  writing(false);
}
