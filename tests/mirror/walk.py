#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""Random players for the screen mirror's test (run.py): each seed is a session of its own, the buttons, keys and knobs a
player might use on any page, with patterns, songs, samples and settings of all kinds, written in the simulator's own
commands. The companion app's picture has to be the FM-1's whenever both rest, and whatever rests in them while the rest
moves (app/host_mirror.h, hm_walk).

  python3 tests/mirror/walk.py --seeds 0:500          500 sessions (after ./build.sh --host; the core is built here)
  python3 tests/mirror/walk.py --seeds 7 --keep DIR   one, its script and what it said left in DIR
  python3 tests/mirror/walk.py --card ...             the SD card edition (./build.sh --card --host)
  python3 tests/mirror/walk.py --rate 96 --lag 2 ...  values that come late, as over Bluetooth
  python3 tests/mirror/walk.py --drop 20 ...          and one message in 20 lost, both ways: it has to heal
  python3 tests/mirror/walk.py --shrink FILE.xy       that script, cut down to the lines its failure needs
  python3 tests/mirror/walk.py --seeds 0:9 --shrink   each kind of failure found, cut down (into --keep's DIR)
  python3 tests/mirror/walk.py --views ...            which pages and lists were never open, of those that could be

What failed is named by its kind and place: "stuck" (both pictures rest, and differ), "part" (what differs rests), "wait"
(a value asked for that never came, or late), "unknown" (a value read that the FM-1 never sends), "list" (its list of what to
draw, played back, is another picture: FOLDS_PX), "silent" (the app was not linked as it ended), "died"."""
import argparse
import collections
import os
import platform
import random
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from run import ROOT, page_names, unknown_reads

WORK = 5                                             # simulators at once
ENG = "knit rayon jacquard bellows cane voile sample slice drumline midi acid tulle lace tartan multi".split()
KIND = ENG + ["?"] + "COND THROW FX1 FX2 WEAVE MOD".split()
WHITE = [f"w{i}" for i in range(16)]
BLACK = [f"b{i}" for i in range(11)]
PAGES = "SEQ EDIT ENV LFO FX ARP HOME GLO".split()
KNOBS = "K1 K2 K3 K4".split()
TRICKS = "pulse hold multiply velocity rampup rampdown random porta bend tonality jump skiplock skiptrick skip flam".split()
SCALES = "h 1 2 3 4 5 6 8 16".split()
RULES = "bars steps rhythm pitch".split()
SHAPES = "step linear ease_in ease_out smooth".split()
CARD_FILES = "pad.wav loop.wav blip.wav".split()
TARGETS = "e1 e2 e3 e4 cut res fenv pan send1 a d s r x1 camt lamt lspeed".split()
FOLDS_PX = 160                                       # run.py's LIST_PX, for any sound: jacquard's picture is 17 waves over one another,
                                                     # one of 200 short steps, and 101 single pixels at their edges came out otherwise
ENDS = "not saved", "eight lanes a MOD"               # what a session may end with: a project too big, too many lanes
MASTER = "lo mid hi clip color camount ctone cmix perc mel comp pump level dfilt melf mfilt fres".split()


class Player:
    """a session's script: self.out, a line each. What it does is chance alone; it only knows what it still holds"""

    def __init__(self, seed, card):
        self.r, self.card, self.out = random.Random(f"{seed}{'c' if card else ''}"), card, []
        r = self.r
        self.kits = {1}
        self.acts = [(f, w * r.choice((0, 1, 1, 2, 4))) for f, w in (   # (a taste of its own)
            (self.page, 14), (self.knobs, 10), (self.keys, 6), (self.step, 9), (self.track, 9), (self.a_list, 12), (self.settings, 5),
            (self.transport, 5), (self.held, 6), (self.card_up, 2), (self.presets, 4), (self.scenes, 4), (self.song, 2), (self.mix, 3),
            (self.project, 2), (self.undo, 2), (self.content, 4), (self.recording, 3), (self.engine, 3), (self.outside, 2),
            (self.weave, 2), (self.mod, 3), (self.throws, 2), (self.slices, 2), (self.menu, 9), (self.octave, 3))]
        if not any(w for _, w in self.acts):
            self.acts = [(self.page, 1), (self.track, 1), (self.a_list, 1)]
        self.setup()
        for _ in range(r.randint(8, 45)):
            f, = r.choices([f for f, _ in self.acts], [w for _, w in self.acts])
            f()
            if r.random() < .45:
                self.rest()
        self.rest()

    def do(self, *a):
        self.out.append(" ".join(map(str, a)))

    def wait(self, a, b):
        self.do("wait", self.r.randint(a, b))

    def rest(self):                                  # long enough for what is wrong to be seen
        self.wait(700, 1100) if self.r.random() < .8 else self.wait(1700, 3200)

    def maybe(self, p):
        return self.r.random() < p

    def tap(self, b):
        self.do("tap", b)

    def turn(self, e, n, ms=0):
        if n:
            self.do("turn", e, n, ms or self.r.choice((8, 20, 20, 40)))

    def any_turn(self, e, most=6):
        r = self.r
        if self.maybe(.75):
            self.turn(e, r.choice((-1, 1)) * r.randint(1, most))
        else:
            self.do("spin", e, r.choice((-1, 1)) * r.choice((1, 2, 5, 12, 30, 64, 127, 256)))

    def seqt(self):                                  # a track with steps: 1..8, the conductor, the throws
        return self.r.choice((1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10))

    # ---- what there is before anybody touches it
    def setup(self):
        r = self.r
        if self.card:
            self.do("sd build/gen/card.img")
            self.do("cardcheck boot")
            self.wait(100, 400)
            for s in range(1, r.randint(1, 4)):
                self.do("cardload", s, "/samples/" + r.choice(CARD_FILES))
        elif self.maybe(.4):
            self.do("samples build/gen/" + r.choice(("user_bank.bin", "cuts_bank.bin", "breaks.bin")))
        if self.maybe(.3):
            self.do("large 1")
        if self.maybe(.15):
            self.do("knobfeel 1")
        for t in range(1, 9):
            if self.maybe(.5):
                self.new_engine(t)
        for _ in range(r.choice((0, 2, 4, 8, 14))):
            self.write()
        if self.maybe(.1):
            self.do("patnoise", r.randint(1, 99))
        self.wait(50, 600)

    def new_engine(self, t):
        n = self.r.randrange(15 if self.card else 14)
        if n == 8 and len(self.kits | {t}) > 4:
            n = 0
        self.kits = self.kits | {t} if n == 8 else self.kits - {t}
        self.do("param", t, 0, n)
        if self.maybe(.6):                           # (with a sound of its own: the first of its presets)
            self.do("track", t)
            self.tap("EDIT")
            self.turn("PRESET", self.r.choice((-1, 1, 1, 2, 3)))

    def write(self):
        """patterns, scenes, a song: as if they had been made before"""
        r, t, p = self.r, self.seqt(), self.r.choice((1, 1, 1, 1, 2, 3, 8))
        kit = t in self.kits
        note = (lambda: r.randint(1, 11)) if kit or t == 10 else (lambda: r.randint(30, 84))
        k = r.randrange(17)
        if k == 0:
            self.do("pat", t, p, r.choice((1, 3, 12, 16, 16, 24, 32, 48, 64, 100, 128, 200, 256)), r.choice(SCALES))
        elif k < 5:
            for _ in range(r.randint(1, 10)):
                self.do("step", t, p, r.randint(1, r.choice((16, 16, 64, 256))), note(), r.randint(1, 127))
        elif k < 7 and not kit and t != 10:
            for _ in range(r.randint(1, 4)):
                self.do("chord", t, p, r.randint(1, 32), r.choice((0, 2, 4, 9, 16, 40, 64)), *(note() for _ in range(r.randint(2, 4))))
        elif k == 7:
            for _ in range(r.randint(1, 4)):
                self.do("trick", t, p, r.randint(1, 16), r.choice(TRICKS), r.randint(1, 10))
        elif k == 8:
            self.do("euc", t, p, r.randint(1, 11) if kit else 1, r.randint(1, 16), r.randint(0, 16), r.randint(0, 15), r.randint(1, 127))
        elif k == 9:
            for _ in range(r.randint(1, 5)):
                self.do("lock", t, p, r.randint(1, 32), r.choice(TARGETS) if not kit else f"d{r.randint(1, 11)}.k{r.randint(1, 4)}", r.randint(0, 100))
        elif k == 10:
            for _ in range(r.randint(1, 4)):
                self.do("chance", t, p, r.randint(1, 16), r.choice(("50", "1:2", "3:4", "FILL", "LAST50", "NOTFILL")))
                self.do("nudge", t, p, r.randint(1, 16), r.randint(-20, 20))
        elif k == 11:
            for s in range(1, r.randint(2, 9)):
                self.do("scenedef", s, *(r.choice("1112345678-") if q < 8 else r.randint(1, 8) for q in range(10)))
            self.do("scenemute", r.randint(1, 8), "".join(r.choice("...x") for _ in range(11)))
        elif k == 12:
            n = r.choice((1, 2, 3, 7, 12, 40))
            self.do("song", *(f"{r.randint(1, 8)}:{r.choice((1, 2, 4, 4, 8, 64))}" for _ in range(n)))
            q = r.randint(1, n)
            self.do(*r.choice((("riser", q, r.choice((1, 2, 4)), r.choice(("cut", "beat", "bar", "2bars"))), ("songcut", q, r.randint(0, 3)),
                               ("songloop", r.randint(0, 1)))))
        elif k == 13:
            self.do("weaveset", r.randint(1, 10), r.randint(1, 10), r.randint(1, 8), r.choice(RULES))
        elif k == 14:
            q = r.randint(1, 3)
            self.do("wvpat", q, r.choice((16, 32, 64)))
            for _ in range(r.randint(1, 4)):
                self.do("wvstep", q, r.randint(1, 16), r.choice(("1", "2,3", "4,c", "t", "1,2,3,4,5,6,7,8")), r.randint(1, 16))
            self.do("sceneweave 1", q)
        elif k == 15:
            q = r.randint(1, 3)
            self.do("modpat", q, r.choice((1, 16, 32, 64, 128, 256)), r.choice(SCALES[1:]))
            for g, n in {(r.choice(("mst", "2", "3", "5")), 0) for _ in range(3)}:
                n = r.choice(MASTER) if g == "mst" else r.choice(TARGETS)
                self.do("modlane", q, g, n, r.choice(SHAPES))
                self.do("modval", q, g, n, *(x for _ in range(r.randint(1, 6)) for x in (r.randint(1, 32), r.randint(0, 100))))
            self.do("scenemod 1", q)
        else:
            a = r.randint(1, 16)
            self.do("patloop", t, p, a, r.randint(a, 16))

    # ---- the player
    def page(self):
        r = self.r
        self.tap(b := r.choice(PAGES))
        if b in ("ARP", "LFO") and self.maybe(.5):   # (a player, an LFO: with pages of its own)
            self.any_turn("K1", 5)
        if self.maybe(.15):
            self.tap(b)
        if self.maybe(.65):
            self.turn("SELECT", r.choice((1, 1, 1, 2, 3, 4, 5, 6, 7, 8, 9, -1)))

    def track(self):
        r = self.r
        if self.maybe(.5):
            self.do("track", r.randint(1, 14))
        else:
            self.turn("ALGO", r.choice((-1, 1)) * r.choice((1, 1, 1, 2, 3, 5, 9, 13)))

    def knobs(self):
        if self.maybe(.12):                          # as often as a mouse can: a value a moment
            for _ in range(self.r.randint(5, 15)):
                self.turn(self.r.choice(KNOBS), self.r.choice((-1, 1)))
        for _ in range(self.r.choice((1, 1, 2, 3, 5))):
            self.any_turn(self.r.choice(KNOBS))
            if self.maybe(.3):
                self.wait(20, 400)

    def presets(self):
        self.any_turn("PRESET", 3) if self.maybe(.9) else self.turn("PRESET", self.r.choice((-20, 20)))

    def key(self):
        return self.r.choice(WHITE if self.maybe(.65) else BLACK)

    def keys(self):
        r = self.r
        if self.maybe(.5):
            for _ in range(r.randint(1, 6)):
                self.do("tapkey", self.key(), *([r.randint(1, 127)] if self.maybe(.3) else []))
        else:
            ks = list(dict.fromkeys(self.key() for _ in range(r.randint(1, 5))))
            for k in ks:
                self.do("key", k, "down")
            self.wait(30, 1500)
            if self.maybe(.4):
                r.choice((self.knobs, self.presets, self.track, self.page))()
            if self.maybe(.4):
                self.rest()
            for k in ks:
                self.do("key", k, "up")

    def step(self):
        """Steps, one or more held, and what can be done with them"""
        r = self.r
        if self.maybe(.8):
            self.tap("SEQ")
        ks = r.sample(WHITE, r.choice((1, 1, 1, 1, 2, 3)))
        for _ in range(r.randint(0, 4)):
            self.do("tapkey", self.key())
        for k in ks:
            self.do("key", k, "down")
        self.wait(10, 900)
        for _ in range(r.randint(0, 5)):
            k = r.randrange(12)
            if k < 3:
                self.any_turn(r.choice(KNOBS), 9)
            elif k == 3:
                self.tap("ARP")
            elif k == 4:
                self.tap(r.choice(("EDIT", "ENV", "LFO", "FX")))
            elif k == 5:
                self.turn("SELECT", r.choice((-1, 1, 2, 3)))
            elif k == 6:
                self.tap(r.choice(("OCT-", "OCT+")))
            elif k == 7:
                self.do("tapkey", r.choice(BLACK))
            elif k == 8:
                self.do("tapkey", r.choice([w for w in WHITE if w not in ks]))
            elif k == 9:
                self.tap("SEQ")
                self.do("tapkey", self.key())
            elif k == 10:
                self.turn("PRESET", r.choice((-1, 1)))
            else:
                self.a_list()
            if self.maybe(.35):
                self.rest()
        for k in ks:
            self.do("key", k, "up")

    def a_list(self):
        """SEL's list on the page there is: some rows turned, some done, some left"""
        r = self.r
        self.tap("SEL")
        for _ in range(r.randint(1, 5)):
            self.turn("SELECT", r.choice((-1, 1, 1, 1, 2, 3, 5, 8, 13, 30, -40)), 8)
            if self.maybe(.4):
                self.any_turn("ALGO", 3)
            if self.maybe(.3):
                self.rest()
            if self.maybe(.4):
                self.tap("SEL")
                if self.maybe(.3):
                    self.tap(r.choice(("SEL", "HOME")))
        if self.maybe(.15):
            self.do("tapkey", self.key())
        self.leave()

    def leave(self):
        if self.maybe(.9):
            for _ in range(self.r.randint(1, 3)):
                self.tap("HOME")

    def menu(self):
        """a submenu of the list there is: the first, the next ..; its rows"""
        r = self.r
        if self.maybe(.8):
            self.page() if self.maybe(.4) else self.tap(r.choice(("EDIT", "EDIT", "ENV")))
            self.turn("SELECT", r.randint(0, 5), 8)
        self.tap("SEL")
        self.do("spin SELECT", r.choice((-40, 40)))
        self.do("spin SELECT", r.choice((0, 1, 2, 3, 4, 5, -1, -2, -3, -4, -5)) or 1)
        self.tap("SEL")
        self.wait(20, 900)
        for _ in range(r.randint(0, 4)):
            self.any_turn("ALGO", 3)
            self.turn("SELECT", r.choice((1, 1, 2, 3, -1)), 8)
            if self.maybe(.4):
                self.rest()
            if self.maybe(.2):
                self.tap("SEL")
        self.leave()

    def settings(self):
        r = self.r
        self.tap("GLO")
        if self.maybe(.8):
            self.turn("SELECT", r.randint(0, 9), 8)
        self.tap("SEL")
        self.do("listgo", r.choice(("PROJECTS", "SETTINGS", "SETTINGS", "SETTINGS")))
        self.tap("SEL")
        if self.maybe(.8):
            self.do("listgo", r.choice(("BLUETOOTH", "BLUETOOTH", "MIDI", "SCREEN", "PLAYING", "ADVANCED")))
            self.tap("SEL")
        for _ in range(r.randint(1, 6)):
            self.turn("SELECT", r.choice((1, 1, 1, 2, 3, -1, -2)), 8)
            k = r.randrange(5)
            if k < 2:
                self.any_turn("ALGO", 2)
            elif k == 2:
                self.tap("SEL")
            if self.maybe(.35):
                self.rest()
            if self.maybe(.1):
                self.do(r.choice(("ble link", "ble connect", "ble disconnect", "passkey 123456", "passkey 42", "passkey -1")))
        self.leave()

    def transport(self):
        r = self.r
        k = r.randrange(8)
        if k < 5:
            self.tap("PLAY")
        elif k == 5:
            self.hold("SEQ", lambda: self.tap("PLAY"))
        elif k == 6:
            self.hold("SEL", lambda: self.tap("PLAY"))
        else:
            self.do("bpm", r.choice((40, 90, 120, 133.3, 174, 220)))
        self.wait(100, 2500)

    def recording(self):
        r, k = self.r, self.r.randrange(4)
        if k == 0:                                   # live
            self.hold("REC", lambda: self.tap("PLAY"))
        elif k == 1:
            self.tap("REC")
        elif k == 2:                                 # its settings (playing: a knob recorded)
            self.hold("REC", lambda: [self.any_turn(r.choice(KNOBS)) for _ in range(r.randint(1, 4))])
        else:                                        # step by step
            self.tap("SEQ")
            self.tap("REC")
        for _ in range(r.randint(0, 6)):
            q = r.randrange(6)
            self.do("tapkey", self.key()) if q < 3 else self.tap(r.choice(("OCT-", "OCT+"))) if q == 3 else self.knobs() if q == 4 else self.wait(100, 900)
        if self.maybe(.6):
            self.tap(r.choice(("REC", "PLAY")))

    def hold(self, b, what, before=20):
        self.do("press", b)
        self.do("wait", before)
        what()
        if self.maybe(.3):
            self.rest()
        self.do("release", b)

    def held(self):
        """a button held, and the knobs and keys that mean something else then"""
        r = self.r
        b = r.choice(("HOME", "HOME", "SEL", "SEQ", "EDIT", "EDIT", "SAVE", "GLO", "ARP", "ENV", "FX", "LFO", "REC"))

        def some():
            for _ in range(r.randint(1, 4)):
                k = r.randrange(9)
                if k < 3:
                    self.any_turn(r.choice(KNOBS), 3)
                elif k == 3:
                    self.turn("ALGO", r.choice((-2, -1, 1, 2)))
                elif k == 4:
                    self.turn("SELECT", r.choice((-3, 1, 2)))
                elif k == 5:
                    self.turn("PRESET", r.choice((-1, 1)))
                elif k == 6 and b not in ("HOME", "SEL"):
                    self.tap(r.choice(("OCT-", "OCT+")))
                else:
                    self.do("tapkey", self.key())
        self.hold(b, some)

    def card_up(self):                               # what a button is for: held a second
        b = self.r.choice(PAGES[:6] + "GLO SEL SAVE REC OCT- OCT+".split())
        self.do("press", b)
        self.wait(1000, 1900)
        if self.maybe(.2):
            self.any_turn(self.r.choice(KNOBS))
        self.do("release", b)

    def scenes(self):
        r = self.r
        self.tap("HOME")
        for _ in range(r.randint(1, 5)):
            k = r.randrange(8)
            if k < 4:
                self.do("tapkey", r.choice(WHITE[:r.choice((3, 16))]))
            elif k == 4:
                self.do("tapkey", r.choice(BLACK))
            elif k == 5:
                self.tap(r.choice(("OCT-", "OCT+")))
            elif k == 6:                             # its question
                self.do("key", w := r.choice(WHITE[:4]), "down")
                self.wait(950, 1500)
                self.do("key", w, "up")
                self.rest()
                self.tap(r.choice(("HOME", "SEL")))
            else:                                    # a kit's sounds muted
                self.do("key", b := r.choice(BLACK[:8]), "down")
                self.do("tapkey", r.choice(WHITE))
                self.do("key", b, "up")
            if self.maybe(.4):
                self.wait(100, 2500)

    def song(self):
        r = self.r
        self.tap("SEQ")
        self.tap("HOME")
        self.tap("HOME")
        for _ in range(r.randint(1, 6)):
            k = r.randrange(5)
            if k < 2:
                self.do("tapkey", r.choice(WHITE))
            elif k == 2:
                self.any_turn(r.choice(KNOBS))
            elif k == 3:
                self.tap("PLAY")
                self.wait(200, 2500)
            else:
                self.a_list()

    def mix(self):
        r = self.r
        self.tap("GLO")
        if self.maybe(.4):
            self.tap("GLO")
        for _ in range(r.randint(1, 4)):
            k = r.randrange(6)
            if k == 0:
                self.hold("HOME", lambda: self.do("tapkey", r.choice(BLACK)))
            elif k == 1:
                b = r.choice(BLACK)
                self.do("tapkey", b), self.do("tapkey", b)
            elif k == 2:
                self.do("key", b := r.choice(BLACK), "down")
                self.wait(20, 900)
                self.do("tapkey", r.choice(WHITE))
                self.do("key", b, "up")
            elif k == 3:
                self.hold("GLO", lambda: self.do("tapkey", self.key()))
            else:
                self.do("tapkey", r.choice(BLACK))
            if self.maybe(.3):
                self.rest()

    def project(self):
        r, k = self.r, self.r.randrange(7)
        if k < 2:
            self.do("projnew")
            self.kits = {1}
            for _ in range(r.randint(0, 5)):
                self.write()
        elif k == 2:
            self.do("projsave", s := r.randint(1, 3))
            self.saved = getattr(self, "saved", set()) | {s}
        elif k == 3 and getattr(self, "saved", None):
            self.do("projload", r.choice(sorted(self.saved)))
        elif k == 4:
            self.tap("SAVE")
        elif k == 5:
            self.hold("SAVE", lambda: self.do("tapkey", r.choice(WHITE)))
            self.rest()
            self.tap(r.choice(("SEL", "HOME")))
        else:
            self.do("large", r.randint(0, 1))

    def undo(self):
        self.hold("HOME", lambda: self.tap(self.r.choice(("REC", "REC", "PLAY"))))

    def content(self):                               # (changed behind the page's back: the page opened again)
        for _ in range(self.r.randint(1, 4)):
            self.write()
        self.page()

    def engine(self):
        r, t = self.r, self.r.randint(1, 8)
        if self.maybe(.5):
            self.new_engine(t)
            self.do("track", t)
        else:
            self.hold("EDIT", lambda: self.turn("ALGO", r.choice((-3, -1, 1, 2, 4))))
        self.tap("EDIT")
        if self.maybe(.7):
            self.turn("SELECT", r.randint(1, 5))

    def outside(self):
        """what comes from elsewhere: MIDI, the load, the second core, the resource region, a cable"""
        r, k = self.r, self.r.randrange(12)
        if k < 3:
            n = r.randint(40, 80)
            self.do(f"midi {0x90 + r.choice((0, 1, 2, 9, 11)):x} {n:x} {r.randint(1, 127):x}")
            self.wait(50, 900)
            self.do(f"midi {0x80 + r.choice((0, 1, 2, 9, 11)):x} {n:x} 0")
        elif k == 3:
            self.do(f"midi {0xB0 + r.randint(0, 11):x} {r.choice((1, 7, 9, 10, 74, 71, 73, 91)):x} {r.randint(0, 127):x}")
        elif k == 4:
            self.do("load", r.choice((-1, 40, 70, 95, 110)))
            self.wait(300, 1500)
            self.do("load -1")
        elif k == 5:
            self.do("cores", r.randint(0, 1))
        elif k == 6:
            self.do("res", r.randint(0, 1))
        elif k == 7:
            self.do("passkey", r.choice((123456, 7, -1)))
        elif k == 8:
            self.do(r.choice(("ble connect", "ble link", "ble disconnect")))
        elif k == 9:
            self.do("clock", r.randint(5, 60))
        elif k == 11:
            self.do("usb unplug")
            self.wait(50, 900)
            self.do("usb plug")
        else:
            self.do("trkname", r.randint(1, 8), r.choice(("Bass_2", "a_name_that_is_long", "x")))

    def weave(self):
        r = self.r
        self.do("track", r.choice((1, 2, 3, 13, 13)))
        self.tap(r.choice(("ARP", "SEQ", "EDIT")))
        self.turn("SELECT", r.randint(0, 2))
        for _ in range(r.randint(1, 4)):
            k = r.randrange(4)
            if k < 2:
                self.do("tapkey", self.key())
            elif k == 2:
                self.do("key", w := r.choice(WHITE), "down")
                self.do("tapkey", self.key())
                self.wait(20, 800)
                self.do("key", w, "up")
            else:
                self.knobs()

    def mod(self):
        r = self.r
        self.do("track 14")
        self.tap("SEQ")
        self.do("spin K1", r.randint(0, 3) or -9)
        for _ in range(r.randint(1, 5)):
            k = r.randrange(6)
            if k == 0:
                self.tap("SEL")
                self.do("listgo", r.choice(("ADD LANE", "LEARN", "REMOVE LANE", "LANE 2", "LANE 1")))
                self.tap("SEL")
                self.leave()
            elif k == 1:
                self.do("key", w := r.choice(WHITE), "down")
                self.any_turn("K4", 9)
                if self.maybe(.4):
                    self.rest()
                self.do("key", w, "up")
            elif k == 2:
                self.do("tapkey", r.choice(WHITE))
            elif k == 3:
                self.tap(r.choice(("OCT-", "OCT+")))
            elif k == 4:
                self.presets()
            else:
                self.knobs()

    def throws(self):
        r = self.r
        self.do("track", r.choice((1, 2, 10, 10)))
        self.tap(r.choice(("FX", "EDIT")))
        self.turn("SELECT", r.randint(0, 3))
        ks = r.sample(WHITE + BLACK, r.randint(1, 3))
        for k in ks:
            self.do("key", k, "down")
        self.wait(100, 1500)
        if self.maybe(.4):
            self.knobs()
        for k in ks:
            self.do("key", k, "up")

    def slices(self):
        r, t = self.r, self.r.randint(2, 8)
        self.kits -= {t}
        self.do("param", t, 0, 7)
        self.do("param", t, 1, r.randint(0, 20))
        self.do("param", t, 4, r.randint(0, 4))
        self.do("track", t)
        self.tap("EDIT")
        self.do("spin K4", r.choice((-9, 9, 9, 9, 2)))
        self.turn("SELECT", 1)
        for _ in range(r.randint(1, 6)):
            k = r.randrange(6)
            if k == 0:
                self.do("tapkey", self.key())
            elif k == 1:
                self.do("cuts", t, *r.choice((("add", 1), ("even", r.choice((2, 5, 16, 32))), ("remove", 2), ("clear",), ("move", 2, 900))))
            elif k == 2:
                self.do("key", w := self.key(), "down")
                self.tap(r.choice(("OCT-", "OCT+")))
                self.do("key", w, "up")
            elif k == 3:
                self.a_list()
            else:
                self.knobs()

    def octave(self):
        for _ in range(self.r.randint(1, 3)):
            self.tap(self.r.choice(("OCT-", "OCT+")))


# ---------------------------------------------------------------- running them
class Sim:
    def __init__(self, a, tmp):
        self.a, self.tmp, self.n = a, Path(tmp), 0
        self.ed = "card" if a.card else "std"
        self.exe = ROOT / f"app/build/host/loom{'-card' if a.card else ''}_host"
        assert self.exe.exists(), f"missing {self.exe}: run ./build.sh {'--card ' if a.card else ''}--host first"
        subprocess.run([sys.executable, ROOT / "clients/mirror/build.py", "test"], check=True, stdout=subprocess.DEVNULL)
        self.core = ROOT / f"clients/mirror/build/test/mirror_{self.ed}.{'dylib' if platform.system() == 'Darwin' else 'so'}"
        self.pages = page_names()
        sm = re.search(r"enum \{ (SM_TOP.*?)\}", (ROOT / "app/pages.c").read_text())[1]
        self.subs = [w.strip()[3:].lower() for w in sm.split(",") if "=" not in w and w.strip()]
        if a.card:
            self.image = self.tmp / "card.img"
            subprocess.run([sys.executable, ROOT / "tests/card/make_image.py", self.image], check=True, stdout=subprocess.DEVNULL, cwd=ROOT)

    def place(self, page, lst):
        s = self.pages[page]
        return s + ("" if not lst else "/list" if lst == 1 else "/bt" + str(lst - 1) if lst < 4 else
                    "/" + (self.subs[lst - 4] if lst - 4 < len(self.subs) else self.pages[lst - 68]))

    def run(self, lines, name, shot=None):
        """-> {failure: what is known of it}, the views, those offered"""
        out = self.tmp / name
        out.mkdir()
        (out / "s.xy").write_text("\n".join(lines) + "\n")
        cwd = ROOT
        if self.a.card:
            cwd = out / "w"
            (cwd / "build/gen").mkdir(parents=True)
            (cwd / "build/card").mkdir()
            shutil.copy(self.image, cwd / "build/gen/card.img")
        env = {**os.environ, "SPOOL_MIRROR": str(self.core), "SPOOL_MIRROR_OUT": str(out / "counts"), "LOOM_LOAD": "0",
               "SPOOL_MIRROR_WALK": str(out / "walk"), "SPOOL_MIRROR_SEEN": str(out / "seen")}
        if self.a.rate:
            env |= {"SPOOL_MIRROR_RATE": str(self.a.rate), "SPOOL_MIRROR_LAG": str(self.a.lag)}
        if self.a.drop:
            env["SPOOL_MIRROR_DROP"] = self.a.drop
        if shot:
            env["SPOOL_MIRROR_SHOT"] = str(shot)
        r = subprocess.run([self.exe, out / "s.xy", out], cwd=cwd, env=env, capture_output=True, text=True, errors="replace", timeout=300)
        fails, seen, could = {}, set(), set()
        if r.returncode < 0 or not (out / "counts").exists():
            fails["died"] = f"signal {-r.returncode} " + (r.stdout + r.stderr)[-300:]
        elif r.returncode == 2 and not any(x in r.stdout for x in ENDS):   # (1: a text that does not fit: tests/scenarios')
            print(f"  {name}: a bad script:", [x for x in r.stdout.split("\n") if x][-1:], r.stderr[-200:])
        if "died" not in fails:
            n = list(map(int, (out / "counts").read_text().split("\n")[0].split()))
            if n[5] > FOLDS_PX:
                fails["list"] = f"played back {n[5]} pixels off"
            if n[10] == 9999 and r.returncode != 2:  # (it ended as the cable came back)
                fails["silent"] = "the FM-1 never answered"
        for line in (out / "walk").read_text().splitlines() if (out / "walk").exists() else []:
            w = line.split(None, 11)
            if w[0] in "vo":
                (seen if w[0] == "v" else could).add(int(w[1], 16))
                continue
            page, lst, kind, ms, n = map(int, w[1:6])
            fails[f"{dict(s='stuck', p='part', w='wait')[w[0]]} {self.place(page, lst)}"] = \
                f"{KIND[kind]} at {ms} ms, {n} pixels in {'-'.join(w[6:8])} .. {'-'.join(w[8:10])}, wrong: {w[10]}; {w[11] if len(w) > 11 else ''}"
        if platform.system() == "Darwin" and (out / "seen").exists() and (out / "seen").stat().st_size:
            for k, (at, _) in unknown_reads(self.core, [(name, out / "seen")]).items():
                fails[f"unknown {k}"] = f"at {sorted(at)[:8]}"
        shutil.rmtree(out)
        return fails, seen, could

    def many(self, scripts, each):
        """each script (lines, name), WORK at once; each(k, result) as they come, in order"""
        with ThreadPoolExecutor(WORK) as ex:
            for k, got in enumerate(ex.map(lambda s: self.run(*s), scripts)):
                each(k, got)

    def shrink(self, lines, what, name):
        """the lines without which failure WHAT is gone"""
        self.n += 1
        tries = 0

        def first(cands):                            # the first of them that still fails so
            nonlocal tries
            for i in range(0, len(cands), WORK):
                part = cands[i:i + WORK]
                with ThreadPoolExecutor(WORK) as ex:
                    got = list(ex.map(lambda q: what in self.run(q[1], f"{name}.{self.n}.{tries + q[0]}")[0], enumerate(part)))
                tries += len(part)
                for c, ok in zip(part, got):
                    if ok:
                        return c
            return None

        lo, hi = 0, len(lines)                       # its end first
        while hi - lo > 1:
            cuts = sorted({lo + (hi - lo) * q // (WORK + 1) for q in range(1, WORK + 1)} - {lo, hi})
            with ThreadPoolExecutor(WORK) as ex:
                got = list(ex.map(lambda q: what in self.run(lines[:q] + ["wait 3500"], f"{name}.{self.n}.e{q}.{tries}")[0], cuts))
            tries += len(cuts)
            ok = [c for c, g in zip(cuts, got) if g]
            bad = [c for c, g in zip(cuts, got) if not g and (not ok or c < ok[0])]
            hi, lo = ok[0] if ok else hi, bad[-1] if bad else lo
            if not cuts:
                break
        if hi < len(lines):
            lines = lines[:hi] + ["wait 3500"]
        n = max(1, len(lines) // 2)
        while True:
            again = False
            i = 0
            while i < len(lines):
                cands = [lines[:j] + lines[j + n:] for j in range(i, len(lines), n)]
                got = first(cands)
                if got is None:
                    break
                i = next(j for j in range(i, len(lines), n) if lines[:j] + lines[j + n:] == got)
                lines, again = got, True
            if n == 1 and not again:
                return lines
            n = max(1, n // 2) if not again or n > 1 else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", default="0:100", help="A:B, or one")
    ap.add_argument("--card", action="store_true")
    ap.add_argument("--rate", type=int, default=0)
    ap.add_argument("--lag", type=int, default=1)
    ap.add_argument("--drop", help="N or N:SEED: one message in N is lost, each way")
    ap.add_argument("--keep", type=Path, help="a folder for the scripts that failed, and their pictures")
    ap.add_argument("--shrink", nargs="?", const=True, help="a script to cut down; alone: each kind of failure found")
    ap.add_argument("--views", action="store_true", help="the pages and lists that were not open")
    a = ap.parse_args()
    keep = a.keep
    if keep:
        keep.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        sim = Sim(a, tmp)
        if a.shrink and a.shrink is not True:
            lines = [x for x in Path(a.shrink).read_text().splitlines() if x and x[0] != "#"]
            fails = sim.run(lines, "all")[0]
            for k, v in fails.items():
                print(f"{k}: {v}")
            for i, what in enumerate(fails):
                small = sim.shrink(lines, what, f"s{i}")
                print(f"\n# {what}", *small, sep="\n")
            return 1 if fails else 0
        lo, _, hi = a.seeds.partition(":")
        seeds = range(int(lo), int(hi) if hi else int(lo) + 1)
        rest = ["wait 14000"] if a.drop else []      # (what a lost message left wrong has to be right by then)
        scripts = [(Player(s, a.card).out + rest, f"walk{s}") for s in seeds]
        by, seen, could = collections.defaultdict(list), set(), set()

        def each(k, got):
            fails, v, o = got
            seen.update(v), could.update(o)
            for what, about in fails.items():
                by[what].append((seeds[k], about))
                if len(by[what]) == 1:
                    print(f"  seed {seeds[k]}: {what}: {about}", flush=True)
            if keep and (fails or len(seeds) == 1):
                (keep / f"{sim.ed}{seeds[k]}.xy").write_text("\n".join(scripts[k][0]) + "\n")
        sim.many(scripts, each)
        failed = {s for f in by.values() for s, _ in f}
        for what, at in sorted(by.items(), key=lambda x: -len(x[1])):
            print(f"{what}: {len(at)} sessions ({' '.join(str(s) for s, _ in at[:12])})")
        base = {v & 0x3FFFF for v in seen}
        pages = {v & 63 for v in base}
        lists = {(v & 63, v >> 6 & 127) for v in base}
        may = {(v & 63, v >> 6 & 127) for v in could} | {(p, 1) for p in {v & 63 for v in could}}
        whose = {v for v in could if not v >> 6 & 127}
        print(f"{len(seeds)} sessions, {len(failed)} failed; {len(pages)} pages, {len(lists & may)} of {len(may)} pages' lists, "
              f"{len(whose & base)} of {len(whose)} pages of each kind of track, {len(seen)} views")
        if a.views:
            print("  not open:", *(sorted(sim.place(*q) for q in may - lists)), *sorted(f"{sim.place(v & 63, 0)}:{KIND[v >> 13]}" for v in whose - base))
        if a.shrink:
            for what, at in sorted(by.items(), key=lambda x: -len(x[1])):
                small = min((sim.shrink(scripts[seeds.index(s)][0], what, f"x{s}") for s, _ in at[:1]), key=len)
                print(f"\n# {what} (seed {at[0][0]})", *small, sep="\n")
                if keep:
                    n = re.sub(r"\W+", "_", what)
                    (keep / f"{sim.ed}.{n}.xy").write_text("\n".join(small) + "\n")
                    sim.run(small, "shot", keep / f"{sim.ed}.{n}.ppm")
    print("walk ok" if not failed else "WALK FAILED")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
