# Obtain the original boot-generation inputs

The repository deliberately excludes Apple firmware, decrypted firmware, patched iBEC, keys, compiled packages and disk images. The original Mac retained these privately. Starting on a new Mac requires acquisition and verification of external inputs. Exact historic asset availability is not guaranteed.

## Apple IPSW

The P107 boot recipe in [the verified historical Orchard recipe](https://github.com/OrchardLinux/orchard/blob/dev-20261220.1207/devices/p107/boot.json) identifies iOS 8.4.1 build 12H321 for iPad2,7:

- File: iPad2,7_8.4.1_12H321_Restore.ipsw
- Size: 1548477911 bytes
- SHA-256: 5d5506635af7aa15ea47f2731f5dbd8c4ebebe0d71a413f3b866ff58d796fc5a

The official Apple URL is recorded in [setup-macos.sh](../scripts/setup-macos.sh). From this repo, bash scripts/setup-macos.sh --fetch-ipsw downloads it into the local WORK/firmware directory and refuses a mismatch. Do not restore this IPSW to the working iOS 9.3.6 device; it is an extraction input only.

## Orchard m1n1

The original run used the published generic ARMv7 Mach-O, 716800 bytes, from the historical Orchard dev recipe dev-20261220.1207. It was cached at:

```text
~/Library/Caches/orchard/components/m1n1-armv7-published/
8194e3c668f547755f7bdae16fb6da0d601e7f959b0aa769cedd0d3a4bdb8224/
m1n1-armv7.macho
```

(The line breaks above are for display.) This directory identifier is the recipe/source key, not the payload SHA-256. Prefer the preserved original file if available. Otherwise, after the historical host-assisted Orchard boot/install, inspect that exact cache path and its published.json (if present). The [pinned Orchard source](https://github.com/OrchardLinux/tools/blob/aa1c3e87a9154838ce8e680f529e44d1c6f6c558/crates/build/src/published.rs) describes the published asset name, source-key check, asset checksum and cached publication record. [Historical Orchard release](https://github.com/OrchardLinux/orchard/releases/tag/dev-20261220.1207) is the recorded recipe tag, not necessarily the asset's publication tag. Use the actual publication record/checksum to obtain that asset; do not assume any current m1n1 file is equivalent.

If the local candidate is absent, the new [fetch-p107-m1n1.py](../scripts/fetch-p107-m1n1.py) implements the pinned upstream publication checks for the historical tag: retrieve SHA256SUMS and component-keys.json, verify the key document's checksum, require the exact historical source key and listed asset, then require 716800 bytes and the published asset checksum. Run from the repository root:

```sh
"$WORK/.venv/bin/python" scripts/fetch-p107-m1n1.py "$WORK/firmware/m1n1-armv7.macho"
```

If a verified original publication record identifies a different dev tag, pass it with --tag; the source key must still match. The real release-asset download could not be exercised in the validation environment. Do not equate release-supplied checksums with independently pinned historical payload hashes; the builder and validator's five golden hashes remain mandatory.

Copy any separately acquired verified candidate into "$WORK/firmware/m1n1-armv7.macho" without overwriting an existing known-good file. Record its own SHA-256 locally. The builder checks structure and the final kernelcache hash; the complete validator must pass. If the original asset cannot be found, stop exact reproduction instead of changing historical hashes. Acquisition on a fresh machine remains untested.

## Local decrypted iBEC and Apple device tree

Prefer previously decrypted local iBEC.raw and DeviceTree.raw in "$WORK/decrypted". They are inputs to the builder, not the already patched iBEC. If unavailable, obtain the P107 boot.json from the original Orchard recipe checkout or cached release, rather than selecting keys for another device. The owner previously used the recipe cache at "$HOME/Library/Caches/orchard/recipes/dev-20261220.1207". Locate devices/p107/boot.json within it. The historical tag's boot.json was retrieved and inspected: schema 1, device iPad2,7, the expected IPSW and IMG3 member/key fields, Git blob SHA `61cde7612fae7ca27b35e5be21f0785fe349a5d7`. If the cache is gone, fetch exactly that file to a private local path and verify its Git blob hash:

```sh
(
    set -eu
    umask 077
    tmp=$(mktemp "$WORK/.p107-recipe.XXXXXXXX")
    trap 'rm -f "$tmp"' EXIT
    curl -fsSL --proto '=https' --proto-redir '=https' \
        https://raw.githubusercontent.com/OrchardLinux/orchard/dev-20261220.1207/devices/p107/boot.json -o "$tmp"
    test "$(git hash-object "$tmp")" = 61cde7612fae7ca27b35e5be21f0785fe349a5d7
    ln "$tmp" "$WORK/p107-boot-recipe.json"
)
```

Use the existing file only after checking its blob hash; the command will not overwrite it. The upstream recipe contains keys; keep the local copy outside this repository.

The new helper [prepare-p107-keys.py](../scripts/prepare-p107-keys.py) checks the selected IPSW build/hash and exact IMG3 member paths, extracts IV/key pairs locally from the Orchard boot-recipe schema and creates a new mode-0600 JSON file without printing its contents. It does not retrieve the recipe or perform decryption.

```sh
export PY="$WORK/.venv/bin/python"
RECIPE="$WORK/p107-boot-recipe.json"  # or the verified historical cached boot.json
"$PY" scripts/prepare-p107-keys.py "$RECIPE" "$WORK/p107-keys.json"
OUT="$WORK/repro-$(date +%Y%m%d-%H%M%S)"
"$PY" scripts/build-p107-boot.py --keys-json "$WORK/p107-keys.json" \
    --cascadia "$CASCADIA" --patcher "$PATCHER" --out "$OUT" &&
"$PY" scripts/validate-p107-boot.py --cascadia "$CASCADIA" --out "$OUT"
```

The optional AES decryption path has not yet been tested on real firmware in the reconstructed pipeline. Treat generated candidates as untrusted until all golden checks and the emulator pass. The pinned Cascadia checkout also has img3decrypt.py for manual local extraction; follow its actual --help rather than guessing arguments. Do not commit keys or decrypted output.

## Legacy iOS Kit tools and Python

See [INSTALL.md](../INSTALL.md#1-prepare-macos) and [reproduction guide](reproduce-p107-boot.md). Record the Legacy iOS Kit source/release and iBoot32Patcher SHA locally. The original kloader hash is known; the exact original Legacy iOS Kit revision and standalone patcher hash have not been recovered in the public evidence. Preserve the original binaries if still available. No substitute binary is accepted by the deployment helper unless all six historical hashes match.

The setup helper creates a Python venv with pycryptodome, capstone and unicorn; exact package versions from the original environment are not in the repository. Record pip freeze after setup. Do not confuse the pinned source revisions with a fully pinned host dependency lock.
