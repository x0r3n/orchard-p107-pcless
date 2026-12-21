# SPDX-License-Identifier: GPL-2.0-only
# Copyright (where applicable) 2026 x0r3n
import hashlib, os, plistlib, re, struct, zlib
from pathlib import Path
b = Path(os.environ['B']); w = Path(os.environ['WORK']); stubs = Path(os.environ['STUBS'])
app = b/'pkg/Applications/Omarchy.app'; deb = b/'pkg/DEBIAN'
build = os.environ['IOS_BUILD']
if not re.fullmatch(r'[0-9]{2}[A-Z][0-9]{1,5}[a-z]?', build):
    raise SystemExit('Invalid IOS_BUILD')
files = {'HASH_KLOADER': Path(os.environ['KLOADER']), 'HASH_NORMAL': w/'output/iBEC.p107.pcless.raw', 'HASH_DIAG': w/'output/iBEC.p107.stop-kernelcache.raw', 'HASH_DT': w/'output/ios-boot/devicetree', 'HASH_RD': w/'output/ios-boot/ramdisk', 'HASH_KC': w/'output/ios-boot/kernelcache'}
expected = {'HASH_DT':'3993304e0226980b879389481ce779746a50a4c2c89dd170655c834a2ca0376d', 'HASH_RD':'22459577003a9dbd6e92c132371e321098044e711b507709ad09b09176008dd8', 'HASH_KC':'c045bd5bf1130dc9d5c9a175ed5b691abccc713d6425c5d727c282d593fe0933'}
lines = [f'#define EXPECTED_BUILD "{build}"']
for key,p in files.items():
    data=p.read_bytes(); digest=hashlib.sha256(data).hexdigest()
    if key in expected and digest != expected[key]: raise SystemExit(f'Unexpected SHA256: {p}')
    if key in ('HASH_NORMAL','HASH_DIAG') and (len(data)!=282624 or b'iBEC for p107' not in data): raise SystemExit(f'Unexpected iBEC: {p}')
    if key=='HASH_KLOADER' and data[:4] not in (b'\xce\xfa\xed\xfe',b'\xca\xfe\xba\xbe'): raise SystemExit(f'Unexpected kloader format: {p}')
    lines.append(f'#define {key} "{digest}"')
    print(f'{digest}  {p}')
(b/'hashes.h').write_text('\n'.join(lines)+'\n')
s=(stubs/'libSystem.tbd').read_text(); symbols=['_lstat','_chdir','_execve','___fixsfsi','___floatsisf','dyld_stub_binder']
for sym in symbols:
    if not re.search(r'(?<![\w$])'+re.escape(sym)+r'(?![\w$])',s):
        s,n=re.subn(r'(symbols:\s*\[[^\]]*)(\])',lambda m:m.group(1).rstrip()+', '+sym+' '+m.group(2),s,count=1)
        if n!=1: raise SystemExit('Unexpected stub format')
(b/'libSystem.tbd').write_text(s)
plistlib.dump(dict(CFBundleDevelopmentRegion='en',CFBundleExecutable='Omarchy',CFBundleIdentifier='local.p107.omarchy.launcher',CFBundleInfoDictionaryVersion='6.0',CFBundleName='Omarchy',CFBundleDisplayName='Omarchy',CFBundlePackageType='APPL',CFBundleShortVersionString='0.1.0',CFBundleVersion='1',CFBundleIconFiles=['icon.png','icon@2x.png'],MinimumOSVersion='9.0',UIDeviceFamily=[2],UISupportedInterfaceOrientations=['UIInterfaceOrientationPortrait'],UIStatusBarHidden=True), (app/'Info.plist').open('wb'))
# A small original geometric terminal icon, rendered with only the Python stdlib.
def png(path,n):
    def chunk(tag,data): return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)
    raw=bytearray()
    for y in range(n):
        raw.append(0)
        for x in range(n):
            X=(x+.5)/n; Y=(y+.5)/n
            rgb=(15,25,40)
            if .14<X<.86 and .20<Y<.80: rgb=(31,48,66)
            if .28<X<.53 and abs(abs(Y-.49)-(.53-X))<.035: rgb=(93,225,182)
            if .54<X<.74 and .63<Y<.68: rgb=(93,225,182)
            raw.extend(rgb)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b''))
png(app/'icon.png',76); png(app/'icon@2x.png',152)
(deb/'control').write_text('Package: local.p107.omarchy.launcher\nName: Omarchy Launcher\nVersion: 0.1.0\nArchitecture: iphoneos-arm\nDescription: Offline launcher for the existing P107 Omarchy installation.\nMaintainer: Local device owner\nSection: Utilities\n')
(deb/'postinst').write_text('#!/bin/sh\nset -e\nchown root:wheel /usr/libexec/omarchy-launcher-helper\nchmod 4755 /usr/libexec/omarchy-launcher-helper\nsu -c uicache mobile || echo "Run uicache as mobile to refresh icons."\nexit 0\n')
(deb/'postrm').write_text('#!/bin/sh\nsu -c uicache mobile || true\nexit 0\n')
