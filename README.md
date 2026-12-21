# Orchard P107 PC-less boot

[![License: GPL-2.0-only](https://img.shields.io/badge/license-GPL--2.0--only-blue.svg)](LICENSE)

Independent hardware validation and experimental standalone Linux boot integration for the **Apple iPad mini 1 Global (A1455 / iPad2,7 / P107)**. Tested on physical hardware on 2026-12-21.

Omarchy A runs natively on internal NAND alongside the original jailbroken iOS 9.3.6 installation. A native ARMv7 UIKit launcher starts the installed system through a Cascadia-derived boot path and Orchard m1n1. No computer, USB cable, Pico or external storage is needed for subsequent Linux boots after setup and jailbreak activation.

> Experimental, independent project; not an official Orchard Linux, Omarchy or Project Cascadia release. This is a hardware report and launcher source release, not a turnkey installer. NAND partitioning and bootloader modification may cause data loss. Back up the device first.

## Tested configuration

| Item | Result |
| --- | --- |
| Hardware | P107 / iPad2,7 / A1455, A5 S5L8942X, 512 MB RAM, 16 GB NAND |
| OS | Omarchy A 0.6.2, Linux 6.12.0-orchard-apple-armv7 |
| Orchard | CLI 0.4.38, tools aa1c3e87a915, recipes dev-20261220.1207 |
| Internal storage | ext4 root on p3, 512 MiB FAT boot on p4 |
| GPU | PowerVR SGX543MP2 rev 1.2.2, two cores initialized |
| Fresh rendering probe | PASS, 1.3 s, 768x1024 |
| Desktop | Labwc / Wayland / GLES2 |
| Touch, Wi-Fi, USB networking | Working; Wi-Fi resume requires a [local workaround](docs/wifi-suspend-resume.md) |
| Original iOS | Retained and bootable |
| Native iOS launcher | v0.1.0, installed and used to boot Linux |

```text
GPU desktop after 1.3 s: GPU-PROBE PASS renderer=PowerVR SGX543MP2 egl=device size=768x1024 render=/dev/dri/renderD128 display=/dev/dri/card1
```

This is a fresh probe, not a cached result. No FPS, glmark2, conformance or long-duration GPU testing was performed. Cellular modem functionality is untested; Global refers to the tested hardware variant, not working mobile data. P106/iPad2,6 is not validated.

## Boot chain

```text
Jailbroken iOS 9.3.6
  -> Omarchy Launcher / privileged helper
  -> kloader
  -> patched P107 iBEC
  -> Orchard ARMv7 m1n1 (autoboot=1)
  -> NAND boot partition (BLS entry)
  -> Linux kernel + initramfs + P107 DTB
  -> internal ext4 root / Omarchy A
```

An active jailbreak is required. This is not an untethered cold boot. The initial NAND install and boot payload preparation require a host.

## Start here: install from scratch

Follow the [checkpoint-based installation runbook](INSTALL.md) for a new P107: host setup, jailbreak/SSH prerequisites, manual NAND partitioning, Orchard installation, verified boot generation, staged deployment, launcher, validation and recovery. The new setup/deployment helpers and the end-to-end clean-machine procedure have not yet been validated on another physical device. No automated partition writes or proprietary firmware are included.

## Documentation and source

- [Full installation runbook](INSTALL.md)
- [Manual HFS/LwVM partitioning](docs/partitioning.md)
- [Firmware and boot input acquisition](docs/boot-inputs.md)
- [Recovery and rollback limitations](docs/recovery.md)
- [Full hardware validation report](docs/hardware-validation.md)
- [P107 camera zoom fix and silent video recording](docs/p107-camera.md)
- [P107 V3 rear autofocus measurements](docs/p107-autofocus-v3.md)
- [NAND installation record](docs/nand-installation.md)
- [PC-less boot integration notes](docs/pcless-boot.md)
- [Reconstructed boot generation and validation](docs/reproduce-p107-boot.md)
- [Known issues and test scope](docs/known-issues.md)
- [BCM4334 Wi-Fi suspend/resume workaround](docs/wifi-suspend-resume.md)
- [Launcher source and build instructions](launcher/README.txt)
- [Recorded GPU diagnostics](logs/gpu-rendering.txt)
- [Collected installation and hardware logs](logs/local/README.md)
- [Original evidence manifest](logs/local/MANIFEST.md)
- [Validation checklist](tests/README.md)
- [Patch contribution status](patches/README.md)
- [Attribution and licensing review](NOTICE.md)

## Reproduce the boot artifacts (verified on the original Mac)

The host-only reconstruction is now available in [scripts/build-p107-boot.py](scripts/build-p107-boot.py) and [scripts/validate-p107-boot.py](scripts/validate-p107-boot.py). Python syntax and the synthetic Mach-O self-test passed. On December 21, 2026, the owner rebuilt from the original local inputs: all five historical SHA-256 hashes matched, and the Unicorn iBEC loader validation passed. See the [validation record](logs/boot-reproduction-validation.md). The optional decryption path and a fresh-machine setup remain untested; no new physical boot was performed. See the [reproduction guide](docs/reproduce-p107-boot.md). The scripts never install anything on the iPad.

## Build the launcher

Requires the already-prepared P107 boot files, Xcode 26.6 (tested), Python 3, ldid, dpkg-deb, and the pinned Cascadia checkout for ARMv7 linker stubs. The launcher checks the exact IMG3 hashes of the tested configuration. It is not a general installer or boot-file generator.

```sh
cd launcher
export WORK="$HOME/orchard-pcless/p107"
export CASCADIA="$HOME/Downloads/Project-Cascadia"
export KLOADER="$HOME/Downloads/Legacy-iOS-Kit/resources/kloader/kloader"
./build.sh
```

See the launcher README for build selection, root/mobile checks and the security limitations of the setuid helper. No firmware or compiled packages are distributed here.

## Upstream projects

- [Orchard Linux](https://github.com/OrchardLinux/orchard)
- [Orchard tools](https://github.com/OrchardLinux/tools)
- [Project Cascadia](https://github.com/rzxvx/Project-Cascadia)
- [Legacy iOS Kit](https://github.com/LukeZGD/Legacy-iOS-Kit)
- [Asahi Linux m1n1](https://github.com/AsahiLinux/m1n1)

Thanks to the upstream developers.

## License

Original project contributions are licensed under the GNU General Public License, version 2 only (`GPL-2.0-only`), as set out in [LICENSE](LICENSE). Copyright (where applicable) 2026 x0r3n. Third-party components and contributions retain their respective licenses and copyright notices; see [NOTICE.md](NOTICE.md). No license is granted here for Apple firmware or other external proprietary materials.
