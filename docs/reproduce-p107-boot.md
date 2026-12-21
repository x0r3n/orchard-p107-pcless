# Reconstruct the P107 PC-less boot files

**Status:** reconstructed from the December 21, 2026 physical-device work and pinned upstream source. The original boot chain was physically tested. The owner subsequently ran the reconstructed pipeline on the original Mac at revision `2796f8f81568caa905f36cfbd43f9adf18afb8ac`: all five historical SHA-256 values matched, the synthetic test passed, and the Unicorn loader validation passed. See the [owner-supplied validation record](../logs/boot-reproduction-validation.md). A physical boot from newly generated files is a separate, unperformed test.

## Scope and safety

These scripts only create files on the host. They do not connect to an iPad, partition NAND, modify iOS, upload firmware, change NVRAM or install the launcher. Keep the known-working installation and output directory untouched. Never distribute Apple firmware, decrypted firmware or patched bootloader images.

## Inputs

For acquisition on a new Mac, see [boot input acquisition](boot-inputs.md) and the [host setup section](../INSTALL.md#1-prepare-macos). The local Python environment may need to be recreated using setup-macos.sh --prepare after cleanup.

- Original `iPad2,7_8.4.1_12H321_Restore.ipsw`, SHA-256 `5d5506635af7aa15ea47f2731f5dbd8c4ebebe0d71a413f3b866ff58d796fc5a`.
- Orchard published ARMv7 m1n1 Mach-O, 716800 bytes, from the tested recipe `dev-20261220.1207`. The original cache path ends in `components/m1n1-armv7-published/8194e3c668f547755f7bdae16fb6da0d601e7f959b0aa769cedd0d3a4bdb8224/m1n1-armv7.macho`. The cache directory identifier is not asserted to be the Mach-O SHA-256.
- Project Cascadia checkout at `c1d3d4aae635e32c35f2f49ba082221b40ee914a`. The builder imports the pinned upstream patcher and IMG3/LZSS tools without editing them.
- Legacy iOS Kit's locally available `iBoot32Patcher` from the tested Mac.
- Decrypted local P107 `iBEC.raw` and `DeviceTree.raw` from the same IPSW, or the matching firmware IVs and keys in an explicit local JSON file.
- Python 3.10+ and Git. The optional decrypt path needs pycryptodome; the emulator test needs unicorn. On the original Mac, use the existing `~/orchard-pcless/p107/.venv/bin/python`.

## Original Mac: reproduce without touching the working installation

Run from the root of this repository:

```sh
WORK="$HOME/orchard-pcless/p107"
PY="$WORK/.venv/bin/python"
OUT="$WORK/repro-$(date +%Y%m%d-%H%M%S)"

"$PY" scripts/validate-p107-boot.py --self-test
"$PY" scripts/build-p107-boot.py --out "$OUT" &&
"$PY" scripts/validate-p107-boot.py --out "$OUT"
```

Defaults match the owner's recorded directories. For other layouts, run the builder with `--help` and specify `--ipsw`, `--m1n1`, `--cascadia`, `--patcher`, and `--decrypted`. The validation script also accepts `--cascadia`. A pre-existing output directory is refused.

### Recreate decrypted inputs from the IPSW (optional)

The default mode reuses the already-decrypted input files, not the previously patched bootloader. To start from the encrypted IPSW, provide a local JSON file containing the matching IV and key (hex strings) for each IMG3 input. Use the P107/iOS 8.4.1 entries from the same pinned Orchard boot recipe; do not use keys for P105 or another firmware build. No key material is committed here.

```json
{
  "iBEC": {"iv": "<32 hex characters>", "key": "<matching AES key in hex>"},
  "DeviceTree": {"iv": "<32 hex characters>", "key": "<matching AES key in hex>"}
}
```

Save it outside the repository as a private local file, e.g. `p107-keys.json`, with mode 600. Use the correct values rather than the placeholders.

```sh
"$PY" scripts/build-p107-boot.py --keys-json "$WORK/p107-keys.json" --out "$OUT"
```

This invokes the upstream IMG3 DATA parser and AES-CBC decryption, then uses the same generation pipeline. The firmware/keys themselves remain local. The optional decryption mode has not yet been exercised in this reconstructed script.

## Generation steps

1. Verify the complete IPSW SHA-256 and pinned Cascadia revision, including absence of modifications to the imported upstream scripts.
2. Validate P107/iBoot-2261.30.37 identity and the matching Apple device tree.
3. Reconstruct the temporary P107 board mapping from Cascadia's P105 layout. The upstream patch function checks original instruction bytes, string anchors, the boot-command table, literal references and call targets.
4. Extend the existing ARMv7 Mach-O's empty `__LAST` segment by exactly 4096 bytes, containing `autoboot=1\n` and zero padding. Do not wrap the Mach-O in another Mach-O. Generate the literal LZSS/Adler-32 container with upstream tools.
5. Produce plaintext IMG3 device tree, zero-page ramdisk and kernelcache using templates from the P107 IPSW. Check IMG3 identity, DATA, size limits and absence of KBAG.
6. Run the local iBoot32Patcher with the recorded RSA/debug and boot-argument flags; generate the normal iBEC and five diagnostic variants through the checked upstream upgrade patcher. The tested patcher returns 1 after writing a candidate; the script accepts that candidate only subject to subsequent validation and golden hash checks.
7. Record candidate output hashes, input m1n1/patcher hashes and historical comparisons in `build-manifest.json`. Exit nonzero on any historical mismatch.

Output includes `iBEC.p107.pcless.raw`, `iBEC.p107.stop-kernelcache.raw`, `iBEC.p107.stay.raw`, `iBEC.p107.stop-{mount,devicetree,ramdisk}.raw`, `m1n1-autoboot.macho`, `ios-boot/{devicetree,ramdisk,kernelcache}` and local raw/intermediate files. None should be committed.

## Historical acceptance hashes

| File | Expected SHA-256 |
| --- | --- |
| iBEC.p107.pcless.raw | `29dbf45ebbd4615058791f3ead61e0e5fb91407d4f1587f9dbbec63ee487eb05` |
| iBEC.p107.stop-kernelcache.raw | `a9c7ba66a1479f396d11060684f42d07e111df287d1f2e4de251bfb362b6856e` |
| ios-boot/devicetree | `3993304e0226980b879389481ce779746a50a4c2c89dd170655c834a2ca0376d` |
| ios-boot/ramdisk | `22459577003a9dbd6e92c132371e321098044e711b507709ad09b09176008dd8` |
| ios-boot/kernelcache | `c045bd5bf1130dc9d5c9a175ed5b691abccc713d6425c5d727c282d593fe0933` |

These are the values recorded from the working build and matched by the reconstructed generator and validator in the owner's successful run. The four other diagnostic variants are generated for bring-up but lack recorded historical SHA-256 baselines.

The local kloader is a separate input for the launcher, not generated by these scripts. Its recorded SHA-256 is `bec212b4d99a1e3b9fa4add663fa884a2435045d1e47051415f4e26e197f8132`.

## Validate

The synthetic test requires no IPSW. It checks the Mach-O segment update, exact autoboot bytes, and rejection of invalid input. The full validator rechecks all five historical SHA-256 values, compares the actual kernelcache payload with the generated m1n1, and exercises the original iBEC LZSS, Adler-32, Mach-O check and segment-loader routines through the pinned upstream Unicorn test harness. It checks the observed entry `0x80002000`, base `0x80000000`, top `0x800e0000`, all file-backed segment bytes and the autoboot page at `0x800df000`.

Success markers observed in the owner's reconstructed pipeline run:

```text
P107 BOOT BUILD: HASH MATCH (5/5); run validate-p107-boot.py next
iBEC LZSS / Adler-32 / Mach-O: PASS
M1N1 AUTOBOOT LOAD TEST: PASS
P107 VALIDATION: PASS (hashes + emulated loader; NOT a physical boot test)
```

On mismatch, stop. Keep the existing boot files intact; compare the candidate's manifest and patcher output against the original build rather than weakening checks or changing the historical hashes. Emulation does not exercise the entire iBEC hardware boot sequence. If all five hashes match, the two iBEC files and three IMG3 files are byte-identical to their previously recorded versions for practical purposes; there is no need to overwrite a working device just to establish that equality.

## Source and attribution

This is a new reconstruction, not recovered original source. See [patch provenance](../patches/README.md) and [NOTICE](../NOTICE.md). References: [Project Cascadia pinned source](https://github.com/rzxvx/Project-Cascadia/tree/c1d3d4aae635e32c35f2f49ba082221b40ee914a/devices/a5), [Orchard ARMv7 m1n1 packing code](https://github.com/OrchardLinux/tools/blob/aa1c3e87a915/crates/formats/src/m1n1.rs).
