#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# Builds the app for a browser into clients/web/build/app: files for any web server, with https (or localhost).
#   clients/web/build.sh            builds it
#   clients/web/build.sh serve      builds it and serves it on this computer: http://localhost:8018 (PORT=... for another)
set -e
cd "$(dirname "$0")"
export ANDROID_HOME="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
[ -n "$JAVA_HOME" ] || [ ! -x /usr/libexec/java_home ] || JAVA_HOME=$(/usr/libexec/java_home -v 21) && export JAVA_HOME
(cd ../android && ./gradlew -q :shared:wasmJsBrowserDistribution)
rm -rf build/app
mkdir -p build
cp -R ../shared/build/dist/wasmJs/productionExecutable build/app
rm -f build/app/*.map
for f in index.html sw.js app.webmanifest loom8control.js; do [ -f "build/app/$f" ] || { echo "no $f in the build"; exit 1; }; done
echo "clients/web/build/app: $(du -sh build/app | cut -f1 | tr -d ' '), $(cat build/app/*.wasm build/app/*.js | gzip -9 | wc -c | awk '{printf "%.1f MB", $1 / 1e6}') of it compressed code"
if [ "$1" = serve ]; then
    echo "http://localhost:${PORT:-8018}/  (Ctrl-C ends it)"
    exec python3 -m http.server --bind 127.0.0.1 --directory build/app "${PORT:-8018}"
fi
