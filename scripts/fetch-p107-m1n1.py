#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Fetch the original Orchard ARMv7 m1n1 candidate from a historical publication."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.request import urlopen

TAG = "dev-20261220.1207"
BASE = "https://github.com/OrchardLinux/orchard/releases/download"
SOURCE_KEY = "8194e3c668f547755f7bdae16fb6da0d601e7f959b0aa769cedd0d3a4bdb8224"
ASSET = "m1n1-armv7.macho"
KEYS = "component-keys.json"
SIZE = 716800

def sha(data):
    return hashlib.sha256(data).hexdigest()

def select_checksum(sums_bytes, keys_bytes):
    sums = {}
    for line in sums_bytes.decode("utf-8").splitlines():
        fields = line.split()
        if len(fields) != 2 or not re.fullmatch(r"[a-fA-F0-9]{64}", fields[0]):
            continue
        name = fields[1].removeprefix("*").removeprefix("./")
        if name in sums:
            raise ValueError("Duplicate checksum entry: " + name)
        sums[name] = fields[0].lower()
    if sums.get(KEYS) != sha(keys_bytes):
        raise ValueError("Published component key document checksum mismatch")
    keys = json.loads(keys_bytes)
    entry = keys["shared"]["m1n1"]
    if keys.get("schema") != 1 or entry.get("key") != SOURCE_KEY or ASSET not in entry.get("files", []):
        raise ValueError("Publication does not match historical m1n1 source key/asset")
    if ASSET not in sums:
        raise ValueError("Missing m1n1 checksum")
    return sums[ASSET]

def fetch(tag, name, limit):
    with urlopen(f"{BASE}/{tag}/{name}", timeout=60) as response:
        if not response.geturl().startswith("https://"):
            raise ValueError("Non-HTTPS asset redirect")
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Unexpected asset size")
    return data

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path, help="New local m1n1 file outside this repo")
    p.add_argument("--tag", default=TAG, help="Historical dev publication tag; source key must still match")
    a = p.parse_args()
    if not re.fullmatch(r"dev-\d{8}\.\d{4}", a.tag):
        raise SystemExit("Expected an explicit Orchard dev publication tag")
    if a.out.exists() or a.out.is_symlink() or a.out.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        raise SystemExit("Choose a new output outside the repository")
    expected = select_checksum(fetch(a.tag, "SHA256SUMS", 1 << 20), fetch(a.tag, KEYS, 1 << 20))
    data = fetch(a.tag, ASSET, SIZE)
    if len(data) != SIZE or sha(data) != expected:
        raise SystemExit("Published m1n1 size or checksum mismatch")
    fd = os.open(a.out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as out:
        out.write(data)
    print(f"Published source key and SHA-256 PASS: {a.tag} {expected}")
    print("Candidate only: the final boot generator and historical golden hashes must also pass.")

if __name__ == "__main__":
    main()
