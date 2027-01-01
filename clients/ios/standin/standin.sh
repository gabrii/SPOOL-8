#!/bin/bash
# SPDX-License-Identifier: MPL-2.0
# A stand-in FM-1 (the real firmware) and APC Key 25 mk2 in the iOS Simulator, for the app there (see standin.swift), or on
# this Mac, for the app in a browser here:
#   standin.sh up [HOST]      starts both in the booted simulator, and the app with them if it is installed
#                             (HOST: the firmware's simulator, app/build/host/loom_host by default: ./build.sh --host)
#   standin.sh mac [HOST]     starts both on this Mac: every program with MIDI sees them, a page in Chrome too
#   standin.sh do "key 60 100" [...]   what is done on the APC, one after another
#   standin.sh log            what went by
#   standin.sh down           ends them
here=$(cd "$(dirname "$0")" && pwd) || exit 1
mkdir -p "$here/../build/standin/out" && dir=$(cd "$here/../build/standin" && pwd) || exit 1
log=$dir/log.txt

down() {
    if [ -f "$dir/pids" ]; then
        [ -p "$dir/ctl.pipe" ] && kill -0 "$(tail -1 "$dir/pids")" 2>/dev/null && echo quit > "$dir/ctl.pipe" && sleep 0.3
        while read -r pid; do kill "$pid" 2>/dev/null; done < "$dir/pids"
    fi
    for f in pids sx.pipe host.in ctl.pipe; do rm -f "${dir:?}/$f"; done
}

case $1 in
    up|mac)
        host=${2:-$here/../../../app/build/host/loom_host}
        [ -x "$host" ] || { echo "no $host: ./build.sh --host makes it"; exit 1; }
        down
        # (iOS lets only an app that says it plays audio make MIDI ports: the program carries an Info.plist that says so)
        cat > "$dir/Info.plist" <<'P'
<?xml version="1.0" encoding="UTF-8"?>
<plist version="1.0"><dict><key>CFBundleIdentifier</key><string>spool8.standin</string>
<key>UIBackgroundModes</key><array><string>audio</string></array></dict></plist>
P
        if [ "$1" = mac ]; then
            sdk=macosx target=$(uname -m)-apple-macos13.0 program=$dir/standin-mac run=()
        else
            sdk=iphonesimulator target=$(uname -m)-apple-ios16.0-simulator program=$dir/standin run=(xcrun simctl spawn booted)
        fi
        if [ "$here/standin.swift" -nt "$program" ]; then
            xcrun --sdk $sdk swiftc -target "$target" -O "$here/standin.swift" \
                -o "$program" -Xlinker -sectcreate -Xlinker __TEXT -Xlinker __info_plist -Xlinker "$dir/Info.plist" || exit 1
        fi
        mkfifo "$dir/sx.pipe" "$dir/host.in" "$dir/ctl.pipe" || exit 1
        # (holds the script's pipe open: the firmware's simulator ends with its script)
        sleep 1000000 > "$dir/host.in" & echo $! > "$dir/pids"
        "$host" /dev/stdin "$dir/out" < "$dir/host.in" > "$dir/host.txt" 2>&1 & echo $! >> "$dir/pids"
        "${run[@]}" "$program" "$dir" > "$log" 2>&1 & echo $! >> "$dir/pids"
        for _ in 1 2 3 4 5 6 7 8 9 10; do sleep 0.5; grep -q ready "$log" && break; done
        cat "$log"
        grep -q ready "$log" || { down; exit 1; }
        [ "$1" = mac ] && exit 0
        app=com.gabrii.loom8control
        if xcrun simctl get_app_container booted $app >/dev/null 2>&1; then
            SIMCTL_CHILD_SPOOL_VIRTUAL_MIDI=1 xcrun simctl launch --terminate-running-process booted $app
        fi;;
    do)
        shift
        [ -p "$dir/ctl.pipe" ] || { echo "not up"; exit 1; }
        n=$(wc -l < "$log")
        for c in "$@"; do echo "$c" > "$dir/ctl.pipe"; sleep 0.25; done
        tail -n +$((n + 1)) "$log";;
    log) cat "$log";;
    down) down;;
    *) sed -n '3,11p' "$0"; exit 1;;
esac
