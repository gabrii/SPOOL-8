#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""LOOM-8 Control's site, https://gabrii.com/loom/: one page, which installs LOOM-8 Control or LOOM-8 Control SD on an FM-1 with
any firmware, with LOOM-8's sounds (tools/installer_page/, and the steps of LOOM-8's own installer: app/web/install_*.js).

Outputs:
  .nojekyll, index.html, app.webp, fonts/ (and app/, the app in a browser: tools/publish_installer.sh puts it there)
  firmware/loom-VERSION.fwsc         LOOM-8 Control, the resource region in it
  firmware/loom-card-VERSION.fwsc    LOOM-8 Control SD, the same
  firmware/*-res.bin                 their resource regions, for an FM-1 that has the firmware without its own
  firmware/factory/, sampler/        LOOM-8's sounds and the Sampler for the card (tools/make_pages.py)
  samples/factory.bin, breaks.bin    LOOM-8's sounds and its breaks for the FM-1's sample bank
  firmware/*.txt                     the licences
  install/, install/card/            to index.html (the installers' addresses until 0.38-rc1)
  backup/, backup/card/              to LOOM-8's backup page

Usage:
  tools/make_installer_pages.py app/build/loom-0.45.fwsc 0.45 build/installer_pages app/build/loom-card-0.45.fwsc [DATE [RELEASE]]
DATE: the release's, YYYY-MM-DD, for "Updated to 0.45 on ..."; today's without it.
RELEASE: its name when it isn't the firmware's version, as 0.45-2, which brought new apps for the firmware of 0.45.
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
sys.path[:0] = [str(BASE / "tools"), str(PAGE), str(SRC / "tools")]
import drawings as draw  # noqa: E402
import gen_samples  # noqa: E402
import make_pages as loom_site  # noqa: E402  (LOOM-8's own site)
import sampleio  # noqa: E402
from fm1_resources import ResError, payload_of  # noqa: E402
from make_site import product_of, read_conf, strip_module  # noqa: E402

LOOM = "https://charlesvestal.github.io/fm1-loom/"
FM_1 = "https://www.m-vave.com/product.html?id=fm-1"
M_CARD = "https://github.com/jvitkauskas/m-card"
APC_KEY_25 = "https://www.akaipro.com/apc-key-25-mk2/"
LINKEDIN = "https://www.linkedin.com/in/gabriel-gavilan/"

# the app's pages in the stores, once it has them. Until then Android's button downloads the release's APK, and iPhone's
# goes to how to put the release's .ipa on one
GOOGLE_PLAY = None
APP_STORE = None
IPHONE_HOW = "/tree/loom-control/clients/ios#install-it-without-building"


def store(href, logo, small, name):
    return f'<a class="store" href="{href}">{logo}<span>{small}<b>{name}</b></span></a>'


def icon():
    bars = "".join(f'<rect x="{3 + i * 7}" y="4" width="5" height="24" rx="2.5" fill="{c}"/>' for i, c in enumerate(draw.INKS[:4]))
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


def steps():
    """what LOOM-8's installers do around the update, as tools/make_pages.py assembles them, with this page's addresses ->
    { std, sd }, each { before, after }"""
    web = SRC / "app" / "web"
    std = strip_module((web / "samples" / "loom_samples.js").read_text(encoding="utf-8")) + "\n" + (web / "install_app.js").read_text(encoding="utf-8")
    parts = []
    for key, code, up in (("std", std, "../"), ("sd", loom_site.card_js("install_card.js"), "../../")):
        code, n = re.subn(rf'(_URL = "){re.escape(up)}(?=\w)', r"\1", code)
        if n != 2:
            raise SystemExit(f"app/web: the {key} installer's two addresses moved ({n} found)")
        parts.append(f"{key}: (() => {{\n{code}\nreturn {{ before, after }};\n}})()")
    return "{\n" + ",\n".join(parts) + "\n}"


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


def page(version, release, base, builds, conf, day):
    repo = conf["repo"]
    apk = f"{repo}/releases/download/lc-{release}/loom-control-{release}.apk"
    fill = {
        "ICON": icon(), "MARK": draw.mark(), "MOCKUPS": draw.mockup(True) + draw.mockup(False), "BRIDGES": draw.words(), "BRIDGE_NAMES": ", ".join(name for name, _ in draw.BRIDGES[:-1]) + " or browser",
        "CLOTH": draw.cloth(), "CLOTH_W": str(draw.STEP_W * len(draw.PATTERN[0])),
        **{f"WARP_{n}": draw.warp(n) for n in (1, 2)},
        "LOOM": LOOM, "REPO": repo, "NEWS": f"{repo}/releases/tag/lc-{release}",
        "DIFF": repo + "#differences-from-upstream", "FM1": FM_1, "MCARD": M_CARD, "APC": APC_KEY_25,
        "LINKEDIN": LINKEDIN,
        "ART_FM1": draw.alone(draw.fm1, draw.FM1_W, draw.FM1_H, 240), "ART_APC": draw.alone(draw.apc, draw.APC_W, draw.APC_H, 320),
        "ART_ANDROID": draw.alone(draw.phone, draw.PHONE_W, draw.PHONE_H, 206), "ART_IPHONE": draw.alone(draw.phone, draw.PHONE_W, draw.PHONE_H, 206, island=True),
        "ART_TABLET": draw.alone(draw.tablet, draw.TABLET_W, draw.TABLET_H, 280),
        "ART_IPAD": draw.alone(draw.ipad, draw.IPAD_W, draw.IPAD_H, 250), "ART_LAPTOP": draw.alone(draw.laptop, draw.LAPTOP_W, draw.LAPTOP_H, 290),
        "LARGE_LATER": " This screen comes with the next release." if release == "0.45" else "",  # (its app is for phones alone)
        "ASK": repo + "/issues/new?title=" + quote("Support for another device: "), "LICENSE": conf["licence"],
        "ANDROID": store(GOOGLE_PLAY, draw.ANDROID, "On Google Play", "Android") if GOOGLE_PLAY else store(apk, draw.ANDROID, "Download the APK", "Android"),
        "IPHONE": store(APP_STORE, draw.APPLE, "On the App Store", "iPhone") if APP_STORE else store(repo + IPHONE_HOW, draw.APPLE, "Build for your", "iPhone or iPad"),
        "BROWSER": store("app/", draw.BROWSER, "Open on a computer", "Browser"),
        "VERSION": version, "RELEASE": release, "BASE": base, "DATE_ISO": day.isoformat(), "DATE": f"{day:%B} {day.day}, {day.year}",
    }
    text = (PAGE / "index.html").read_text(encoding="utf-8")
    text = re.sub(r"(?s)<header .*</footer>", lambda m: whole_names(m.group(0)), text)
    text = re.sub(r"\{\{(\w+)\}\}", lambda m: fill[m.group(1)], text)
    meta = {"version": version, "base": [int(x) for x in (base + ".0.0").split(".")[:3]], "builds": builds}
    play = {"pattern": draw.PATTERN, "stepWidth": draw.STEP_W, "melody": draw.MELODY, "meters": draw.METERS, "turns": draw.TURNS}
    return text.replace("/*LIB*/", script()).replace("/*STEPS*/", steps()).replace("/*META*/", json.dumps(meta)).replace("/*PLAY*/", json.dumps(play))


def main(pkg_path, version, out_dir, card_path, day=None, release=None):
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
        res = pkg.with_name(pkg.stem + "-res.bin")
        payload_of(res.read_bytes())                                # (it checks)
        shutil.copy(res, out / "firmware" / (Path(name).stem + "-res.bin"))
        builds[key] = {"pkg": "firmware/" + name, "res": f"firmware/{Path(name).stem}-res.bin", "product": product}
    loom_site.factory_files(out)
    loom_site.sampler_files(out)
    (out / "samples").mkdir()
    (out / "samples" / "factory.bin").write_bytes(sampleio.user_bank(gen_samples.factory_set()))
    (out / "samples" / "breaks.bin").write_bytes(sampleio.user_bank(gen_samples.breaks()))
    for lic in sorted((BASE / "LICENSES").glob("*.txt")):
        shutil.copy(lic, out / "firmware" / lic.name)
    shutil.copytree(BASE / "web" / "fonts", out / "fonts")
    shutil.copy(PAGE / "app.webp", out / "app.webp")
    (out / "index.html").write_text(page(version, release or version, base, builds, conf, date.fromisoformat(day) if day else date.today()), encoding="utf-8")
    for path, to in (("install", "../"), ("install/card", "../../"),
                     ("backup", LOOM + "backup/"), ("backup/card", LOOM + "backup/")):
        (out / path).mkdir(exist_ok=True)
        (out / path / "index.html").write_text(redirect(to), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"site: {out}, {size / 1e6:.1f} MB: LOOM-8 Control {version} for {std[1]} and {card[1]}")


if __name__ == "__main__":
    if len(sys.argv) not in (5, 6, 7):
        sys.exit(__doc__)
    main(*sys.argv[1:])
