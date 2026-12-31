// SPDX-License-Identifier: MPL-2.0
// fuzz.mjs CORE.wasm FROM TO: fuzz.c's sessions with the browser's build of the core, which comes back from a frame that
// it leaves halfway by another way (core/guard.h)
import fs from "node:fs";

const core = new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(process.argv[2])), {}).exports, io = core.mir_io();
let s = 0, ms = 1000, left = 0;
const rnd = (n) => {
  s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
  return Math.floor(((s ^ (s >>> 15)) >>> 0) / 2 ** 32 * n);
};
const feed = (msg, b) => {
  new Uint8Array(core.memory.buffer, io, b.length).set(b);
  return core.mir_feed(msg, io, b.length);
};
const chunk = (c, kind) => {
  const b = [c & 127, c >> 7, kind ? 0x7C : 0];
  for (let i = 0; kind && i < 28; i++) {             // (every byte of its four groups, and their top bits)
    if (i % 7 === 0) b.push(127);
    b.push(kind === 1 || !rnd(4) ? rnd(128) : rnd(3));
    if (i % 7 === 6) b.push(rnd(3) ? 0 : rnd(128));
  }
  feed(0x57, b);
};
const info = (id) => (core.mir_reset(), feed(0x58, [id & 127, id >> 7, 96, 0, 0, 0, 0, 0]));
let id = 0;
while (id < 1 << 14 && info(id) !== 1) id++;
for (let seed = +process.argv[3]; seed < +process.argv[4]; seed++) {
  s = Math.imul(seed, 2654435761) >>> 0;
  info(id);
  const slot = new Map(), kind = seed % 3 ? 2 : 1;
  for (let f = 0; f < 340; f++) {
    const right = f >= 300;
    if (f === 300) for (const c of slot.values()) chunk(c, 0);
    try {
      core.mir_frame(ms += 16);
    } catch (e) {
      if (!(e instanceof WebAssembly.RuntimeError)) throw e;
      core.mir_left();
      left++;
    }
    for (let n; (n = core.mir_ask(io)) > 0;) {
      const a = [...new Uint8Array(core.memory.buffer, io, n)];
      for (let r = 1, at = a[0]; r + 2 < n; r += 3)
        for (let i = 0; i < a[r]; i++, at++) {
          slot.set(at, a[r + 1] + (a[r + 2] << 7) + i);
          if (right || rnd(8)) chunk(slot.get(at), right ? 0 : kind);
        }
    }
    for (let k = right ? 0 : rnd(4); k > 0; k--) if (slot.size) chunk([...slot.values()][rnd(slot.size)], kind);
  }
  if (core.mir_waits()) {
    console.log(`seed ${seed}: it does not get over the wrong values`);
    process.exit(1);
  }
}
console.log(left);
