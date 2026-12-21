# Known issues and untested features

- BootROM DFU attempt failed; jailbreak-assisted kDFU worked.
- Initial automatic boot after NAND installation timed out; proxy launch succeeded.
- Temporary RAM environment had a WPA2 issue with wpa_supplicant 2.11. Installed Omarchy A Wi-Fi worked without the local workaround.
- `orchard-edge` database missing; `omarchy-channel-edge.service` failed. No package database refresh or graphics stack upgrade was performed for benchmarking.
- GPU firmware initially failed to load with error -2, but the microkernel subsequently started and the fresh GPU probe passed.
- FPS, glmark2, dEQP and sustained GPU testing were not performed.
- P107 BCM4334 Wi-Fi loses USB authorization after s2idle resume. A device-specific [udev workaround](wifi-suspend-resume.md) restored connectivity in three consecutive owner-confirmed cycles. Root cause and cold-reboot behavior remain unverified.
- Cellular modem, GPS, Bluetooth, audio, cameras, sensors, charging control, comprehensive power-management testing and USB host were not independently validated.
- The launcher contains a setuid-root helper; other eligible mobile processes may invoke the fixed actions. No independent security audit. Battery threshold is an app UI check, not a helper enforcement mechanism.
- The source bundle is tied to the tested boot-file hashes and iOS build. No generic installer or prebuilt package is included.
- P106/iPad2,6 is untested. One physical P107 device was tested.
