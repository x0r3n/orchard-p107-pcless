# P107 camera and silent recording

These patches were tested on the iPad mini 1 Global (A1455 / iPad2,7 / P107) with Omarchy A 0.6.2 and kernel `6.12.0-orchard-apple-armv7`. Apply them to an existing working installation. The repository does not include Apple firmware or compiled artifacts.

## Source patches

| Patch | Base and behavior |
|---|---|
| [H4ISP V2](../patches/camera/p107-h4isp-v2.patch) | Applies to `drivers/media/platform/apple/apple-h4isp.c` with preimage Git blob `eff553fc8aa6fbefefdade3a0ca0255f5e692318`. The P107 ISP scales an aspect-ratio-matched sensor crop to the requested output. At 640×480 it uses the full sensor on both cameras. |
| [P107 camera device tree](../patches/camera/p107-camera-rotation-v2-dts.patch) | Applies to the original P107 DTB decompiled as sorted DTS. Enables the ISP, camera regulators and sensor configuration, and sets both sensor rotations to 270°. |
| [OmaCam](../patches/camera/p107-omacam-native.patch) | Applies to [OrchardLinux/camera at 06b0e2f](https://github.com/OrchardLinux/camera/tree/06b0e2ffd670c47a6fb5fed355a6d54e6a28ed24). Targets 640×480 preview on systems with up to 512 MiB of RAM and adds explicit video-only FFmpeg output when `OMACAM_AUDIO=0`. The full-resolution photo path is unchanged. |

The kernel build used Orchard recipe `dev-20261220.1207` with ARMv7 source revision `805652adebded8ec3c60df1c3fa4e4498f5b8017`. Build against the configuration and symbol versions of the running kernel. Check the driver preimage with `git hash-object` before applying the patch.

For the device tree, run `dtc -I dtb -O dts -s -o p107.dts ORIGINAL.dtb` on a copy of the original Linux DTB, then apply the DTS patch to `p107.dts` and compile with `dtc -I dts -O dtb -o camera-rotation-v2-p107.dtb p107.dts`. The rebuilt tree matched the previously tested V2 tree after normalization. The rebuilt binary itself was not boot-tested.

For OmaCam, the [OrchardLinux ARMv7h build tools](https://github.com/OrchardLinux/packages/tree/d2794e33eb43a7e6dcc42e5a13aac6a63af2ba64/ci) provided the test container. Build with CMake and Ninja, then run `ctest --test-dir build --output-on-failure`. The tested executable and iPad used Qt 6.12.1. OmaCam uses Qt private headers, so match the target Qt build when compiling.

## Persistent setup tested on the iPad

- The `p107-camera-rotation-v2` boot entry points to the tested V2 DTB and is the default in `/boot/loader/loader.conf`. The original entry and DTB remain available.
- The V2 `apple-h4isp.ko` resides in `/lib/modules/6.12.0-orchard-apple-armv7/updates/`. After `depmod`, `modinfo -F filename apple_h4isp` resolves there. The tested initramfs did not contain this module. The package-owned kernel module remains in place.
- The per-user copy of `org.orchardlinux.camera.desktop` in `~/.local/share/applications/` runs the following command on the tested device. It uses the system FFmpeg directly.

  ```ini
  Exec=/usr/bin/env OMACAM_AUDIO=0 PATH=/usr/bin /home/tablet/.local/lib/omacam-p107/omacam
  ```

To roll back, restore the original default boot entry, remove the module from `updates/`, run `depmod`, and reboot into Linux. Remove the per-user desktop override or restore its previous copy to return to the packaged Kamera launcher. A kernel update requires a matching V2 module.

## Hardware validation

Four OmaCam unit tests passed in the ARMv7h container. The ISP log showed the full rear sensor frame (2592×1944) and full front sensor frame (1280×960) scaled to 640×480. After restarting through the existing iOS launcher, SSH showed the V2 module loaded automatically and both camera devices reporting the 640×480 mode and 270° rotation.

A recording made after that restart was 23.27 seconds at 480×640, 15 FPS, H.264, with no audio stream. FFmpeg decoded the entire file without errors. The running OmaCam used `OMACAM_AUDIO=0` and `PATH=/usr/bin`, where FFmpeg belonged to the system package. Autofocus and long-duration recording are outside this validation.

See the separate [H4ISP V3 autofocus experiment](p107-autofocus-v3.md) for rear one-shot autofocus and lens-position measurements.
