#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Copyright (where applicable) 2026 x0r3n
set -eu
cd "$(dirname "$0")"
HERE=$(pwd)
WORK=${WORK:-"$HOME/orchard-pcless/p107"}
CASCADIA=${CASCADIA:-"$HOME/Downloads/Project-Cascadia"}
KLOADER=${KLOADER:-"$HOME/Downloads/Legacy-iOS-Kit/resources/kloader/kloader"}
IOS_BUILD=${IOS_BUILD:-13G37}
export WORK KLOADER IOS_BUILD
for c in xcrun clang ldid dpkg-deb python3; do
  command -v "$c" >/dev/null || { echo "Missing tool: $c" >&2; exit 1; }
done
SDK=$(xcrun --sdk iphoneos --show-sdk-path)
STUBS="$CASCADIA/devices/a5/app/stubs"
for f in libSystem.tbd libobjc.tbd UIKit.tbd; do
  test -f "$STUBS/$f" || { echo "Missing stub: $STUBS/$f" >&2; exit 1; }
done
B=$(mktemp -d "${TMPDIR:-/tmp}/omarchy-launcher.XXXXXXXX")
trap 'rm -rf "$B"' EXIT HUP INT TERM
export B STUBS
A="$B/pkg/Applications/Omarchy.app"
H="$B/pkg/usr/libexec/omarchy-launcher-helper"
mkdir -p "$A" "$B/pkg/usr/libexec" "$B/pkg/DEBIAN" "$HERE/dist"
python3 "$HERE/prepare.py"
clang -arch armv7 -miphoneos-version-min=9.0 -isysroot "$SDK" -marm -Os -Wall -fstack-protector-strong -Wno-deprecated-declarations -I"$B" -c helper.c -o "$B/helper.o"
clang -arch armv7 -miphoneos-version-min=9.0 -nostdlib "$B/helper.o" "$B/libSystem.tbd" -o "$H"
clang -arch armv7 -miphoneos-version-min=9.0 -isysroot "$SDK" -marm -Os -Wall -fblocks -Wno-deprecated-declarations -c app.m -o "$B/app.o"
clang -arch armv7 -miphoneos-version-min=9.0 -nostdlib "$B/app.o" "$B/libSystem.tbd" "$STUBS/libobjc.tbd" "$STUBS/UIKit.tbd" -o "$A/Omarchy"
ldid -S "$H"
ldid -S "$A/Omarchy"
chmod 4755 "$H"
chmod 755 "$A/Omarchy"
chmod 755 "$B/pkg/DEBIAN/postinst" "$B/pkg/DEBIAN/postrm"
file "$H" "$A/Omarchy"
otool -hv "$H" "$A/Omarchy"
dpkg-deb --root-owner-group -Zgzip -b "$B/pkg" "$HERE/dist/omarchy-launcher-p107_0.1.0_iphoneos-arm.deb"
dpkg-deb -c "$HERE/dist/omarchy-launcher-p107_0.1.0_iphoneos-arm.deb"
echo "BUILD PASS: $HERE/dist/omarchy-launcher-p107_0.1.0_iphoneos-arm.deb"
