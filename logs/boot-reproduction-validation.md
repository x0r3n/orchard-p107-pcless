# P107 boot reproduction validation

Date: 2026-12-21, approximately 04:49 local time (Europe/Budapest).
Host: owner's Apple Silicon Mac. Tested repository revision: `2796f8f81568caa905f36cfbd43f9adf18afb8ac`.

Source: owner-supplied terminal transcript of the build and validation commands. This record preserves the relevant output excerpts; it is not the full raw log or an independently executed test.

## Commands

```sh
export WORK="$HOME/orchard-pcless/p107"
export PY="$WORK/.venv/bin/python"
export OUT="$WORK/repro-$(date +%Y%m%d-%H%M%S)"
"$PY" scripts/build-p107-boot.py --out "$OUT" &&
"$PY" scripts/validate-p107-boot.py --out "$OUT"
```

## Observed results

```text
PASS iBEC.p107.pcless.raw 29dbf45ebbd4615058791f3ead61e0e5fb91407d4f1587f9dbbec63ee487eb05
PASS iBEC.p107.stop-kernelcache.raw a9c7ba66a1479f396d11060684f42d07e111df287d1f2e4de251bfb362b6856e
PASS ios-boot/devicetree 3993304e0226980b879389481ce779746a50a4c2c89dd170655c834a2ca0376d
PASS ios-boot/ramdisk 22459577003a9dbd6e92c132371e321098044e711b507709ad09b09176008dd8
PASS ios-boot/kernelcache c045bd5bf1130dc9d5c9a175ed5b691abccc713d6425c5d727c282d593fe0933
P107 BOOT BUILD: HASH MATCH (5/5); run validate-p107-boot.py next
SYNTHETIC MACH-O TEST: PASS
SHA256 PASS iBEC.p107.pcless.raw
SHA256 PASS iBEC.p107.stop-kernelcache.raw
SHA256 PASS ios-boot/devicetree
SHA256 PASS ios-boot/ramdisk
SHA256 PASS ios-boot/kernelcache
iBEC LZSS / Adler-32 / Mach-O: PASS
iBEC segment loader returned 1; entry=0x80002000 base=0x80000000 top=0x800e0000
M1N1 AUTOBOOT LOAD TEST: PASS
P107 VALIDATION: PASS (hashes + emulated loader; NOT a physical boot test)
```

## Interpretation and limitations

All five historical SHA-256 values match, including the normal bootloader and all three IMG3 files used by the earlier successful physical-device boot. The synthetic and Unicorn tests also passed. This establishes byte-equivalent reproduction against the recorded baseline on the owner's Mac with its original inputs. The reconstructed script is not the recovered original interactive source.

The tested path used previously decrypted firmware inputs. Optional JSON-key decryption, a fresh machine setup, and the four other diagnostic iBEC variants' historical byte equivalence remain unverified. No new firmware was installed on the iPad, and the new artifacts were not physically booted. The earlier physical boot and GPU results are separate evidence. The full local manifest was not supplied with this transcript. No proprietary firmware binaries are distributed.
