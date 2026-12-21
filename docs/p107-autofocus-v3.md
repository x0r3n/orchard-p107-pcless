# P107 H4ISP V3 rear autofocus

The [V3 experiment](../patches/camera/p107-h4isp-v3-autofocus.patch) applies on top of the [V2 camera patch](p107-camera.md). It was built against the same `6.12.0-orchard-apple-armv7` configuration and tested on the P107 rear OV5690. It preserves the V2 crop and scaling behavior.

The module parameter `p107_af_test=1` exposes two controls only on the P107 rear camera when its focus regulator is available. While the stream is active, `auto_focus_start` sends the ISP's one-shot request and the read-only, volatile `focus_absolute` control retrieves the firmware's raw lens position. The raw value is a device-specific position code. The current OmaCam build does not trigger autofocus from its interface.

With the rear camera streaming on `/dev/video0`, use the following to read the position and request one-shot autofocus. Read-back requires an active stream.

```sh
v4l2-ctl -d /dev/video0 --get-ctrl=focus_absolute
v4l2-ctl -d /dev/video0 --set-ctrl=auto_focus_start=1
v4l2-ctl -d /dev/video0 --get-ctrl=focus_absolute
```

## Physical-device measurements

The firmware loaded `apple/h4isp-setfile-5690.bin`, and the rear camera streamed 640×480 YUYV from the full 2592×1944 sensor frame. The first test captured 100 frames. The ISP accepted the autofocus request and the unchanged scene's central luma sharpness score went from 4.65 to 4.67.

A second test used near and far targets in the same stream. A high-contrast near target was held roughly 20–30 cm from the rear camera. The iPad stayed still while the near target was removed for the far measurement. In the first two-target run, before position read-back was added, the near sharpness score went from 6.14 to 22.81 and the far score went from 13.33 to 12.31.

The final test included position read-back. Both one-shot requests returned zero at the ISP command level.

| Target | Raw position before → after | Median central luma sharpness before → after | Samples before/after |
|---|---:|---:|---:|
| Near | 0 → 64 | 7.66 → 11.31 | 5 / 5 |
| Far | 64 → 96 | 13.99 → 12.46 | 3 / 3 |

Sharpness is the average absolute luma Laplacian sampled in the central area of the preview, with the median taken over several frames. Compare the before and after values within each scene. The firmware reported lens movement for both targets and the near scene became sharper. Far focus accuracy remains unverified.

## Persistent setup and rollback

The test device uses the V3 module under `/lib/modules/6.12.0-orchard-apple-armv7/updates/apple-h4isp.ko`. The loader uses the existing P107 Camera Rotation V2 entry and device tree. Only the kernel module changed. The package-owned kernel module stays in place. The file `/etc/modprobe.d/90-p107-h4isp-v3.conf` contains:

```text
options apple_h4isp p107_af_test=1
```

The validated V2 module is backed up as `/var/lib/omacam-p107/apple-h4isp-v2.ko`. To roll back, close the camera application, unload `apple_h4isp`, remove the V3 modprobe configuration, copy the V2 backup over the module in `updates/`, run `depmod`, and load `apple_h4isp` again. Both versions need a module built for the matching kernel release. Compiled modules and proprietary firmware are not included.
