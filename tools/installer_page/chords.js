// SPDX-License-Identifier: MPL-2.0
/* The chord pads, to play: the FM-1's 27 keys, the first 8 the pads. They glow, those that go well after the last one more, and
   the one held most of all. The notes of its chord are shown on the other keys, by name: one that the FM-1 has under a pad (its
   lights are of one color, and there it lights the pad) is shown an octave up. What sounds is as on the FM-1. The sets are the
   firmware's (chords.c) */
for (const box of document.querySelectorAll(".chords")) {
  const SETS = /*SETS*/[], FIRST = 53, NOTES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"];
  const keys = [...box.querySelectorAll("[data-k]")], pads = keys.filter((k) => k.dataset.k < 8).sort((a, b) => a.dataset.k - b.dataset.k);
  const families = [...box.querySelectorAll("[data-family]")], thirds = [...box.querySelectorAll("[data-third]")], said = box.querySelector(".said");
  const down = new Map();                            /* what holds each key (a pointer, or the keyboard) -> { k, notes, end } */
  let family = 0, third = 0, last = 0;               /* last: the chord pressed last */
  const chords = () => SETS[family * 3 + third][1];
  const beside = (n) => { const k = n - FIRST; return k < 8 ? k + 12 : k > 26 ? k - 12 : k; };   /* the key a note is shown on */

  /* ---- a plain sound: a triangle and a little of a saw for each note, darker as it goes on */
  let audio = null;
  function sound(notes) {
    if (!window.AudioContext) return () => {};
    if (!audio) {
      audio = new AudioContext();
      audio.all = audio.createDynamicsCompressor();
      audio.all.connect(audio.destination);
    }
    audio.resume();
    const from = audio.currentTime + .01, tone = audio.createBiquadFilter(), loud = audio.createGain(), saw = audio.createGain(), end = audio.createGain();
    tone.frequency.setValueAtTime(2800, from);
    tone.frequency.setTargetAtTime(900, from, .4);
    loud.gain.setValueAtTime(0, from);
    loud.gain.linearRampToValueAtTime(.12, from + .012);
    loud.gain.setTargetAtTime(.06, from + .02, .5);
    saw.gain.value = .22;
    saw.connect(tone).connect(loud).connect(end).connect(audio.all);
    const voices = notes.flatMap((n) => [["triangle", 0, tone], ["sawtooth", 7, saw]].map(([type, detune, to]) => {
      const v = new OscillatorNode(audio, { type, detune, frequency: 440 * 2 ** ((n - 69) / 12) });
      v.connect(to);
      v.start(from);
      return v;
    }));
    return () => {                                   /* (a tap is heard too: also the first on a phone, whose sound starts as the finger leaves) */
      audio.resume();
      const at = Math.max(audio.currentTime, from + .3);
      end.gain.setTargetAtTime(0, at, .12);
      for (const v of voices) v.stop(at + 1);
    };
  }

  /* ---- the keys */
  function show() {
    const now = [...down.values()], pad = now.find((d) => d.k < 8)?.k ?? -1, on = new Set(now.flatMap((d) => d.notes.map(beside)));
    const [title, notes, next] = chords()[last], was = new Set(pad < 0 ? notes.map(beside) : []);
    for (const key of keys) {
      const k = +key.dataset.k;
      if (k < 8) key.dataset.lit = k === pad ? "full" : pad < 0 && next >> k & 1 ? "more" : "glow";
      else {
        key.dataset.lit = on.has(k) ? "full" : was.has(k) ? "was" : "no";
        key.textContent = key.dataset.lit === "no" ? "" : NOTES[(FIRST + k) % 12];
      }
    }
    pads.forEach((key, k) => {
      const [name, , , borrowed] = chords()[k];
      const [, root, type] = name.match(/^(.[b#]?(?:m(?!aj))?)(.*)$/);              /* ("Dm" over "7", "C" over "maj7") */
      key.firstElementChild.textContent = root;
      key.lastElementChild.textContent = type;
      key.classList.toggle("borrowed", !!borrowed);
      key.classList.toggle("chosen", k === last);
      key.setAttribute("aria-label", `Pad ${k + 1}: ${name}${next >> k & 1 ? ", goes well next" : ""}`);
    });
    const line = `${title}: ${notes.map((n) => NOTES[n % 12]).join(" ")}`;
    if (said.textContent !== line) said.textContent = line;
  }
  function press(by, k) {
    if (down.has(by)) return;
    if (k < 8) {                                     /* (one chord at a time) */
      for (const [other, d] of down) if (d.k < 8) release(other);
      last = k;
    }
    const notes = k < 8 ? chords()[k][1] : [FIRST + k];
    down.set(by, { k, notes, end: sound(notes) });
    show();
  }
  function release(by) {
    down.get(by)?.end();
    if (down.delete(by)) show();
  }
  const stop = () => { for (const by of [...down.keys()]) release(by); };
  const panel = box.querySelector(".keys"), keyOf = (e) => e.target.closest("[data-k]");
  panel.addEventListener("pointerdown", (e) => {
    if (e.button || !keyOf(e)) return;
    panel.setPointerCapture(e.pointerId);
    press(e.pointerId, +keyOf(e).dataset.k);
  });
  for (const end of ["pointerup", "pointercancel", "lostpointercapture"]) panel.addEventListener(end, (e) => release(e.pointerId));
  panel.addEventListener("contextmenu", (e) => e.preventDefault());
  /* Enter and Space hold a chord as a finger does; a screen reader's press is a tap */
  const holds = (e) => (e.key === "Enter" || e.key === " ") && keyOf(e);
  panel.addEventListener("keydown", (e) => { if (holds(e)) { e.preventDefault(); if (!e.repeat) press("keyboard", +keyOf(e).dataset.k); } });
  panel.addEventListener("keyup", (e) => { if (holds(e)) { e.preventDefault(); release("keyboard"); } });
  panel.addEventListener("focusout", () => release("keyboard"));
  panel.addEventListener("click", (e) => { if (!e.detail && !e.pointerType && keyOf(e)) { press("click", +keyOf(e).dataset.k); setTimeout(release, 500, "click"); } });
  addEventListener("blur", stop);

  /* ---- the set */
  function choose(f, t) {
    stop();
    [family, third, last] = [f, t, 0];
    families.forEach((b, i) => b.setAttribute("aria-pressed", i === f));
    thirds.forEach((b, i) => b.setAttribute("aria-pressed", i === t));
    show();
  }
  families.forEach((b, i) => b.addEventListener("click", () => choose(i, 0)));
  thirds.forEach((b, i) => b.addEventListener("click", () => choose(family, i)));
  choose(0, 0);
}
