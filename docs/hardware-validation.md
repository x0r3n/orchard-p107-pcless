# iPad mini 1 Global (P107) – Successful hardware validation and standalone Linux dual-boot

## Summary

I would like to report a successful installation and hardware validation of Orchard Linux / Omarchy A on a physical iPad mini 1 Global (iPad2,7 / A1455 / P107).

Omarchy A is running natively from the device's internal NAND storage alongside the original iOS 9.3.6 installation, with confirmed hardware-accelerated graphics, touchscreen support, Wi-Fi connectivity and both CPU cores online.

Additionally, I successfully adapted the Project Cascadia PC-less boot approach to launch the existing Orchard installation directly from a custom native iOS application.

After the initial installation and bootloader preparation, Linux can be started without a computer, USB cable, Raspberry Pi Pico or external storage.

Testing was completed on December 21, 2026.

## 1. Device information

| Property | Value |
|---|---|
| Device | Apple iPad mini 1 Global |
| Model number | A1455 |
| Product identifier | iPad2,7 |
| Board | P107 / P107AP |
| SoC | Apple A5 / S5L8942X |
| CPID | 0x8942 |
| BDID | 0x0E |
| CPU | Dual-core ARM Cortex-A9 |
| Architecture | ARMv7 |
| Physical RAM | 512 MB |
| Linux-visible RAM | Approximately 474 MiB |
| GPU | PowerVR SGX543MP2 |
| GPU revision | 1.2.2 |
| GPU cores | 2 |
| Display resolution | 768 × 1024 |
| Internal storage | 16 GB NAND |
| Original operating system | iOS 9.3.6 |
| Apple firmware source | iPad2,7_8.4.1_12H321_Restore.ipsw |

## 2. Software environment

| Component | Version |
|---|---|
| Orchard CLI | 0.4.38 |
| Orchard tools revision | aa1c3e87a915 |
| Orchard development recipes | dev-20261220.1207 |
| Distribution | Omarchy A 0.6.2 |
| Linux kernel | 6.12.0-orchard-apple-armv7 |
| Kernel package | linux-orchard-dev-apple-armv7 20261220.1207-1 |
| Mesa | 1:27.0.0.15-1 |
| libdrm | 2.4.134-1 |
| libglvnd | 1.7.1-1 |
| Wayland | 1.26.0-1 |
| Labwc | 1:0.20.2-27 |
| wlroots | 1:0.20.2-9 |
| GPU kernel driver | apple_sgx 0.1.0 |
| Custom iOS launcher | Omarchy Launcher 0.1.0 |

The installation and development host was an Apple Silicon Mac.

## 3. Verified hardware functionality

| Feature | Result | Notes |
|---|---|---|
| Native Linux boot | PASS | Physical P107 hardware |
| Both CPU cores | PASS | CPU 0 and CPU 1 online |
| Display | PASS | Native 768 × 1024 resolution |
| GPU acceleration | PASS | Fresh, uncached GPU rendering probe |
| GPU initialization | PASS | Both SGX543MP2 cores initialized |
| Wayland desktop | PASS | Labwc / GLES2 |
| Touchscreen | PASS | Functional graphical desktop interaction |
| Wi-Fi | PASS | WPA2, DHCP and network access; resume requires a local workaround |
| Suspend/resume (s2idle) | PASS with workaround | Owner reports three successful cycles after applying the Wi-Fi rule |
| USB networking | PASS | SSH access through USB Ethernet |
| Internal NAND read | PASS | Linux root filesystem mounted |
| Internal NAND write | PASS | Installation and persistent operation |
| LwVM write protection | PASS | Linux-owned writable regions recognized |
| Battery detection | PASS | Battery information available |
| iOS preservation | PASS | Original iOS remains bootable |
| Dual-boot | PASS | Both operating systems remain accessible |
| PC-less Linux boot | PASS | Custom Cascadia-derived boot path |
| USB-free Linux boot | PASS | No external boot host required |
| Native iOS launcher | PASS | Linux successfully launched from the home screen |

The following features have not been independently validated and should remain marked as untested:

- Bluetooth input and audio
- Speakers and microphones
- Camera
- Cellular modem, mobile data and GPS
- Accelerometer, gyroscope and automatic rotation
- Charging control and power-management behavior
- Comprehensive suspend/resume and long-duration power-management testing
- USB host functionality
- Full OpenGL ES conformance and sustained GPU performance

This report confirms operation on one physical P107 device. It does not establish support for the P106 / iPad2,6 GSM variant.

## 4. Internal NAND installation

The original iOS system was retained. The iOS data partition was reduced to approximately 3 GiB, and the remaining space was allocated to Linux.

The successful Orchard NAND installation used the following command:

```bash
orchard install omarchy-a \
    --boot ibss \
    --no-kloader \
    --no-split \
    --ssh \
    --channel stable \
    --orchard dev \
    --log "$HOME/orchard-disks/install-nand-p107.log"
```

The device was initially placed into kDFU using Legacy iOS Kit from jailbroken iOS.

The installer correctly identified the available Linux storage and created a dedicated boot partition.

Final partition layout:

| Partition | Purpose | Approximate size |
|---|---|---|
| /dev/applesftl0p1 | Original iOS system | 2.1 GiB |
| /dev/applesftl0p2 | Original iOS data | 3.0 GiB |
| /dev/applesftl0p3 | Linux ext4 root | 9.1 GiB |
| /dev/applesftl0p4 | FAT boot partition | 512 MiB |

The installation wrote approximately 3509.6 MB of image data. The installation process completed, although the initial automatic boot resulted in a black-screen timeout.

A subsequent launch through Orchard's proxy successfully booted the installed system.

The Linux root filesystem is mounted directly from:

```text
/dev/applesftl0p3 ext4 rw,noatime
```

The boot partition is:

```text
/dev/applesftl0p4 vfat
```

No host-backed NBD disk or external root filesystem is required.

The LwVM driver reported:

```text
LwVM write fence: 618 Linux-owned chunks and the header pages are writable
```

No NAND I/O, EXT4 corruption or ECC errors were observed in the inspected logs. iOS remained bootable after Linux installation and subsequent Linux operation.

## 5. Confirmed hardware GPU rendering

A fresh GPU validation was performed after removing the existing GPU-probe cache and rebooting through the custom iOS launcher.

The following result was obtained from the current boot journal:

```text
Dec 21 03:52:28 omarchy-a omarchy-gpu-probe[573]:
GPU desktop after 1.3 s: GPU-PROBE PASS
renderer=PowerVR SGX543MP2
egl=device
size=768x1024
render=/dev/dri/renderD128
display=/dev/dri/card1
```

This result was not retrieved from the GPU-probe cache.

Relevant kernel output:

```text
[0.370760] apple-sgx 35100000.gpu:
SGX543MP2 rev 1.2.2, 2 core(s) up, clocks on

[0.371780] apple-sgx 35100000.gpu: [drm]
screen: 768x1024 at 0x9f6fc000

[0.372450] [drm]
Initialized apple_sgx 0.1.0 for 35100000.gpu on minor 1

[41.357001] apple-sgx 35100000.gpu:
starting the microkernel

[41.357167] apple-sgx 35100000.gpu:
microkernel is up: host[0] 0x00000001

[42.580067] apple-sgx 35100000.gpu: [drm]
the kernel's parameter buffer: 0x89000000, 8516 KiB
```

The driver initially reported that `apple/sgx543.fw` could not be loaded, with error -2. However, the microkernel subsequently initialized successfully and the fresh GPU rendering probe passed.

The running Labwc compositor was also verified to have the following configuration:

```text
WLR_DRM_DEVICES=/dev/dri/card1
WLR_RENDERER=gles2
WLR_RENDER_DRM_DEVICE=/dev/dri/renderD128
```

The compositor had active file descriptors for both `/dev/dri/card1` and `/dev/dri/renderD128`.

No llvmpipe or softpipe fallback was observed in the inspected GPU logs.

The fresh rendering probe and operational Wayland desktop confirm functional GPU acceleration on P107. Independent glmark2, FPS and dEQP conformance testing were not performed.

## 6. Standalone boot from jailbroken iOS

The existing Orchard installation was extended with a separate, experimental PC-less boot path based on Project Cascadia.

Cascadia reference revision:

```text
c1d3d4aae635e32c35f2f49ba082221b40ee914a
```

The implementation uses the P107-specific iBEC and Apple device tree extracted from the iPad2,7 iOS 8.4.1 firmware.

The existing P105 PC-less iBEC patch layout was tested against the P107 iBEC binary. The relevant patch compatibility checks passed.

The Orchard ARMv7 m1n1 Mach-O payload was extended with:

```text
autoboot=1
```

The modified payload passed the Cascadia-based Unicorn loading tests before deployment.

The resulting boot chain is:

```text
Jailbroken iOS 9.3.6
    |
Custom native iOS launcher
    |
Privileged boot helper
    |
kloader
    |
Patched P107 iBEC
    |
Orchard ARMv7 m1n1 with autoboot
    |
Boot Loader Specification entry on NAND
    |
Orchard Linux kernel + initramfs + P107 DTB
    |
Internal ext4 root filesystem
    |
Hardware-accelerated Omarchy A desktop
```

The Linux kernel, initramfs and Linux device tree remain on the existing Orchard boot partition.

The custom boot path does not require replacing the installed Orchard Linux kernel.

Once prepared, the complete system can boot Linux without a connected host or USB cable.

An active iOS jailbreak is still required. This is not an untethered cold-boot exploit or a replacement for Apple's BootROM.

## 7. Native iOS launcher

A small native Objective-C / UIKit application was developed specifically for the P107 device.

Package information:

```text
Package: local.p107.omarchy.launcher
Name: Omarchy Launcher
Version: 0.1.0
Architecture: iphoneos-arm
Package size: approximately 12 KiB
```

Features include:

- Native ARMv7 application
- Offline operation
- P107 device and iOS build validation
- SHA-256 integrity verification of boot files
- Battery-level checks
- Linux partition presence checks
- Graphical Linux boot button
- Diagnostic recovery boot option
- Restricted privileged helper

The helper's validation command returned exit status 0 when invoked both as root and through the mobile user.

The application was installed successfully and subsequently launched Linux from the iOS home screen.

The launcher was compiled using Xcode 26.6 with minimal ARMv7 linker stubs derived from the Cascadia approach.

It is currently an experimental local implementation. The privileged helper has not undergone an independent security audit.

## 8. Remaining issues and observations

- The initial BootROM DFU path was unsuccessful. Jailbreak-assisted kDFU worked.
- The initial automatic boot immediately following NAND installation timed out. A subsequent Orchard proxy launch succeeded.
- The temporary RAM-based environment exhibited a WPA2 issue with wpa_supplicant 2.11. A local workaround was used for that environment. The installed Omarchy A system connected successfully using NetworkManager without requiring that workaround.
- The orchard-edge package database was missing, and omarchy-channel-edge.service reported a failure. This did not prevent successful desktop operation.
- GPU firmware initialization occurs later than the initial kernel probe.
- BCM4334 Wi-Fi disappears after s2idle resume because the re-enumerated device is unauthorized. A targeted udev rule restores Wi-Fi; the owner reports three consecutive successful suspend/resume cycles. See [Wi-Fi resume diagnostics and workaround](wifi-suspend-resume.md). Root cause and cold-reboot behavior remain unverified.
- A full GPU performance or conformance benchmark was not performed.
- Cellular modem functionality has not been tested.

## 9. Suggested upstream updates

Based on these physical hardware results, I would suggest reviewing the P107 compatibility entries and marking the following features as tested and working, where appropriate:

- Internal NAND installation and persistent storage
- Native graphical Linux boot
- Hardware-accelerated GPU desktop
- Touchscreen
- Wi-Fi
- USB networking

The experimental P107 PC-less boot implementation may also be useful as the basis for adding an officially supported jailbreak-assisted standalone boot method.

I can provide additional sanitized installation logs, kernel diagnostics, photographs, source changes and further hardware testing if needed.

Thank you to the Orchard Linux and Project Cascadia developers and everyone involved in making native Linux possible on these devices.
