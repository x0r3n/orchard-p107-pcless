#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Extract local IV/key JSON from a reviewed Orchard P107 boot recipe; no network."""
import argparse
import json
import os
from pathlib import Path
import re

IPSW_SHA = "5d5506635af7aa15ea47f2731f5dbd8c4ebebe0d71a413f3b866ff58d796fc5a"
MEMBERS = {
    "iBEC": "Firmware/dfu/iBEC.p107.RELEASE.dfu",
    "DeviceTree": "Firmware/all_flash/all_flash.p107ap.production/DeviceTree.p107ap.img3",
}

def extract(recipe):
    candidates = [f for f in recipe["firmware"]
                  if f["ipsw"]["build"] == "12H321"
                  and f["ipsw"]["version"] == "8.4.1"
                  and f["ipsw"]["sha256"] == IPSW_SHA]
    if len(candidates) != 1:
        raise ValueError("Expected exactly one pinned P107 IPSW recipe")
    f = candidates[0]
    result = {}
    for name, member in MEMBERS.items():
        if f["inputs"][name]["ipsw"]["zip"] != member:
            raise ValueError("Unexpected IPSW member: " + name)
        k = f["keys"][member]
        iv, key = k["iv"], k["key"]
        if not re.fullmatch(r"[0-9a-fA-F]{32}", iv) or not re.fullmatch(r"(?:[0-9a-fA-F]{32}|[0-9a-fA-F]{48}|[0-9a-fA-F]{64})", key):
            raise ValueError("Unexpected key format: " + name)
        result[name] = {"iv": iv, "key": key}
    return result

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("recipe", type=Path)
    p.add_argument("out", type=Path, help="New local file outside repository")
    a = p.parse_args()
    result = extract(json.loads(a.recipe.read_text()))
    fd = os.open(a.out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as out:
        json.dump(result, out, indent=2)
        out.write("\n")
    print("Local key JSON created (not printed); validate generated boot artifacts before use.")

if __name__ == "__main__":
    main()
