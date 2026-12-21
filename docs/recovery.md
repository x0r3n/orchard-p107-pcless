# P107 recovery and rollback

Read before partitioning or deploying boot files. This is a failure-triage runbook, not a guarantee of data recovery. No complete NAND backup or restore was tested by the original owner. Keep a verified independent backup before beginning.

## Identify the failing stage

| Observation | First action |
| --- | --- |
| iOS boots but launcher check fails | Keep iOS running; inspect model/build, permissions and hashes. |
| kloader handoff fails or enters recovery | Do not overwrite boot files; try normal iOS reboot or the recovery path below. |
| Installer reports written/checked, then ready timeout | Inspect install log; try kDFU plus the existing BLS entry, not an immediate reinstall. |
| Host-assisted Linux boots but standalone boot fails | Isolate the iBEC/m1n1 path; preserve the working NAND install. |
| Linux boots but Wi-Fi disappears after wake | Use [Wi-Fi diagnostics](wifi-suspend-resume.md); no bootloader changes needed. |
| iOS fails after GPT change or NAND I/O errors appear | Stop all writes. Preserve logs and backup. Device-specific recovery is required. |

## Recovery mode and host-assisted boot

The original device could return from diagnostic iBEC recovery using irecovery -c reboot after confirming it was in recovery, not BootROM DFU. With only the intended iPad connected, inspect irecovery -q first. If recovery keeps returning, consult the [pinned Orchard DFU/recovery docs](https://github.com/OrchardLinux/tools/blob/aa1c3e87a9154838ce8e680f529e44d1c6f6c558/docs/install.md#dfu-mode). Do not change NVRAM or flash NOR blindly. A normal hardware restart may be needed. No automatic recovery command is embedded in the deployment script.

When iOS starts, activate the existing jailbreak and verify SSH. If Linux is already installed on NAND, use the original Legacy iOS Kit kDFU route and Orchard launch --boot ibss --no-kloader --list, then launch the actual entry from the existing proxy. See [NAND installation record](nand-installation.md).

## Partial fresh deployment

The new deployment helper refuses existing destination files and retains its private stage directory. It does not automatically roll back partially written files. Record the stage path printed by the script. Reconnect to the same verified iOS host, inspect /private/var/root/orchard-pcless and /devicetree, /ramdisk, /kernelcache, and compare them with local known-good SHA-256 values by SSH read-back. If the helper failed after creating any destinations, do not rerun with force or remove unrelated files.

For a fresh deployment only, after proving each affected path was absent before deployment and belongs to this project, move those newly created files into a private quarantine directory (or remove them after confirming local copies). Never touch /System/Library/Caches/com.apple.kernelcaches/kernelcache or other original iOS files. The stage directory may be removed manually after checking its exact path and keeping the host copy. Inspect free space and filesystem health. Then repeat the fresh deployment only once the destination paths are clear. A power loss or partial write may require additional device-specific recovery.

## Remove the launcher without changing partitions

From bootable jailbroken iOS root SSH:

```sh
dpkg -r local.p107.omarchy.launcher
```

This removes the launcher/helper but not standalone boot payloads or Linux partitions. The iOS app's diagnostic option invokes the stop-kernelcache variant; its button was not independently tested. Prefer the host-assisted path for diagnosis.

## Remove the Wi-Fi workaround

```sh
sudo rm /etc/udev/rules.d/99-p107-wifi-recovery.rules
sudo udevadm control --reload-rules
```

Run on Linux only. This restores the original udev policy but the known resume problem can recur.

## Full rollback of the NAND split

No tested automatic reverse-partitioning or complete NAND restore exists in this project. A restore may erase all user data and Linux, change iOS version or involve device-specific signing and activation limitations. Consult the [official Legacy iOS Kit documentation](https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Restore-Downgrade) for the actual unit before attempting it. Do not simply delete p3/p4 and enlarge Data or restore another device's NAND/GPT. Preserve the original System/Data metadata and use a qualified device-specific procedure. A partial NAND file cannot establish full recoverability.

## Keep a private local recovery set

- Verified backup and private device partition inventory.
- Original Apple IPSW, exact published m1n1, decrypted local inputs, verified boot output and manifest, original kloader and patcher.
- Launcher package and source revision; upstream releases, host versions and dependency records.
- Sanitized install and validation logs.

The public repo is a recipe and evidence set, not a backup of the iPad. No proprietary firmware or personal device files belong in it.
