#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""SPOOL-8's site, https://gabrii.com/spool/: a page which backs up an FM-1 with any firmware and installs SPOOL-8 or
SPOOL-8 SD on it, with LOOM-8's sounds (tools/installer_page/, and the steps of LOOM-8's own installer:
app/web/install_*.js), and LOOM-8's own samples and backup pages under this site's header. Every page has a tab to report an issue
(report.html, report.js).

Outputs:
  .nojekyll, index.html, app.webp, ipad.webp, ipad-pads.webp, fonts/ (and app/, the app in a browser: tools/publish_installer.sh puts it there)
  features/                          what it adds to LOOM-8 (tools/installer_page/features.html), with its chords to play (chords.js, chords.c)
  privacy/                           the privacy policy of the app and the site (tools/installer_page/privacy.html), which the stores ask for
  screens.json                       the FM-1's screens that the first two play (tools/installer_page/make_screens.mjs)
  firmware/spool-8-VERSION.fwsc      SPOOL-8, the resource region in it
  firmware/spool-8-sd-VERSION.fwsc   SPOOL-8 SD, the same
  firmware/*-res.bin                 their resource regions, for an FM-1 that has the firmware without its own
  firmware/factory/, sampler/        LOOM-8's sounds and the Sampler for the card (tools/make_pages.py)
  samples/                           the samples page (app/web/samples/) and what it fetches: LOOM-8's sounds and its breaks
                                     for the FM-1's sample bank (factory.bin, breaks.bin, breaks/), kitdata.json
  samples/card/                      LOOM-8 SD's samples page (app/web/card_samples/)
  backup/                            backup and restore, for both (base/web/backup/)
  manual/                            docs/MANUAL.md as a page (tools/make_manual.py), and its screenshots
  changes/                           what's new in each version: the releases' notes (tools/changelog.py)
  firmware/*.txt                     the licences
  install/, install/card/            to index.html (the installers' addresses until 0.38-rc1)
  backup/card/                       to backup/

Usage:
  tools/make_installer_pages.py app/build/loom-0.45.fwsc 0.45 build/installer_pages app/build/loom-card-0.45.fwsc [DATE [RELEASE]]
DATE: the release's, YYYY-MM-DD, for "Updated to 0.45 on ..."; today's without it.
RELEASE: its name when it isn't the firmware's version, as 0.45-2, which brought new apps for the firmware of 0.45.
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from urllib.parse import quote

SRC = Path(__file__).resolve().parents[1]
BASE = SRC / "base"
PAGE = SRC / "tools" / "installer_page"
sys.path[:0] = [str(BASE / "tools"), str(PAGE), str(SRC / "tools")]
import changelog  # noqa: E402
import drawings as draw  # noqa: E402
import gen_samples  # noqa: E402
import make_pages as loom_site  # noqa: E402  (LOOM-8's own site)
import sampleio  # noqa: E402
from fm1_resources import ResError, payload_of  # noqa: E402
from make_site import product_of, read_conf, strip_module  # noqa: E402

# what this fork and its app are called and where they are, for the tab to report an issue and Google Play's test
PRODUCT = "SPOOL-8"
PACKAGE = "com.gabrii.spool8"                                                                  # (the Android app's id)
PLAY_GROUP = "https://groups.google.com/a/gabrii.com/g/spool-8-testers"                        # (who is in it may join the test)
REPO = read_conf(SRC / "app" / "fm1.toml")["repo"]

LOOM = "https://charlesvestal.github.io/fm1-loom/"
FM_1 = "https://www.m-vave.com/product.html?id=fm-1"
M_CARD = "https://github.com/jvitkauskas/m-card"
APC_KEY_25 = "https://www.akaipro.com/apc-key-25-mk2/"
LINKEDIN = "https://www.linkedin.com/in/gabriel-gavilan/"

# the app's pages in the stores, once it has them. Until then Android's button downloads the release's APK, and iPhone's
# is the public invite to the beta on TestFlight, with how to join in a dialog (testflight.svg is the invite's QR code)
GOOGLE_PLAY = None
APP_STORE = None
TESTFLIGHT = "https://testflight.apple.com/join/mPmZH6jE"
TESTFLIGHT_APP = "https://apps.apple.com/app/testflight/id899247664"
# Google Play's closed test, which the app has to be in before it can be in the store: with the test's address here, Android's button
# says how to join it in a dialog (google_play.html), which has the APK too. None until Google approves the test, and once it's in the store
GOOGLE_PLAY_TEST = None         # f"https://play.google.com/apps/testing/{PACKAGE}"
PLAY_PAGE = f"https://play.google.com/store/apps/details?id={PACKAGE}"                         # (google_play.svg is its QR code)


def store(href, logo, small, name):
    return f'<a class="store" href="{href}">{logo}<span>{small}<b>{name}</b></span></a>'


def qr(name, to):
    svg = (PAGE / name).read_text(encoding="utf-8").strip()
    if f'"QR code of {to}"' not in svg:
        raise SystemExit(f"tools/installer_page/{name}: it isn't the QR code of {to}")
    return svg


def android(apk):
    """Android's button, and the dialog it opens: the store, its test, or the release's APK"""
    if GOOGLE_PLAY:
        return store(GOOGLE_PLAY, draw.ANDROID, "On Google Play", "Android"), ""
    if not GOOGLE_PLAY_TEST:
        return store(apk, draw.ANDROID, "Download the APK", "Android"), ""
    fill = {"APK": apk, "PLAY_TEST": GOOGLE_PLAY_TEST, "PLAY_GROUP": PLAY_GROUP, "PLAY_PAGE": PLAY_PAGE, "PLAY_QR": qr("google_play.svg", PLAY_PAGE)}
    dialog = re.sub(r"\{\{(\w+)\}\}", lambda m: fill[m.group(1)], (PAGE / "google_play.html").read_text(encoding="utf-8").rstrip())
    return store(GOOGLE_PLAY_TEST, draw.ANDROID, "Test on Google Play", "Android"), "\n\n" + dialog


def icon():
    """the mark, in the middle of a square"""
    return quote(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {(draw.MARK_H - draw.MARK_W) / 2:g} {draw.MARK_W} {draw.MARK_W}">{draw.wound()}</svg>')


def whole_names(text):
    """the products' names in the page's text (not in its tags) never broken at their hyphen"""
    parts = re.split(r"(<[^>]*>)", text)
    parts[::2] = (re.sub(r"\b(?:M-VAVE|FM-1|LOOM-8|SPOOL-8)\b", r'<span class="nb">\g<0></span>', p) for p in parts[::2])
    return "".join(parts)


def script():
    """control.js after the update code it imports, as one plain script"""
    files = [BASE / "web" / f for f in ("fm1ports.js", "fm1pkg.js", "fm1ota.js")] + [PAGE / "control.js"]
    return "\n".join(strip_module(f.read_text(encoding="utf-8")) for f in files)


# where LOOM-8's installers send people to its backup page: here that is step 2, and one page restores for both builds
# (and the FM-1 may have either edition from LOOM-8 or from here)
REWORD = {
    "std": [("SD_PORT = /LOOM-8 (SD|card) FM-1/i", "SD_PORT = /(?:LOOM|SPOOL)-8 (SD|card) FM-1/i"),
            ("This FM-1 runs LOOM-8 SD", "This FM-1 runs the SD edition"),
            ("Installing the standard LOOM-8 erases what LOOM-8 SD keeps on the FM-1 itself", "Installing the standard edition erases what the SD edition keeps on the FM-1 itself"),
            ("Back up on LOOM-8 SD's backup page first. A restore there brings everything back if you return.",
             "Back up in step 2 first. A restore brings everything back if you return.")],
    "sd": [("This FM-1 runs the standard LOOM-8", "This FM-1 runs the standard edition"),
           ("Installing LOOM-8 SD erases what the standard LOOM-8 keeps on the FM-1", "Installing SPOOL-8 SD erases what the standard edition keeps on the FM-1"),
           ("Back up on the backup page first, then restore that backup on LOOM-8 SD's backup page.",
            "Back up in step 2 first, then restore that backup on the backup page."),
           ("Your LOOM-8 holds ${n}", "Your FM-1 holds ${n}"),
           ("Back up on the backup page first: a restore there brings your projects and presets to LOOM-8 SD.",
            "Back up in step 2 first: restored on the backup page, it brings your projects and presets to SPOOL-8 SD.")],
}


def our_name(text):
    """what LOOM-8's own pages and installers say of the firmware that runs, said of SPOOL-8. LOOM-8 stays where it is LOOM-8's: its sounds
    and kits, its releases, its source and its backups' format; and in what the code compares or writes (the name that the FM-1
    answers with, the samples' folder on the card)"""
    return re.sub(r"(?<![\w^/])(?<!older )(?<!newer )LOOM-8(?!'s (?:own|sounds|kits|repository)\b| (?:backup|bank|knows|is MPL|\d)|'s\n *(?:own|sounds))", PRODUCT, text)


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
        for said, here in REWORD[key]:
            if code.count(said) != 1:
                raise SystemExit(f"app/web: the {key} installer no longer says {said!r}: see REWORD")
            code = code.replace(said, here)
        parts.append(f"{key}: (() => {{\n{our_name(code)}\nreturn {{ before, after }};\n}})()")
    return "{\n" + ",\n".join(parts) + "\n}"


def backup_js(filled):
    """step 2's code: the backup page's own, as it is filled in (its protocol, LOOM-8's sections and its Link, which follow one
    another), then backup.js -> { save }"""
    m = re.search(r"// --- backup protocol: begin[^\n]*\n(.*?)\n// a backup without the parts the firmware couldn't reach", filled, re.S)
    if not m or any(m.group(1).count(x) != 1 for x in ("const FW = ", "const PB = ", "\nconst EXTRAS = ", "(as fm1ota.js)\nclass Link ")):
        raise SystemExit("base/web/backup/index.html: its protocol, sections and Link are no longer together")
    return "(() => {\n" + m.group(1) + "\n" + (PAGE / "backup.js").read_text(encoding="utf-8") + "\nreturn { save };\n})()"


# LOOM-8's own pages under this site's header, in its colors and with its fonts
COLORS = {"light": loom_site.PALETTE["light"],
          "dark": {**loom_site.PALETTE["dark"], "bg": "#101014", "card": "#18181e", "now": "#26262e", "rule": "#2e2e36"}}
SHARED_CSS = """<style>
:root { %s color-scheme: light; }
@media (prefers-color-scheme: dark) { :root { %s color-scheme: dark; } }
body { padding-top: 0; padding-inline: 24px; }
.sp-top { background: #000; box-shadow: 0 0 0 100vmax #000; clip-path: inset(0 -100vmax); margin-bottom: 2.6rem; }
.sp-top > div { max-width: 65rem; margin: 0 auto; display: flex; flex-wrap: wrap; align-items: center; gap: .5rem 2rem; padding: .95rem 0;
                font: 600 1rem/1.6 "Barlow", "Helvetica Neue", Arial, sans-serif; }
.sp-top a { color: #a2a2aa; text-decoration: none; }
.sp-top a:hover, .sp-top a[aria-current] { color: #ebebee; }
.sp-top a:focus-visible { outline: 3px solid #8fb4e0; outline-offset: 3px; border-radius: 4px; }
.sp-top .sp-brand { display: inline-flex; align-items: center; gap: .7rem; color: #ebebee; font: 700 1.45rem/1 "Barlow Semi Condensed", "Barlow", sans-serif; }
.sp-top .sp-brand svg { height: 1.75rem; width: auto; }
.sp-top nav { display: flex; flex-wrap: wrap; gap: .2rem 1.5rem; margin-left: auto; }
@media (max-width: 58rem) { .sp-top > div { column-gap: 1rem; } .sp-top nav { column-gap: .9rem; } }
@media (max-width: 51.4rem) { .sp-top nav { margin-left: 0; } }
</style>
""" % (loom_site.tokens(COLORS["light"]), loom_site.tokens(COLORS["dark"]))


def nav(repo, up="", here=""):
    """the top bar's links, the same on every page; up: from the page to the site's first one, here: the page's folder"""
    links = (("features/", "Features"), ("#install", "Install"), ("#app", "App"), ("samples/", "Samples"), ("backup/", "Backup"), ("manual/", "Manual"), ("changes/", "What's new"))
    return "".join(f'<a href="{up}{to}"' + (' aria-current="page"' if to == here.split("/")[0] + "/" else "") + f">{name}</a>" for to, name in links) + f'<a href="{repo}">Source</a>'


def shared(text, here, repo):
    """one of LOOM-8's pages as a page of this site; here: its folder"""
    up = "../" * here.count("/")
    top = (f'<header class="sp-top"><div><a class="sp-brand" href="{up}">{draw.mark()}<span>{PRODUCT}</span></a>'
           f'<nav aria-label="{PRODUCT}">{nav(repo, up, here)}</nav></div></header>')
    text = re.sub(r'<link [^>]*fonts\.(?:googleapis|gstatic)\.com[^>]*>\n', "", text)
    if "fonts/fonts.css" not in text:
        text = text.replace("<style>", f'<link rel="stylesheet" href="{up}fonts/fonts.css">\n<style>', 1)
    text = re.sub(r'(href=\\?")(?:\.\./)+(?=(?:export|presets)/)', rf"\g<1>{LOOM}", text)       # (pages that are only there)
    text = text.replace("</head>", f'<link rel="icon" href="data:image/svg+xml,{icon()}">\n{SHARED_CSS}</head>', 1)
    return re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + "\n" + top, text, count=1)


def shared_pages(out, tools, repo):
    """samples/, samples/card/ and backup/, filled in as tools/make_pages.py does"""
    web = SRC / "app" / "web"
    read = lambda f: (web / f).read_text(encoding="utf-8")
    plain = lambda *files: "\n".join(strip_module(read(f)) for f in files)
    lib = loom_site.base_site.ports_js() + "\n" + plain("samples/loom_samples.js", "presets/presets.js", "samples/kit.js")
    pages = {"samples/": read("samples/index.html").replace("/*LIB*/", lib),
             "samples/card/": read("card_samples/index.html").replace("/*LIB*/", loom_site.card_page_lib()),
             "backup/": tools["backup/index.html"]}
    lost = "`${res.loom} didn't answer "                   # (the name that the FM-1 answers with, LOOM-8's in both)
    if pages["samples/"].count(lost) != 1:
        raise SystemExit(f"app/web/samples/loom_samples.js: it no longer says {lost!r}")
    pages["samples/"] = pages["samples/"].replace(lost, "`The FM-1 didn't answer ")
    for here, text in pages.items():
        text = our_name(text)
        (out / here).mkdir(parents=True, exist_ok=True)
        (out / here / "index.html").write_text(shared(text, here, repo), encoding="utf-8")
    shutil.copy(web / "samples" / "kitdata.json", out / "samples" / "kitdata.json")
    (out / "samples" / "factory.bin").write_bytes(sampleio.user_bank(gen_samples.factory_set()))
    (out / "samples" / "breaks.bin").write_bytes(sampleio.user_bank(gen_samples.breaks()))
    (out / "samples" / "breaks").mkdir()
    for name, f, _, _ in gen_samples.RECORDINGS:
        shutil.copy(gen_samples.SAMPLE_DIR / f, out / "samples" / "breaks" / f"{name}.wav")


def manual_page(out, repo):
    """manual/: docs/MANUAL.md as LOOM-8's site has it, the pages it sends to that are here too being these"""
    at = out / "manual"
    (at / "img").mkdir(parents=True)
    subprocess.run([sys.executable, str(SRC / "tools" / "make_manual.py"), str(SRC / "docs" / "MANUAL.md"), str(at / "index.html")], check=True)
    text = (at / "index.html").read_text(encoding="utf-8")
    text = text.replace("<title>LOOM-8 manual<", f"<title>LOOM-8 manual · {PRODUCT}<", 1)
    text = text.replace(':root:not([data-theme="light"])', ":root")       # (its dark colors: the site's, which come after, win)
    text = text.replace(f'href="{LOOM}install/card/"', 'href="../#install"')       # (install/ stays: it has M-VAVE's firmware too)
    text = re.sub(rf'href="{re.escape(LOOM)}(?=(?:samples|backup)/)', 'href="../', text)
    for name in set(re.findall(r'src="img/([^"]+)"', text)):
        shutil.copy(SRC / "docs" / "img" / name, at / "img" / name)
    (at / "index.html").write_text(shared(text, "manual/", repo), encoding="utf-8")


TAG = r"^(?:spool|lc)-(?=\d)"


def our_releases(repo):
    """this repository's published releases, newest first, as tools/changelog.py has LOOM-8's: {"version", "date", "body"}, the body
    without how to install it and its files, which its page on GitHub has. And "firmware": the version of the one in it, which the
    FM-1 shows as it starts (0.45 in 0.45-2), and "apk": the address of its Android app, None without one. Their tags are
    spool-VERSION, and lc-VERSION until 0.47-3, whose files have the names from before SPOOL-8"""
    src = os.environ.get("CHANGELOG_JSON")
    path = "repos/" + repo.removeprefix("https://github.com/") + "/releases?per_page=100"
    raw = json.loads(Path(src).read_text(encoding="utf-8") if src else subprocess.run(["gh", "api", path], capture_output=True, text=True, check=True).stdout)
    out = []
    for r in sorted((r for r in raw if not r["draft"] and re.match(TAG, r["tag_name"])), key=lambda r: r["published_at"], reverse=True):
        body = re.sub(r"(?ms)^##+ (?:Quick Install|Install|Files|Assets)[ \t]*\n.*?(?=^##+ |\Z)", "", r["body"].replace("\r\n", "\n"))
        version, files = re.sub(TAG, "", r["tag_name"]), [a["name"] for a in r.get("assets", ())]
        firmware = [m[1] for name in files if (m := re.fullmatch(r"(?:loom|spool-8)-(\d.*)\.fwsc", name))]
        apk = [f"{repo}/releases/download/{r['tag_name']}/{name}" for name in files if name.endswith(".apk")]
        out.append({"version": version, "firmware": firmware[0] if firmware else version, "apk": apk[0] if apk else None, "date": r["published_at"][:10],
                    "body": f"{body.strip()}\n\n[Its files and how to install it]({repo}/releases/tag/{r['tag_name']})"})
    return out


def changes_page(out, repo, releases):
    """changes/: LOOM-8's page of what's new, with this fork's versions"""
    text = changelog.page(releases, repo, loom_site.CHANGES_STYLE)
    for was, now in (("<title>What's new in LOOM-8<", f"<title>What's new in {PRODUCT}<"), ("each version of LOOM-8.", f"each version of {PRODUCT}."),
                     ('<a href="../install/">install LOOM-8</a>.</p>', f'<a href="../#install">install {PRODUCT}</a>. '
                      f'Each one also has what was new in LOOM-8 up to then, which is on <a href="{LOOM}changes/">LOOM-8\'s own page</a>.</p>')):
        if text.count(was) != 1:
            raise SystemExit(f"tools/changelog.py: its page no longer has {was!r}")
        text = text.replace(was, now)
    text = re.sub(rf'href="{re.escape(repo)}/releases/tag/(?:spool|lc)-([^"]+)">(?!Its files)', r'href="#v\1">', text)     # (another version's notes: on this page)
    (out / "changes").mkdir(parents=True, exist_ok=True)
    (out / "changes" / "index.html").write_text(shared(text, "changes/", repo), encoding="utf-8")


def reported(text, repo, versions):
    """a page with the tab to report an issue at its end (report.html); versions: the firmware's, newest first"""
    fill = {"REPO": repo, "PRODUCT": PRODUCT, "VERSIONS": "".join(f"<option>{html.escape(v)}</option>" for v in versions), "START": draw.start(html.escape(versions[0]))}
    tab = re.sub(r"\{\{(\w+)\}\}", lambda m: fill[m.group(1)], (PAGE / "report.html").read_text(encoding="utf-8"))
    tab = tab.replace("/*REPORT*/", (PAGE / "report.js").read_text(encoding="utf-8").rstrip())
    page, end = text.rsplit("</body>", 1)
    return f"{page}{tab}</body>{end}"


def check_links(out):
    """every address in the pages that is in this site is there (app/: tools/publish_installer.sh puts it there after)"""
    for f in out.rglob("*.html"):
        for to in re.findall(r'(?:href|src)="([^"#?]+)', re.sub(r"(?s)<script.*?</script>", "", f.read_text(encoding="utf-8"))):
            if re.match(r"[a-z]+:", to) or to in ("app/", "../app/"):
                continue
            at = (f.parent / to).resolve()
            if not (at / "index.html" if at.is_dir() else at).exists():
                raise SystemExit(f"{f.relative_to(out)}: no {to} in the site")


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


def demo(up):
    """the FM-1's screens, to zoom into (screens.js)"""
    names = [s["name"] for s in json.loads((PAGE / "screens.json").read_text(encoding="utf-8"))["screens"]]
    tabs = "".join(f'<button type="button" aria-pressed="{"false" if i else "true"}">{name}</button>' for i, name in enumerate(names))
    return (f'<div class="demo" data-src="{up}screens.json"><div class="tabs" role="group" aria-label="Which screen">{tabs}</div>'
            '<div class="glass"><canvas role="img" aria-label="The FM-1\'s screen as a song plays: at the left of a divider in the FM-1\'s own 240 by 240 '
            'pixels, at its right as the app draws it, sharp however close it is."></canvas>'
            '<div class="split" role="slider" tabindex="0" aria-label="Divider between the FM-1\'s pixels and the app" aria-valuemin="0" aria-valuemax="100" aria-valuenow="50"></div>'
            '<span class="side-a" aria-hidden="true">FM-1, 240 × 240</span><span class="side-b" aria-hidden="true">The app</span></div>'
            '<div class="under"><label>Zoom<input class="zoom" type="range" min="0" max="100" step="any" value="0"></label><output>1.0×</output>'
            '<button class="pause plain" type="button">Pause</button></div></div>')


def chord_sets():
    """the FM-1's sets of chords (tools/installer_page/chords.c, from the firmware's own table), as JSON"""
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([os.environ.get("CC", "cc"), "-I", str(SRC / "app" / "seq"), "-o", f"{tmp}/chords", str(PAGE / "chords.c"), str(SRC / "app" / "seq" / "pattern.c")], check=True)
        return subprocess.run([f"{tmp}/chords"], capture_output=True, text=True, check=True).stdout.strip()


def chords(sets):
    """the FM-1's keys, to play the sets on (chords.js), from its first, an F: the eight chord pads are buttons"""
    names = [name.rsplit(" ", 1)[0] for name, _ in json.loads(sets)[::3]]
    tabs = [f'<div role="group" aria-label="{label}">' + "".join(f'<button type="button" data-{to}>{name}</button>' for name in some) + "</div>"
            for label, to, some in (("Which kind of set", "family", names), ("Which of the three", "third", (1, 2, 3)))]
    pads, notes, white = [], [], 0
    for k in range(27):
        black = (k + 5) % 12 in (1, 3, 6, 8, 10)
        at = f'data-k="{k}" style="--x: {2 * white - black}"' + (' class="black"' if black else "")
        (pads if k < 8 else notes).append(f'<button type="button" {at}><b></b><small></small></button>' if k < 8 else f'<span {at}></span>')
        white += not black
    return (f'<div class="chords"><div class="tabs">{"".join(tabs)}</div><div class="board"><div class="keys"><div class="pads"><div class="label">Chord pads</div>{"".join(pads)}</div>'
            f'<div class="notes"><div class="label">The notes they play</div>{"".join(notes)}</div></div></div><div class="told"><p class="said" aria-live="polite"></p>'
            '<p><span><i></i>Goes well next</span><span><u>Name</u> From another key</span></p></div></div>')


def another(name, index, fill, **more):
    """NAME/: its text (NAME.html) between the header and the footer of index.html, as filled in, and with its styles"""
    text = (PAGE / f"{name}.html").read_text(encoding="utf-8")
    text = re.sub(r"(?s)<main\b.*</main>", lambda m: whole_names(m.group(0)), text)
    cut = lambda begin, end: re.sub(r'href="(?![a-z]+:)(?:\./)?', 'href="../', re.search(rf"(?s){begin}.*?{end}", index).group(0))
    here = {"CSS": re.search(r"(?s)<style>\n(.*?)</style>", index).group(1).replace("url(Barlow", "url(../Barlow"), "HEADER": cut("<header ", "</header>"), "FOOTER": cut("<footer ", "</footer>")}
    here = {k: v.replace(f'href="../{name}/"', 'href="./" aria-current="page"') for k, v in here.items()}
    return re.sub(r"\{\{(\w+)\}\}", lambda m: {**fill, **here, **more}[m.group(1)], text)


def features(index, fill):
    text = another("features", index, fill, DEMO=demo("../"), CHORDS=chords(sets := chord_sets()))
    return text.replace("/*SCREENS*/", fill["SCREENS"]).replace("/*CHORDS*/", (PAGE / "chords.js").read_text(encoding="utf-8").replace("/*SETS*/[]", sets))


def redirect(to):
    to = html.escape(to)
    return (f'<!doctype html>\n<html lang="en">\n<meta charset="utf-8">\n<meta http-equiv="refresh" content="0; url={to}">\n'
            f'<title>{PRODUCT}</title>\n<p>This page is now at <a href="{to}">{to}</a>.</p>\n</html>\n')


def pages(version, release, base, builds, conf, day, backup, apk=None):
    """-> index.html, features/index.html, privacy/index.html; apk: the release's, where it is"""
    repo = REPO
    button, play_dialog = android(apk or f"{repo}/releases/download/spool-{release}/spool-8-{release}.apk")
    fill = {
        "ICON": icon(), "MARK": draw.mark(), "MOCKUPS": draw.mockup(True) + draw.mockup(False), "BRIDGES": draw.words(), "BRIDGE_NAMES": ", ".join(name for name, _ in draw.BRIDGES[:-1]) + " or browser",
        "CLOTH": draw.cloth(), "CLOTH_W": str(draw.STEP_W * len(draw.PATTERN[0])),
        **{f"WARP_{n}": draw.warp(n) for n in (1, 2, 3)},
        "LOOM": LOOM, "REPO": repo, "NAV": nav(repo),
        "DIFF": repo + "#differences-from-upstream", "FM1": FM_1, "MCARD": M_CARD, "APC": APC_KEY_25,
        "LINKEDIN": LINKEDIN,
        "ART_FM1": draw.alone(draw.fm1, draw.FM1_W, draw.FM1_H, 240), "ART_APC": draw.alone(draw.apc, draw.APC_W, draw.APC_H, 320),
        "ART_ANDROID": draw.alone(draw.phone, draw.PHONE_W, draw.PHONE_H, 206), "ART_IPHONE": draw.alone(draw.phone, draw.PHONE_W, draw.PHONE_H, 206, island=True),
        "ART_TABLET": draw.alone(draw.tablet, draw.TABLET_W, draw.TABLET_H, 280),
        "ART_IPAD": draw.alone(draw.ipad, draw.IPAD_W, draw.IPAD_H, 250), "ART_LAPTOP": draw.alone(draw.laptop, draw.LAPTOP_W, draw.LAPTOP_H, 290),
        "ASK": repo + "/issues/new?title=" + quote("Support for another device: "), "LICENSE": conf["licence"],
        "ANDROID": button, "PLAY_DIALOG": play_dialog,
        "IPHONE": store(APP_STORE, draw.APPLE, "On the App Store", "iPhone") if APP_STORE else store(TESTFLIGHT, draw.APPLE, "Beta on TestFlight", "iPhone or iPad"),
        "TESTFLIGHT": TESTFLIGHT, "TESTFLIGHT_SHORT": TESTFLIGHT.removeprefix("https://"), "TESTFLIGHT_APP": TESTFLIGHT_APP, "TESTFLIGHT_QR": qr("testflight.svg", TESTFLIGHT),
        "BROWSER": store("app/", draw.BROWSER, "Open on a computer", "Browser"),
        "DEMO": demo(""), "SCREENS_CSS": (PAGE / "screens.css").read_text(encoding="utf-8").rstrip(), "SCREENS": (PAGE / "screens.js").read_text(encoding="utf-8"),
        "VERSION": version, "RELEASE": release, "BASE": base, "DATE_ISO": day.isoformat(), "DATE": f"{day:%B} {day.day}, {day.year}",
    }
    text = (PAGE / "index.html").read_text(encoding="utf-8")
    text = re.sub(r"(?s)<header .*</footer>", lambda m: whole_names(m.group(0)), text)
    text = re.sub(r"\{\{(\w+)\}\}", lambda m: fill[m.group(1)], text)
    meta = {"version": version, "base": [int(x) for x in (base + ".0.0").split(".")[:3]], "builds": builds}
    play = {"pattern": draw.PATTERN, "stepWidth": draw.STEP_W, "melody": draw.MELODY, "meters": draw.METERS, "turns": draw.TURNS}
    more, policy = features(text, fill), another("privacy", text, fill)
    text = text.replace("/*SCREENS*/", fill["SCREENS"])
    return text.replace("/*LIB*/", script()).replace("/*STEPS*/", steps()).replace("/*BACKUP*/", backup).replace("/*META*/", json.dumps(meta)).replace("/*PLAY*/", json.dumps(play)), more, policy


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
    for key, stem, (pkg, product) in (("std", "spool-8", std), ("sd", "spool-8-sd", card)):
        name = f"{stem}-{re.sub(r'[^A-Za-z0-9.-]', '-', version)}.fwsc"
        shutil.copy(pkg, out / "firmware" / name)
        res = pkg.with_name(pkg.stem + "-res.bin")
        payload_of(res.read_bytes())                                # (it checks)
        shutil.copy(res, out / "firmware" / (Path(name).stem + "-res.bin"))
        builds[key] = {"pkg": "firmware/" + name, "res": f"firmware/{Path(name).stem}-res.bin", "product": product}
    loom_site.factory_files(out)
    loom_site.sampler_files(out)
    tools = loom_site.backup_tools(conf)
    shared_pages(out, tools, REPO)
    manual_page(out, REPO)
    releases = our_releases(REPO)
    changes_page(out, REPO, releases)
    for lic in sorted((BASE / "LICENSES").glob("*.txt")):
        shutil.copy(lic, out / "firmware" / lic.name)
    shutil.copytree(BASE / "web" / "fonts", out / "fonts")
    for f in ("app.webp", "ipad.webp", "ipad-pads.webp", "screens.json", "BarlowSemiCondensed-500.woff2"):
        shutil.copy(PAGE / f, out / f)
    (out / "features").mkdir()
    for f in ("knobs-loom.webp", "knobs-spool.webp", "chance-loom.webp", "chance-spool.webp"):
        shutil.copy(PAGE / f, out / "features" / f)
    apk = next((r["apk"] for r in releases if r["version"] == (release or version)), None)
    index, more, policy = pages(version, release or version, base, builds, conf, date.fromisoformat(day) if day else date.today(), backup_js(our_name(tools["backup/index.html"])), apk)
    (out / "index.html").write_text(index, encoding="utf-8")
    (out / "features" / "index.html").write_text(more, encoding="utf-8")
    (out / "privacy").mkdir()
    (out / "privacy" / "index.html").write_text(policy, encoding="utf-8")
    versions = list(dict.fromkeys([version, *(r["firmware"] for r in releases)]))
    for page in out.rglob("*.html"):
        page.write_text(reported(page.read_text(encoding="utf-8"), REPO, versions), encoding="utf-8")
    for path, to in (("install", "../"), ("install/card", "../../"), ("backup/card", "../")):
        (out / path).mkdir(exist_ok=True)
        (out / path / "index.html").write_text(redirect(to), encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    check_links(out)
    size = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    print(f"site: {out}, {size / 1e6:.1f} MB: {PRODUCT} {version} for {std[1]} and {card[1]}")


if __name__ == "__main__":
    if len(sys.argv) not in (5, 6, 7):
        sys.exit(__doc__)
    main(*sys.argv[1:])
