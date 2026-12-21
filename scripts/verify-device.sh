#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Read-only diagnostic checks (accessing /boot may trigger its automount).
set -eu
bad=0
check() {
    label="$1"; shift
    if "$@"; then printf 'PASS %s\n' "$label"; else printf 'FAIL %s\n' "$label"; bad=$((bad+1)); fi
}
[ "$(uname -s)" = Linux ] || { echo "Run on the iPad Linux system" >&2; exit 1; }
[ "$(id -u)" = 0 ] || { echo "Run with sudo to inspect /boot and kernel logs" >&2; exit 1; }
model=$(tr -d '\000' < /proc/device-tree/model 2>/dev/null || true)
echo "Model: $model"
echo "Kernel: $(uname -r)"
[ "$model" = "Apple iPad mini (iPad2,7)" ] && [ "$(uname -m)" = armv7l ] || { echo "FAIL wrong device or architecture" >&2; exit 1; }
echo "PASS P107 device and ARMv7 architecture"
check "NAND root" test "$(findmnt -rn -o SOURCE,FSTYPE /)" = "/dev/applesftl0p3 ext4"
opts=$(findmnt -rn -o OPTIONS /)
case ",$opts," in *,rw,*) echo "PASS writable root";; *) echo "FAIL root not rw"; bad=$((bad+1));; esac
ls /boot >/dev/null || true
check "NAND FAT boot" test "$(findmnt -rn -o SOURCE,FSTYPE -T /boot | tail -n 1)" = "/dev/applesftl0p4 vfat"
check "BLS entry" sh -c 'for f in /boot/loader/entries/*.conf; do [ -f "$f" ] && exit 0; done; exit 1'
echo "Online CPUs: $(cat /sys/devices/system/cpu/online)"
lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINTS
echo "GPU nodes:"
ls -l /dev/dri || true
echo "Current boot GPU evidence (may be cached; inspect manually):"
journalctl -b --no-pager | grep -Ei 'GPU-PROBE|GPU desktop|renderer=|llvmpipe|softpipe' | tail -n 30 || true
echo "Network status:"
nmcli device status || true
echo "Internal Wi-Fi authorization:"
for p in /sys/bus/usb/devices/*-3; do
    [ -r "$p/idVendor" ] && [ -r "$p/idProduct" ] || continue
    [ "$(cat "$p/idVendor")" = 0a5c ] && [ "$(cat "$p/idProduct")" = bd1a ] || continue
    case "$(readlink -f "$p")" in */36400000.usb/*) cat "$p/authorized";; esac
done
echo "Failed units:"
systemctl --failed --no-pager || true
echo "Review kernel errors (matches are not automatically failures):"
dmesg | grep -Ei 'I/O error|EXT4-fs error|ECC|corrupt|brcmfmac|not authorized' | tail -n 60 || true
[ "$bad" -eq 0 ] || { echo "CORE CHECKS FAIL: $bad"; exit 1; }
echo "CORE CHECKS PASS; review GPU, connectivity, failed units and logs separately."
