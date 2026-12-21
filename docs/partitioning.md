# P107 NAND partitioning: preserve iOS

**High-risk manual operation.** This guide reconstructs the tested owner's workflow and adapts the upstream [nyansatan partitioning guide](https://nyansatan.github.io/dualboot/partitioning.html) to an Orchard install. It is not newly tested on fresh hardware. Partitioning can render iOS unbootable or cause permanent loss of data. Do not automate writes to the partition table, and do not proceed without a verified complete backup and a recovery plan. The owner's historical partial NAND image was not a complete backup.

## 1. Inventory, backup and HFS shrink

Confirm P107 / iPad2,7 / iOS 9.3.6, active jailbreak and root SSH. Install the trusted [dualbootstuff package](https://nyansatan.github.io/apt/depictions/dualbootstuff.html) (the original used 1.0.7a) from its author's [repository](https://nyansatan.github.io/apt/). Verify source and package before installing; never install an arbitrary repackaged binary. This provides hfs_resize and the iOS-modified gptfdisk. A normal macOS/Linux GPT editor is not a substitute.

On iOS root SSH, record the output privately:

```sh
sysctl -n hw.machine
sysctl -n kern.osversion
df -k / /private/var
mount
ls -l /dev/disk0s1*
gptfdisk /dev/rdisk0s1
```

At the interactive prompt: p (table), i then 1 (System), i then 2 (Data), q (exit without saving). Record logical sector size, first/last usable sectors, disk GUID, partition names, type codes, start/end sectors, unique GUIDs and attribute bits. On this platform /dev/disk0s1 is the GPT exposed by LwVM; use the raw view /dev/rdisk0s1. **Never edit /dev/rdisk0 directly or assume a physical NAND dump is interchangeable with this logical view.**

Original 16 GB example, before the Linux split: 4096-byte logical sectors, System p1 AF00 at sectors 6–557022, Data p2 AF00 starting at 557023. Data had attribute bits 48 and 49. These observations are not constants for another device; compare its real table. If it has an unexpected layout, pre-existing Linux partitions, other sector size or insufficient space, stop and review rather than copying the example.

A complete backup must include user data, and for partition-level recovery the relevant original metadata and data captured by a verified device-appropriate method; verify completeness and recoverability before writing. Do not publish these files. Keep the device charged and connected, and close apps. Check that the intended smaller filesystem will still have adequate free space for iOS. The original device used about 1.2 GiB of Data and shrank to 3 GiB. If your Data usage does not fit with comfortable headroom, choose a larger target or do not split.

**Only after those checks**, for a device whose Data can safely fit in 3 GiB:

```sh
hfs_resize /private/var 3221225472
df -k /private/var
```

This shrinks the HFS+ filesystem, not the GPT partition. Confirm the utility completed and record the actual resulting size (it may adjust for alignment). If it fails, do not edit the partition table. Keep the actual HFS size in bytes for the next step.

## 2. Calculate boundaries from this device

For an exactly sector-aligned resized filesystem:

```text
data_sectors = actual_resized_filesystem_bytes / logical_sector_bytes
data_end = original_data_start + data_sectors - 1
linux_start = data_end + 1
```

GPT end sectors are inclusive. If actual filesystem size is not sector aligned, the partition must cover the entire filesystem (round the sector count up, never down). Never truncate it. In the original example: 3221225472 / 4096 = 786432 sectors; start 557023 gives end 1343454, Linux starts 1343455. Verify the proposed Linux area fits through the actual last usable sector without overlapping iOS or GPT/LwVM metadata. The original usable Linux area was about 10.4 GB decimal, including room for the eventual 512 MiB boot partition. Confirm it meets the exact Orchard distribution minimum; a smaller iPad or fuller Data volume may not.

## 3. Interactive GPT edit (no blind command paste)

Reopen gptfdisk /dev/rdisk0s1. The following is the historical approach, adapted from the upstream interactive guide. Check the prompts of your specific gptfdisk build, not just the command letters. If the tool cannot make or verify any requested change, quit without writing.

- Print the table again. Leave partition 1 unchanged. Delete only entry 2 in the in-memory editor, then recreate entry 2 with exactly the original start, the calculated inclusive end, the original type (AF00 on the tested device) and name Data. Do not format it.
- In expert mode (x), restore the original unique GUID (c then partition 2) and exact attributes (a then partition 2). Bits 48/49 were set on the original device; do not blindly set them on another unit. Attribute operations may toggle existing bits, so inspect the resulting mask.
- If the table is limited to two entries, use the tool's supported table-resize operation (expert s) to allow four entries; check the resulting usable range. Return to the basic menu (m).
- Create entry 3 in the verified free region, using the calculated start and actual last usable sector, type 8300, name Linux. Let the tool create a fresh unique GUID for it. Do not name it System or Data. Leave entry 4 unused; the tested Orchard installer created the FAT boot entry from this Linux area.
- Print the proposed table (p), inspect entries (i), and run the tool's verification command (v) if supported. Check the disk GUID and System entry are unchanged, Data keeps its original start/type/name/unique GUID/flags and contains the resized HFS volume, the Linux region does not overlap anything, and there is room for p4. If any check fails, q exits without committing the GPT (it does not undo the prior HFS shrink).

Only commit (w, then confirm) after a separate review of the proposed table and backup. Then sync, inspect the published device nodes and re-read the table; do not proceed if there is any inconsistency. Reboot normally to iOS and verify its Data volume, jailbreak activation and SSH. This is a mandatory checkpoint before the Orchard NAND install.

## 4. Expected result

Original final layout after the Orchard install (not a template to write):

| Node | Purpose | Approximate size |
| --- | --- | --- |
| p1 | iOS System HFS+ | 2.1 GiB |
| p2 | iOS Data HFS+ | 3.0 GiB |
| p3 | Linux ext4 | 9.1 GiB |
| p4 | FAT boot | 512 MiB |

Original iOS GPT entry 3 ended at 3739653; p4 used 3739654–3870725. These are historical examples only. Do not restore original GUIDs from another device. Use the actual BLS root PARTUUID generated for the new installation.

Continue with [INSTALL.md](../INSTALL.md#4-host-assisted-orchard-installation) using --no-split. Review Orchard's erase plan and stop if it includes iOS. The standard APFS resize workflow for newer iPhones is not the tested A5 HFS+/LwVM procedure.
