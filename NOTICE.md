# Attribution and licensing review

Independent local integration and validation, not an official release of the referenced projects.

Project Cascadia: https://github.com/rzxvx/Project-Cascadia (reference commit c1d3d4aae635e32c35f2f49ba082221b40ee914a). Cascadia is GPL-2.0; the launcher build reads its local ARMv7 linker stubs. Those stubs are not included here.

Orchard Linux: https://github.com/OrchardLinux/orchard and https://github.com/OrchardLinux/tools (tools aa1c3e87a915). Orchard has component-specific licenses and upstream notices. No Orchard binaries or sources are bundled here.

Legacy iOS Kit and Asahi Linux m1n1 are external dependencies. Apple firmware must be obtained and prepared locally. No Apple firmware, modified firmware, compiled binaries, disk images or private keys are supplied.

The owner has selected GNU General Public License version 2 only (SPDX: GPL-2.0-only) for the original project contributions, including original documentation and launcher source code, to the extent the owner holds rights in those contributions. See LICENSE. Copyright (where applicable) 2026 x0r3n.

Third-party material, including any adapted code, remains subject to its applicable original license and copyright notices. This choice does not relicense upstream components, external dependencies, Apple firmware or proprietary SDK materials. Future patch contributions must preserve applicable upstream terms. Review source provenance and dependency-specific terms before public distribution, particularly for any bundled binaries or third-party code. No independent legal or complete source-provenance audit has been performed.

The H4ISP driver patch targets a GPL-2.0-only kernel source file. The OmaCam patch contains context from [OrchardLinux/camera](https://github.com/OrchardLinux/camera). Its [upstream MIT notice](patches/camera/OMACAM-UPSTREAM-LICENSE) is included alongside the patch.
