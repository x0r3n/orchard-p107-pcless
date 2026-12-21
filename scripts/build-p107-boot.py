#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Reconstructed, host-only P107 boot artifact builder. No device writes."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import sys
sys.dont_write_bytecode = True
import zipfile

HOME = Path.home()
WORK = HOME / "orchard-pcless/p107"
CASCADIA_REF = "c1d3d4aae635e32c35f2f49ba082221b40ee914a"
IPSW_SHA = "5d5506635af7aa15ea47f2731f5dbd8c4ebebe0d71a413f3b866ff58d796fc5a"
EXPECTED = {
    "iBEC.p107.pcless.raw": "29dbf45ebbd4615058791f3ead61e0e5fb91407d4f1587f9dbbec63ee487eb05",
    "iBEC.p107.stop-kernelcache.raw": "a9c7ba66a1479f396d11060684f42d07e111df287d1f2e4de251bfb362b6856e",
    "ios-boot/devicetree": "3993304e0226980b879389481ce779746a50a4c2c89dd170655c834a2ca0376d",
    "ios-boot/ramdisk": "22459577003a9dbd6e92c132371e321098044e711b507709ad09b09176008dd8",
    "ios-boot/kernelcache": "c045bd5bf1130dc9d5c9a175ed5b691abccc713d6425c5d727c282d593fe0933",
}
PAGE = 4096
BASE = 0x80000000
ENTRY = 0x80002000
LAST_VA = 0x800df000
TOP = 0x800e0000

def require(condition, message):
    if not condition:
        raise SystemExit(message)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def file_sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    require(spec is not None and spec.loader is not None, f"Cannot import {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def unique_member(z, suffix):
    names = [n for n in z.namelist() if n.rsplit("/", 1)[-1] == suffix]
    require(len(names) == 1, f"Expected exactly one IPSW member {suffix}: {names}")
    return z.read(names[0])

def segments(image):
    require(len(image) >= 28, "Truncated Mach-O")
    magic, cpu, subtype, kind, ncmds, cmdsize, flags = struct.unpack_from("<7I", image)
    require((magic, cpu, subtype & 0x00ffffff, kind) == (0xfeedface, 12, 9, 2),
            "Expected ARMv7 executable Mach-O")
    end = 28 + cmdsize
    require(end <= len(image), "Truncated load commands")
    pos = 28
    found = []
    for _ in range(ncmds):
        require(pos + 8 <= end, "Truncated command")
        cmd, size = struct.unpack_from("<II", image, pos)
        require(size >= 8 and pos + size <= end, "Invalid command size")
        if cmd == 1:
            require(size >= 56, "Truncated segment command")
            name, va, vs, fo, fs, maxprot, initprot, nsect, segflags = struct.unpack_from("<16s8I", image, pos+8)
            require(fs <= vs and fo + fs <= len(image), "Invalid segment range")
            found.append((pos, name.rstrip(b"\0"), va, vs, fo, fs))
        pos += size
    require(pos == end and found, "Invalid Mach-O command table")
    return found

def pack_autoboot(image):
    require(len(image) == 716800 and len(image) % PAGE == 0,
            "Unexpected m1n1 input size; use the tested Orchard published ARMv7 build")
    found = segments(image)
    last = [s for s in found if s[1] == b"__LAST"]
    require(len(last) == 1, "Expected exactly one __LAST segment")
    pos, _, va, vs, fo, fs = last[0]
    require((va, vs, fo, fs) == (LAST_VA, 0, len(image), 0),
            "Unexpected or already populated __LAST")
    # Do not infer the physical iBEC load base from the smallest declared
    # Mach-O segment VA. The original Apple-style header/layout may contain
    # segments outside the eventual loaded range. Orchard's behind_arm()
    # requires the empty, page-aligned __LAST at EOF, not a minimum VA.
    # The complete generated kernelcache still must match its golden hash;
    # the physical base, entry and top are checked by the iBEC emulator.
    for _, name, va, vs, fo, fs in found:
        print(f"m1n1 segment {name.decode('ascii', 'replace'):16s} "
              f"va={va:#010x} vmsize={vs:#x} fileoff={fo:#x} filesize={fs:#x}")
    out = bytearray(image)
    struct.pack_into("<I", out, pos+28, PAGE)
    struct.pack_into("<I", out, pos+36, PAGE)
    out.extend(b"autoboot=1\n".ljust(PAGE, b"\0"))
    require(len(out) == 720896, "Unexpected packed size")
    return bytes(out)

def parse_keys(path):
    """Explicit local JSON: {"iBEC":{"iv":"...","key":"..."}, "DeviceTree":{...}}."""
    cfg = json.loads(path.read_text())
    out = {}
    for name in ("iBEC", "DeviceTree"):
        obj = cfg[name]
        iv, key = bytes.fromhex(obj["iv"]), bytes.fromhex(obj["key"])
        require(len(iv) == 16 and len(key) in (16, 24, 32), f"Invalid {name} AES key/IV lengths")
        out[name] = (iv, key)
    return out

def decrypt(mod, data, pair):
    from Crypto.Cipher import AES
    iv, key = pair
    cipher, length = mod.parse_img3(data)
    require(length <= len(cipher), "Invalid IMG3 DATA length")
    return AES.new(key, AES.MODE_CBC, iv).decrypt(cipher)[:length]

def validate_img3(mk, blob, ident, plain):
    require(mk.ident(blob) == ident, f"Wrong IMG3 type: {ident!r}")
    _, full, nopack, sig, _ = struct.unpack_from("<4sIII4s", blob)
    require((full, nopack, sig) == (len(blob), len(blob)-20, 0), "Invalid IMG3 header")
    tags = mk.parse_tags(blob)
    require(not any(t == b"GABK" for _,t,_,_ in tags), "KBAG survived")
    require(sum(t == b"ATAD" for _,t,_,_ in tags) == 1, "Invalid DATA count")
    require(mk.tag_data(blob,b"ATAD") == plain, "IMG3 DATA mismatch")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ipsw", type=Path, default=WORK/"firmware/iPad2,7_8.4.1_12H321_Restore.ipsw")
    p.add_argument("--m1n1", type=Path, default=WORK/"firmware/m1n1-armv7.macho")
    p.add_argument("--cascadia", type=Path, default=HOME/"Downloads/Project-Cascadia")
    p.add_argument("--patcher", type=Path, default=HOME/"Downloads/Legacy-iOS-Kit/bin/macos/iBoot32Patcher")
    p.add_argument("--decrypted", type=Path, default=WORK/"decrypted",
                   help="Existing local iBEC.raw and DeviceTree.raw")
    p.add_argument("--keys-json", type=Path, help="Alternatively decrypt from the IPSW with local IV/key JSON")
    p.add_argument("--out", type=Path, required=True, help="A NEW directory; never point this at the working output")
    a = p.parse_args()
    require(not a.out.exists(), "Output directory already exists; choose a fresh directory")
    require(file_sha(a.ipsw) == IPSW_SHA, "IPSW SHA-256 mismatch; use the tested iPad2,7 12H321 IPSW")
    rev = subprocess.check_output(["git","-C",str(a.cascadia),"rev-parse","HEAD"],text=True).strip()
    require(rev == CASCADIA_REF, "Wrong Cascadia revision")
    # Require untouched upstream scripts/tests, but do not modify the checkout.
    a5 = a.cascadia/"devices/a5"
    upstream = ["devices/a5/scripts/"+n for n in
                ("make-pcless.py","img3pack.py","img3decrypt.py","patch-ibec-upgrade.py")]
    upstream.append("devices/a5/tests/test-pcless-ibec.py")
    subprocess.run(["git","-C",str(a.cascadia),"diff","--quiet",CASCADIA_REF,"--",*upstream],check=True)
    scripts = a5/"scripts"
    sys.path.insert(0,str(scripts))
    mk = load("p107_mk",scripts/"make-pcless.py")
    patch = load("p107_patch",scripts/"patch-ibec-upgrade.py")
    with zipfile.ZipFile(a.ipsw) as z:
        dt_template = unique_member(z,"DeviceTree.p107ap.img3")
        krnl_template = unique_member(z,"kernelcache.release.p107")
        small = [i.filename for i in z.infolist() if i.filename.endswith(".dmg") and i.file_size < 100 << 20]
        rd_template = mk.ipsw_img3(z,b"rdsk",small)
        if a.keys_json:
            keys = parse_keys(a.keys_json)
            dec = load("p107_decrypt",scripts/"img3decrypt.py")
            ibec = decrypt(dec,unique_member(z,"iBEC.p107.RELEASE.dfu"),keys["iBEC"])
            adt = decrypt(dec,dt_template,keys["DeviceTree"])
        else:
            ibec = (a.decrypted/"iBEC.raw").read_bytes()
            adt = (a.decrypted/"DeviceTree.raw").read_bytes()
    require(len(ibec)==282624 and b"iBEC for p107" in ibec and b"iBoot-2261.30.37" in ibec,
            "Unexpected decrypted iBEC")
    require(b"P107AP\0" in adt and b"iPad2,7\0" in adt and b"AppleARM" in adt,
            "Unexpected decrypted Apple device tree")
    # Confirm the existing P105 layout against the P107 binary using upstream
    # instruction, literal, string, boot table and call-target checks.
    patch.BOARDS["p107"] = patch.BOARDS["p105"].copy()
    require(patch.board_of(ibec) == "p107", "P107 board recognition failed")
    macho = pack_autoboot(a.m1n1.read_bytes())
    comp = mk.complzss(macho)  # m1n1 is already Mach-O; do NOT wrap a second time.
    require(TOP < mk.MACHO_END_LIMIT and len(comp) <= mk.LOAD_MAX and
            len(comp)-mk.COMP_DATA_OFF <= mk.HEAP_ROOM, "iBEC load limits exceeded")
    outputs = {}
    for name, template, ident, data in (
        ("devicetree",dt_template,b"dtre",adt),
        ("ramdisk",rd_template,b"rdsk",b"\0"*PAGE),
        ("kernelcache",krnl_template,b"krnl",comp),
    ):
        blob = mk.pack_plain(template,data)
        validate_img3(mk,blob,ident,data)
        require(len(blob) <= mk.LOAD_MAX, "IMG3 too large")
        outputs["ios-boot/"+name] = blob
    a.out.mkdir(parents=True,mode=0o700)
    # A failed run leaves an isolated candidate directory, not deployed files.
    (a.out/"iBEC.input.raw").write_bytes(ibec)
    intermediate = a.out/"iBEC.patched.raw"
    # The tested Legacy iOS Kit patcher may return 1 even after writing
    # its output. Treat that as a candidate, never as proof of success.
    result = subprocess.run([str(a.patcher),str(a.out/"iBEC.input.raw"),str(intermediate),
                             "--rsa","--debug","-b","cs_enforcement_disable=1 debug=0x14"],
                            check=False)
    require(result.returncode in (0, 1), f"iBoot32Patcher failed: exit {result.returncode}")
    require(intermediate.is_file(), f"iBoot32Patcher produced no output (exit {result.returncode})")
    patched = intermediate.read_bytes()
    require(len(patched)==len(ibec)==282624 and patched!=ibec and
            patch.board_of(patched)=="p107","Unexpected or unchanged patched iBEC")
    if result.returncode == 1:
        print("iBoot32Patcher returned 1 after producing a candidate; "
              "upstream patch-site checks and final golden SHA-256 checks are mandatory.")
    for label,stay,stop in [("pcless",False,None),("stay",True,None)] + [
            ("stop-"+s,False,s) for s in ("mount","devicetree","ramdisk","kernelcache")]:
        image = bytearray(patched)
        for line in patch.patch(image,stay=stay,stop=stop):
            print(label+": "+line)
        outputs["iBEC.p107."+label+".raw"] = bytes(image)
    outputs["m1n1-autoboot.macho"] = macho
    # Preserve the candidates for offline inspection, but no PASS until all
    # five historically recorded boot-file hashes match.
    for name,data in outputs.items():
        dest=a.out/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
    checks = {name: {"expected":wanted,"actual":sha(outputs[name]),"match":sha(outputs[name])==wanted}
              for name,wanted in EXPECTED.items()}
    manifest={"status":"HASH_MATCH" if all(c["match"] for c in checks.values()) else "HASH_MISMATCH",
              "cascadia":rev,"ipsw_sha256":IPSW_SHA,"m1n1_input_sha256":file_sha(a.m1n1),
              "patcher_sha256":file_sha(a.patcher),"patcher_exit_code":result.returncode,"checks":checks,
              "outputs":{name:sha(data) for name,data in outputs.items()}}
    (a.out/"build-manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    for name,c in checks.items():
        print(("PASS " if c["match"] else "FAIL ")+name+" "+c["actual"])
    require(manifest["status"]=="HASH_MATCH",
            "HASH MISMATCH: candidate files are NOT verified; do not deploy")
    print("P107 BOOT BUILD: HASH MATCH (5/5); run validate-p107-boot.py next")

if __name__=="__main__":
    main()
