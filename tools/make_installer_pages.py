#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""LOOM-8 Control's GitHub Pages site: one page, which sends people to LOOM-8's own installer and samples first and
then puts LOOM-8 Control over the LOOM-8 (or LOOM-8 SD) it finds on the FM-1 (tools/installer_page/).

Outputs:
  .nojekyll, index.html, app.webp, fonts/
  firmware/loom-VERSION.fwsc         LOOM-8 Control, the resource region in it
  firmware/loom-card-VERSION.fwsc    LOOM-8 Control SD, the same
  firmware/*.txt                     the licences
  install/, install/card/            to index.html (the installers' addresses until 0.38-rc1)
  backup/, backup/card/              to LOOM-8's backup page

Usage:
  tools/make_installer_pages.py app/build/loom-0.45.fwsc 0.45 build/installer_pages app/build/loom-card-0.45.fwsc [DATE]
DATE: the release's, YYYY-MM-DD, for "Updated to 0.45 on ..."; today's without it.
"""
import html
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path
from urllib.parse import quote

SRC = Path(__file__).resolve().parents[1]
BASE = SRC / "base"
PAGE = SRC / "tools" / "installer_page"
sys.path.insert(0, str(BASE / "tools"))
from fm1_resources import ResError, payload_of  # noqa: E402
from make_site import product_of, read_conf, strip_module  # noqa: E402

LOOM = "https://charlesvestal.github.io/fm1-loom/"

# the app's pages in the stores, once it has them. Until then Android's button downloads the release's APK, and iPhone's
# says that it's coming
GOOGLE_PLAY = None
APP_STORE = None

# the threads of the FM-1's boot splash (app/app.c app_splash, THEMES[THEME_BW] in app/pages.c): the eight tracks' inks, the weft
INKS = ("#ff5caa", "#28ccc0", "#f4c83c", "#6898ff", "#ff8840", "#28af50", "#b288ff", "#d6b088")
WEFT = "#3a3a40"

# the cloth under the logo: four bars, a line for each track. x a step, - its length, . none
CLOTH = (
    ("x...x...x...x...", "x...x...x...x...", "x...x...x...x...", "x...x...x..xx.x."),
    ("....x.......x...", "....x.......x..x", "....x.......x...", "....x..x....x.xx"),
    ("x.x.x.x.x.xxx.x.", "x.x.x.x.x.x.x.xx", "x.x.x.x.x.xxx.x.", "x.x.xxx.x.x.xxxx"),
    ("x--.x.x-..x-.x..", "x--.x.x-..x---..", "x--.x.x-..x-.x..", "x-x-..x-x-..x---"),
    ("x-------....x---", "x-------........", "x-------....x---", "x-----x-----x---"),
    ("..x..x..x..x..x.", ".x..x..x..x..x..", "..x..x..x..x..x.", "x.x.x.x.x.x.x.x."),
    ("x---------------", "--------x-------", "x---------------", "--------x-------"),
    ("................", "......x-x-..x---", "................", "..x-x-x---..x-x-"),
)
STEP_W, LINE_H = 20, 12


def threads(w=8, pitch=16, rows=12, row=3):
    """the warp, a group for each row of the weft (the page weaves them in from both sides)"""
    return "".join(f'<g style="--j:{j};--from:{-8 if j & 1 else 8}px">' + "".join(
        f'<rect x="{i * pitch}" y="{j * row}" width="{w}" height="{row if (i + j) & 1 else row * 2 / 3:g}" '
        f'fill="{ink if (i + j) & 1 else WEFT}"/>' for i, ink in enumerate(INKS)) + "</g>" for j in range(rows))


def mark():
    """the same threads, small, for the bar at the top"""
    return f'<svg viewBox="0 0 53 21" aria-hidden="true">{threads(4, 7, 7, 3)}</svg>'


def warp(step):
    """the threads beside a step of the install, its own in color"""
    return '<div class="warp" aria-hidden="true">' + "".join(
        f'<i{" class=on" if i == step - 1 else ""} style="--c:{ink}"></i>' for i, ink in enumerate(INKS)) + "</div>"


def cloth():
    out = []
    for i, (ink, bars) in enumerate(zip(INKS, CLOTH)):
        y = i * LINE_H + 4
        for m in re.finditer(r"x-*|\.", "".join(bars)):
            x, w, on = m.start() * STEP_W, len(m.group(0)) * STEP_W - 4, m.group(0) != "."
            out.append(f'<rect x="{x}" y="{y if on else y + 3}" width="{w}" height="{8 if on else 2}" fill="{ink if on else WEFT}"/>')
    w = STEP_W * 64
    return (f'<svg><defs><pattern id="cloth" width="{w}" height="100" patternUnits="userSpaceOnUse">{"".join(out)}</pattern></defs>'
            f'<rect width="100%" height="100%" fill="url(#cloth)"/></svg>')


def store(href, small, name):
    return f'<a class="store" href="{href}">{small}<b>{name}</b></a>' if href else f'<span class="store">{small}<b>{name}</b></span>'


def icon():
    bars = "".join(f'<rect x="{3 + i * 7}" y="4" width="5" height="24" rx="2.5" fill="{c}"/>' for i, c in enumerate(INKS[:4]))
    return quote(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">{bars}</svg>')


def whole_names(text):
    """the products' names in the page's text (not in its tags) never broken at their hyphen"""
    parts = re.split(r"(<[^>]*>)", text)
    parts[::2] = (re.sub(r"\b(?:M-VAVE|FM-1|LOOM-8)\b", r'<span class="nb">\g<0></span>', p) for p in parts[::2])
    return "".join(parts)


def script():
    """control.js after the update code it imports, as one plain script"""
    files = [BASE / "web" / f for f in ("fm1ports.js", "fm1pkg.js", "fm1ota.js")] + [PAGE / "control.js"]
    return "\n".join(strip_module(f.read_text(encoding="utf-8")) for f in files)


def has_resources(raw):
    """the package brings its resource region (fm1pkg_make.py --res), as the page writes nothing but the package"""
    at = raw.find(b"RES1")
    while at >= 0:
        try:
            return bool(payload_of(raw[at:]))
        except ResError:
            at = raw.find(b"RES1", at + 1)
    return False


def build_of(path, version, prefix, card):
    """a release package, checked -> what the page needs to know of it"""
    pkg = Path(path).resolve()
    raw, flag = pkg.read_bytes(), "--card " if card else ""
    product = product_of(raw)
    if not re.fullmatch(re.escape(prefix) + r"\d{6}", product):
        raise SystemExit(f"{pkg}: identity {product!r} is not that of ./build.sh {flag}--release {version}")
    if b"FELUCCA-LOADER-1" not in raw:
        raise SystemExit(f"{pkg}: no update loader in it")
    if not has_resources(raw):
        raise SystemExit(f"{pkg}: no resource region in it")
    return pkg, product


def redirect(to):
    to = html.escape(to)
    return (f'<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n<meta http-equiv="refresh" content="0; url={to}">\n'
            f'<title>LOOM-8 Control</title>\n<p>This page is now at <a href="{to}">{to}</a>.</p>\n</html>\n')


def page(version, base, builds, conf, day):
    repo = conf["repo"]
    apk = f"{repo}/releases/download/lc-{version}/loom-control-{version}.apk"
    fill = {
        "ICON": icon(), "MARK": mark(), "THREADS": threads(), "CLOTH": cloth(), "CLOTH_W": str(STEP_W * 64), "STEPS": "64",
        **{f"WARP_{n}": warp(n) for n in (1, 2, 3)},
        "LOOM": LOOM, "REPO": repo, "NEWS": f"{repo}/releases/tag/lc-{version}",
        "DIFF": repo + "#differences-from-upstream", "LICENSE": conf["licence"],
        "ANDROID": store(GOOGLE_PLAY, "On Google Play", "Android") if GOOGLE_PLAY else store(apk, "Download the APK", "Android"),
        "IPHONE": store(APP_STORE, "On the App Store" if APP_STORE else "Coming soon", "iPhone"),
        "NEEDS": "It needs Android 11 or later" + (", or iOS 16 or later on an iPhone with USB-C." if APP_STORE else ". The iPhone version is on its way."),
        "VERSION": version, "BASE": base, "DATE_ISO": day.isoformat(), "DATE": f"{day:%B} {day.day}, {day.year}",
    }
    text = (PAGE / "index.html").read_text(encoding="utf-8")
    text = re.sub(r"(?s)<header .*</footer>", lambda m: whole_names(m.group(0)), text)
    text = re.sub(r"\{\{(\w+)\}\}", lambda m: fill[m.group(1)], text)
    meta = {"version": version, "base": [int(x) for x in (base + ".0.0").split(".")[:3]], "builds": builds}
    return text.replace("/*LIB*/", script()).replace("/*META*/", json.dumps(meta))


def main(pkg_path, version, out_dir, card_path, day=None):
    out = Path(out_dir).resolve()
    conf = read_conf(SRC / "app" / "fm1.toml")
    base = re.match(r"\d+\.\d+(\.\d+)?", version).group(0)          # the LOOM-8 it is built on: 0.45 for 0.45-rc1
    std = build_of(pkg_path, version, conf["id_prefix"], False)
    card = build_of(card_path, version, "FM-1_16", True)

    if out.exists():
        shutil.rmtree(out)
    (out / "firmware").mkdir(parents=True)
    builds = {}
    for key, stem, (pkg, product) in (("std", "loom", std), ("sd", "loom-card", card)):
        name = f"{stem}-{re.sub(r'[^A-Za-z0-9.-]', '-', version)}.fwsc"
        shutil.copy(pkg, out / "firmware" / name)
        builds[key] = {"pkg": "firmware/" + name, "product": product}
    for lic in sorted((BASE / "LICENSES").glob("*.txt")):
        shutil.copy(lic, out / "firmware" / lic.name)
    shutil.copytree(BASE / "web" / "fonts", out / "fonts")
    shutil.copy(PAGE / "app.webp", out / "app.webp")
    (out / "index.html").write_text(page(version, base, builds, conf, date.fromisoformat(day) if day else date.today()), encoding="utf-8")
    for path, to in (("install", "../"), ("install/card", "../../"),
                     ("backup", LOOM + "backup/"), ("backup/card", LOOM + "backup/")):
        (out / path).mkdir(exist_ok=True)
        (out / path / "index.html").write_text(redirect(to), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"site: {out}, {size / 1e6:.1f} MB: LOOM-8 Control {version} for {std[1]} and {card[1]}")


if __name__ == "__main__":
    if len(sys.argv) not in (5, 6):
        sys.exit(__doc__)
    main(*sys.argv[1:])
