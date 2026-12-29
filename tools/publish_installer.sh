#!/bin/sh
# SPDX-License-Identifier: MPL-2.0
# Build LOOM-8 Control's site (tools/make_installer_pages.py) and put it at https://gabrii.com/loom/: the folder loom/ of
# gabrii/gabrii.github.io, the repository that GitHub Pages serves as gabrii.com. The rest of that repository stays as it is.
#   tools/publish_installer.sh 0.45
#   tools/publish_installer.sh 0.45 0.45-2      the firmware 0.45 with the apps of the release lc-0.45-2
# Run ./build.sh --release VERSION, ./build.sh --card --release VERSION and clients/web/build.sh first, and publish the release lc-VERSION with
# its APK: the page links to it.
# SITE_REPO and SITE_DIR put it elsewhere: another repository that is there already, and the folder in it.
set -e
cd "$(dirname "$0")/.."
V="${1:?usage: tools/publish_installer.sh VERSION [RELEASE]}"
R="${2:-$V}"
SITE_REPO="${SITE_REPO:-gabrii/gabrii.github.io}"
SITE_DIR="${SITE_DIR:-loom}"
case "$SITE_DIR" in ""|.*|/*|*..*) echo "SITE_DIR is a folder in $SITE_REPO, not '$SITE_DIR'"; exit 1;; esac
PY="${PYTHON:-python3}"
PKG="app/build/loom-$V.fwsc"
CARD="app/build/loom-card-$V.fwsc"
[ -f "$PKG" ] || { echo "no $PKG: run ./build.sh --release $V first"; exit 1; }
[ -f "$CARD" ] || { echo "no $CARD: run ./build.sh --card --release $V first"; exit 1; }
APP=clients/web/build/app
[ -f "$APP/index.html" ] || { echo "no $APP: run clients/web/build.sh first"; exit 1; }
REPO="$(git remote get-url origin | sed -E 's#(git@github.com:|https://github.com/)##; s#\.git$##')"
REL="$(gh release view "lc-$R" -R "$REPO" --json assets,publishedAt --jq '.publishedAt[:10], .assets[].name' 2>/dev/null || true)"
printf '%s\n' "$REL" | grep -qx "loom-control-$R.apk" ||
    { echo "no loom-control-$R.apk in a release lc-$R of $REPO: publish that first, the page links to it"; exit 1; }
"$PY" tools/make_installer_pages.py "$PKG" "$V" build/installer_pages "$CARD" "$(printf '%s\n' "$REL" | head -1)" "$R"
SHA="$(git rev-parse --short HEAD)"

rm -rf build/site_repo
gh repo clone "$SITE_REPO" build/site_repo -- -q --depth 1
cd build/site_repo
# (as whoever made the site's last commit: this computer's address may be one for something else)
git config user.name "$(git log -1 --format=%an)"
git config user.email "$(git log -1 --format=%ae)"
rm -rf "./$SITE_DIR"
mkdir -p "$SITE_DIR"
cp -R ../installer_pages/. "$SITE_DIR/"
cp -R "../../$APP" "$SITE_DIR/app"                      # (the app in a browser, its button on the page)
rm -f "$SITE_DIR/.nojekyll"                              # (it counts only at the top)
touch .nojekyll
git add -A
if git diff --cached --quiet; then
    echo "$SITE_REPO has this site for $R already"
else
    git commit -q -m "LOOM-8 Control $R (from $SHA)"
    git push -q origin HEAD
    echo "pushed the site for $R to $SITE_REPO, in $SITE_DIR/"
fi
