# Bugs in upstream's firmware, found while building the screen mirror

Each was reproduced in the simulator of `charlesvestal/fm1-loom` itself, at `284d9db2` (2026-12-31), without any of this
fork's code. Line numbers are of that commit. None has been reported yet. One file each under `issues/`.

| | What one sees | Fix | In this fork |
|---|---|---|---|
| 01 | Arrange: a track muted (or unmuted) still looks as before, when its pattern's loop ends on an odd step | tried on upstream, works | fixed |
| 02 | Players: the keys for the notes 31, 63, 95 and 127 don't light, or stay lit | tried on upstream, works | fixed |
| 03 | Lanes (the MOD track): with a pattern of 256 steps the playhead moves on every second step only | tried on upstream, works | fixed |
| 04 | Hold: KEYS turned to "chords", the line above still says how notes play | tried on upstream, works | fixed |
| 05 | "LOOKING FOR HEADPHONES OR SPEAKERS" doesn't fit the header | needs shorter words | open |
| 06 | "NO SAMPLES PUT WAVS IN /SAMPLES ON THE CARD" doesn't fit the header (SD card edition) | needs shorter words | open |
| 07 | Debug page: the voices and the peak load can stay at an old number (development builds only) | tried on upstream, works | fixed |
| 08 | Engine: jacquard on a user table keeps its old picture when another bank is loaded | tried in this fork, works | fixed |
| 09 | Engine: tartan on "cond" keeps the picture of the conductor's chord before | tried in this fork, works | fixed |
| 10 | Slices: from one missing sample to another, the old one's name stays | tried in this fork, works | fixed |
| 11 | Kit, Sound page: "tambourine" is cut to "tambouri" | needs a shorter word | open |
| 12 | Multisample: a number with no instrument says "reading" for ever (SD card edition) | not tried | open |

01 to 04 and 07 to 10 are one kind: a page is drawn again only when a number made of what it shows changes, and there two
values share the same bits of it, or one is missing. The picture stays wrong until something else has the page drawn (seen:
8 seconds and more). They could go upstream as one `Bugfix:` pull request, 05, 06 and 11 as another, 12 alone.

## Looked at, not for upstream

- Arrange, KNOB 4 at "-" went on showing "P1": already fixed upstream (`pat_none` is in the number there).
- Weave after a step is changed from the companion app: only this fork can change it from outside; an undo on the FM-1
  itself is drawn right.
- A step's list goes on saying "Step 5" in the header after the step is let go, and "Steps" once drawn again: not clear
  which of the two is meant.
- Large type: tulle's position mark touches the line above it, and in the SD card edition the mark of a lock touches a
  "no sample" in two lines. A pixel or two; the layout check of the tests names them.

## How they were found

A simulator command, `stale`, in a copy of upstream's code: on a screen that stands still it has everything drawn again and
counts the pixels that change. Run after every pause of 258 scripts (upstream's and this fork's); what is left with the
fixes in are highlights that fade, messages that go and things that move.
