#!/usr/bin/env node
// SPDX-License-Identifier: MPL-2.0
// screens.json: the FM-1's screens that the site plays (screens.js), as the companion app draws them. The firmware's
// simulator plays a song on each of them with the mirror on (app/host_mirror.h, SPOOL_MIRROR_REC), and the browser's build
// of the app's core makes of it what it does in the app: lists of shapes and letters (clients/mirror/core/gfx_list.h).
//   ./build.sh --host && python3 clients/mirror/build.py test steps && node tools/installer_page/make_screens.mjs
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url)), ROOT = path.join(HERE, "../..");
const CORES = path.join(ROOT, "clients/mirror/build");
const LOOP = 2000, STEP = 50;                         // (ms: a bar at 120, so that its end leads into its start; a picture each)
// the song: a demo's sounds, patterns and scenes, its samples of its own left out
const song = fs.readFileSync(path.join(ROOT, "tools/demos/house.xy"), "utf8");
const SONG = song.slice(song.indexOf("\nbpm "), song.indexOf("\nsong ")).replace(/^bpm .*$/m, "bpm 120").split("\n")
  .filter((l) => l && !l.startsWith("#") && !/ e1 u\d/.test(l)).join("\n");
const MORE = "knob 5 engine rayon\nnotes 5 1 1 3 90 A4\nnotes 5 1 7 3 90 C5\nnotes 5 1 11 4 90 E5\nscene 4\n";
// each screen: how to get there, and where on it to look closer (the FM-1's pixels)
const SCREENS = [
  { name: "Arrange", go: "tap HOME", at: [22, 60] },
  { name: "Steps", go: "tap SEQ", at: [30, 49] },
  { name: "Kit", go: "track 1\nwait 300\ntap EDIT", at: [85, 72] },
  { name: "Engine", go: "track 4\nwait 300\ntap EDIT", at: [84, 92] },
  { name: "Filter", go: "track 4\nwait 300\ntap ENV\nturn SELECT 1", at: [155, 78] },
  { name: "Mix", go: "tap GLO", at: [66, 62] },
];

// a recording given to the core -> the picture every STEP ms of its last LOOP: the regions, the later ones over the earlier
function pictures(file, module) {
  const core = new WebAssembly.Instance(module, {}).exports, b = fs.readFileSync(file), io = core.mir_io(), all = [];
  let i = 0, regions = [];
  const word = () => b.readUInt32LE((i += 4) - 4);
  while (i < b.length) {
    const kind = word(), ms = word();
    if (kind === 1) { core.mir_reset(); core.mir_frame(ms); regions = []; continue; }
    const n = word(), end = i + n;
    while (i < end) {
      const stop = b.indexOf(0xF7, i);
      if (stop - i > 6 && b[i + 1] === 0x7D && [0x4B, 0x4C, 0x57, 0x58].includes(b[i + 5])) {
        new Uint8Array(core.memory.buffer, io, 256).set(b.subarray(i + 6, stop));
        core.mir_feed(b[i + 5], io, stop - i - 6);
      }
      i = stop + 1;
    }
    const words = core.mir_frame(ms), list = new Int16Array(core.memory.buffer, core.mir_list(), words).slice();
    i += 8;
    for (let k; (k = word()); i += k) core.mir_ask(io);
    core.mir_ask(io);
    for (let at = 0; at + 7 <= words; at += 2 + (list[at + 1] & 0xFFFF)) {
      const [x, y, w, h] = list.subarray(at + 2, at + 6), end = at + 2 + (list[at + 1] & 0xFFFF);
      regions = regions.filter((r) => !(x <= r[0] && y <= r[1] && x + w >= r[0] + r[2] && y + h >= r[1] + r[3]));
      regions.push([x, y, w, h, list[at + 6] & 0xFFFF, ...list.subarray(at + 7, end)]);
    }
    all.push({ ms, regions });
  }
  const last = all.at(-1).ms, out = [];
  for (let t = last - LOOP; t < last; t += STEP) out.push(all.findLast((p) => p.ms <= t).regions);
  return out;
}

const dir = fs.mkdtempSync(path.join(os.tmpdir(), "screens-"));
const module = new WebAssembly.Module(fs.readFileSync(path.join(CORES, "steps/mirror_std.wasm")));
const lib = ["dylib", "so"].map((e) => path.join(CORES, `test/mirror_std.${e}`)).find(fs.existsSync);
const parts = [], known = new Map();                  // (a region is kept once, whichever pictures have it)
const screens = SCREENS.map(({ name, go, at }) => {
  const script = path.join(dir, `${name}.xy`), rec = path.join(dir, `${name}.rec`);
  fs.writeFileSync(script, `wait 300\n${SONG}\n${MORE}${go}\nwait 1000\ntap PLAY\nwait ${LOOP * 5}\n`);
  execFileSync(path.join(ROOT, "app/build/host/loom_host"), [script, dir], { env: { ...process.env, SPOOL_MIRROR: lib, SPOOL_MIRROR_REC: rec }, stdio: "ignore" });
  const frames = pictures(rec, module).map((regions) => regions.map((r) => {
    const key = r.join();
    if (!known.has(key)) known.set(key, parts.push(r) - 1);
    return known.get(key);
  }));
  // (what is as in the picture before isn't said again)
  return { name, at, frames: frames.map((f, i) => (i && f.join() === frames[i - 1].join() ? 0 : f)) };
});
fs.rmSync(dir, { recursive: true });
const text = JSON.stringify({ step: STEP, screens, parts });
fs.writeFileSync(path.join(HERE, "screens.json"), text + "\n");
console.log(`screens.json: ${screens.length} screens, ${parts.length} parts, ${(text.length / 1000).toFixed(0)} KB`);
for (const s of screens) console.log(`  ${s.name}: ${new Set(s.frames.filter(Boolean).flat()).size} parts, ${Math.round(JSON.stringify([...new Set(s.frames.filter(Boolean).flat())].map((k) => parts[k])).length / 1000)} KB`);
