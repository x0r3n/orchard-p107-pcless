# Validation checklist

## Offline installation-helper checks

From the repository root, run `python3 tests/test-install-helpers.py`. The new helper suite passed seven tests in the Linux validation container on 2026-12-21: shell syntax (including remote deploy body), synthetic private key extraction and no-overwrite, invalid recipe/keys rejection, repository output refusal, invalid deployment hash stops before SSH/SCP, m1n1 publication checksum/source-key checks and macOS guard. This is not a real firmware download, macOS setup, SSH deployment or physical-device test. See [validation record](../logs/install-helper-validation.md).

Completed on one physical P107: NAND install, root persistence, iOS reboot, native launcher build/install, root and mobile helper checks (exit 0), launcher boot, both CPU and GPU cores initialized, fresh GPU probe, touch, Wi-Fi, USB networking.

For maintainers, useful read-only evidence commands on the running Linux system:

```sh
uname -a
lscpu
free -h
lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINTS
findmnt /
findmnt /boot
sudo journalctl -b --no-pager | grep -Ei 'GPU-PROBE|GPU desktop|renderer=|llvmpipe|softpipe|swrast|EGL'
sudo dmesg | grep -Ei 'apple-sgx|gpu|microkernel|drm'
ls -l /dev/dri
systemctl --failed
```

To repeat the fresh probe, rename the user GPU probe cache at `~/.cache/omarchy-a/gpu-probe.cache`, then reboot and launch Linux again. Inspect the new boot log for a non-cached PASS. Do not equate the probe duration with FPS. No automated GPU performance tests or benchmarking are claimed here.

## Host-side boot reproduction

On 2026-12-21, the owner ran the reconstructed boot generator and validator at revision `2796f8f` on the original Mac. All five historical SHA-256 checks, the synthetic Mach-O test, and the Unicorn iBEC loader test passed. See the [validation record](../logs/boot-reproduction-validation.md). This is separate from the earlier physical boot test.

## Wi-Fi suspend/resume regression

The owner reproduced BCM4334 authorization loss after s2idle wake, confirmed manual recovery and then reported three successful consecutive suspend/resume cycles with the targeted udev rule. See [diagnostics and workaround](../docs/wifi-suspend-resume.md). These are owner-reported cycle results, not an automated suite or a complete power-management validation.
