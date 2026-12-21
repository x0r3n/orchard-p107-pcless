#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Validate the reconstructed P107 package with golden hashes and iBEC's own loader."""
import argparse
from pathlib import Path
import struct
import subprocess
import sys
sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
import importlib.util
spec = importlib.util.spec_from_file_location("p107_builder", HERE/"build-p107-boot.py")
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)

def self_test():
    """Synthetic Mach-O fixture, no firmware or external modules required."""
    original = bytearray(716800)
    head = struct.pack("<7I",0xfeedface,12,9,2,2,112,1)
    first = struct.pack("<II16s8I",1,56,b"_HDR",b.BASE,4096,0,4096,7,5,0,0)
    last = struct.pack("<II16s8I",1,56,b"__LAST",b.LAST_VA,0,len(original),0,7,5,0,0)
    original[:len(head+first+last)] = head+first+last
    packed = b.pack_autoboot(bytes(original))
    b.require(len(packed)==720896 and packed[-4096:]==b"autoboot=1\n".ljust(4096,b"\0"),
              "Synthetic payload mismatch")
    b.require(b.segments(packed)[-1][2:]==(b.LAST_VA,4096,len(original),4096),
              "Synthetic last segment mismatch")
    # Regression: a lower declared VA in a non-file-backed segment is
    # not a reason to reject the __LAST payload operation.
    lower = bytearray(original)
    lower_head = struct.pack("<7I",0xfeedface,12,9,2,3,168,1)
    zero = struct.pack("<II16s8I",1,56,b"__PAGEZERO",0,b.BASE,0,0,0,0,0,0)
    lower[:len(lower_head+zero+first+last)] = lower_head+zero+first+last
    lower_packed = b.pack_autoboot(bytes(lower))
    b.require(b.segments(lower_packed)[0][2:]==(0,b.BASE,0,0),
              "Non-file-backed segment was changed")
    b.require(b.segments(lower_packed)[-1][2:]==(b.LAST_VA,4096,len(lower),4096),
              "Lower-VA regression: last segment mismatch")
    b.require(lower_packed[-4096:]==packed[-4096:],"Lower-VA regression: payload mismatch")
    for bad in (packed,bytes(original[:-1]),b"X"+bytes(original[1:])):
        try:
            b.pack_autoboot(bad)
        except SystemExit:
            pass
        else:
            raise SystemExit("Unexpected acceptance of invalid fixture")
    print("SYNTHETIC MACH-O TEST: PASS")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path)
    p.add_argument("--cascadia",type=Path,default=b.HOME/"Downloads/Project-Cascadia")
    p.add_argument("--self-test",action="store_true")
    a=p.parse_args()
    self_test()
    if a.self_test and not a.out:
        return
    b.require(a.out is not None,"Specify --out or --self-test")
    for name,want in b.EXPECTED.items():
        got=b.file_sha(a.out/name)
        b.require(got==want,f"{name}: golden SHA-256 mismatch; do not deploy")
        print("SHA256 PASS",name)
    rev=subprocess.check_output(["git","-C",str(a.cascadia),"rev-parse","HEAD"],text=True).strip()
    b.require(rev==b.CASCADIA_REF,"Wrong Cascadia revision")
    paths=["devices/a5/tests/test-pcless-ibec.py","devices/a5/scripts/make-pcless.py",
           "devices/a5/scripts/img3pack.py"]
    subprocess.run(["git","-C",str(a.cascadia),"diff","--quiet",rev,"--",*paths],check=True)
    a5=a.cascadia/"devices/a5"
    sys.path.insert(0,str(a5/"scripts"))
    t=b.load("p107_unicorn",a5/"tests/test-pcless-ibec.py")
    mk=t.mk
    image=(a.out/"m1n1-autoboot.macho").read_bytes()
    ibec=(a.out/"iBEC.input.raw").read_bytes()
    b.require(len(ibec)==282624 and b"iBEC for p107" in ibec and b"iBoot-2261.30.37" in ibec,
              "Wrong raw iBEC for emulator")
    blob=(a.out/"ios-boot/kernelcache").read_bytes()
    comp=mk.tag_data(blob,b"ATAD")
    b.validate_img3(mk,blob,b"krnl",comp)
    b.require(comp==mk.complzss(image),"Kernelcache does not contain this m1n1 payload")
    b.require(comp[:8]==b"complzss","Invalid compression header")
    adler,usize,csize=struct.unpack_from(">III",comp,8)
    b.require(usize==len(image) and len(comp)==0x180+csize,"Invalid compression sizes")
    uc=t.machine(ibec)
    uc.mem_write(t.SRC,comp[0x180:])
    n=t.call(uc,t.DECODE,t.DST,0x3f00000,t.SRC,csize)
    b.require(n==usize and bytes(uc.mem_read(t.DST,usize))==image,"iBEC decoder mismatch")
    b.require(t.call(uc,t.ADLER,t.DST,usize)==adler,"iBEC Adler-32 mismatch")
    b.require(t.call(uc,t.MACHO_OK,t.DST)==1,"iBEC rejected Mach-O")
    print("iBEC LZSS / Adler-32 / Mach-O: PASS")
    uc.mem_write(t.KSTATE+0x14,struct.pack("<II",b.BASE,b.BASE))
    out=t.SP-0x40
    r=t.call(uc,t.SEGMENTS,t.DST,b.BASE,out+8,out+4,stack=(out,1))
    entry,top,base=struct.unpack("<III",bytes(uc.mem_read(out,12)))
    print(f"iBEC segment loader returned {r}; entry={entry:#x} base={base:#x} top={top:#x}")
    b.require((entry,base,top)==(b.ENTRY,b.BASE,b.TOP),"Unexpected iBEC segment loader result")
    for _,name,va,vs,fo,fs in b.segments(image):
        if fs:
            b.require(bytes(uc.mem_read(va,fs))==image[fo:fo+fs],f"Segment mismatch: {name!r}")
    expected=b"autoboot=1\n".ljust(4096,b"\0")
    b.require(bytes(uc.mem_read(b.LAST_VA,4096))==expected,"Missing m1n1 autoboot configuration")
    print("M1N1 AUTOBOOT LOAD TEST: PASS")
    print("P107 VALIDATION: PASS (hashes + emulated loader; NOT a physical boot test)")

if __name__=="__main__":
    main()
