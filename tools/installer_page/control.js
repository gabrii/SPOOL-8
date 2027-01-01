// SPDX-License-Identifier: MPL-2.0
// SPOOL-8's installer: over any firmware an FM-1 runs, all in one go. The update itself is fm1-base's
// (web/fm1ota.js), and what LOOM-8's own installer does before and after it (LOOM-8's sounds into the sample bank or onto
// the card, the user's samples kept) is app/web/install_app.js and install_card.js. m-bootloader and M-VAVE's own firmware
// are LOOM-8's site's. tools/make_installer_pages.py inlines this file in the page.
import { Updater, IS_MVAVE_LOADER } from "../../base/web/fm1ota.js";
import { productOf, logicalImage, checkUfw, ufwEntries } from "../../base/web/fm1pkg.js";

const problem = (code, detail = "") => Object.assign(new Error(code), { code, detail });

// an identity -> which LOOM-8 it is, or SPOOL-8, which has the same ones: { build: "std" | "sd", version: [major, minor, patch], or null when it doesn't say
// (a development build, or one too old to tell) }; null: not a LOOM-8 (app/fm1.toml id_prefix, and the card build's)
export function loomOf(text) {
  const m = /^FM-1_1([06])(\d*)$/.exec(text);
  if (!m) return null;
  const v = /^(\d\d)(\d\d)(\d\d)$/.exec(m[2]);
  return { build: m[1] === "0" ? "std" : "sd", version: v ? v.slice(1).map(Number) : null };
}
export const versionText = (v) => (v ? `${v[0]}.${v[1]}${v[2] ? "." + v[2] : ""}` : "");
export const compare = (a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2];

const updater = (midi, log, picked = []) => {
  const up = new Updater(midi, log);
  for (const name of picked) up.allow(name);
  return up;
};

// who is on the USB cable. -> { build, version, ours, resume: false } (build null: it has another firmware; ours: its USB name
// is SPOOL-8's. It is LOOM-8's too in 0.47-3 and older, and on a Mac that saw this FM-1 with that name before: macOS keeps the first),
// or { build, resume: true } for an FM-1 in update mode (build: what an install from here was writing, left; null when it was another's).
// picked: ports to ask too, whatever they are called. Throws notfound (detail: the ports it didn't ask), foreign (in
// M-VAVE's own update mode) or open (M-VAVE's Open firmware, which takes only M-VAVE's)
export async function look(midi, left, log, picked) {
  const up = updater(midi, log, picked), dev = await up.findAny();
  if (!dev) throw problem("notfound", up.ports().filter((name) => !up.askable(name)));
  dev.link.close();
  if (/^ota-/i.test(dev.id.text)) {
    if (IS_MVAVE_LOADER(dev.id)) throw problem("foreign", dev.id.text);
    return { build: left || null, resume: true };
  }
  if (dev.id.open) throw problem("open", dev.id.text);
  return { build: null, version: null, ...loomOf(dev.id.text), ours: /SPOOL-8/i.test(dev.name), resume: false };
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
export async function install(midi, image, product, resume, say, writing, log, picked) {
  const up = updater(midi, log, picked);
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

// the package brought the resource region (jacquard's wavetables, the 909's cymbals, the large letters) and the update
// loader wrote it. Asked for here again: an FM-1 that has it says so at once, and one that doesn't takes it now
export async function resources(midi, { res, product }, say, log, picked) {
  const r = await fetch(res);
  if (!r.ok) throw problem("nofile", `HTTP ${r.status}`);
  const why = await updater(midi, log, picked).installRes(new Uint8Array(await r.arrayBuffer()), product, (p) => say("resources", p));
  if (why) throw problem("resources", why);
}
