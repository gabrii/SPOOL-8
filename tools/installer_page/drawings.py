# SPDX-License-Identifier: MPL-2.0
"""The site's drawings, as SVG: the logo's thread, the FM-1 wired to a phone and an APC Key 25 MK2, the pattern under them
(tools/make_installer_pages.py puts them in index.html, whose script plays them)."""
import math
import re

# the eight tracks' inks, as on the FM-1 (THEMES[THEME_BW] in app/pages.c)
INKS = ("#ff5caa", "#28ccc0", "#f4c83c", "#6898ff", "#ff8840", "#28af50", "#b288ff", "#d6b088")
WEFT, TEXT, DIM = "#3a3a40", "#ebebee", "#96969c"

# four bars, a line for each track. x a step, - its length (at the start, of the last one's), . none. The long notes change at
# different steps, some held over each bar line, so that no gap runs down all the tracks
PATTERN = tuple("".join(bars) for bars in (
    ("x...x...x...x...", "x...x...x...x...", "x...x...x...x...", "x...x...x..xx.x."),
    ("....x.......x...", "....x.......x..x", "....x.......x...", "....x..x....x.xx"),
    ("x.x.x.x.x.xxx.x.", "x.x.x.x.x.x.x.xx", "x.x.x.x.x.xxx.x.", "x.x.xxx.x.x.xxxx"),
    ("x--.x.x-..x-..x-", "-..x.x---.x---..", "x--.x.x-..x-..x-", "-.x-..x-x-..x---"),
    ("x-------....x---", "x-------........", "x-------....x---", "x-----x-----x---"),
    ("..x..x..x..x..x.", ".x..x..x..x..x..", "..x..x..x..x..x.", "x.x.x.x.x.x.x.x."),
    ("----------------", "------x---------", "--------------x-", "--------x-----x-"),
    ("--..............", ".....x-x--..x---", "--..............", "..x-x-x---..x-x-"),
))
STEP_W, LINE_H = 20, 12
# the fifth track's notes, played on the keys: the FM-1's white keys from its first, an F
MELODY = (4, 6, 8, 5, 9, 7, 6, 4)
# before it plays and after: the eight tracks' meters (0-4), and where the eight knobs point (-135 to 135)
METERS = (3, 1, 4, 2, 3, 1, 2, 0)
TURNS = (-60, 20, -110, 40, 45, -30, 10, -80)


# the mark: the eight tracks' threads of LOOM-8's start screen, each in pieces and a piece lower or higher than the next, wound into one. Its
# loose end comes along the top to the first line, and each line goes on round a corner into the next one. The FM-1 draws its own as it
# starts (app/app.c app_splash); the apps' icons are made of this one (tools/make_mark.py)
WOUND = (INKS[6], *INKS[:6], INKS[7])
PIECE_W, PIECE_H, LINE, ROWS = 4, 3, 7, 8
THREAD, CORNER, TOP = 1.5, 2.65, 6.1                     # (the thread's width, its corners' outer radius; the pieces begin TOP down)
MARK_W, MARK_H = 7 * LINE + PIECE_W, TOP + ROWS * PIECE_H


def turn(x, y, r, a, b):
    """points along a round corner about (x, y), from angle a to b, in quarters"""
    return [(x + r * math.cos(math.pi / 2 * (a + (b - a) * k / 8)), y + r * math.sin(math.pi / 2 * (a + (b - a) * k / 8))) for k in range(9)]


def shapes():
    """(color, its points) of each, on MARK_W by MARK_H: the thread, then the pieces over it"""
    t, r, q = THREAD, CORNER, CORNER - THREAD
    wave = [(r + (MARK_W - r) * k / 32, 1 - math.cos(1.6 * math.pi * k / 32)) for k in range(33)]     # (four fifths of a wave)
    out = [(WOUND[0], [(0, TOP + 1), *turn(r, r, r, 2, 3), *wave, *((x, y + t) for x, y in reversed(wave)), *turn(r, r, q, 3, 2), (t, TOP + 1)])]
    for i, ink in enumerate(WOUND[:-1]):
        x, to = i * LINE + PIECE_W - t, (i + 1) * LINE + .1
        link = [(x, PIECE_H + 1), *turn(x + r, r, r, 2, 3), (to, 0), (to, t), *turn(x + r, r, q, 3, 2), (x + t, PIECE_H + 1)]
        out.append((ink, [(px, TOP + py if i % 2 else MARK_H - py) for px, py in link]))
    for i, ink in enumerate(WOUND):
        for j in range(i % 2, ROWS, 2):
            x, y = i * LINE, TOP + j * PIECE_H
            out.append((ink, [(x, y), (x + PIECE_W, y), (x + PIECE_W, y + PIECE_H), (x, y + PIECE_H)]))
    return out


def outline(points, left=0, top=0, scale=1):
    """points as a path's d"""
    n = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")
    return "M" + "L".join(f"{n(left + x * scale)},{n(top + y * scale)}" for x, y in points) + "Z"


def wound():
    return "".join(f'<path d="{outline(points)}" fill="{ink}"/>' for ink, points in shapes())


def mark():
    """the mark alone, for the bar at the top"""
    return f'<svg viewBox="0 0 {MARK_W} {MARK_H:g}" aria-hidden="true">{wound()}</svg>'


def start(version):
    """the middle of the FM-1's screen as it starts (app/app.c app_splash), with a version"""
    text = lambda y, size, ink, said: f'<text x="120" y="{y}" font-size="{size}" fill="{ink}" text-anchor="middle">{said}</text>'
    return (f'<svg viewBox="28 24 184 188" aria-hidden="true" font-family="Barlow Semi Condensed, Barlow, sans-serif" font-weight="700">'
            f'{text(61, 32, TEXT, "SPOOL-8")}<g transform="translate(40.5 80) scale(3)">{wound()}</g>{text(200, 19, TEXT, version)}</svg>')


def cloth():
    """the pattern, repeated along the page"""
    out = []
    for i, (ink, steps) in enumerate(zip(INKS, PATTERN)):
        y = i * LINE_H + 4
        for m in re.finditer(r"x-*|^-+|\.", steps):
            on, over = m.group(0) != ".", m.end() == len(steps) and steps[0] == "-"
            x, w = m.start() * STEP_W, len(m.group(0)) * STEP_W - (0 if over else 4)
            out.append(f'<rect x="{x}" y="{y if on else y + 3}" width="{w}" height="{8 if on else 2}" fill="{ink if on else WEFT}"/>')
    w = STEP_W * len(PATTERN[0])
    return (f'<svg><defs><pattern id="cloth" width="{w}" height="100" patternUnits="userSpaceOnUse">{"".join(out)}</pattern></defs>'
            f'<rect width="100%" height="100%" fill="url(#cloth)"/></svg>')


# ---- the FM-1, what the app runs on and the APC Key 25 MK2, wired as the app wires them: FM-1, phone, APC. Knobs 0-3 are the FM-1's
# MASTER, SELECT, PRESETS and ALGORITHM and the APC's top row, 4-7 the FM-1's KNOB 1-4 and the APC's bottom row; knob k has the
# color of track k on all three. The two rows take ways of their own, and no knob's thread crosses another. Two of the buttons
# are wired the same way, REC (0) and PLAY (1). A key's thread shows only while it's played. Each device is drawn at 0, 0 and
# placed by (x, y, scale)
R, WIRE, GAP = 11, 4, 9
FM1_KNOBS = [(28, 36), (70, 36), (28, 92), (70, 92)] + [(262 + 29 * i, 36) for i in range(4)]
APC_KNOBS = [(448 + 36 * (i % 4), 22 + 36 * (i // 4)) for i in range(8)]
FM1_W, FM1_H, PHONE_W, PHONE_H, APC_W, APC_H, IPAD_W, IPAD_H, TABLET_W, TABLET_H, LAPTOP_W, LAPTOP_H = 376, 225, 216, 100, 632, 210, 250, 180, 280, 175, 290, 180
KEYS = sorted(set(MELODY))
F = 3                                                 # (the FM-1's first white key, on the APC, whose first is a C)
PANEL = "#1c1c22"


def box(x, y, w, h, r, fill, more=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{fill}"{more}/>'


def body(w, h, r, edge):
    """a device's, with its border edge wide"""
    return box(0, 0, w, h, r, "#141418", f' stroke="{WEFT}" stroke-width="{edge:.3g}"')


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


def value(on, k, x, y, w, size):
    """a knob's name (a line), its value and its bar, w wide and centered on x"""
    v = (TURNS[k] + 135) / 270
    return (box(x - 7, y, 14, 3, 1.5, "#5a5a62") + f'<text class="value" data-on="{on}" data-k="{k}" x="{x:g}" y="{y + 5 + size:g}" text-anchor="middle" '
            f'font-size="{size}" font-weight="700" fill="{TEXT}">{round(v * 127)}</text>' + box(x - w / 2, y + 12 + size, w, 5, 2.5, WEFT)
            + box(x - w / 2, y + 12 + size, w * v, 5, 2.5, INKS[k], f' class="bar" data-on="{on}" data-k="{k}" data-w="{w}"'))


def screen():
    """the FM-1's, 124 x 124: Arrange in large type, a cell for each track with its meter over what KNOB 1-4 do"""
    out = [box(0, 0, 124, 124, 13, "#000"), f'<text x="8" y="17" font-size="12" font-weight="700" fill="{TEXT}">Arrange</text>'
           f'<text x="116" y="17" text-anchor="end" font-size="12" font-weight="600" fill="{DIM}">120.0</text>']
    for i, ink in enumerate(INKS):
        x, y, h = 7 + 28 * (i % 4), 23 + 24 * (i // 4), 4 * METERS[i]
        out += [box(x, y, 26, 22, 4, PANEL, f' class="cell" data-k="{i}" stroke-width="1.5"'), box(x + 3.5, y + 4.5, 12, 13, 3, ink),
                f'<text x="{x + 9.5}" y="{y + 14.5}" text-anchor="middle" font-size="10" font-weight="700" fill="#000">{i + 1}</text>',
                box(x + 18.5, y + 3, 4, 16, 1.5, "#000"), box(x + 18.5, y + 19 - h, 4, h, 1.5, ink, f' class="rise" data-t="{i}" data-foot="{y + 19}"')]
    out += [box(7, 73, 110, 44, 6, PANEL)] + [value("fm1", 4 + i, 20.75 + 27.5 * i, 79, 21, 13) for i in range(4)]
    return "".join(out)


def fm1(edge):
    out = [body(FM1_W, FM1_H, 20, edge), f'<g transform="translate(118 12)">{screen()}</g>', knobs(FM1_KNOBS, "fm1")]
    out += [box(8, 143, FM1_W - 16, 73, 13, WEFT)]        # (all its keys in one box)
    out += [key(fm1_white(a + .5), 150, 15, 22, 7.5, "#141418") for a in (0, 1, 2, 4, 5, 7, 8, 9, 11, 12, 14)]
    out += [button(252 + 18.5 * i, 96 + 17 * j, 15, 13, "fm1" if j and i > 3 else "", 5 - i) for j in range(2) for i in range(6)]
    out += [key(fm1_white(i), 177, 15, 32, 7.5, "#141418", "fm1", i) for i in range(16)]
    return "".join(out)


def phone(edge, island=False):
    """the app: the tracks with their meters at the left, the eight knobs' values at the right, REC and PLAY under them.
    island: on an iPhone"""
    out = [body(PHONE_W, PHONE_H, 18, edge), box(5, 5, PHONE_W - 10, PHONE_H - 10, 13, "#000"),
           box(11, 38, 6, 24, 3, WEFT) if island else f'<circle cx="14" cy="50" r="3" fill="{WEFT}"/>']
    for i, ink in enumerate(INKS):
        y = 10.5 + 10.3 * i
        out += [box(24, y, 5, 7, 1.5, ink), box(33, y + 1, 36, 5, 2.5, "#26262c"),
                box(33, y + 1, 9 * METERS[i], 5, 2.5, ink, f' class="level" data-t="{i}" data-w="9"')]
        x, y = 77 + 33 * (i % 4), 9.5 + 36.5 * (i // 4)
        out += [box(x, y, 30, 34, 5, PANEL), value("phone", i, x + 15, y + 3, 22, 12)]
    return "".join(out + [button(174, 83, 14, 7, "phone", 0), button(192, 83, 14, 7, "phone", 1)])


def apc(edge, right=0):
    """right: how far its knobs and buttons are moved, for threads to come down at their left"""
    out = [body(APC_W, APC_H, 14, edge)]
    for t, ink in enumerate(INKS):                       # (the track's own pad at the bottom, its meter over it)
        out += [box(12 + t * 51, 12 + (4 - r) * 22, 46, 18, 3, ink, f' class="pad{" on" if r <= METERS[t] else ""}" data-t="{t}" data-r="{r}"')
                for r in range(5)]
    out += [knobs([(x + right, y) for x, y in APC_KNOBS], "apc")]
    out += [button(437 + right + 28 * i, 108, 22, 13, "apc" if i > 2 else "", 4 - i) for i in range(5)]
    out += [key(apc_white(i), 134, 36, 64, 4, WEFT, "apc", i - F) for i in range(15)]
    out += [box(apc_white(i + .5) - 11, 132, 22, 36, 3, "#141418") for i in range(14) if i % 7 not in (2, 6)]
    return "".join(out)


def large(x, y, w, h):
    """the app's large screen: the tracks with SOLO and MUTE at the left, the knobs' values over the APC's pads and buttons"""
    left, gap, row, tall = .27 * w, w / 90, h / 8, .225 * h
    out, x0 = [], x + left + 3 * gap
    cell, top = (x + w - x0 - 3 * gap) / 4, y + 2 * (tall + gap) + gap
    pad, high = (x + w - x0 - 12 * gap) / 11, (y + h - top - 4 * gap) / 5
    meter = left - 29
    for i, ink in enumerate(INKS):
        at, v = y + row * (i + .5), (TURNS[i] + 135) / 270
        out += [box(x, at - 4.5, 4, 9, 1.5, ink), box(x + 7, at - 2.5, meter, 5, 2.5, "#26262c"), box(x + 7, at - 2.5, meter * METERS[i] / 4, 5, 2.5, ink, f' class="level" data-t="{i}" data-w="{meter / 4:.4g}"')]
        out += [box(x + left - 19 + 10 * j, at - 4.5, 9, 9, 2, WEFT) for j in range(2)]
        a, b = x0 + (cell + gap) * (i % 4), y + (tall + gap) * (i // 4)
        out += [box(a, b, cell, tall, 4, PANEL), box(a + cell / 2 - 7, b + .1 * tall, 14, .08 * tall, .04 * tall, "#5a5a62"),
                f'<text class="value" data-on="phone" data-k="{i}" x="{a + cell / 2:.4g}" y="{b + .62 * tall:.4g}" text-anchor="middle" font-size="{.4 * tall:.3g}" font-weight="700" fill="{TEXT}">'
                f'{round(v * 127)}</text>', box(a + 5, b + .76 * tall, cell - 10, .14 * tall, .07 * tall, WEFT),
                box(a + 5, b + .76 * tall, (cell - 10) * v, .14 * tall, .07 * tall, ink, f' class="bar" data-on="phone" data-k="{i}" data-w="{cell - 10:.4g}"')]
        out += [box(x0 + (pad + gap) * i, top + (high + gap) * (4 - r), pad, high, 2, ink,
                    f' class="pad{" on" if r <= METERS[i] else ""}" data-t="{i}" data-r="{r}"') for r in range(5)]
    a, b = x0 + 8 * (pad + gap) + gap, x0 + 9 * (pad + gap) + 2 * gap
    out += [box(a, top + (high + gap) * r, pad, high, 2, WEFT) for r in range(5)] + [box(b, top + 4 * (high + gap), 2 * pad + gap, high, 2, WEFT)]
    for j, c in enumerate((b, b + pad + gap)):           # (REC and PLAY, two pads high)
        out += [box(c, top, pad, 2 * high + gap, 2, WEFT, f' class="press on" data-on="phone" data-press="{j}"')] + [box(c, top + (high + gap) * r, pad, high, 2, WEFT) for r in (2, 3)]
    return "".join(out)


def slab(w, h, r, edge, x, y):
    """a tablet with the app, its camera at (x, y) in its border"""
    return "".join([body(w, h, r, edge), box(9, 9, w - 18, h - 18, 6, "#000"), f'<circle cx="{x:g}" cy="{y:g}" r="1.6" fill="{WEFT}"/>', large(16, 16, w - 32, h - 32)])


def ipad(edge):
    return slab(IPAD_W, IPAD_H, 14, edge, 4.8, IPAD_H / 2)


def tablet(edge):
    """Android's: longer, with its camera over the screen"""
    return slab(TABLET_W, TABLET_H, 11, edge, TABLET_W / 2, 4.8)


def laptop(edge):
    """with the app in a browser's window, which fills its screen"""
    lid, foot = LAPTOP_W - 40, LAPTOP_H - 11
    out = [f'<g transform="translate(20 0)">{body(lid, foot + 4, 10, edge)}</g>', box(26, 6, lid - 12, foot - 10, 5, "#000"), box(26, 6, lid - 12, 13, 5, PANEL),
           box(26, 13, lid - 12, 6, 0, PANEL), box(62, 9, 120, 7, 3.5, "#000")] + [f'<circle cx="{34 + 7 * i}" cy="12.5" r="2" fill="#5a5a62"/>' for i in range(3)]
    out += [large(32, 25, lid - 24, foot - 35), f'<path d="M0 {foot}H{LAPTOP_W}V{foot + 3}a8 8 0 0 1-8 8H8a8 8 0 0 1-8-8z" fill="#141418" stroke="{WEFT}" stroke-width="{edge:.3g}"/>',
            box(LAPTOP_W / 2 - 22, foot, 44, 4, 2, WEFT)]
    return "".join(out)


# ---- the supported devices, each in a drawing of its own
def alone(draw, w, h, width, **more):
    """width: how wide it is on the page, for every border to be 1.5 px"""
    return f'<svg viewBox="-2 -2 {w + 4} {h + 4}" aria-hidden="true">{draw(1.5 * (w + 4) / width, **more)}</svg>'


def way(points, r=7):
    """a line through the points, its corners round"""
    d = f"M{points[0][0]:g} {points[0][1]:g}"
    for (x0, y0), (x, y), (x1, y1) in zip(points, points[1:], points[2:]):
        a, b = abs(x - x0) + abs(y - y0), abs(x1 - x) + abs(y1 - y)
        q = min(r, a / 2, b / 2)
        d += f"L{x - (x - x0) / a * q:g} {y - (y - y0) / a * q:g}Q{x:g} {y:g} {x + (x1 - x) / b * q:g} {y + (y1 - y) / b * q:g}"
    return d + f"L{points[-1][0]:g} {points[-1][1]:g}"


# what the app runs on, in the order in which the page's title names them, each in its color
BRIDGES = (("iPhone", INKS[0]), ("Android", INKS[1]), ("iPad", INKS[2]), ("Browser", INKS[3]))


def words():
    """the title's last word: the four in one place, the first shown. The script at the page's end goes through them"""
    return "".join(f'<b data-bridge="{i}" style="--c: {ink}"{" class=now" if i == 0 else ""}>{name}</b>' for i, (name, ink) in enumerate(BRIDGES))


def mockup(wide):
    """wide: 1044 x 636, its top left free for the page's title. Otherwise 664 x 572, the FM-1 over the APC.
    The iPad and the laptop take the phones' place, as wide as they are, and cover the threads' ends as they do"""
    f, p, a = ((2, 270, 1.38), (675, 8, 1.7), (562, 462, .76)) if wide else ((24, 100, .97), (408, 8, 1.15), (24, 348, 1))
    right, edge = 30 if wide else 0, 2 * f[2]            # (the three borders as wide as the FM-1's)
    at = lambda place, x, y: (place[0] + x * place[2], place[1] + y * place[2])
    left, bottom = p[0], p[1] + PHONE_H * p[2] - 10      # (the phone's edges; it covers the threads' ends)
    pad, book = ((675, 8), (675, 8)) if wide else ((408, 17), (408, 42))
    pad, book = (*pad, PHONE_W * p[2] / IPAD_W), (*book, PHONE_W * p[2] / LAPTOP_W)
    side = left + 32                                     # (into the laptop's screen, narrower than its foot. At its right the threads down to the APC are hidden)
    hide = box(LAPTOP_W - 19, 0, 20, LAPTOP_H - 12, 0, "#000")
    lines = []                                           # (attributes, color, points), from the FM-1 on
    for i, k in enumerate((0, 1, 2, 3)):                 # the encoders: out over the FM-1, into the phone's side
        x, y = at(f, *FM1_KNOBS[k])
        r, over = R * f[2], f[1] - 34 + GAP * i
        start = [[(x, y - r)], [(x, y - r)], [(x, y - r), at(f, 28, 64), at(f, 91, 64)], [(x + r, y), at(f, 106, 92)]][i]
        end = [(left - 50 + GAP * i, over), (left - 50 + GAP * i, p[1] + 52 + 22 * i), (side, p[1] + 52 + 22 * i)] if wide else [(side, over)]
        lines.append((f'data-leg="0" data-k="{k}"', INKS[k], start + [(start[-1][0], over)] + end))
    for i, k in enumerate((7, 6, 5, 4, "rec", "play")):  # KNOB 1-4 and the buttons: out of its side, up into the phone
        into = left + (40 + 2 * GAP * i if wide else 26 + 6 * i)
        if k == "rec":
            start, out = [at(f, 359.5, 119.5)], at(f, 0, 119.5)[1]
        elif k == "play":
            start, out = [at(f, 333.5, 126), at(f, 333.5, 132.5)], at(f, 0, 132.5)[1]
        else:
            x, y = at(f, *FM1_KNOBS[k])
            out = at(f, 0, 62)[1] + GAP * i
            start = [(x, y + R * f[2]), (x, out)]
        more, ink = (f'data-press="{i - 4}"', TEXT) if i > 3 else (f'data-k="{k}"', INKS[k])
        lines.append((f'data-leg="0" {more}', ink, start + [(into, out), (into, bottom)]))
    for k in range(8):                                   # the phone to the APC: its top row from above, the other round it, at the
        x, y = at(a, APC_KNOBS[k][0] + right, APC_KNOBS[k][1])   # left in the wide one, at the right in the tall one
        if k < 4:
            points = [(x, bottom), (x, y - R * a[2])]
        else:
            i = k - 4 if wide else 7 - k
            lane, under = a[0] + (455 - 9 * i if wide else 577 + 8 * i) * a[2], a[1] + (75 + 8 * i) * a[2]
            points = [(lane, bottom), (lane, under), (x, under), (x, y + R * a[2])]
        lines.append((f'data-leg="1" data-k="{k}"', INKS[k], points))
    for i, end in enumerate(([(611, 114.5), (571 + right, 114.5)], [(620, 127), (532 + right, 127), (532 + right, 121)])):
        end = [at(a, *point) for point in end]
        lines.append((f'data-leg="1" data-press="{i}"', TEXT, [(end[0][0], bottom)] + end))
    under, y1 = a[1] + APC_H * a[2] + 10, f[1] + FM1_H * f[2] + 11
    for k in KEYS:                                       # the keys, one at a time: under both, or round the left
        (x, y), (ax, ay) = at(f, fm1_white(k), 204), at(a, apc_white(k + F), 192)
        points = [(x, y), (x, under)] if wide else [(x, y), (x, y1), (10, y1), (10, under)]
        lines.append((f'data-key="{k}"', TEXT, points + [(ax, under), (ax, ay)]))
    paths = "".join(f'<path {more} stroke="{ink}" d="{way(points)}"/>' for more, ink, points in lines)
    put = lambda place, what: f'<g transform="translate({place[0]} {place[1]}) scale({place[2]})">{what}</g>'
    return (f'<svg class="mockup {"wide" if wide else "tall"}" viewBox="0 0 {"1044 636" if wide else "664 572"}" role="img" aria-label="An FM-1, a phone, '
            f'an iPad or a laptop with the app, and an Akai APC Key 25 MK2. A thread of its own color joins each of the FM-1\'s eight knobs to its value in the '
            f'app, and that to a knob of the APC. White threads join two buttons the same way. As it plays, the threads in use light up, and a '
            f'key played on one keyboard lights on the other.">'
            f'{put(f, fm1(edge / f[2]))}{put(a, apc(edge / a[2], right))}<g class="threads" fill="none" stroke-width="{WIRE}">{paths}</g>'
            + "".join(f'<g class="bridge{" now" if i == 0 else ""}" data-bridge="{i}">{put(place, draw(edge / place[2]))}</g>' for i, (place, draw) in
                      enumerate(((p, lambda e: phone(e, island=True)), (p, phone), (pad, ipad), (book, lambda e: hide + laptop(e))))) + "</svg>")


def warp(step):
    """the threads beside a step of the install, its own in color"""
    return '<div class="warp" aria-hidden="true">' + "".join(
        f'<i{" class=on" if i == step - 1 else ""} style="--c:{ink}"></i>' for i, ink in enumerate(INKS)) + "</div>"


# the logos for the app's buttons (Apple's as in Simple Icons, CC0)
APPLE = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12.152 6.896c-.948 0-2.415-1.078-3.96-1.04-2.04.027-3.91 '
         '1.183-4.961 3.014-2.117 3.675-.546 9.103 1.519 12.09 1.013 1.454 2.208 3.09 3.792 3.039 1.52-.065 2.09-.987 3.935-.987 1.831 0 '
         '2.35.987 3.96.948 1.637-.026 2.676-1.48 3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221-3.22-4.857-.026-3.04 '
         '2.48-4.494 2.597-4.559-1.429-2.09-3.623-2.324-4.39-2.376-2-.156-3.675 1.09-4.61 1.09zM15.53 3.83c.843-1.012 1.4-2.427 1.245-3.83-1.207'
         '.052-2.662.805-3.532 1.818-.78.896-1.454 2.338-1.273 3.714 1.338.104 2.715-.688 3.559-1.701"/></svg>')
BROWSER = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path stroke="currentColor" stroke-width="1.9" stroke-linejoin="round" '
           'd="M3 4.5h18a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1H3a1 1 0 0 1-1-1v-13a1 1 0 0 1 1-1zM2 9h20"/>'
           '<path stroke="currentColor" stroke-width="1.9" stroke-linecap="round" d="M5.2 6.8h.01M8.2 6.8h.01"/></svg>')
ANDROID = ('<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" fill-rule="evenodd" d="M1.5 18.5a10.5 10.5 0 0 1 21 0z'
           'M6 14.2a1.15 1.15 0 1 0 2.3 0a1.15 1.15 0 1 0-2.3 0M15.7 14.2a1.15 1.15 0 1 0 2.3 0a1.15 1.15 0 1 0-2.3 0"/>'
           '<path stroke="currentColor" stroke-width="1.3" stroke-linecap="round" d="M7.4 10 5 5.8M16.6 10 19 5.8"/></svg>')
