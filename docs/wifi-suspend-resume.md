# P107 BCM4334 Wi-Fi disappears after s2idle resume

**Status (2026-12-21):** reproduced on one physical iPad mini 1 Global (P107 / iPad2,7 / A1455). Manual recovery succeeded, and the owner reports three consecutive successful suspend/resume cycles after installing the udev workaround. No per-cycle raw logs or reboot test were supplied for those three cycles.

## Environment

- Omarchy A 0.6.2, Linux 6.12.0-orchard-apple-armv7, dev kernel package 20261220.1207-1.
- Booted through the Cascadia-derived iOS launcher and Orchard m1n1.
- Internal Broadcom BCM4334/3 Wi-Fi, USB ID `0a5c:bd1a`, port `1-3`, EHCI platform controller `36400000.usb`.
- NetworkManager 1.58.1-3; brcmfmac firmware 6.25.65.182 (r532850).

## Reproduction and evidence

Before suspend, `wlan0` was connected, DHCP and the default route worked, and a four-packet gateway ping had 0% loss. After `sudo systemctl suspend` and wake, `wlan0` disappeared, the device authorization was 0, and the gateway was unreachable. The supplied kernel transcript contains these lines:

```text
[ 2936.847598] PM: suspend entry (s2idle)
[ 2938.048039] usb 1-3: reset high-speed USB device number 3 using ehci-platform
[ 2938.219463] usb 1-3: device firmware changed
[ 2938.221359] usb 1-3: USB disconnect, device number 3
[ 2938.225961] PM: suspend exit
[ 2938.958381] usb 1-3: new high-speed USB device number 4 using ehci-platform
[ 2939.154454] usb 1-3: New USB device found, idVendor=0a5c, idProduct=bd1a, bcdDevice= 0.01
[ 2939.154932] usb 1-3: Device is not authorized for usage
```

The device's `authorized` was 0 while the root hub's `authorized_default` and `interface_authorized_default` were both 1 when inspected. USBGuard service was not found. The owner's grep of common udev and systemd configuration directories did not identify an authorization rule. When the device was operational, `power/control=on`, `power/runtime_status=active`, and `power/persist=1`.

Manual reauthorization and loading brcmfmac restored the wireless interface without rebooting; firmware started and reset the HSIC bus. The owner then successfully connected using NetworkManager, obtained DHCP, and pinged the gateway (4/4 replies).

## Tested workaround

Inspect the [rule](../workarounds/99-p107-wifi-recovery.rules) before installation. This is an explicit device-specific authorization exception; do not install it on other hardware or on systems where USB authorization policy must prohibit this device. It matches USB device add events, the specific internal platform controller and port, the USB VID/PID, and the unauthorized state. It does not change the root hub's default authorization policy. It is not a cryptographic device identity check.

From the repository root on the affected Linux device:

```sh
sudo install -m 0644 workarounds/99-p107-wifi-recovery.rules /etc/udev/rules.d/99-p107-wifi-recovery.rules
sudo udevadm control --reload-rules
sudo udevadm trigger --action=add /sys/bus/usb/devices/1-3
```

Allow firmware initialization to complete and check `nmcli device status` and `cat /sys/bus/usb/devices/1-3/authorized`. If needed, load the installed driver with `sudo modprobe brcmfmac`. For validation, suspend from the local console, wake, check authorization and connection, and ping the local gateway.

The owner reports three consecutive successful suspend/resume cycles with the rule installed. The rule is persistent on disk, but its behavior after a cold reboot has not been separately validated. Remove it with:

```sh
sudo rm /etc/udev/rules.d/99-p107-wifi-recovery.rules
sudo udevadm control --reload-rules
```

## Recover a missing adapter at boot

In a subsequent launcher boot, the internal EHCI root hub was present but the BCM4334 did not enumerate at all. The udev authorization rule was installed and had no device to act on. Rebinding the internal EHCI controller restored enumeration and NetworkManager reconnected.

The [boot recovery script](../workarounds/p107-wifi-boot-recovery) and [systemd unit](../workarounds/p107-wifi-boot-recovery.service) automate that recovery. The script checks the P107 device tree, port and USB ID. It waits up to 15 seconds for the radio's interface and power-cycles only the internal `36400000.usb` controller if needed, at most twice. It leaves the separate USB gadget connection and USB authorization defaults alone. The existing udev rule remains useful for the separate case where the radio enumerates but is unauthorized.

```sh
sudo install -Dm755 workarounds/p107-wifi-boot-recovery /usr/local/libexec/p107-wifi-boot-recovery
sudo install -m644 workarounds/p107-wifi-boot-recovery.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now p107-wifi-boot-recovery.service
```

On the P107, the installed unit did nothing to a healthy radio. In a separate live test, the Broadcom driver was detached to reproduce a missing wireless interface. The unit recovered the interface on its first controller cycle, NetworkManager obtained an address, and the gateway answered 3 of 3 pings. Wi-Fi SSH succeeded afterward. The unit was enabled for boot. Its execution during a subsequent full launcher boot has not yet been verified.

To disable automatic boot recovery, run `sudo systemctl disable p107-wifi-boot-recovery.service`.

## Remaining investigation

The immediate failure is USB authorization after device re-enumeration. The exact kernel or userspace mechanism setting or retaining the unauthorized state is not established. A comparison with the stock host-assisted Orchard boot path has not been performed. This workaround is not a kernel fix, and three successful cycles do not establish comprehensive power management support. No bootloader or NAND partition changes were required.

Related original hardware report: https://github.com/OrchardLinux/orchard/issues/973
