# "NO SAMPLES PUT WAVS IN /SAMPLES ON THE CARD" doesn't fit the header

Status: ready-for-human
Pull request: https://github.com/charlesvestal/fm1-loom/pull/193 (draft)

**Steps:** SD card edition, a card with no WAVs, a track with the slice engine: EDIT, SEL, SAMPLE, SEL.
**Seen:** "NO SAMPLES PUT WAVS IN /SAMPLES O". The simulator says so itself ("too wide").
**Where:** `app/ui.c` 4485, the words in `tools/gen_cards.py` 840. The line for instruments (4483) is as long: not tried.
**Fix:** shorter words, for example "put WAVs in /samples".
