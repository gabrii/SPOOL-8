#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""SPOOL-8's mark in every form the apps need, from the one drawing of it (tools/installer_page/drawings.py, spool): Android's
launcher and notification icons, the splash screen's (with the name, in the FM-1's typeface), and the icons of the iPhone's app, the
browser's and Google Play. The FM-1 draws its own (app/app.c app_splash).

  python3 tools/make_mark.py       (needs Pillow and fontTools)
"""
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "installer_page"))
import drawings as draw  # noqa: E402

ANDROID = ROOT / "clients/android/app/src/main/res/drawable"
SHARED = ROOT / "clients/shared/src/commonMain"
GROUND = "#101014"
WHITE = "#ffffff"
# one color: each thread a line with a gap after it, for the eight to be told apart
LINES = ((3, 1, 18, 2.5, 1.2, WHITE), *((5, 4.3 + 2 * i, 14, 1.3, .3, WHITE) for i in range(8)), (3, 20.5, 18, 2.5, 1.2, WHITE))


def path(x, y, w, h, r):
    """a rectangle with round corners, as a vector drawable's path"""
    n = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")
    if not r:
        return f"M{n(x)},{n(y)}h{n(w)}v{n(h)}h{n(-w)}z"
    a = lambda dx, dy: f"a{n(r)},{n(r)} 0 0 1 {n(dx)},{n(dy)}"
    return f"M{n(x + r)},{n(y)}h{n(w - 2 * r)}{a(r, r)}v{n(h - 2 * r)}{a(-r, r)}h{n(2 * r - w)}{a(-r, -r)}v{n(2 * r - h)}{a(r, -r)}z"


def drawable(size, parts, left=0, top=0, scale=1, more=""):
    """parts at (left, top), on a square of size"""
    paths = "".join(f'    <path android:fillColor="#FF{ink[1:].upper()}" android:pathData="{path(left + x * scale, top + y * scale, w * scale, h * scale, r * scale)}" />\n'
                    for x, y, w, h, r, ink in parts)
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<!-- made by tools/make_mark.py -->\n<vector xmlns:android="http://schemas.android.com/apk/res/android"\n    android:width="{size}dp"\n'
            f'    android:height="{size}dp"\n    android:viewportWidth="{size}"\n    android:viewportHeight="{size}">\n{paths}{more}</vector>\n')


def name(text, middle, foot, tall):
    """text as a path, its capitals tall high, its foot at foot"""
    font = TTFont(SHARED / "composeResources/font/barlow_semi_condensed_bold.ttf")
    glyphs, cmap, k = font.getGlyphSet(), font.getBestCmap(), tall / font["OS/2"].sCapHeight
    x = middle - k * sum(glyphs[cmap[ord(c)]].width for c in text) / 2
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
    for c in text:
        g = glyphs[cmap[ord(c)]]
        g.draw(TransformPen(pen, (k, 0, 0, -k, x, foot)))
        x += k * g.width
    return f'    <path android:fillColor="#FF{draw.TEXT[1:].upper()}" android:pathData="{pen.getCommands()}" />\n'


def picture(to, size, scale):
    """the spool in the middle of a square, scale pixels to each of its 24"""
    n = 4                                                # (drawn four times as large: smooth corners)
    im = Image.new("RGB", (size * n, size * n), GROUND)
    d, at = ImageDraw.Draw(im), (size - 24 * scale) / 2
    for x, y, w, h, r, ink in draw.spool():
        box = [round((at + v * scale) * n) for v in (x, y, x + w, y + h)]
        d.rounded_rectangle((box[0], box[1], box[2] - 1, box[3] - 1), r * scale * n, fill=ink)
    im.resize((size, size), Image.LANCZOS).save(to, optimize=True)


def main():
    icon = (30, 30, 2)                                   # (Android shows the middle 66 to 72 of an icon's 108)
    (ANDROID / "ic_launcher_foreground.xml").write_text(drawable(108, draw.spool(), *icon))
    (ANDROID / "ic_launcher_monochrome.xml").write_text(drawable(108, LINES, *icon))
    (ANDROID / "ic_notification_spool.xml").write_text(drawable(24, LINES))
    (SHARED / "composeResources/drawable/spool_mark.xml").write_text(
        drawable(108, draw.spool(), 54 - 12 * 1.6, 45.4 - 1.6, 1.6, name("SPOOL-8", 54, 37.4, 10)))
    picture(ROOT / "clients/ios/App/Assets.xcassets/AppIcon.appiconset/icon.png", 1024, 28)
    picture(SHARED.parent / "wasmJsMain/resources/icon-192.png", 192, 6)
    picture(SHARED.parent / "wasmJsMain/resources/icon-512.png", 512, 16)
    picture(ROOT / "clients/android/play/icon.png", 512, 14)


if __name__ == "__main__":
    main()
