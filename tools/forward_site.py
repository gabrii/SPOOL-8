#!/usr/bin/env python3
# SPDX-License-Identifier: MPL-2.0
"""The addresses that the site had before, kept: for each page of it a small one in its old place, which goes on to the new one with the
rest of the address as it was (the path, what is after ? and after #). tools/publish_installer.sh runs it in the repository that
GitHub Pages serves, where the site's folder was loom/ until it was SPOOL-8's.

  python3 tools/forward_site.py build/site_repo spool loom        every page of spool/, from loom/
"""
import shutil
import sys
from pathlib import Path

PAGE = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>SPOOL-8</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="{to}">
<script>location.replace(location.pathname.replace(/^\\/{old}(?=\\/|$)/, "/{new}") + location.search + location.hash);</script>
<noscript><meta http-equiv="refresh" content="0; url={to}"></noscript>
<p>This page is now at <a href="{to}">{to}</a>.</p>
</html>
"""


def forward(root, new, old):
    """-> how many pages"""
    site, was = Path(root) / new, Path(root) / old
    if was.exists():
        shutil.rmtree(was)
    pages = sorted(f.parent.relative_to(site) for f in site.rglob("index.html"))
    for page in pages:
        to = f"/{new}/" + ("" if page == Path(".") else f"{page.as_posix()}/")
        (was / page).mkdir(parents=True, exist_ok=True)
        (was / page / "index.html").write_text(PAGE.format(to=to, old=old, new=new), encoding="utf-8")
    return len(pages)


if __name__ == "__main__":
    if len(sys.argv) != 4 or not all(x and "/" not in x and not x.startswith(".") for x in sys.argv[2:]) or sys.argv[2] == sys.argv[3]:
        sys.exit(__doc__)
    print(f"{sys.argv[3]}/: {forward(*sys.argv[1:])} pages that go on to {sys.argv[2]}/")
