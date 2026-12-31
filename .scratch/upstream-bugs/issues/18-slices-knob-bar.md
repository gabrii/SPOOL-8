# Slices: a knob's bar stays after an undo

Status: ready-for-agent

**Steps:** a slice cut in two on the Slices page, then undo.
**Seen:** the number of slices is right again, the bar under it isn't (until the page is opened again).
**Cause:** `app/pages.c` 3402, `draw_knobs`: the number has each knob's value, not its `max`, which the bar's length is a part
of (3255).
**Fix (tried):** `h = hash_u(h, (uint32_t)k[i].max);`
