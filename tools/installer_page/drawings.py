# SPDX-License-Identifier: MPL-2.0
"""The site's drawings, as SVG: the logo and its threads, the FM-1 wired to an APC Key 25 MK2, the pattern under them
(tools/make_installer_pages.py puts them in index.html, whose script plays them)."""
import re

# the threads of the FM-1's boot splash (app/app.c app_splash, THEMES[THEME_BW] in app/pages.c): the eight tracks' inks
INKS = ("#ff5caa", "#28ccc0", "#f4c83c", "#6898ff", "#ff8840", "#28af50", "#b288ff", "#d6b088")
WEFT, TEXT, DIM = "#3a3a40", "#ebebee", "#96969c"

# the logo's words as paths, their ink as wide as the threads (120): LOOM-8 in Barlow Semi Condensed Bold, 28 high, and
# CONTROL in Barlow Regular, 15 high, spaced out
LOOM_8 = "M0 27.55V0.48Q0 0.28 0.14 0.14Q0.28 0 0.48 0H5.17Q5.37 0 5.51 0.14Q5.65 0.28 5.65 0.48V22.98Q5.65 23.18 5.85 23.18H16.58Q16.78 23.18 16.92 23.32Q17.06 23.46 17.06 23.66V27.55Q17.06 27.75 16.92 27.89Q16.78 28.03 16.58 28.03H0.48Q0.28 28.03 0.14 27.89Q0 27.75 0 27.55ZM19.5 19.34V8.69Q19.5 6.01 20.66 3.96Q21.82 1.92 23.92 0.8Q26.03 -0.32 28.79 -0.32Q31.55 -0.32 33.67 0.8Q35.8 1.92 36.96 3.96Q38.12 6.01 38.12 8.69V19.34Q38.12 22.06 36.96 24.1Q35.8 26.15 33.67 27.27Q31.55 28.39 28.79 28.39Q26.03 28.39 23.92 27.27Q21.82 26.15 20.66 24.1Q19.5 22.06 19.5 19.34ZM32.47 19.58V8.53Q32.47 6.73 31.47 5.63Q30.47 4.52 28.79 4.52Q27.15 4.52 26.15 5.63Q25.15 6.73 25.15 8.53V19.58Q25.15 21.34 26.15 22.44Q27.15 23.54 28.79 23.54Q30.47 23.54 31.47 22.44Q32.47 21.34 32.47 19.58ZM41.4 19.34V8.69Q41.4 6.01 42.56 3.96Q43.72 1.92 45.83 0.8Q47.93 -0.32 50.69 -0.32Q53.45 -0.32 55.58 0.8Q57.7 1.92 58.86 3.96Q60.02 6.01 60.02 8.69V19.34Q60.02 22.06 58.86 24.1Q57.7 26.15 55.58 27.27Q53.45 28.39 50.69 28.39Q47.93 28.39 45.83 27.27Q43.72 26.15 42.56 24.1Q41.4 22.06 41.4 19.34ZM54.37 19.58V8.53Q54.37 6.73 53.37 5.63Q52.37 4.52 50.69 4.52Q49.05 4.52 48.05 5.63Q47.05 6.73 47.05 8.53V19.58Q47.05 21.34 48.05 22.44Q49.05 23.54 50.69 23.54Q52.37 23.54 53.37 22.44Q54.37 21.34 54.37 19.58ZM79.76 0H84.4Q84.6 0 84.74 0.14Q84.88 0.28 84.88 0.48V27.55Q84.88 27.75 84.74 27.89Q84.6 28.03 84.4 28.03H79.72Q79.52 28.03 79.38 27.89Q79.24 27.75 79.24 27.55V9.77Q79.24 9.61 79.16 9.59Q79.08 9.57 79 9.69L75.32 15.78Q75.16 16.1 74.75 16.1H73.83Q73.43 16.1 73.27 15.78L69.59 9.69Q69.51 9.57 69.43 9.59Q69.35 9.61 69.35 9.77V27.55Q69.35 27.75 69.21 27.89Q69.07 28.03 68.87 28.03H64.18Q63.98 28.03 63.84 27.89Q63.7 27.75 63.7 27.55V0.48Q63.7 0.28 63.84 0.14Q63.98 0 64.18 0H68.83Q69.23 0 69.39 0.32L74.19 8.21Q74.31 8.45 74.43 8.21L79.2 0.32Q79.36 0 79.76 0ZM87.97 18.14V14.25Q87.97 14.05 88.11 13.91Q88.25 13.77 88.45 13.77H100.22Q100.42 13.77 100.56 13.91Q100.7 14.05 100.7 14.25V18.14Q100.7 18.34 100.56 18.48Q100.42 18.62 100.22 18.62H88.45Q88.25 18.62 88.11 18.48Q87.97 18.34 87.97 18.14ZM120 19.86Q120 22.06 119.2 23.78Q118.24 25.91 116.26 27.13Q114.27 28.35 111.59 28.35Q108.95 28.35 106.91 27.17Q104.86 25.99 103.86 23.78Q103.1 22.02 103.1 19.86Q103.1 17.54 103.9 15.86Q104.54 14.37 105.95 13.49Q106.11 13.37 105.95 13.21Q104.74 12.33 104.1 11.05Q103.26 9.41 103.26 7.37Q103.26 4.92 104.42 3.16Q105.43 1.44 107.31 0.46Q109.19 -0.52 111.55 -0.52Q113.95 -0.52 115.8 0.42Q117.64 1.36 118.68 3.12Q119.84 4.96 119.84 7.41Q119.84 9.41 118.96 11.09Q118.2 12.41 117.08 13.17Q116.92 13.33 117.08 13.45Q118.48 14.29 119.16 15.82Q120 17.58 120 19.86ZM108.83 7.77Q108.83 8.81 109.23 9.69Q109.91 11.29 111.55 11.29Q113.23 11.29 113.91 9.65Q114.27 8.85 114.27 7.73Q114.27 6.89 113.95 6.05Q113.67 5.29 113.03 4.8Q112.39 4.32 111.55 4.32Q110.71 4.32 110.07 4.78Q109.43 5.25 109.15 6.09Q108.83 6.93 108.83 7.77ZM114.39 19.46Q114.39 18.18 113.99 17.18Q113.67 16.34 113.05 15.86Q112.43 15.38 111.55 15.38Q109.79 15.38 109.15 17.18Q108.75 18.02 108.75 19.42Q108.75 20.62 109.15 21.7Q109.47 22.54 110.09 23.02Q110.71 23.5 111.55 23.5Q112.39 23.5 113.01 23.04Q113.63 22.58 113.95 21.74Q114.39 20.78 114.39 19.46Z"
CONTROL = "M0 10.44V4.54Q0 3.15 0.63 2.08Q1.26 1.01 2.4 0.42Q3.54 -0.17 5.04 -0.17Q6.54 -0.17 7.67 0.41Q8.81 0.99 9.44 2.04Q10.07 3.09 10.07 4.46Q10.07 4.56 10.01 4.63Q9.94 4.69 9.86 4.69L8.76 4.76Q8.55 4.76 8.55 4.56V4.5Q8.55 2.98 7.59 2.07Q6.62 1.16 5.04 1.16Q3.45 1.16 2.49 2.08Q1.52 3 1.52 4.5V10.5Q1.52 12 2.49 12.92Q3.45 13.84 5.04 13.84Q6.62 13.84 7.59 12.93Q8.55 12.02 8.55 10.5V10.46Q8.55 10.26 8.76 10.26L9.86 10.33Q10.07 10.33 10.07 10.52Q10.07 11.91 9.44 12.98Q8.81 14.04 7.67 14.61Q6.54 15.19 5.04 15.19Q3.54 15.19 2.4 14.6Q1.26 14.01 0.63 12.93Q0 11.85 0 10.44ZM18.12 10.2V4.8Q18.12 3.32 18.75 2.2Q19.39 1.07 20.54 0.45Q21.7 -0.17 23.22 -0.17Q24.74 -0.17 25.91 0.45Q27.08 1.07 27.71 2.2Q28.34 3.32 28.34 4.8V10.2Q28.34 11.68 27.71 12.8Q27.08 13.93 25.91 14.55Q24.74 15.17 23.22 15.17Q21.7 15.17 20.54 14.55Q19.39 13.93 18.75 12.8Q18.12 11.68 18.12 10.2ZM26.82 10.26V4.78Q26.82 3.15 25.84 2.15Q24.85 1.16 23.22 1.16Q21.61 1.16 20.63 2.15Q19.64 3.15 19.64 4.78V10.26Q19.64 11.89 20.63 12.88Q21.61 13.86 23.22 13.86Q24.85 13.86 25.84 12.88Q26.82 11.89 26.82 10.26ZM46.19 0H47.28Q47.49 0 47.49 0.21V14.79Q47.49 15 47.28 15H46.21Q46.06 15 45.95 14.85L38.64 2.96Q38.62 2.89 38.58 2.9Q38.54 2.91 38.54 2.98L38.56 14.79Q38.56 15 38.34 15H37.25Q37.04 15 37.04 14.79V0.21Q37.04 0 37.25 0H38.32Q38.47 0 38.58 0.15L45.89 12.04Q45.91 12.11 45.95 12.1Q45.99 12.09 45.99 12.02L45.97 0.21Q45.97 0 46.19 0ZM65.89 0.21V1.14Q65.89 1.35 65.68 1.35H61.48Q61.39 1.35 61.39 1.44V14.79Q61.39 15 61.18 15H60.09Q59.87 15 59.87 14.79V1.44Q59.87 1.35 59.79 1.35H55.76Q55.54 1.35 55.54 1.14V0.21Q55.54 0 55.76 0H65.68Q65.89 0 65.89 0.21ZM82.43 14.85 79.28 8.21Q79.26 8.14 79.19 8.14H75.55Q75.46 8.14 75.46 8.23V14.79Q75.46 15 75.25 15H74.16Q73.94 15 73.94 14.79V0.21Q73.94 0 74.16 0H79.71Q81.55 0 82.69 1.15Q83.82 2.29 83.82 4.14Q83.82 5.64 83.01 6.69Q82.19 7.74 80.8 8.04Q80.71 8.08 80.76 8.14L83.97 14.74Q83.99 14.79 83.99 14.85Q83.99 15 83.82 15H82.69Q82.49 15 82.43 14.85ZM75.46 1.41V6.84Q75.46 6.92 75.55 6.92H79.54Q80.78 6.92 81.55 6.15Q82.32 5.38 82.32 4.14Q82.32 2.89 81.55 2.11Q80.78 1.33 79.54 1.33H75.55Q75.46 1.33 75.46 1.41ZM91.7 10.2V4.8Q91.7 3.32 92.33 2.2Q92.96 1.07 94.12 0.45Q95.28 -0.17 96.8 -0.17Q98.32 -0.17 99.49 0.45Q100.66 1.07 101.29 2.2Q101.92 3.32 101.92 4.8V10.2Q101.92 11.68 101.29 12.8Q100.66 13.93 99.49 14.55Q98.32 15.17 96.8 15.17Q95.28 15.17 94.12 14.55Q92.96 13.93 92.33 12.8Q91.7 11.68 91.7 10.2ZM100.4 10.26V4.78Q100.4 3.15 99.41 2.15Q98.43 1.16 96.8 1.16Q95.19 1.16 94.21 2.15Q93.22 3.15 93.22 4.78V10.26Q93.22 11.89 94.21 12.88Q95.19 13.86 96.8 13.86Q98.43 13.86 99.41 12.88Q100.4 11.89 100.4 10.26ZM110.61 14.79V0.21Q110.61 0 110.83 0H111.92Q112.14 0 112.14 0.21V13.59Q112.14 13.67 112.22 13.67H119.79Q120 13.67 120 13.89V14.79Q120 15 119.79 15H110.83Q110.61 15 110.61 14.79Z"

# four bars, a line for each track. x a step, - its length, . none
PATTERN = tuple("".join(bars) for bars in (
    ("x...x...x...x...", "x...x...x...x...", "x...x...x...x...", "x...x...x..xx.x."),
    ("....x.......x...", "....x.......x..x", "....x.......x...", "....x..x....x.xx"),
    ("x.x.x.x.x.xxx.x.", "x.x.x.x.x.x.x.xx", "x.x.x.x.x.xxx.x.", "x.x.xxx.x.x.xxxx"),
    ("x--.x.x-..x-.x..", "x--.x.x-..x---..", "x--.x.x-..x-.x..", "x-x-..x-x-..x---"),
    ("x-------....x---", "x-------........", "x-------....x---", "x-----x-----x---"),
    ("..x..x..x..x..x.", ".x..x..x..x..x..", "..x..x..x..x..x.", "x.x.x.x.x.x.x.x."),
    ("x---------------", "--------x-------", "x---------------", "--------x-------"),
    ("................", "......x-x-..x---", "................", "..x-x-x---..x-x-"),
))
STEP_W, LINE_H = 20, 12
# the fifth track's notes, played on the keys: the FM-1's white keys from its first, an F
MELODY = (4, 6, 8, 5, 9, 7, 6, 4)
# before it plays and after: the eight tracks' meters (0-4), and where the eight knobs point (-135 to 135)
METERS = (3, 1, 4, 2, 3, 1, 2, 0)
TURNS = (-60, 20, -110, 40, 45, -30, 10, -80)


def threads(w, pitch, rows, row):
    """the eight threads, each as many pieces as the next, every other one a row lower"""
    return "".join(f'<rect x="{i * pitch}" y="{j * row}" width="{w}" height="{row}" fill="{ink}"/>'
                   for i, ink in enumerate(INKS) for j in range(rows) if (i + j) & 1)


def mark():
    """the threads alone, for the bar at the top"""
    return f'<svg viewBox="0 0 53 24" aria-hidden="true">{threads(4, 7, 8, 3)}</svg>'


def logo():
    """120 wide, 94 high"""
    return (f'<path fill="{TEXT}" d="{LOOM_8}"/><g transform="translate(0 36)">{threads(8, 16, 12, 3)}</g>'
            f'<path fill="{DIM}" transform="translate(0 80)" d="{CONTROL}"/>')


def cloth():
    """the pattern, repeated along the page"""
    out = []
    for i, (ink, steps) in enumerate(zip(INKS, PATTERN)):
        y = i * LINE_H + 4
        for m in re.finditer(r"x-*|\.", steps):
            x, w, on = m.start() * STEP_W, len(m.group(0)) * STEP_W - 4, m.group(0) != "."
            out.append(f'<rect x="{x}" y="{y if on else y + 3}" width="{w}" height="{8 if on else 2}" fill="{ink if on else WEFT}"/>')
    w = STEP_W * len(PATTERN[0])
    return (f'<svg><defs><pattern id="cloth" width="{w}" height="100" patternUnits="userSpaceOnUse">{"".join(out)}</pattern></defs>'
            f'<rect width="100%" height="100%" fill="url(#cloth)"/></svg>')


# ---- the FM-1, the phone and the APC Key 25 MK2, wired as the app wires them: FM-1, phone, APC. Knobs 0-3 are the FM-1's
# MASTER, SELECT, PRESETS and ALGORITHM and the APC's top row, 4-7 the FM-1's KNOB 1-4 and the APC's bottom row; knob k has the
# color of track k on all three. The two rows take ways of their own, and no knob's thread crosses another. Two of the buttons
# are wired the same way, REC (0) and PLAY (1). A key's thread shows only while it's played. Each device is drawn at 0, 0 and
# placed by (x, y, scale)
R, WIRE, GAP = 11, 4, 9
FM1_KNOBS = [(28, 36), (70, 36), (28, 92), (70, 92)] + [(262 + 29 * i, 36) for i in range(4)]
APC_KNOBS = [(448 + 36 * (i % 4), 22 + 36 * (i // 4)) for i in range(8)]
FM1_W, FM1_H, PHONE_W, PHONE_H, APC_W, APC_H = 376, 240, 216, 120, 632, 210
KEYS = sorted(set(MELODY))
F = 3                                                 # (the FM-1's first white key, on the APC, whose first is a C)
BODY = f' stroke="{WEFT}" stroke-width="2"'


def box(x, y, w, h, r, fill, more=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{fill}"{more}/>'


def knobs(at, on):
    return "".join(f'<g transform="translate({x} {y})"><circle r="{R}" fill="#000" stroke="{INKS[k]}" stroke-width="2.5"/>'
                   f'<path class="turn" data-on="{on}" data-k="{k}" transform="rotate({TURNS[k]})" stroke="{TEXT}" stroke-width="2.5" '
                   f'stroke-linecap="round" d="M0 -2.5V-6.5"/></g>' for k, (x, y) in enumerate(at))


def key(x, y, w, h, r, fill, on="", k=None):
    return box(x - w / 2, y, w, h, r, fill, f' class="note" data-on="{on}" data-key="{k}"' if k in KEYS else "")


def button(x, y, w, h, on="", press=0):
    return box(x, y, w, h, 3, WEFT, f' class="press on" data-on="{on}" data-press="{press}"' if on else "")


def fm1_white(i):
    return 12 + (FM1_W - 24) / 16 * (i + .5)


def apc_white(i):
    return 10 + (APC_W - 20) / 15 * (i + .5)


def fm1():
    out = [box(0, 0, FM1_W, FM1_H, 20, "#141418", BODY), box(122, 14, 116, 116, 12, "#000"),
           f'<g transform="translate(138 38) scale(.7)">{logo()}</g>', knobs(FM1_KNOBS, "fm1")]
    out += [box(8, 141, FM1_W - 16, 90, 13, WEFT)]        # (all its keys in one box)
    out += [key(fm1_white(a + .5), 149, 15, 26, 7.5, "#141418") for a in (0, 1, 2, 4, 5, 7, 8, 9, 11, 12, 14)]
    out += [button(252 + 18.5 * i, 100 + 17 * j, 15, 13, "fm1" if j and i > 3 else "", 5 - i) for j in range(2) for i in range(6)]
    out += [key(fm1_white(i), 181, 15, 42, 7.5, "#141418", "fm1", i) for i in range(16)]
    return "".join(out)


def phone():
    """the app: the tracks with their meters at the left, the eight knobs' values at the right, REC and PLAY under them"""
    out = [box(0, 0, PHONE_W, PHONE_H, 18, "#141418", BODY), box(5, 5, PHONE_W - 10, PHONE_H - 10, 13, "#000"),
           f'<circle cx="14" cy="60" r="3" fill="{WEFT}"/>']
    for i, ink in enumerate(INKS):
        y = 13 + 12.4 * i
        out += [box(24, y, 5, 7, 1.5, ink), box(33, y + 1, 36, 5, 2.5, "#26262c"),
                box(33, y + 1, 9 * METERS[i], 5, 2.5, ink, f' class="level" data-t="{i}"')]
        x, y, v = 77 + 33 * (i % 4), 11 + 43 * (i // 4), (TURNS[i] + 135) / 270
        out += [box(x, y, 30, 40, 5, "#1c1c22"), box(x + 8, y + 5, 14, 3, 1.5, "#5a5a62"),
                f'<text class="value" data-k="{i}" x="{x + 15}" y="{y + 23}" text-anchor="middle" font-size="13" font-weight="700" fill="{TEXT}">'
                f'{round(v * 127)}</text>',
                box(x + 4, y + 30, 22, 5, 2.5, WEFT), box(x + 4, y + 30, 22 * v, 5, 2.5, ink, f' class="bar" data-k="{i}"')]
    return "".join(out + [button(174, 98, 14, 8, "phone", 0), button(192, 98, 14, 8, "phone", 1)])


def apc(right):
    """right: how far its knobs and buttons are moved, for threads to come down at their left"""
    out = [box(0, 0, APC_W, APC_H, 14, "#141418", BODY)]
    for t, ink in enumerate(INKS):                       # (the track's own pad at the bottom, its meter over it)
        out += [box(12 + t * 51, 12 + (4 - r) * 22, 46, 18, 3, ink, f' class="pad{" on" if r <= METERS[t] else ""}" data-t="{t}" data-r="{r}"')
                for r in range(5)]
    out += [knobs([(x + right, y) for x, y in APC_KNOBS], "apc")]
    out += [button(437 + right + 28 * i, 108, 22, 13, "apc" if i > 2 else "", 4 - i) for i in range(5)]
    out += [key(apc_white(i), 134, 36, 64, 4, WEFT, "apc", i - F) for i in range(15)]
    out += [box(apc_white(i + .5) - 11, 132, 22, 36, 3, "#141418") for i in range(14) if i % 7 not in (2, 6)]
    return "".join(out)


def way(points, r=7):
    """a line through the points, its corners round"""
    d = f"M{points[0][0]:g} {points[0][1]:g}"
    for (x0, y0), (x, y), (x1, y1) in zip(points, points[1:], points[2:]):
        a, b = abs(x - x0) + abs(y - y0), abs(x1 - x) + abs(y1 - y)
        q = min(r, a / 2, b / 2)
        d += f"L{x - (x - x0) / a * q:g} {y - (y - y0) / a * q:g}Q{x:g} {y:g} {x + (x1 - x) / b * q:g} {y + (y1 - y) / b * q:g}"
    return d + f"L{points[-1][0]:g} {points[-1][1]:g}"


def mockup(wide):
    """wide: 1044 x 612, its top left free for the page's title. Otherwise 680 x 602, the FM-1 over the APC"""
    f, p, a = ((8, 316, 1.1), (675, 8, 1.7), (486, 395, .88)) if wide else ((44, 100, .9), (428, 8, 1.15), (44, 358, 1))
    right = 24 if wide else 0
    at = lambda place, x, y: (place[0] + x * place[2], place[1] + y * place[2])
    left, bottom = p[0], p[1] + PHONE_H * p[2] - 10      # (the phone's edges; it covers the threads' ends)
    lines = []                                           # (attributes, color, points), from the FM-1 on
    for i, k in enumerate((0, 1, 2, 3)):                 # the encoders: out over the FM-1, into the phone's side
        x, y = at(f, *FM1_KNOBS[k])
        r, over = R * f[2], f[1] - 38 + GAP * i
        start = [[(x, y - r)], [(x, y - r)], [(x, y - r), at(f, 28, 64), at(f, 91, 64)], [(x + r, y), at(f, 106, 92)]][i]
        end = [(left - 50 + GAP * i, over), (left - 50 + GAP * i, p[1] + 60 + 24 * i), (left, p[1] + 60 + 24 * i)] if wide else [(left, over)]
        lines.append((f'data-leg="0" data-k="{k}"', INKS[k], start + [(start[-1][0], over)] + end))
    for i, k in enumerate((7, 6, 5, 4, "rec", "play")):  # KNOB 1-4 and the buttons: out of its side, into the phone from below
        into = left + (40 + 2 * GAP * i if wide else 18 + 6.5 * i)
        if k == "rec":
            start, out = [at(f, 359.5, 123.5)], at(f, 0, 123.5)[1]
        elif k == "play":
            start, out = [at(f, 333.5, 130), at(f, 333.5, 136)], at(f, 0, 136)[1]
        else:
            x, y = at(f, *FM1_KNOBS[k])
            out = at(f, 0, 62)[1] + GAP * i
            start = [(x, y + R * f[2]), (x, out)]
        side = f[0] + FM1_W * f[2] + 8 + GAP * i
        up = [(side, out), (side, f[1] + 18 + GAP * i), (into, f[1] + 18 + GAP * i)] if wide else [(into, out)]
        more, ink = (f'data-press="{i - 4}"', TEXT) if i > 3 else (f'data-k="{k}"', INKS[k])
        lines.append((f'data-leg="0" {more}', ink, start + up + [(into, bottom)]))
    for k in range(8):                                   # the phone to the APC: its top row from above, the other round it, at the
        x, y = at(a, APC_KNOBS[k][0] + right, APC_KNOBS[k][1])   # left in the wide one, at the right in the tall one
        if k < 4:
            points = [(x, bottom), (x, y - R * a[2])]
        else:
            i = k - 4 if wide else 7 - k
            lane, under = a[0] + (449 - 8 * i if wide else 577 + 8 * i) * a[2], a[1] + (76 + 7 * i) * a[2]
            points = [(lane, bottom), (lane, under), (x, under), (x, y + R * a[2])]
        lines.append((f'data-leg="1" data-k="{k}"', INKS[k], points))
    for i, end in enumerate(([(609, 114.5), (571 + right, 114.5)], [(617, 127), (532 + right, 127), (532 + right, 121)])):
        end = [at(a, *point) for point in end]
        lines.append((f'data-leg="1" data-press="{i}"', TEXT, [(end[0][0], bottom)] + end))
    low = a[1] + APC_H * a[2]                            # the keys: under both, or round the left
    for k in KEYS:
        i = k % 3
        (x, y), (ax, ay), under = at(f, fm1_white(k), 217), at(a, apc_white(k + F), 192), low + 28 - GAP * i
        y1 = f[1] + FM1_H * f[2] + 10 + GAP * i
        points = [(x, y), (x, under)] if wide else [(x, y), (x, y1), (8 + GAP * i, y1), (8 + GAP * i, under)]
        lines.append((f'data-key="{k}"', TEXT, points + [(ax, under), (ax, ay)]))
    paths = "".join(f'<path {more} stroke="{ink}" d="{way(points)}"/>' for more, ink, points in lines)
    put = lambda place, what: f'<g transform="translate({place[0]} {place[1]}) scale({place[2]})">{what}</g>'
    return (f'<svg class="mockup {"wide" if wide else "tall"}" viewBox="0 0 {"1044 612" if wide else "680 602"}" role="img" aria-label="An FM-1, a phone '
            f'with the app and an Akai APC Key 25 MK2. A thread of its own color joins each of the FM-1\'s eight knobs to its value on the '
            f'phone, and that to a knob of the APC. White threads join two buttons the same way. As it plays, the threads in use light up, and a '
            f'key played on one keyboard lights on the other.">'
            f'{put(f, fm1())}{put(a, apc(right))}<g class="threads" fill="none" stroke-width="{WIRE}">{paths}</g>{put(p, phone())}</svg>')


def warp(step):
    """the threads beside a step of the install, its own in color"""
    return '<div class="warp" aria-hidden="true">' + "".join(
        f'<i{" class=on" if i == step - 1 else ""} style="--c:{ink}"></i>' for i, ink in enumerate(INKS)) + "</div>"


# the two systems' logos, for the app's buttons (Apple's as in Simple Icons, CC0)
APPLE = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12.152 6.896c-.948 0-2.415-1.078-3.96-1.04-2.04.027-3.91 '
         '1.183-4.961 3.014-2.117 3.675-.546 9.103 1.519 12.09 1.013 1.454 2.208 3.09 3.792 3.039 1.52-.065 2.09-.987 3.935-.987 1.831 0 '
         '2.35.987 3.96.948 1.637-.026 2.676-1.48 3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221-3.22-4.857-.026-3.04 '
         '2.48-4.494 2.597-4.559-1.429-2.09-3.623-2.324-4.39-2.376-2-.156-3.675 1.09-4.61 1.09zM15.53 3.83c.843-1.012 1.4-2.427 1.245-3.83-1.207'
         '.052-2.662.805-3.532 1.818-.78.896-1.454 2.338-1.273 3.714 1.338.104 2.715-.688 3.559-1.701"/></svg>')
ANDROID = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="M1.5 18.5a10.5 10.5 0 0 1 21 0z'
           'M6 14.2a1.15 1.15 0 1 0 2.3 0a1.15 1.15 0 1 0-2.3 0M15.7 14.2a1.15 1.15 0 1 0 2.3 0a1.15 1.15 0 1 0-2.3 0"/>'
           '<path stroke="currentColor" stroke-width="1.3" stroke-linecap="round" d="M7.4 10 5 5.8M16.6 10 19 5.8"/></svg>')
