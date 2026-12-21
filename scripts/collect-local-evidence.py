#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Collect reviewable P107 evidence from the owner's Mac. No upload or device writes."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

HOME = Path.home()
DL = HOME / "Downloads"
WORK = HOME / "orchard-pcless/p107"
OUT = Path(tempfile.mkdtemp(prefix="p107-evidence-", dir=DL))
notes = []
records = []
MAX = 32 * 1024 * 1024
SOURCE_SUFFIX = {".py", ".sh", ".c", ".h", ".m", ".rs", ".patch", ".diff", ".md"}
EXCLUDED = {".git", ".venv", "__pycache__", "firmware", "decrypted", "output", "build", "dist", "target", "stubs"}
SENSITIVE = re.compile(r"(?i)(-----BEGIN [^-]*(?:PRIVATE KEY|OPENSSH)|(?:password|passwd|passphrase|authorization|access[_ -]?token|api[_ -]?key|client[_ -]?secret|secret[_ -]?key)\s*[:=]\s*\S+|(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{15,}|AKIA[A-Z0-9]{16})")
MAC = re.compile(r"(?i)(?<![0-9a-f])(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}(?![0-9a-f])")
UUID = re.compile(r"(?i)\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
IP = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
ID_FIELD = re.compile(r"(?i)\b(?:ecid|udid|serial(?:[ _-]?number)?|imei|imsi|iccid|ssid|bssid)\b\s*[:=]\s*(?:\"[^\"]*\"|'[^']*'|[^\s,;]+)")
SSH_KEY = re.compile(r"\b(?:ssh-rsa|ssh-ed25519|ecdsa-sha2-\S+)\s+[A-Za-z0-9+/=]{20,}")
URL_AUTH = re.compile(r"(https?://)[^/\s@]+@", re.I)
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")

def note(s):
    notes.append(s)

def write(rel, data):
    dest = OUT / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    records.append((rel, hashlib.sha256(data).hexdigest(), len(data)))

def read_text(p):
    if p.is_symlink() or not p.is_file():
        return None
    if p.stat().st_size > MAX:
        raise ValueError("file exceeds 32 MiB")
    data = p.read_bytes()
    if b"\x00" in data:
        # Some device-tree properties are NUL-terminated text.
        if p.name == "device-model.txt":
            data = data.rstrip(b"\x00")
        else:
            raise ValueError("binary or NUL-containing file")
    return data.decode("utf-8", errors="strict")

def redact(s):
    lines = []
    private_block = False
    for line in ANSI.sub("", s).splitlines(keepends=True):
        if re.search(r"-----BEGIN [^-]*(?:PRIVATE KEY|OPENSSH)", line, re.I):
            private_block = True
            lines.append("[REDACTED PRIVATE KEY BLOCK]\n")
            continue
        if private_block:
            if "-----END " in line:
                private_block = False
            continue
        if SENSITIVE.search(line):
            lines.append("[REDACTED POSSIBLE CREDENTIAL]\n")
            continue
        line = line.replace(str(HOME), "$HOME")
        line = ID_FIELD.sub(lambda m: re.split(r"[:=]", m.group(), 1)[0] + "=[REDACTED]", line)
        line = MAC.sub("[MAC]", line)
        line = UUID.sub("[UUID]", line)
        line = IP.sub(lambda m: "[IPv4]" if all(int(x)<=255 for x in m.group().split(".")) else m.group(), line)
        line = SSH_KEY.sub("[SSH PUBLIC KEY]", line)
        line = URL_AUTH.sub(r"\1[REDACTED]@", line)
        lines.append(line)
    return "".join(lines)

def collect_log(p, rel):
    try:
        s = read_text(p)
        if s is None:
            note("Missing: " + rel)
            return
        write(rel, redact(s).encode("utf-8"))
    except (OSError, UnicodeError, ValueError) as e:
        note("Skipped log " + rel + ": " + type(e).__name__)

def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.DEVNULL)

def allowed(rel):
    p = Path(rel)
    return (not p.is_absolute() and ".." not in p.parts
            and not EXCLUDED.intersection(p.parts)
            and p.suffix.lower() in SOURCE_SUFFIX
            and not any(re.search(r"(?i)(^|[._-])(keys?|secrets?|credentials?)([._-]|$)", part) for part in p.parts))

def collect_source(p, rel):
    try:
        s = read_text(p)
        if s is None:
            return
        if SENSITIVE.search(s) or SSH_KEY.search(s) or URL_AUTH.search(s):
            note("Source withheld for manual review: " + rel)
            return
        write(rel, s.encode("utf-8"))
    except (OSError, UnicodeError, ValueError) as e:
        note("Skipped source " + rel + ": " + type(e).__name__)

def collect_checkout(root, base, label, prefixes):
    if not root.is_dir():
        note("Missing checkout: " + label)
        return
    try:
        revision = git(root, "rev-parse", "HEAD").decode().strip()
        baseline = git(root, "rev-parse", base).decode().strip()
        git(root, "merge-base", "--is-ancestor", baseline, revision)
        def permitted(p):
            return allowed(p) and any(p.startswith(prefix) for prefix in prefixes)
        changed = git(root, "diff", "--name-only", "--no-renames", "-z", baseline, "--").decode().split("\0")
        untracked = git(root, "ls-files", "--others", "--exclude-standard", "-z").decode().split("\0")
        write("patches/local/" + label + "-revision.txt",
              ("Base: " + baseline + "\nHEAD: " + revision + "\n"
               "Diff includes tracked working-tree and committed changes relative to base.\n").encode())
        count = 0
        for rel in sorted(set(filter(None, changed))):
            if not permitted(rel):
                note("Excluded changed path in " + label + ": " + rel)
                continue
            d = git(root, "diff", "--no-ext-diff", "--no-textconv", "--no-renames", baseline, "--", rel)
            if not d:
                continue
            if len(d)>MAX or b"\0" in d or b"Binary files " in d or b"GIT binary patch" in d:
                note("Skipped binary/large diff: " + label + "/" + rel)
                continue
            try:
                s=d.decode("utf-8")
            except UnicodeError:
                note("Skipped non-text diff: " + label + "/" + rel)
                continue
            if SENSITIVE.search(s) or SSH_KEY.search(s) or URL_AUTH.search(s):
                note("Diff withheld for manual review: " + label + "/" + rel)
                continue
            write("patches/local/" + label + "/diffs/" + rel + ".patch", d)
            count += 1
        for rel in sorted(set(filter(None, untracked))):
            if permitted(rel):
                collect_source(root / rel, "patches/local/" + label + "/untracked/" + rel)
        note(label + ": " + str(count) + " tracked text diff(s) exported.")
    except (OSError, UnicodeError, subprocess.CalledProcessError) as e:
        note("Checkout export failed for " + label + ": " + type(e).__name__)

for name in ("install-p107.log", "install-nand-p107.log", "launch-nand-p107.log"):
    collect_log(HOME / "orchard-disks" / name, "logs/local/" + name)

for name in ("kernel.txt", "cpu.txt", "memory.txt", "storage.txt", "root.txt",
             "boot.txt", "cmdline.txt", "packages.txt", "gpu-driver.txt", "nand.txt",
             "gpu-rendering.txt", "failed-services.txt", "drm.txt", "device-model.txt"):
    collect_log(DL / "p107-report" / name, "logs/local/hardware/" + name)

collect_checkout(DL / "Project-Cascadia", "c1d3d4aae635e32c35f2f49ba082221b40ee914a",
                 "cascadia", ("devices/a5/", "tools/"))
collect_checkout(DL / "orchard-tools-pcless", "aa1c3e87a915",
                 "orchard-tools", ("crates/", "scripts/"))

# Only small text source files in the local work directory, not firmware or build outputs.
if WORK.is_dir():
    for root, dirs, names in os.walk(WORK, followlinks=False):
        dirs[:] = [d for d in dirs if d not in EXCLUDED and not d.startswith(".")]
        for name in sorted(names):
            p = Path(root) / name
            rel = p.relative_to(WORK).as_posix()
            if allowed(rel):
                collect_source(p, "patches/local/work/" + rel)
else:
    note("Missing P107 work directory.")

note("No shell history collected. Inline-only changes may not exist as source files.")
note("No firmware, compiled binaries, disk images or archives collected.")
note("Logs are full available text with automated redaction; manual privacy review is still required.")
note("Source diffs are actual local changes, not a reconstruction; review provenance and licenses before publishing.")
manifest = ["# Local P107 evidence", "", "## Collection status", ""] + ["- " + n for n in notes]
manifest += ["", "## SHA-256 manifest of collected files", ""]
manifest += [digest + "  " + rel + "  (" + str(size) + " bytes)" for rel,digest,size in records]
(OUT / "MANIFEST.md").write_text("\n".join(manifest) + "\n", encoding="utf-8")
archive = OUT.with_suffix(".zip")
with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to(OUT).as_posix())
print("Review directory:", OUT)
print("Review archive:", archive)
print("Collected files:", len(records))
print("No files uploaded. Review MANIFEST.md and all files before sharing.")
