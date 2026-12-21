# NAND installation record

This is a record of the successful test, not a general partitioning guide. For a new device see the [checkpoint-based install guide](../INSTALL.md) and [manual partitioning guide](partitioning.md). Back up before touching the partition table. The owner retained iOS 9.3.6 and resized its Data volume to about 3 GiB using dualbootstuff 1.0.7a. The remaining space was assigned to Linux. Exact operations depend on the device's existing layout. Do not copy another device's GPT or UUIDs.

Jailbreak-assisted kDFU through Legacy iOS Kit worked; the initial BootROM DFU path did not. The installer used Orchard CLI 0.4.38 and development recipes dev-20261220.1207:

```sh
orchard install omarchy-a --boot ibss --no-kloader --no-split --ssh --channel stable --orchard dev --log "$HOME/orchard-disks/install-nand-p107.log"
```

Approximately 3509.6 MB were written. Initial automatic boot timed out with a black screen. After returning to iOS and entering kDFU again, the installed entry was found with:

```sh
orchard launch --boot ibss --no-kloader --list
```

The proxy was left running and the installed entry launched using `orchard launch --from-proxy --entry <entry-id>` (replace with the entry returned by the listing). The graphical desktop then booted successfully.

| Device node | Purpose | Approximate size |
|---|---|---|
| /dev/applesftl0p1 | iOS System | 2.1 GiB |
| /dev/applesftl0p2 | iOS Data | 3.0 GiB |
| /dev/applesftl0p3 | Linux ext4 | 9.1 GiB |
| /dev/applesftl0p4 | FAT boot | 512 MiB |

Root mounted read-write on p3; p4 held the BLS entry, kernel, initramfs and `s5l8942x-p107.dtb`. No NBD backing disk required. LwVM reported 618 Linux-owned writable chunks plus header pages. The inspected logs did not show NAND I/O, EXT4 corruption or ECC errors. iOS remained bootable. These observations are not a guarantee of long-term NAND safety.
