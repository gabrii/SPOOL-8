#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""SPOOL-8's mark in every form the apps need, from the one drawing of it (tools/installer_page/drawings.py, shapes): Android's
launcher and notification icons, the splash screen's, and the icons of the iPhone's app, the browser's and Google Play. All but the
notification's with the name over it, in the FM-1's typeface, as the FM-1 has it on its start screen (it draws its own: app/app.c app_splash).

  python3 tools/make_mark.py       (needs Pillow and fontTools)
"""
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "installer_page"))
import drawings as draw  # noqa: E402

ANDROID = ROOT / "clients/android/app/src/main/res/drawable"
SHARED = ROOT / "clients/shared/src/commonMain"
FONT = SHARED / "composeResources/font/barlow_semi_condensed_bold.ttf"
GROUND, NAME = "#101014", "SPOOL-8"


def drawable(size, scale, left, top, ink=None, more=""):
    """the mark at (left, top) of a square of size; ink: all of it in one color"""
    paths = "".join(f'    <path android:fillColor="#FF{(ink or c)[1:].upper()}" android:pathData="{draw.outline(points, left, top, scale)}" />\n' for c, points in draw.shapes())
    return (f'<?xml version="1.0" encoding="utf-8"?>\n<!-- made by tools/make_mark.py -->\n<vector xmlns:android="http://schemas.android.com/apk/res/android"\n    android:width="{size}dp"\n'
            f'    android:height="{size}dp"\n    android:viewportWidth="{size}"\n    android:viewportHeight="{size}">\n{paths}{more}</vector>\n')


def middle(size, wide):
    """-> scale, left, top: the mark wide of a square of size, in the middle of it"""
    scale = size * wide / draw.MARK_W
    return scale, (size - draw.MARK_W * scale) / 2, (size - draw.MARK_H * scale) / 2


def icon(size, wide):
    """-> the mark's scale, left, top, and the name's foot and height: the two as wide as each other, wide of a square of size, in the
    middle of it"""
    scale, left, _ = middle(size, wide)
    x0, y0, x1, _ = ImageFont.truetype(str(FONT), 1000).getbbox(NAME, anchor="ls")
    k = size * wide / (x1 - x0)                          # (the name's size, in thousandths; -y0: as high as its round letters)
    gap = size * wide * .11
    top = (size - (-y0 * k + gap + draw.MARK_H * scale)) / 2
    return (scale, left, top - y0 * k + gap), (top - y0 * k, k)


def name(text, middle, foot, tall, ink=draw.TEXT):
    """text as a path, its capitals tall high, its foot at foot"""
    font = TTFont(FONT)
    glyphs, cmap, k = font.getGlyphSet(), font.getBestCmap(), tall / font["OS/2"].sCapHeight
    x = middle - k * sum(glyphs[cmap[ord(c)]].width for c in text) / 2
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
    for c in text:
        g = glyphs[cmap[ord(c)]]
        g.draw(TransformPen(pen, (k, 0, 0, -k, x, foot)))
        x += k * g.width
    return f'    <path android:fillColor="#FF{ink[1:].upper()}" android:pathData="{pen.getCommands()}" />\n'


def picture(to, size):
    """the icon, a square"""
    n = 8                                                # (drawn eight times as large: smooth edges)
    im = Image.new("RGB", (size * n, size * n), GROUND)
    d, ((scale, left, top), (foot, k)) = ImageDraw.Draw(im), icon(size * n, .76)
    font = ImageFont.truetype(str(FONT), 1000 * k)
    x0, _, x1, _ = font.getbbox(NAME, anchor="ls")
    d.text((size * n / 2 - (x0 + x1) / 2, foot), NAME, font=font, fill=draw.TEXT, anchor="ls")
    for ink, points in draw.shapes():
        d.polygon([(left + x * scale, top + y * scale) for x, y in points], fill=ink)
    im.resize((size, size), Image.LANCZOS).save(to, optimize=True)


def main():
    (scale, left, top), (foot, k) = icon(72, .66)        # (Android shows the middle 72 of an icon's 108, as a circle or a square)
    tall = k * 1000 * TTFont(FONT)["OS/2"].sCapHeight / TTFont(FONT)["head"].unitsPerEm
    for to, ink in (("foreground", None), ("monochrome", "#ffffff")):
        (ANDROID / f"ic_launcher_{to}.xml").write_text(
            drawable(108, scale, left + 18, top + 18, ink, name(NAME, 54, foot + 18, tall, ink or draw.TEXT)))
    (ANDROID / "ic_notification_spool.xml").write_text(drawable(24, *middle(24, .92), "#ffffff"))
    (SHARED / "composeResources/drawable/spool_mark.xml").write_text(
        drawable(108, 1.3, 54 - 1.3 * draw.MARK_W / 2, 42.5, more=name(NAME, 54, 36.5, 10)))
    picture(ROOT / "clients/ios/App/Assets.xcassets/AppIcon.appiconset/icon.png", 1024)
    picture(SHARED.parent / "wasmJsMain/resources/icon-192.png", 192)
    picture(SHARED.parent / "wasmJsMain/resources/icon-512.png", 512)
    picture(ROOT / "clients/android/play/icon.png", 512)


if __name__ == "__main__":
    main()
