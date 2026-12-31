# Hold: the line about the keys stays when KEYS is turned

Status: ready-for-human
Pull request: https://github.com/charlesvestal/fm1-loom/pull/193 (draft)

**Steps:** T2, ARP, KNOB 1 to arp, SELECT to Hold, KNOB 2 (KEYS) to chords.
**Seen:** "held notes play one after another" stays; it should say "each key adds its chord's notes".
**Cause:** `app/pages.c` 8907 asks `arp_chords(trk)`, which is not in the number (8897).
**Fix (tried):** `(arp_chords(trk) != 0) << 17` in 8897.
