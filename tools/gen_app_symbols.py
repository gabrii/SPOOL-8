#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The symbols that the companion app's font (Barlow) lacks, for the app in a browser: a page has no fonts of the system's to
take them from, and Compose would fetch them from a server of Google's. Draws them, for Barlow's size.
  uv run --no-project --with fonttools python tools/gen_app_symbols.py
A new symbol in the app's texts is drawn here too: this script says which ones are missing."""
import glob
import math
import os
import re

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

SHARED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "clients", "shared", "src")
OUT = os.path.join(SHARED, "wasmJsMain", "composeResources", "font", "loom_symbols.ttf")
MID = 350  # half of a capital's height


def bar(x0, y0, x1, y1, thick):
    n = math.hypot(x1 - x0, y1 - y0)
    dx, dy = (y1 - y0) / n * thick / 2, (x1 - x0) / n * thick / 2
    return [(x0 - dx, y0 + dy), (x1 - dx, y1 + dy), (x1 + dx, y1 - dy), (x0 + dx, y0 - dy)]


UP = [(400, 640), (720, 80), (80, 80)]
RIGHT = [(680, 350), (150, 70), (150, 630)]
CIRCLE = [(400 + 290 * math.cos(-a * math.pi / 24), MID + 290 * math.sin(-a * math.pi / 24)) for a in range(48)]
GLYPHS = {
    "▲": [UP],
    "▼": [[(x, 2 * MID + 20 - y) for x, y in reversed(UP)]],
    "►": [RIGHT],
    "◄": [[(800 - x, y) for x, y in reversed(RIGHT)]],
    "●": [CIRCLE],
    "✕": [bar(150, 100, 650, 600, 110), bar(150, 600, 650, 100, 110)],
    "❚": [[(300, 40), (300, 660), (500, 660), (500, 40)]],
    "→": [bar(90, MID, 650, MID, 80), [(720, MID), (450, 130), (395, 185), (560, MID), (395, 515), (450, 570)]],
}


def missing():
    """What the texts have and neither font does."""
    fonts = [set(TTFont(f).getBestCmap()) for f in glob.glob(f"{SHARED}/commonMain/composeResources/font/*.ttf")]
    have = set.intersection(*fonts) | {ord(c) for c in GLYPHS}
    text = ""
    for where in ("commonMain", "wasmJsMain"):
        for path in glob.glob(f"{SHARED}/{where}/kotlin/**/*.kt", recursive=True):
            source = re.sub(r"/\*.*?\*/", "", open(path, encoding="utf-8").read(), flags=re.S)
            text += re.sub(r"(?:^|\s)//\s.*", "", source)
    return sorted({c for c in text if ord(c) > 126 and ord(c) not in have})


def main():
    names, glyphs = [".notdef"], {".notdef": TTGlyphPen(None).glyph()}
    for char, shapes in GLYPHS.items():
        pen = TTGlyphPen(None)
        for shape in shapes:
            # (outlines go clockwise: what overlaps is filled, not cut out)
            area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(shape, shape[1:] + shape[:1]))
            shape = [(round(x), round(y)) for x, y in (shape if area < 0 else reversed(shape))]
            pen.moveTo(shape[0])
            for point in shape[1:]:
                pen.lineTo(point)
            pen.closePath()
        names.append(f"uni{ord(char):04X}")
        glyphs[names[-1]] = pen.glyph()
    font = FontBuilder(1000, isTTF=True)
    font.setupGlyphOrder(names)
    font.setupCharacterMap({ord(c): f"uni{ord(c):04X}" for c in GLYPHS})
    font.setupGlyf(glyphs)
    font.setupHorizontalMetrics({n: (800, glyphs[n].xMin if hasattr(glyphs[n], "xMin") else 0) for n in names})
    font.setupHorizontalHeader(ascent=1000, descent=-200)
    font.setupNameTable({"familyName": "LOOM Symbols", "styleName": "Regular"})
    font.setupOS2(sTypoAscender=1000, sTypoDescender=-200, usWinAscent=1000, usWinDescent=200, sCapHeight=700)
    font.setupPost()
    font.font["head"].created = font.font["head"].modified = 0  # (the same file every time)
    font.font.recalcTimestamp = False
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    font.save(OUT)
    print(f"{os.path.relpath(OUT)}: {len(GLYPHS)} symbols, {os.path.getsize(OUT)} bytes")
    left = missing()
    if left:
        raise SystemExit("not drawn yet: " + " ".join(left))


if __name__ == "__main__":
    main()
