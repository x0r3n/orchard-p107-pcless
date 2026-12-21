# Installation helper offline validation

Date: 2026-12-21. The new clean-machine installation guide and helpers were reconstructed from the existing repository, pinned upstream source and the owner's prior physical-device evidence. This is a separate validation from the original Mac's golden-hash/Unicorn boot generation run.

The following files were copied to a Linux validation container. Git blob hashes calculated locally matched the published repository objects exactly:

| File | Git blob SHA |
| --- | --- |
| scripts/setup-macos.sh | 275055deb80732994080cb24f58d49ed215c4301 |
| scripts/prepare-p107-keys.py | 7546a4867f69307fcdfc777a95a615f951057931 |
| scripts/fetch-p107-m1n1.py | cfd71c44d1c55163648e9d0a522f54ec1cb8a2bb |
| scripts/deploy-p107-boot.sh | cf2ee5e070e594dbb8963b2ff801d5bf104954d3 |
| scripts/verify-device.sh | 314b8b7038d7fd5b8976c741e6c5c5ad5bd5b90b |
| tests/test-install-helpers.py | 501a4421272463662506cafb593b5def53004516 |

Python syntax checks for the new Python helpers passed. Reproduce the offline suite from the repository root:

```sh
python3 tests/test-install-helpers.py
```

Actual final test output:

```text
test_deploy_bad_hash_never_contacts_ssh ... ok
test_keys_refuse_repo_path ... ok
test_published_m1n1_checksums_and_source_key ... ok
test_setup_refuses_non_macos ... ok
test_shell_syntax ... ok
test_synthetic_keys_private_and_no_overwrite ... ok
test_wrong_recipe_and_keys_rejected ... ok
Ran 7 tests in 11.404s
OK
```

The test fixtures are synthetic, use no real firmware keys, and stub SSH/SCP for the negative deployment test. The tests do not exercise a successful real deployment, device permissions, live macOS setup, actual release/firmware download, encrypted IPSW decryption, partition writes or another physical boot. The remote shell body passed syntax validation, not hardware execution.

The historical Orchard P107 boot recipe was fetched through the GitHub repository interface at dev-20261220.1207 and inspected; its Git blob SHA is 61cde7612fae7ca27b35e5be21f0785fe349a5d7. The actual archived m1n1 and distribution index assets could not be retrieved in the validation environment; direct container GitHub DNS access failed. The downloader is based on the pinned upstream published-component selection/checksum logic, not on a newly verified asset download.

The old golden SHA-256 values and boot generator/validator were not changed. No physical iPad or owner's Mac was accessed or modified during this documentation and helper work. The next acceptance milestone is a clean host and another eligible device with a verified backup, using the new INSTALL.md checkpoints.
