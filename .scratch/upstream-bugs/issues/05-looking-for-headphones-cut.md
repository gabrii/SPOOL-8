# "LOOKING FOR HEADPHONES OR SPEAKERS" doesn't fit the header

Status: needs-triage

**Steps:** GLO, SEL, AUDIO DEVICE, SEL, LOOK AGAIN, SEL, in small type.
**Seen:** "LOOKING FOR HEADPHONES OR SPEAKER". The simulator says so itself ("too wide").
**Where:** `app/ui.c` 7085, the words in `tools/gen_cards.py` 323.
**Fix:** shorter words, for example "for audio devices". Large type wraps it and is right.
