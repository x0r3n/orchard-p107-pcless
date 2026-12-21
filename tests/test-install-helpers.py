#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Offline synthetic and fail-closed tests. No network or iPad access."""
import copy
import hashlib
import runpy
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
MEMBERS = {
    "iBEC": "Firmware/dfu/iBEC.p107.RELEASE.dfu",
    "DeviceTree": "Firmware/all_flash/all_flash.p107ap.production/DeviceTree.p107ap.img3",
}
RECIPE = {"schema": 1, "device": "iPad2,7", "firmware": [{
    "ipsw": {"build": "12H321", "version": "8.4.1", "sha256": "5d5506635af7aa15ea47f2731f5dbd8c4ebebe0d71a413f3b866ff58d796fc5a"},
    "inputs": {name: {"ipsw": {"zip": member}} for name, member in MEMBERS.items()},
    "keys": {member: {"kind": "img3", "iv": "00" * 16, "key": "11" * 32} for member in MEMBERS.values()},
}]}

class Helpers(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p = Path(self.tmp.name)
        self.env = os.environ.copy()
        self.bin = self.p / "bin"
        self.bin.mkdir()
        self.marker = self.p / "network-attempts"
        self.env["PATH"] = str(self.bin) + os.pathsep + self.env["PATH"]
        self.env["MARKER"] = str(self.marker)
        for name in ("ssh", "scp"):
            self.stub(name, '#!/bin/sh\necho "' + name + '" >> "$MARKER"\nexit 99\n')

    def stub(self, name, body):
        p = self.bin / name
        p.write_text(body)
        p.chmod(0o700)

    def run_cmd(self, *args, input=None):
        return subprocess.run(args, text=True, input=input, env=self.env,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)

    def key_cmd(self, recipe, out=None):
        src = self.p / "recipe.json"
        src.write_text(json.dumps(recipe))
        return self.run_cmd(sys.executable, str(SCRIPTS / "prepare-p107-keys.py"),
                            str(src), str(out or self.p / "keys.json"))

    def test_shell_syntax(self):
        for shell, name in (("bash", "setup-macos.sh"), ("bash", "deploy-p107-boot.sh"), ("sh", "verify-device.sh")):
            result = self.run_cmd(shell, "-n", str(SCRIPTS / name))
            self.assertEqual(result.returncode, 0, result.stderr)
        deploy = (SCRIPTS / "deploy-p107-boot.sh").read_text()
        body = deploy.split("<<'REMOTE'\n", 1)[1].split("\nREMOTE\n", 1)[0]
        self.assertEqual(self.run_cmd("sh", "-n", input=body).returncode, 0)

    def test_synthetic_keys_private_and_no_overwrite(self):
        result = self.key_cmd(RECIPE)
        self.assertEqual(result.returncode, 0, result.stderr)
        out = self.p / "keys.json"
        self.assertEqual(stat.S_IMODE(out.stat().st_mode), 0o600)
        self.assertEqual(json.loads(out.read_text()), {n: {"iv": "00" * 16, "key": "11" * 32} for n in MEMBERS})
        before = out.read_bytes()
        self.assertNotEqual(self.key_cmd(RECIPE).returncode, 0)
        self.assertEqual(out.read_bytes(), before)

    def test_wrong_recipe_and_keys_rejected(self):
        for field in ("device", "schema", "build", "sha256", "member", "kind", "iv", "key"):
            r = copy.deepcopy(RECIPE)
            f = r["firmware"][0]
            if field in ("device", "schema"):
                r[field] = "wrong"
            elif field in ("build", "sha256"):
                f["ipsw"][field] = "wrong"
            elif field == "member":
                f["inputs"]["iBEC"]["ipsw"]["zip"] = "wrong"
            else:
                f["keys"][MEMBERS["iBEC"]][field] = "wrong"
            self.assertNotEqual(self.key_cmd(r).returncode, 0, field)
            self.assertFalse((self.p / "keys.json").exists())

    def test_keys_refuse_repo_path(self):
        # Path is rejected before creation; never create a secret in the repo.
        self.assertNotEqual(self.key_cmd(RECIPE, ROOT / "p107-keys.json").returncode, 0)

    @unittest.skipUnless(shutil.which("shasum"), "requires real shasum")
    def test_deploy_bad_hash_never_contacts_ssh(self):
        out = self.p / "output"
        out.mkdir()
        kloader = self.p / "kloader"
        kloader.write_bytes(b"not a real bootloader")
        for mode in ("--check", "--apply"):
            result = self.run_cmd("bash", str(SCRIPTS / "deploy-p107-boot.sh"), mode, str(out), str(kloader))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("SHA-256 mismatch", result.stderr)
            self.assertFalse(self.marker.exists())

    def test_published_m1n1_checksums_and_source_key(self):
        module = runpy.run_path(str(SCRIPTS / "fetch-p107-m1n1.py"))
        select = module["select_checksum"]
        keys = {"schema": 1, "shared": {"m1n1": {"key": module["SOURCE_KEY"], "files": [module["ASSET"]]}}}
        raw = json.dumps(keys).encode()
        digest = hashlib.sha256(raw).hexdigest()
        sums = f"{digest}  component-keys.json\n{'a' * 64}  m1n1-armv7.macho\n".encode()
        self.assertEqual(select(sums, raw), "a" * 64)
        with self.assertRaises(ValueError):
            select(sums, raw + b" ")
        with self.assertRaises(ValueError):
            select(sums + b"b" * 64 + b"  m1n1-armv7.macho\n", raw)
        keys["shared"]["m1n1"]["key"] = "wrong"
        raw = json.dumps(keys).encode()
        digest = hashlib.sha256(raw).hexdigest()
        with self.assertRaises(ValueError):
            select(f"{digest}  component-keys.json\n{'a' * 64}  m1n1-armv7.macho\n".encode(), raw)

    def test_setup_refuses_non_macos(self):
        self.stub("uname", "#!/bin/sh\necho Linux\n")
        result = self.run_cmd("bash", str(SCRIPTS / "setup-macos.sh"), "--check")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("for macOS", result.stderr)
        self.assertFalse(self.marker.exists())

if __name__ == "__main__":
    unittest.main(verbosity=2)
