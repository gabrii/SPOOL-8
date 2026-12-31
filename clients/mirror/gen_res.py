#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""mir_res.h: what the mirror's core has of the firmware's resource region (tools/gen_res.py): the two biggest letters
and the wavetables' pictures, as bytes. The 909 cymbals' samples stay out: nothing plays here.
  clients/mirror/gen_res.py OUT.h      (run by build.py)"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import gen_font  # noqa: E402
import gen_wavetables  # noqa: E402

sections = [(b"LFL1", gen_font.in_region()), (b"WTB1", gen_wavetables.in_region())]
at, table, body = 8 + 12 * len(sections), b"", b""
for tag, b in sections:
    b += bytes(-len(b) % 4)
    table += tag + struct.pack("<II", at, len(b))
    at += len(b)
    body += b
Path(sys.argv[1]).write_text(",".join(map(str, struct.pack("<IHH", 0x3153524C, len(sections), 0) + table + body)) + "\n")
