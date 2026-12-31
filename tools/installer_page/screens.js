// SPDX-License-Identifier: MPL-2.0
/* The FM-1's screens, playing (screens.json: make_screens.mjs), as large as one likes: at the left of the divider with the
   FM-1's own 240 x 240 pixels, at its right as the companion app draws them, from the same lists of shapes and letters. The
   painter is the app's (clients/shared, MirrorView.kt), for a canvas */
for (const box of document.querySelectorAll(".demo")) {
  const q = (c) => box.querySelector(c), canvas = q("canvas"), ctx = canvas.getContext("2d"), glass = q(".glass");
  const zoomer = q(".zoom"), handle = q(".split"), pause = q(".pause"), tabs = [...box.querySelectorAll(".tabs button")];
  const SIDE = 240, MOST = 32, calm = matchMedia("(prefers-reduced-motion: reduce)");
  const pixels = Object.assign(document.createElement("canvas"), { width: SIDE, height: SIDE }), small = pixels.getContext("2d");

  /* ---- the painter: lengths in 1/64 of an FM-1's pixel, colors RGB565 */
  const inks = new Map();
  const ink = (v, alpha = 1) => {
    const key = (v & 0xFFFF) + 65536 * Math.round(alpha * 255);
    if (!inks.has(key)) inks.set(key, `rgb(${(v >> 11 & 31) * 255 / 31} ${(v >> 5 & 63) * 255 / 63} ${(v & 31) * 255 / 31} / ${alpha})`);
    return inks.get(key);
  };
  const FACES = [[600, 12], [500, 15], [700, 15], [600, 23], [700, 31], [700, 17.4], [700, 19.4]].map(([w, s]) => `${w} ${s}px "Barlow Semi Condensed"`);
  const widths = new Map();
  function region(g, [x, y, w, h, back, ...d]) {
    const n = (i) => d[i] / 64;
    g.save();
    g.translate(x, y);
    g.beginPath();
    g.rect(0, 0, w, h);
    g.clip();
    g.fillStyle = ink(back);
    g.fillRect(0, 0, w, h);
    g.lineCap = g.lineJoin = "round";
    const round = (px, py, pw, ph, r, c) => { g.fillStyle = ink(c); g.beginPath(); g.roundRect(px, py, pw, ph, Math.max(0, r)); g.fill(); };
    for (let i = 0; i < d.length;) switch (d[i]) {
      case 2: g.fillStyle = ink(d[i + 5]); g.fillRect(n(i + 1), n(i + 2), n(i + 3), n(i + 4)); i += 6; break;
      case 3: round(n(i + 1), n(i + 2), n(i + 3), n(i + 4), n(i + 5), d[i + 6]); i += 7; break;
      case 4:
        round(n(i + 1), n(i + 2), n(i + 3), n(i + 4), n(i + 5), d[i + 6]);
        if (n(i + 3) > 2 && n(i + 4) > 2) round(n(i + 1) + 1, n(i + 2) + 1, n(i + 3) - 2, n(i + 4) - 2, n(i + 5) - 1, d[i + 7]);
        i += 8; break;
      case 5:
        g.strokeStyle = ink(d[i + 6]); g.lineWidth = n(i + 5);
        g.beginPath(); g.moveTo(n(i + 1), n(i + 2)); g.lineTo(n(i + 3), n(i + 4)); g.stroke();
        i += 7; break;
      case 6: {
        const points = d[i + 1];
        g.beginPath();
        for (let k = 0; k < points; k++) g.lineTo(n(i + 4 + 2 * k), n(i + 5 + 2 * k));
        if (d[i + 2]) { g.strokeStyle = ink(d[i + 3]); g.lineWidth = n(i + 2); g.stroke(); } else { g.fillStyle = ink(d[i + 3]); g.fill(); }
        i += 4 + 2 * points; break;
      }
      case 7: g.fillStyle = ink(d[i + 4]); g.beginPath(); g.arc(n(i + 1), n(i + 2), n(i + 3), 0, 7); g.fill(); i += 5; break;
      case 8: {                                      /* exactly as wide as on the FM-1, so that everything around it fits */
        const letters = Array.from({ length: d[i + 6] }, (_, k) => String.fromCharCode(d[i + 7 + (k >> 1)] >> (k & 1) * 8 & 255)).join("");
        if (letters.trim() && d[i + 4] > 0) {
          const face = FACES[d[i + 1] & 255] ?? FACES[0], key = face + letters;
          g.font = face;
          if (!widths.has(key)) widths.set(key, g.measureText(letters).width);
          g.save();
          g.translate(n(i + 2), n(i + 3));
          g.scale(n(i + 4) / widths.get(key), 1);
          g.fillStyle = g.strokeStyle = ink(d[i + 5]);
          g.fillText(letters, 0, 0);
          if (d[i + 1] & 256) { g.lineWidth = .6; g.strokeText(letters, 0, 0); }
          g.restore();
        }
        i += 7 + (d[i + 6] + 1 >> 1); break;
      }
      case 9: {                                      /* columns a pixel wide: one shape, from the middle of each to the next */
        const columns = d[i + 1], from = n(i + 3) + .5, step = n(i + 4), at = i + 5;
        g.beginPath();
        g.moveTo(from - step / 2, n(at));
        for (let k = 0; k < columns; k++) g.lineTo(from + k * step, n(at + 2 * k));
        g.lineTo(from + (columns - .5) * step, n(at + 2 * columns - 2));
        g.lineTo(from + (columns - .5) * step, n(at + 2 * columns - 1));
        for (let k = columns - 1; k >= 0; k--) g.lineTo(from + k * step, n(at + 2 * k + 1));
        g.lineTo(from - step / 2, n(at + 1));
        g.fillStyle = ink(d[i + 2]); g.fill();
        i = at + 2 * columns; break;
      }
      case 10: g.fillStyle = ink(d[i + 5], d[i + 6] / 256); g.fillRect(n(i + 1), n(i + 2), n(i + 3), n(i + 4)); i += 7; break;
      default: i = d.length;                         /* (columns that fade: none of these screens has them) */
    }
    g.restore();
  }

  /* ---- what is shown: the screen (which, and where in its loop), how large, from where, and the divider's place (0-1) */
  let film = null, which = 0, frames = [], zoom = 1, center = [120, 120], split = .5, playing = !calm.matches, touched = false, seen = false;
  let clock = 0, last = 0, drawn = "", held = null;
  const pick = (i) => {
    which = i;
    let now = [];
    frames = film.screens[i].frames.map((f) => (now = f || now).map((k) => film.parts[k]));   /* (0: as before) */
    center = [...film.screens[i].at];
    tabs.forEach((t, k) => t.setAttribute("aria-pressed", k === i));
    drawn = "";
  };
  function draw() {
    if (!film || !canvas.width) return;
    const at = Math.floor(clock / film.step) % frames.length, key = [which, at, zoom, center, split, canvas.width, canvas.height].join();
    if (key === drawn) return;
    drawn = key;
    const W = canvas.width, H = canvas.height, scale = H / SIDE * zoom, cut = Math.round(W * split);
    /* the whole screen in the middle at 1x; closer, what the divider starts on comes under it */
    const [cx, cy] = center.map((c) => c + (120 - c) / zoom ** 3), left = W / 2 - cx * scale, top = H / 2 - cy * scale;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = "#000";
    ctx.fillRect(0, 0, W, H);
    small.setTransform(1, 0, 0, 1, 0, 0);
    for (const r of frames[at]) region(small, r);
    for (const side of [0, 1]) {
      ctx.save();
      ctx.beginPath();
      ctx.rect(side ? cut : 0, 0, side ? W - cut : cut, H);
      ctx.clip();
      ctx.setTransform(scale, 0, 0, scale, left, top);
      ctx.imageSmoothingEnabled = false;
      if (side) for (const r of frames[at]) region(ctx, r); else ctx.drawImage(pixels, 0, 0);
      ctx.restore();
    }
    handle.style.left = `${100 * split}%`;
    handle.setAttribute("aria-valuenow", Math.round(100 * split));
    zoomer.value = Math.log(zoom) / Math.log(MOST) * 100;
    const said = `${zoom < 9.95 ? zoom.toFixed(1) : Math.round(zoom)}×`;
    zoomer.setAttribute("aria-valuetext", said);
    q("output").textContent = said;
  }
  /* until it is touched it goes closer and back by itself */
  const ROUND = 16000, CLOSE = 12;
  function tick(now) {
    if (!seen) return;
    const gone = Math.min(100, Math.max(0, now - last));   /* (a frame's time can be from before it was asked for) */
    last = now;
    if (playing) {
      clock += gone;
      if (!touched) {
        const wave = .5 - .5 * Math.cos(2 * Math.PI * clock / ROUND);
        zoom = CLOSE ** (wave * wave * (3 - 2 * wave));
      }
    }
    draw();
    requestAnimationFrame(tick);
  }
  const play = (on) => { playing = on; pause.textContent = on ? "Pause" : "Play"; };

  /* ---- what one does with it */
  tabs.forEach((t, i) => t.addEventListener("click", () => { if (film) pick(i); }));
  pause.addEventListener("click", () => play(!playing));
  zoomer.addEventListener("input", () => { touched = true; zoom = MOST ** (zoomer.value / 100); });
  const slide = (to) => { split = Math.min(1, Math.max(0, to)); };
  handle.addEventListener("keydown", (e) => {
    const to = { ArrowLeft: split - .05, ArrowRight: split + .05, Home: 0, End: 1 }[e.key];
    if (to === undefined) return;
    e.preventDefault();
    slide(to);
  });
  /* the divider is dragged, and the screen under it */
  glass.addEventListener("pointerdown", (e) => {
    if (e.button || !film) return;
    held = { x: e.clientX, y: e.clientY, split: handle.contains(e.target) };
    glass.setPointerCapture(e.pointerId);
    glass.classList.toggle("moving", !held.split);
  });
  glass.addEventListener("pointermove", (e) => {
    if (!held) return;
    const r = glass.getBoundingClientRect(), scale = r.height / SIDE * zoom;
    if (held.split) slide((e.clientX - r.left) / r.width);
    else {
      touched = true;
      center = [[center[0], e.clientX - held.x], [center[1], e.clientY - held.y]].map(([c, by]) => Math.min(SIDE, Math.max(0, c - by / scale / Math.max(.1, 1 - zoom ** -3))));
    }
    held.x = e.clientX;
    held.y = e.clientY;
  });
  for (const end of ["pointerup", "pointercancel"]) glass.addEventListener(end, () => { held = null; glass.classList.remove("moving"); });

  /* ---- fetched as it comes near, and playing only while it is in sight */
  const load = async () => {
    const [got] = await Promise.all([fetch(box.dataset.src).then((r) => r.json()), ...[500, 600, 700].map((w) => document.fonts.load(`${w} 15px "Barlow Semi Condensed"`))]);
    film = got;
    pick(+(box.dataset.first ?? 0));
    if (calm.matches) { zoom = 5; clock = 300; }
    draw();
  };
  new ResizeObserver(() => {
    const r = glass.getBoundingClientRect(), dense = Math.min(devicePixelRatio || 1, 3);
    canvas.width = Math.round(r.width * dense);
    canvas.height = Math.round(r.height * dense);
    draw();
  }).observe(glass);
  new IntersectionObserver((es, o) => { if (es.at(-1).isIntersecting) { o.disconnect(); load().catch((e) => { console.error(e); box.hidden = true; }); } }, { rootMargin: "800px" }).observe(box);
  new IntersectionObserver((es) => {
    const now = es.at(-1).isIntersecting;
    if (now && !seen) { seen = true; last = performance.now(); requestAnimationFrame(tick); }
    seen = now;
  }).observe(glass);
  play(playing);
}
