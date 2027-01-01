// SPDX-License-Identifier: MPL-2.0
// replay.mjs CORE.wasm RECORDING...: what a simulator run gave the companion app's core (app/host_mirror.h,
// SPOOL_MIRROR_REC), given to the browser's build of it. A frame's list and what it asks the FM-1 for have to be the ones
// that this computer's build made: a structure laid out otherwise in 32 bits, or a read not noticed, shows here.
// Prints: frames, lists that differ, requests that differ, the mean time of a frame (us), frames left halfway
import fs from "node:fs";

// a frame, or what is left of one that the core gave up (core/guard.h)
function frame(core, ms) {
  try {
    return core.mir_frame(ms);
  } catch (e) {
    if (!(e instanceof WebAssembly.RuntimeError)) throw e;
    left++;
    return core.mir_left();
  }
}
let left = 0;

const SENT = [0x42, 0x4B, 0x4C, 0x57, 0x58];         // a snapshot's start, meters, drum hits, chunks, the mirror's info
const module = new WebAssembly.Module(fs.readFileSync(process.argv[2]));
let frames = 0, lists = 0, asks = 0, time = 0;
for (const file of process.argv.slice(3)) {
  const core = new WebAssembly.Instance(module, {}).exports, b = fs.readFileSync(file), io = core.mir_io();
  const memory = (at, n) => new Uint8Array(core.memory.buffer, at, n);
  let i = 0, said = false;
  const word = () => b.readUInt32LE((i += 4) - 4);
  while (i < b.length) {
    const kind = word(), ms = word();
    if (kind === 1) {                                // (the app links)
      core.mir_reset();
      frame(core, ms);
      continue;
    }
    const n = word(), end = i + n, t0 = performance.now();
    while (i < end) {
      const stop = b.indexOf(0xF7, i), msg = b[i + 5];
      if (stop - i > 6 && b[i + 1] === 0x7D && SENT.includes(msg)) {
        memory(io, 256).set(b.subarray(i + 6, stop));
        core.mir_feed(msg, io, stop - i - 6);
      }
      i = stop + 1;
    }
    const words = frame(core, ms);
    time += performance.now() - t0;
    frames++;
    let hash = 2166136261;
    for (const v of memory(core.mir_list(), words * 2)) hash = Math.imul(hash ^ v, 16777619);
    if (words !== word() | hash >>> 0 !== word()) {
      lists++;
      if (!said) console.error(`  ${file.split("/").at(-1)}: another list at ${ms} ms`);
      said = true;
    }
    for (let k; (k = word()); i += k) {
      const got = core.mir_ask(io);
      if (got !== k || Buffer.compare(memory(io, k), b.subarray(i, i + k))) asks++;
    }
    if (core.mir_ask(io)) asks++;
  }
}
console.log(frames, lists, asks, (time * 1000 / Math.max(frames, 1)).toFixed(1), left);
