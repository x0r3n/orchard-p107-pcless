# Host preparation, deployment, validation and evidence

## Fresh-device installation helpers

Follow [INSTALL.md](../INSTALL.md) in order. New helpers (not yet run end-to-end on hardware):

- [setup-macos.sh](setup-macos.sh): default read-only host tool check; explicit --prepare creates pinned source checkouts and a local venv, --fetch-ipsw downloads and verifies the historical IPSW. No global installation or device access.
- [fetch-p107-m1n1.py](fetch-p107-m1n1.py): historical release asset acquisition with source-key, release checksum and exact size verification; real download still untested, golden output validation mandatory.
- [prepare-p107-keys.py](prepare-p107-keys.py): extract matching IMG3 IV/key pairs from a local schema-1 P107 Orchard recipe into a new private file outside this repo; optional real-firmware decryption remains untested.
- [deploy-p107-boot.sh](deploy-p107-boot.sh): --check OUT KLOADER is a local six-hash gate. --apply requires the verified local USB SSH session, confirms exact iOS identity/partition-node presence, refuses existing files, requires explicit confirmation, stages and reads back files. No partition writes, automatic boot or rollback.
- [verify-device.sh](verify-device.sh): run with sudo on the installed Linux device; checks core layout, prints other observations for manual review (may activate the normal /boot automount).

Use bash or sh explicitly as shown in the installation guide. Keep the known-good output and device backup private. No automatic NAND partitioning is provided.

## Local evidence and publishing

The root README and docs are ready for owner review. The owner has supplied a local evidence archive; the collected logs and revision records are now included under `logs/local/` and `patches/local/`. No original boot-generation scripts were found in that archive. Review and sanitize any additional files before adding them. Do not copy entire working directories, firmware, or archives into the repository. See NOTICE.md for the licensing gate before public release.

## Collect the original local evidence

Run [collect-local-evidence.py](collect-local-evidence.py) on the Mac that performed the installation:

```sh
python3 scripts/collect-local-evidence.py
```

The collector reads the known Orchard install/launch logs, the extracted hardware report, and relevant text changes relative to the pinned Cascadia and Orchard tools revisions. It also checks the local P107 work directory for source files, excluding firmware and build outputs. It does not collect shell history, access the device, modify source checkouts, or upload anything.

It creates a review directory and ZIP in `~/Downloads`. Inspect the manifest for missing inputs and review every file before sharing. Log redaction is best-effort; do not treat it as a complete privacy audit. Original patch files may not exist if the adaptation was executed only through interactive scripts. Do not label reconstructed patches as the original tested source.

After owner review, the selected files can be committed under `logs/local/` and `patches/local/` with the collection manifest. Do not commit the ZIP itself.

## Reconstructed P107 boot generation

- [build-p107-boot.py](build-p107-boot.py): host-only candidate generation, fail-closed historical SHA-256 comparison.
- [validate-p107-boot.py](validate-p107-boot.py): synthetic self-test and independent golden-hash/Unicorn validation.

See the [reproduction guide](../docs/reproduce-p107-boot.md) for all inputs and commands. The owner successfully ran the reconstruction on the original Mac: five of five historical hashes matched and the synthetic and Unicorn tests passed. See the [validation record](../logs/boot-reproduction-validation.md). Optional decryption and a fresh-machine setup remain untested. No new firmware is distributed.
