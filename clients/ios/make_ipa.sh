#!/bin/sh
# SPDX-License-Identifier: MPL-2.0
# The iPhone app as a file for people to sign with an Apple ID of their own and install (README.md, "Install it without building").
#   clients/ios/make_ipa.sh 0.45 [OUT_DIR]        -> OUT_DIR/loom-control-0.45-ios-unsigned.ipa  (OUT_DIR: clients/ios/build)
# Nobody's signature, team or folders are in it: it stops if it finds any.
set -e
V="${1:?usage: clients/ios/make_ipa.sh VERSION [OUT_DIR]}"
mkdir -p "${2:-$(dirname "$0")/build}"
OUT="$(cd "${2:-$(dirname "$0")/build}" && pwd)"
cd "$(dirname "$0")"
WORK="$PWD/build/ipa"
rm -rf "$WORK"
mkdir -p "$WORK/Payload"

xcodegen --quiet
xcodebuild -project LoomControl.xcodeproj -scheme LoomControl -configuration Release -destination "generic/platform=iOS" \
    -derivedDataPath build/derived CODE_SIGNING_ALLOWED=NO DEVELOPMENT_TEAM= build > "$WORK/xcodebuild.log" 2>&1 ||
    { tail -40 "$WORK/xcodebuild.log"; exit 1; }
cp -R build/derived/Build/Products/Release-iphoneos/LoomControl.app "$WORK/Payload/"
APP="$WORK/Payload/LoomControl.app"
strip -S -x "$APP/LoomControl"                          # (its debug symbols name the folders it was built in)

fail() { echo "not made: $1"; exit 1; }
[ ! -e "$APP/embedded.mobileprovision" ] || fail "a provisioning profile is in it"
[ ! -e "$APP/_CodeSignature" ] || fail "it is signed"
! grep -rqaF "$HOME" "$APP" || fail "it names $HOME"
TEAM="$(sed -n 's/^DEVELOPMENT_TEAM *= *//p' Local.xcconfig 2>/dev/null || true)"
[ -z "$TEAM" ] || ! grep -rqaF "$TEAM" "$APP" || fail "your team is in it"

IPA="$OUT/loom-control-$V-ios-unsigned.ipa"
rm -f "$IPA"
(cd "$WORK" && zip -qry -X "$IPA" Payload)
echo "$IPA: $(stat -f %z "$IPA") bytes, app $(plutil -extract CFBundleShortVersionString raw "$APP/Info.plist") ($(plutil -extract CFBundleVersion raw "$APP/Info.plist")), $(plutil -extract CFBundleIdentifier raw "$APP/Info.plist")"
