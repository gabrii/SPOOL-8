#!/bin/sh
# SPDX-License-Identifier: MPL-2.0
# Build LOOM-8 Control's site (tools/make_installer_pages.py) and push it to GitHub Pages.
#   tools/publish_installer.sh 0.45 [TARGET_BRANCH]
# Defaults TARGET_BRANCH to gh-pages. Run ./build.sh --release VERSION and ./build.sh --card --release VERSION first, and
# publish the release lc-VERSION with its APK: the page links to it.
set -e
cd "$(dirname "$0")/.."
V="${1:?usage: tools/publish_installer.sh VERSION [TARGET_BRANCH]}"
BRANCH="${2:-gh-pages}"
PY="${PYTHON:-python3}"
PKG="app/build/loom-$V.fwsc"
CARD="app/build/loom-card-$V.fwsc"
[ -f "$PKG" ] || { echo "no $PKG: run ./build.sh --release $V first"; exit 1; }
[ -f "$CARD" ] || { echo "no $CARD: run ./build.sh --card --release $V first"; exit 1; }
REMOTE="$(git remote get-url origin)"
REPO="$(printf %s "$REMOTE" | sed -E 's#(git@github.com:|https://github.com/)##; s#\.git$##')"
REL="$(gh release view "lc-$V" -R "$REPO" --json assets,publishedAt --jq '.publishedAt[:10], .assets[].name' 2>/dev/null || true)"
printf '%s\n' "$REL" | grep -qx "loom-control-$V.apk" ||
    { echo "no loom-control-$V.apk in a release lc-$V of $REPO: publish that first, the page links to it"; exit 1; }
"$PY" tools/make_installer_pages.py "$PKG" "$V" build/installer_pages "$CARD" "$(printf '%s\n' "$REL" | head -1)"
SHA="$(git rev-parse --short HEAD)"
cd build/installer_pages
rm -rf .git
git init -q -b "$BRANCH"
git add -A
git commit -q -m "Site for LOOM-8 Control $V (from $SHA)"
git push -q -f "$REMOTE" "$BRANCH"
rm -rf .git
if [ "$BRANCH" = "gh-pages" ]; then
    gh api -X POST "repos/$REPO/pages/builds" >/dev/null 2>&1 || true
fi
echo "pushed the site for $V to $BRANCH"
