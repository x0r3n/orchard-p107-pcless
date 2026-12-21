# Install Omarchy A on a P107 from scratch

This is a **checkpoint-based reconstruction**, not a one-click installer. The original owner installed Linux on one physical iPad and booted it without a USB cable. The boot generator was later reproduced byte-for-byte against five historical hashes on that Mac. The new end-to-end guide and helpers have not been run on a second iPad or clean macOS installation. Do not equate documented steps with new hardware validation.

## 0. Scope and prerequisites

- Apple iPad mini 1 Global **A1455 / iPad2,7 / P107**, 16 GB NAND, iOS 9.3.6 build 13G37. P105 and P106 are different targets.
- Owner-controlled, activated device; active jailbreak and local root SSH. No Pico is needed with the tested jailbreak-assisted kDFU route. Do not restore or downgrade iOS just to obtain the 8.4.1 boot inputs.
- Apple Silicon Mac, USB cable, enough host storage, reliable power and a verified independent backup of the device. An incomplete NAND image is not a backup.
- The known-working Linux environment was Omarchy A 0.6.2, Orchard CLI 0.4.38 (aa1c3e87a915), Orchard dev recipe dev-20261220.1207 and kernel package 20261220.1207-1.

**Stop at any identity, filesystem, GPT or hash mismatch.** All UUIDs and partition positions must come from the target device. Never copy another iPad's partition table, activation records, calibration, or user data.

## 1. Prepare macOS

Install Apple Command Line Tools if missing, Homebrew from [brew.sh](https://brew.sh/), and the full Xcode from [Apple Developer Downloads](https://developer.apple.com/download/all/) when building the launcher. Xcode 26.6 was tested with ARMv7 and Cascadia linker stubs; newer versions may not support this path.

Review the required packages and install only missing ones:

```sh
brew install python@3.12 libirecovery libusbmuxd ldid dpkg
git clone https://github.com/x0r3n/orchard-p107-pcless.git
cd orchard-p107-pcless
export WORK="$HOME/orchard-pcless/p107"
export CASCADIA="$HOME/Downloads/Project-Cascadia"
export ORCHARD_TOOLS="$HOME/Downloads/orchard-tools-pcless"
export PYTHON=python3.12
bash scripts/setup-macos.sh --check
bash scripts/setup-macos.sh --prepare
bash scripts/setup-macos.sh --fetch-ipsw
```

The helper checks or creates local pinned upstream checkouts and a local Python venv; it does not install global packages, contact an iPad or erase existing directories. Python 3.12 is a suggested host environment; the owner used Python 3.15.1 for the recorded reconstruction. The new venv setup is not yet validated on clean macOS; record its package versions. The IPSW download is checked against its full historical SHA-256.

Get the original Orchard CLI or build its [pinned source](https://github.com/OrchardLinux/tools/tree/aa1c3e87a9154838ce8e680f529e44d1c6f6c558) (upstream specifies Rust 1.98; install the Rust toolchain from its official source if building):

```sh
(cd "$ORCHARD_TOOLS" && cargo build --release --locked -p orchard-cli)
export PATH="$ORCHARD_TOOLS/target/release:$PATH"
orchard --version
orchard doctor
```

The tested published CLI reported 0.4.38 / aa1c3e87a915. A locally compiled binary may not carry the release version metadata (upstream promotion fills its version slot); verify the exact source checkout instead and record the binary version/hash. If using a published CLI, review its checksum and version before using it. Do not silently substitute the latest installer. Podman is not a required dependency for every published-image install; install it only if a needed Orchard build actually requires containers.

Obtain [Legacy iOS Kit](https://github.com/LukeZGD/Legacy-iOS-Kit) through its official release or repository. Its exact original checkout revision was not captured; record the revision or release you use. Follow its setup instructions. The tested Mac paths were:

```sh
export KIT="$HOME/Downloads/Legacy-iOS-Kit"
export PATCHER="$KIT/bin/macos/iBoot32Patcher"
export KLOADER="$KIT/resources/kloader/kloader"
shasum -a 256 "$PATCHER" "$KLOADER"
```

Alternatively use the preserved local binaries in "$WORK/tools". The kloader must match the historical hash in [the boot reproduction guide](docs/reproduce-p107-boot.md). The patcher is accepted only through the generator's mandatory output checks. Do not download random prepatched firmware binaries.

## 2. Jailbreak, SSH and device identity

If already jailbroken, keep the working jailbreak. Otherwise use a trusted iOS 9.3.6 procedure from the [iPad mini iOS guide](https://ios.cfw.guide/get-started/iPad-mini.html) or the supported [EverPwnage project](https://github.com/LukeZGD/EverPwnage). This is an upstream prerequisite, not a jailbreak installation tested by this repository from factory state. Do not mix incompatible jailbreaks or change activation status.

Install OpenSSH and the required command-line utilities through the jailbreak's package manager. Use a unique root password and preferably a dedicated local SSH key; do not expose legacy SSH to an untrusted network. Connect only this iPad to the Mac, unlock and trust it. Start USB forwarding in a separate terminal:

```sh
iproxy 2222 22
```

Confirm the listener is local-only (e.g. lsof -nP -iTCP:2222 -sTCP:LISTEN); stop if exposed to the network. In another terminal:

```sh
ssh -o HostKeyAlgorithms=+ssh-rsa -o PubkeyAcceptedAlgorithms=+ssh-rsa -p 2222 root@127.0.0.1
```

Verify the iPad's SSH host key out of band before accepting it; do not disable host-key verification. The legacy algorithm exceptions are for this loopback connection only. In iOS root SSH:

```sh
sysctl -n hw.machine
sysctl -n kern.osversion
uname -a
df -k / /private/var
ls -l /dev/disk0s1*
```

Expected model iPad2,7, build 13G37. Ensure iOS is usable and has sufficient free space. If the device differs, stop.

## 3. NAND preparation

Follow [partitioning.md](docs/partitioning.md) and its backup, filesystem-resize, GPT review and reboot checkpoints. You need an existing Linux partition after iOS; do not ask Orchard to remove iOS. The original owner used dualbootstuff 1.0.7a and resized Data to 3 GiB; the exact boundaries are not portable.

## 4. Host-assisted Orchard installation

From iOS, activate jailbreak and confirm root SSH again. Exit SSH before changing modes; stop any old iproxy process if it interferes. From the Mac:

```sh
(cd "$KIT" && ./restore.sh --kdfu)
irecovery -q
```

The tested kDFU had CPID 8942, BDID 0e and IBFL 0x1b. BootROM DFU with SRTG rom and IBFL 0x00 failed on the original device. Do not proceed with the wrong board or mode. An optional RAM-only minimal boot or host-backed disk install is a useful diagnostic before NAND changes; see [Orchard upstream](https://github.com/OrchardLinux/orchard).

Run the historical install command:

```sh
mkdir -p "$HOME/orchard-disks"
orchard install omarchy-a --boot ibss --no-kloader --no-split --ssh \
    --channel stable --orchard dev --log "$HOME/orchard-disks/install-nand-p107.log"
```

The stable/dev selections are **moving channels**, not immutable pins. The [Omarchy A v0.6.2 release](https://github.com/OrchardLinux/omarchy-a/releases/tag/v0.6.2) exists; the pinned CLI's [index resolver](https://github.com/OrchardLinux/tools/blob/aa1c3e87a9154838ce8e680f529e44d1c6f6c558/crates/runtime/src/distributions.rs) constructs release index URLs of the form `https://github.com/OrchardLinux/omarchy-a/releases/download/v0.6.2/index.toml`. If this archived index is available and reviewed, it may replace `omarchy-a --channel stable` in the historical command (pass the URL as the install source, omit --channel). This would pin the root release, not the Orchard kernel/platform build. The archived index asset was not fetched successfully in the validation environment. The pinned CLI's [Orchard selector](https://github.com/OrchardLinux/tools/blob/aa1c3e87a9154838ce8e680f529e44d1c6f6c558/crates/flow/src/rules.rs) accepts dev, latest and numeric release tags, not timestamped dev tags, so do not simply pass --orchard dev-20261220.1207. Exact recreation of the full historical NAND installation remains dependent on upstream archived assets and a suitable install path. Inspect the log for actual recipe tag, distro and kernel; stop before approving writes if exact historical reproduction is required and they differ. See [pinned CLI install documentation](https://github.com/OrchardLinux/tools/blob/aa1c3e87a9154838ce8e680f529e44d1c6f6c558/docs/install.md).

Review the displayed erase plan before entering yes: only the dedicated Linux region may be erased; iOS System and Data must be preserved. Create a unique Linux user password and PIN. The original plan placed ext4 root on p3 and a 512 MiB FAT boot partition on p4. The original initial ready check timed out after installation had completed. If the same happens, inspect the log, do not immediately reinstall.

Return to iOS, re-enter kDFU, then:

```sh
orchard launch --boot ibss --no-kloader --list
# In the same m1n1 proxy session, substitute the actual entry from the list:
orchard launch --from-proxy --entry '<actual-entry-id>'
```

Verify the installed Linux desktop, touch, CPU, GPU and Wi-Fi, and that iOS still boots. Use [the device checks](#8-validation-and-wi-fi-resume) and [the recorded installation](docs/nand-installation.md). Do not prepare standalone boot until host-assisted boot works.

## 5. Generate and validate PC-less files

Back on the Mac, from this repo, obtain the exact historical published m1n1 ARMv7 Mach-O and firmware inputs using [acquisition notes](docs/boot-inputs.md). Reuse known-good local decrypted files if available. The acquisition notes include a verified historical recipe URL/blob and a source-key/checksum-gated m1n1 downloader. The real fresh encrypted-input path and release asset retrieval are not yet validated end-to-end.

```sh
export PY="$WORK/.venv/bin/python"
export OUT="$WORK/repro-$(date +%Y%m%d-%H%M%S)"
"$PY" scripts/build-p107-boot.py --cascadia "$CASCADIA" --patcher "$PATCHER" --out "$OUT" &&
"$PY" scripts/validate-p107-boot.py --cascadia "$CASCADIA" --out "$OUT"
bash scripts/deploy-p107-boot.sh --check "$OUT" "$KLOADER"
```

Require five historical SHA-256 matches and the Unicorn loader PASS, then all six hashes (including kloader) in deploy check. See [full reproduction guide](docs/reproduce-p107-boot.md). A different m1n1 or patcher output must not bypass these checks.

## 6. Deploy the verified boot files

Reboot into iOS and activate jailbreak. Confirm root SSH, the two Linux partition nodes, and enough free space on iOS System and Data. If the device already has /kernelcache, /ramdisk, /devicetree or the orchard-pcless boot directory, do not overwrite them. The original fresh device did not have these root-level paths. In particular do not replace the real iOS kernelcache under /System/Library/Caches.

With the verified USB SSH forward on port 2222, review [the new deployment helper](scripts/deploy-p107-boot.sh). It checks all six hashes, identity and destination absence, requests explicit confirmation, stages over legacy SCP, and hashes both staged and final files by SSH read-back. It deliberately refuses existing destinations. It is not a transactional installer and has **not** been run on physical iOS hardware. Use the existing manual steps in [PC-less notes](docs/pcless-boot.md) if it fails; do not blindly rerun on a partial installation.

```sh
bash scripts/deploy-p107-boot.sh --apply "$OUT" "$KLOADER"
```

After verifying ownership, modes and hashes, test manual kloader boot from iOS root SSH, with all work saved:

```sh
cd /private/var/root/orchard-pcless
sync
./kloader ./iBEC.p107.pcless.raw
```

SSH disconnects during a successful handoff. Expect the existing NAND-installed Linux desktop. If it does not boot, see [recovery](docs/recovery.md). Do not flash NOR or change persistent boot variables as a workaround.

## 7. Build and install the optional native iOS launcher

Use the full Xcode selection for this shell (adjust the path to your actual Xcode):

```sh
export DEVELOPER_DIR="/Applications/Xcode.app/Contents/Developer"
export PATH="$DEVELOPER_DIR/Toolchains/XcodeDefault.xctoolchain/usr/bin:$PATH"
xcrun --sdk iphoneos --show-sdk-path
xcodebuild -version
LAUNCH_WORK=$(mktemp -d "$WORK/launcher-inputs.XXXXXXXX")
ln -s "$OUT" "$LAUNCH_WORK/output"
WORK="$LAUNCH_WORK" CASCADIA="$CASCADIA" KLOADER="$KLOADER" IOS_BUILD=13G37 \
    sh launcher/build.sh
dpkg-deb -c launcher/dist/omarchy-launcher-p107_0.1.0_iphoneos-arm.deb
```

This uses an isolated input directory so the verified output need not be renamed or overwrite a known-good build. Inspect ARMv7 binary types, package contents, ownership and setuid helper. The package is experimental, not independently security audited. Return to iOS and reactivate jailbreak before installing.

```sh
scp -O -P 2222 -o HostKeyAlgorithms=+ssh-rsa -o PubkeyAcceptedAlgorithms=+ssh-rsa \
    launcher/dist/omarchy-launcher-p107_0.1.0_iphoneos-arm.deb root@127.0.0.1:/var/root/
```

In iOS root SSH (after verifying the transferred package):

```sh
dpkg -i /var/root/omarchy-launcher-p107_0.1.0_iphoneos-arm.deb
/usr/libexec/omarchy-launcher-helper check
su -c '/usr/libexec/omarchy-launcher-helper check' mobile
```

Both checks must exit 0. Use the home-screen Omarchy icon. An active jailbreak is required; this is not a cold-boot exploit. See [launcher README](launcher/README.txt) for limitations.

## 8. Validation and Wi-Fi resume

Copy the read-only [verify-device.sh](scripts/verify-device.sh) to the running Linux system (e.g. through the established Orchard SSH session or paste it into a local file). Use sudo sh verify-device.sh. The script checks model, architecture, root and boot layout and BLS presence, and prints GPU/network/kernel observations for manual review. Access to /boot may activate its normal automount. Do not interpret its CORE CHECKS PASS as a full hardware test.

Test the actual desktop and touch, verify both CPUs, repeat the uncached GPU probe as described in [tests](tests/README.md), connect to Wi-Fi through NetworkManager, check DHCP and ping the actual gateway. Verify iOS and Linux still boot with the cable disconnected (after jailbreak activation for Linux).

For the reproduced BCM4334 Wi-Fi resume failure, review [the narrow udev workaround](docs/wifi-suspend-resume.md) and install it on the affected P107 only. It adds a device-specific authorization exception. Test three consecutive s2idle suspend/resume cycles, allowing time for reconnect, and record results. Do not claim modem, audio, sensors or complete power management unless separately tested.

## 9. Preserve a local recovery set

Keep the original IPSW, exact m1n1, decrypted inputs, patcher, kloader, validated output, launcher package, build manifest, dependency/release versions, device-specific backup and sanitized logs privately. The public repo intentionally contains no proprietary firmware, complete NAND image, personal SSH credentials or per-unit data. See [recovery](docs/recovery.md). Keep a full verified backup independent from the working Mac.

For any failure, record the exact stage and sanitized output. Do not alter acceptance hashes to make a candidate pass.
