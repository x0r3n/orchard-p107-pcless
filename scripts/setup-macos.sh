#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# New, untested-on-macOS helper. No device access or global package installation.
set -euo pipefail
umask 077
WORK=${WORK:-"$HOME/orchard-pcless/p107"}
CASCADIA=${CASCADIA:-"$HOME/Downloads/Project-Cascadia"}
TOOLS=${ORCHARD_TOOLS:-"$HOME/Downloads/orchard-tools-pcless"}
PYTHON=${PYTHON:-python3}
CREF=c1d3d4aae635e32c35f2f49ba082221b40ee914a
TREF=aa1c3e87a9154838ce8e680f529e44d1c6f6c558
IPSW=iPad2,7_8.4.1_12H321_Restore.ipsw
IPSW_SHA=5d5506635af7aa15ea47f2731f5dbd8c4ebebe0d71a413f3b866ff58d796fc5a
die() { echo "ERROR: $*" >&2; exit 1; }
mode=${1:---check}
case "$mode" in --check|--prepare|--fetch-ipsw) ;; *) die "Usage: bash $0 [--check|--prepare|--fetch-ipsw]";; esac
[ "$#" -le 1 ] || die "Too many arguments"
[ "$(uname -s)" = Darwin ] || die "This helper is for macOS"
echo "Host architecture: $(uname -m)"
missing=0
for tool in git curl shasum ssh scp "$PYTHON"; do
    if ! command -v "$tool" >/dev/null 2>&1; then echo "Missing required tool: $tool"; missing=1; fi
done
[ "$missing" -eq 0 ] || die "Install missing host prerequisites first"
"$PYTHON" -c 'import sys; assert sys.version_info >= (3,10), "Python 3.10+ required"'
for tool in brew orchard irecovery iproxy ldid dpkg-deb cargo; do
    command -v "$tool" || echo "Not on PATH (may be needed for later steps): $tool"
done
if xcrun --sdk iphoneos --show-sdk-path 2>/dev/null; then xcodebuild -version; else
    echo "Full Xcode iPhoneOS SDK not selected; needed for launcher build only."
fi
echo "WORK=$WORK"
echo "CASCADIA=$CASCADIA"
echo "ORCHARD_TOOLS=$TOOLS"

checkout() {
    local url="$1" dir="$2" ref="$3"
    if [ ! -e "$dir" ]; then
        mkdir -p "$(dirname "$dir")"
        git clone --no-checkout "$url" "$dir"
        git -C "$dir" checkout --detach "$ref"
    fi
    [ "$(git -C "$dir" rev-parse HEAD)" = "$ref" ] || die "Unexpected revision in $dir; use a different checkout path"
    [ -z "$(git -C "$dir" status --porcelain --untracked-files=normal)" ] || die "Existing checkout has local changes: $dir"
}
if [ "$mode" = --prepare ]; then
    mkdir -p "$WORK/firmware" "$WORK/decrypted" "$WORK/tools"
    checkout https://github.com/rzxvx/Project-Cascadia.git "$CASCADIA" "$CREF"
    checkout https://github.com/OrchardLinux/tools.git "$TOOLS" "$TREF"
    if [ ! -e "$WORK/.venv" ]; then
        "$PYTHON" -m venv "$WORK/.venv"
        "$WORK/.venv/bin/python" -m pip install pycryptodome capstone unicorn
    else
        echo "Reusing existing venv without updating packages."
    fi
    "$WORK/.venv/bin/python" -c 'import Crypto, capstone, unicorn'
    "$WORK/.venv/bin/python" -m pip freeze
elif [ "$mode" = --fetch-ipsw ]; then
    mkdir -p "$WORK/firmware"
    dst="$WORK/firmware/$IPSW"
    if [ ! -e "$dst" ]; then
        tmp=$(mktemp "$WORK/firmware/.ipsw.XXXXXXXX")
        trap 'rm -f "$tmp"' EXIT
        curl --fail --location --proto '=https' --proto-redir '=https' \
            --output "$tmp" \
            'https://secure-appldnld.apple.com/ios8.4.1/031-30932-20150812-7516F936-3C8F-11E5-849C-911A3A53DB92/iPad2,7_8.4.1_12H321_Restore.ipsw'
        [ "$(shasum -a 256 "$tmp" | awk '{print $1}')" = "$IPSW_SHA" ] || die "Downloaded IPSW SHA-256 mismatch"
        # Hard link fails rather than overwriting an existing file.
        ln "$tmp" "$dst"
    fi
    [ "$(shasum -a 256 "$dst" | awk '{print $1}')" = "$IPSW_SHA" ] || die "Existing IPSW SHA-256 mismatch"
    echo "IPSW SHA-256 PASS: $dst"
fi
echo "Host preparation/check complete; see INSTALL.md and docs/reproduce-p107-boot.md."
echo "Orchard binary, Legacy iOS Kit binaries, m1n1 and decrypted inputs are separate prerequisites."
