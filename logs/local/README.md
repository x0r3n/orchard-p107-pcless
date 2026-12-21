# P107 local evidence (2026-12-21)

Imported from the owner's `p107-evidence-zs_8lvfa.zip`, collected on the Mac that performed the installation. These are the collected, automatically redacted files, not unrestricted raw logs or a complete system dump. The [manifest](MANIFEST.md) lists the original collection SHA-256 digests and sizes; its paths are relative to the repository root. The ZIP itself is not committed.

## Evidence

- [Internal NAND installation log](install-nand-p107.log): 3509.6 MB written, verified on-device; initial ready check timed out at 180 seconds.
- [Successful subsequent proxy launch](launch-nand-p107.log).
- [Earlier host-backed disk installation](install-p107.log).
- [Fresh GPU rendering probe](hardware/gpu-rendering.txt): PASS in 1.3 seconds.
- [GPU driver log](hardware/gpu-driver.txt), [NAND driver log](hardware/nand.txt), [root mount](hardware/root.txt), [storage layout](hardware/storage.txt), [package inventory](hardware/packages.txt), and other [hardware diagnostics](hardware/).

The collector's IPv4 redaction also masks some dotted software version strings in the package inventory. For example, the Mesa version is obscured there; the separately recorded version in the hardware report is 1:27.0.0.15-1. The boot mount snapshot shows the systemd automount rather than a mounted FAT filesystem. The iOS System partition is exposed through the scattered LwVM device in the collected Linux storage output. These details should not be mistaken for a missing boot partition or a failed iOS installation.

## Patch provenance

The collection exported no original source diffs. The [revision records](../../patches/local/) and [patch status](../../patches/README.md) document what was actually recovered. No firmware binaries or disk images are included.

The source archive was checked against all 19 manifest entries. The committed evidence files and the manifest were checked against the Git blob hashes calculated from the uploaded archive. Automated redaction is not a guarantee of anonymity; review before making the repository public.
