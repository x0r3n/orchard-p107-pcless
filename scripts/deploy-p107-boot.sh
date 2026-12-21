#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-only
# Fresh deployment only. Experimental; not yet tested on iOS hardware.
set -euo pipefail
umask 077
die() { echo "ERROR: $*" >&2; exit 1; }
[ "$#" -eq 3 ] || die "Usage: bash $0 --check|--apply OUT /absolute/path/to/kloader"
mode="$1"
case "$mode" in --check|--apply) ;; *) die "Unknown mode";; esac
out=$(cd "$2" && pwd -P)
case "$3" in /*) kloader="$3";; *) die "Use an absolute kloader path";; esac
files=("$kloader" "$out/iBEC.p107.pcless.raw" "$out/iBEC.p107.stop-kernelcache.raw" "$out/ios-boot/devicetree" "$out/ios-boot/ramdisk" "$out/ios-boot/kernelcache")
names=(kloader iBEC.p107.pcless.raw iBEC.p107.stop-kernelcache.raw devicetree ramdisk kernelcache)
hashes=(bec212b4d99a1e3b9fa4add663fa884a2435045d1e47051415f4e26e197f8132 29dbf45ebbd4615058791f3ead61e0e5fb91407d4f1587f9dbbec63ee487eb05 a9c7ba66a1479f396d11060684f42d07e111df287d1f2e4de251bfb362b6856e 3993304e0226980b879389481ce779746a50a4c2c89dd170655c834a2ca0376d 22459577003a9dbd6e92c132371e321098044e711b507709ad09b09176008dd8 c045bd5bf1130dc9d5c9a175ed5b691abccc713d6425c5d727c282d593fe0933)
boot=/private/var/root/orchard-pcless
for i in "${!files[@]}"; do
    [ -f "${files[$i]}" ] && [ ! -L "${files[$i]}" ] || die "Missing or symlinked input: ${files[$i]}"
    got=$(shasum -a 256 "${files[$i]}" | awk '{print $1}')
    [ "$got" = "${hashes[$i]}" ] || die "SHA-256 mismatch: ${files[$i]}"
    echo "PASS ${names[$i]}"
done
echo "All six historical hashes match."
[ "$mode" = --apply ] || exit 0

# Only a deliberately prepared, local USB forwarding session is accepted.
# Never disable host-key verification. Verify/pin the host key beforehand.
target=root@127.0.0.1
opts=(-o StrictHostKeyChecking=yes -o HostKeyAlgorithms=+ssh-rsa -o PubkeyAcceptedAlgorithms=+ssh-rsa)
remote() { ssh -T -p 2222 "${opts[@]}" "$target" "$@"; }
copy() { scp -O -P 2222 "${opts[@]}" "$1" "$target:$2"; }
check_remote_hash() {
    local got
    got=$(remote "cat '$1'" </dev/null | shasum -a 256 | awk '{print $1}')
    [ "$got" = "$2" ] || die "Remote read-back mismatch: $1"
    echo "READ-BACK PASS $1"
}
preflight() {
    remote 'set -e
    [ "$(sysctl -n hw.machine)" = iPad2,7 ]
    [ "$(sysctl -n kern.osversion)" = 13G37 ]
    [ -b /dev/disk0s1s3 ]
    [ -b /dev/disk0s1s4 ]
    [ -w / ]
    [ -w /private/var/root ]
    for p in /private/var/root/orchard-pcless /devicetree /ramdisk /kernelcache; do
        if [ -e "$p" ] || [ -L "$p" ]; then echo "Refusing existing $p" >&2; exit 1; fi
    done
    df -k / /private/var
    ' </dev/null
}
preflight || die "Device preflight failed. Do not overwrite or remount automatically."
echo "Confirm this is your own P107, with a verified backup, working NAND Linux and bootable iOS."
echo "Check free space above (at least 16 MiB on each volume recommended)."
echo "This writes six files to jailbroken iOS; it does not partition or boot."
printf 'Type DEPLOY-P107 to proceed: '
read -r answer
[ "$answer" = DEPLOY-P107 ] || die "Cancelled"
stage="/private/var/root/orchard-pcless-stage-$(date +%Y%m%d%H%M%S)-$$"
echo "Staging directory: $stage (retained for diagnosis, including on failure)"
remote "umask 077; mkdir '$stage'" </dev/null
for i in "${!files[@]}"; do
    copy "${files[$i]}" "$stage/${names[$i]}"
    check_remote_hash "$stage/${names[$i]}" "${hashes[$i]}"
done
preflight || die "Device/destination changed during staging"
# Stop on any error. This is not a transaction; a power loss can leave
# a partial deployment. See docs/recovery.md instead of rerunning blindly.
remote "sh -s '$stage'" <<'REMOTE'
set -eu
umask 077
stage="$1"
boot=/private/var/root/orchard-pcless
[ "$(sysctl -n hw.machine)" = iPad2,7 ]
[ "$(sysctl -n kern.osversion)" = 13G37 ]
[ -b /dev/disk0s1s3 ]
[ -b /dev/disk0s1s4 ]
[ -w / ]
[ -w /private/var/root ]
for p in "$boot" /devicetree /ramdisk /kernelcache; do
    if [ -e "$p" ] || [ -L "$p" ]; then exit 1; fi
done
mkdir "$boot"
chown root:wheel "$boot"
chmod 700 "$boot"
for n in kloader iBEC.p107.pcless.raw iBEC.p107.stop-kernelcache.raw; do
    cp "$stage/$n" "$boot/$n"
    chown root:wheel "$boot/$n"
    chmod 600 "$boot/$n"
done
chmod 700 "$boot/kloader"
set -C
for n in devicetree ramdisk kernelcache; do
    cat "$stage/$n" > "/$n"
    chown root:wheel "/$n"
    chmod 600 "/$n"
done
sync
REMOTE
for i in "${!names[@]}"; do
    case "${names[$i]}" in kloader|iBEC*) dest="$boot/${names[$i]}";; *) dest="/${names[$i]}";; esac
    check_remote_hash "$dest" "${hashes[$i]}"
done
echo "DEPLOY READ-BACK PASS (not a physical boot test)"
echo "Retained stage: $stage. Inspect permissions, then follow INSTALL.md for manual boot and launcher."
