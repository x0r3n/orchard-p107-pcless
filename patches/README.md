# Pending upstream patch export

The exact local boot-generation changes are not available in this repository snapshot. The tested adaptation is documented in `../docs/pcless-boot.md`. Export and review any actual local source changes from the pinned Cascadia and Orchard tools checkouts before submitting upstream. Do not publish firmware binaries or decrypted/patched Apple files. A temporary Python board mapping used during testing is not itself a finished upstream patch.

## Local evidence export (2026-12-21)

The owner's uploaded collection recorded the exact [Cascadia revision](local/cascadia-revision.txt) and [Orchard tools revision](local/orchard-tools-revision.txt). Both HEADs matched their pinned baselines; the collector exported zero tracked text diffs from either checkout and no eligible untracked or local work source files. This is consistent with the earlier interactive-only adaptation, but it does not prove that no changes exist elsewhere on the Mac. No original boot patch has been recovered from this archive. See the [collection manifest](../logs/local/MANIFEST.md). Reconstructed patches must be identified as such and separately validated against the tested boot artifacts.
