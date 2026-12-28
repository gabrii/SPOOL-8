// SPDX-License-Identifier: MPL-2.0
// The site's installer (tools/installer_page/control.js) on a fake WebMIDI: which FM-1s it takes, and a whole install,
// each part of the package read back as an FM-1 reads it. What the update loader does with it is fm1-base's to test
// (base/tests/installer_fast_test.mjs, against the real one).
//   node tests/host/installer_page_test.mjs
import { readFileSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
// the files as the page has them: one script (tools/make_installer_pages.py script())
const strip = (s) => s.replace(/^export\s+/gm, "").replace(/^import .*?;\n/gm, "");
const lib = ["base/web/fm1ports.js", "base/web/fm1pkg.js", "base/web/fm1ota.js", "tools/installer_page/control.js"]
  .map((f) => strip(readFileSync(path.join(ROOT, f), "utf8"))).join("\n");
const file = path.join(mkdtempSync(path.join(tmpdir(), "control-")), "page.mjs");
writeFileSync(file, `${lib}\nexport { loomOf, compare, versionText, look, install, pack7, unpack7 };\n`);
const { loomOf, compare, versionText, look, install, pack7, unpack7 } = await import(pathToFileURL(file));

let fails = 0;
const check = (ok, msg) => { console.log(`${msg.padEnd(74)} ${ok ? "ok" : "FAIL"}`); if (!ok) fails++; };
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

// ---- identities
check(same(loomOf("FM-1_10004500"), { build: "std", version: [0, 45, 0] }), "FM-1_10004500: LOOM-8 0.45");
check(same(loomOf("FM-1_16004201"), { build: "sd", version: [0, 42, 1] }), "FM-1_16004201: LOOM-8 SD 0.42.1");
check(same(loomOf("FM-1_1000"), { build: "std", version: null }), "FM-1_1000: LOOM-8, a development build");
check(["FM-1_016", "FM-1_099", "FM-1_1100", "FM-1_12000100", "FM-1_8000014", "FM1_OFFICIAL_OPEN"].every((t) => loomOf(t) === null),
  "M-VAVE's and other firmwares: not LOOM-8");
check(compare([0, 46, 0], [0, 45, 0]) > 0 && compare([0, 45, 0], [0, 45, 0]) === 0 && compare([0, 42, 1], [0, 45, 0]) < 0, "versions in order");
check(versionText([0, 45, 0]) === "0.45" && versionText([0, 42, 1]) === "0.42.1" && versionText(null) === "", "versions in words");

// ---- an FM-1: id its identity, reads what it asks for in each step
const HS = "240,0,50,69,0,0,0,64,127,247", HS_FULL = "240,0,50,69,8,0,0,64,0,126,1,247", UPGRADE = "240,34,36,53,127,247";
class FakeFM1 {
  constructor(id, image, { cut = false } = {}) {
    Object.assign(this, { id, home: id, image, cut, bad: 0, read: 0 });
    this.input = { name: "FM-1", state: "connected", open: async () => {}, onmidimessage: null };
    this.output = { name: "FM-1", state: "connected", open: async () => {}, send: (b) => this.rx(Array.from(b)) };
    this.midi = { inputs: new Map([["i", this.input]]), outputs: new Map([["o", this.output]]) };
  }
  tx(b) { setTimeout(() => this.input.onmidimessage?.({ data: Uint8Array.from(b) }), 0); }
  say(id) { const t = [...id].map((c) => c.charCodeAt(0)); this.tx([0xF0, ...pack7([0, 0x59, 0x11, 0, 0, 0, ...t, ...Array(28 - t.length).fill(0)]), 0xF7]); }
  ask() {
    const [addr, len] = this.asked = this.queue.shift();
    const u = [0, 0x59, 0x30, 8, 0, 0, 0, addr & 255, addr >>> 8 & 255, addr >>> 16 & 255, addr >>> 24, len & 255, len >> 8, 0];
    this.tx([0xF0, ...pack7([...u, ~u.slice(6).reduce((a, b) => a + b) & 255]), 0xF7]);
  }
  away(id) {
    this.input.state = this.output.state = "disconnected";
    setTimeout(() => { this.id = id; this.input.state = this.output.state = "connected"; }, 1500);
  }
  rx(d) {
    const ota = this.id.startsWith("ota-");
    if (d.join() === HS) return this.say(ota || this.id.length < 8 ? this.id : this.id.slice(0, 8));
    if (d.join() === HS_FULL) return ota ? null : this.say(this.id);
    if (d.join() === UPGRADE) {
      this.queue = [];
      const n = ota ? this.image.length : 2048;
      for (let a = 0; a < n; a += 512) this.queue.push([a, Math.min(512, n - a)]);
      this.queue.push([ota ? 0xF0000000 : 0xE0000000, 8]);
      return this.ask();
    }
    if (!this.asked) return null;
    const [addr, len] = this.asked, got = unpack7(d.slice(1, -1)).slice(14, 14 + len);
    this.asked = null;
    if (addr < 0xE0000000) {
      if (got.join() !== Array.from(this.image.subarray(addr, addr + len)).join()) this.bad++;
      this.read += len;
      if (ota && this.cut && this.read > 6000) { this.input.state = this.output.state = "disconnected"; return null; }
      return this.ask();
    }
    return this.away(ota ? this.home : "ota-FM-1_900");
  }
}
const code = async (p) => { try { await p; return null; } catch (e) { return e.code; } };

// ---- who it takes
const image = Uint8Array.from({ length: 9000 }, (_, i) => (i * 31 + (i >> 8)) & 255);
const on = (id) => new FakeFM1(id, image).midi;
check(same(await look(on("FM-1_10004500"), null), { build: "std", version: [0, 45, 0], resume: false }), "LOOM-8 0.45 on the cable: found");
check(same(await look(on("FM-1_16004500"), null), { build: "sd", version: [0, 45, 0], resume: false }), "LOOM-8 SD 0.45: found, its build");
check(await code(look(on("FM-1_016"), null)) === "other", "M-VAVE's firmware: step 1 first");
check(await code(look(on("ota-FM-1_900"), null)) === "busy", "update mode, not from here: left alone");
check(same(await look(on("ota-FM-1_900"), "sd"), { build: "sd", resume: true }), "update mode after an install from here: carried on");
check(await code(look(on("ota-FM-1_016"), "std")) === "busy", "M-VAVE's update mode: left alone, always");
check(await code(look({ inputs: new Map(), outputs: new Map() }, null)) === "notfound", "no FM-1");

// ---- a whole install, and one cut off in update mode and carried on
async function whole() {
  const fm1 = new FakeFM1("FM-1_10004500", image), steps = [], modes = [];
  const err = await code(install(fm1.midi, image, "FM-1_10004500", false, (k, p) => steps.push([k, p]), (o) => modes.push(o)));
  check(!err && fm1.bad === 0 && fm1.read === 2048 + image.length && fm1.id === "FM-1_10004500", `an install: all of it read, as it is (${err || "done"})`);
  check(same([...new Set(steps.map((s) => s[0]))], ["check", "restart", "write", "finish"]) && steps.every((s, i) => !i || s[1] >= steps[i - 1][1]),
    "its steps in order, the bar never back");
  check(same(modes, [true, false]), "marked as unfinished while in update mode only");
}
async function cutOff() {
  const fm1 = new FakeFM1("FM-1_16004500", image, { cut: true }), modes = [];
  const err = await code(install(fm1.midi, image, "FM-1_16004500", false, () => {}, (o) => modes.push(o)));
  check(err === "lost" && same(modes, [true]), "the cable pulled while it writes: said, and still marked");
  fm1.cut = false;
  fm1.input.state = fm1.output.state = "connected";
  const found = await look(fm1.midi, "sd");
  const again = await code(install(fm1.midi, image, "FM-1_16004500", found.resume, () => {}, (o) => modes.push(o)));
  check(found.resume && !again && fm1.bad === 0 && same(modes, [true, false]), `pressed again: carried on to the end (${again || "done"})`);
}
await Promise.all([whole(), cutOff()]);   // (side by side: the update's own pauses take most of the time)
console.log(fails ? "INSTALLER PAGE TEST FAILED" : "installer page test passed");
process.exit(fails ? 1 : 0);
