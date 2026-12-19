#!/usr/bin/env python3
# M154: locate IAT VAs of key imports in a PE (MessageBoxW/GetProcAddress/...)
import struct, sys

d = open(sys.argv[1] if len(sys.argv) > 1 else
         'artifacts/sweep50/dl/rammap64/RAMMap64.exe', 'rb').read()
pe = struct.unpack_from('<I', d, 0x3c)[0]
opt = pe + 24
img = struct.unpack_from('<Q', d, opt + 24)[0]
imp_rva, imp_sz = struct.unpack_from('<II', d, opt + 120)  # DataDir[1]=import
nsec = struct.unpack_from('<H', d, pe + 6)[0]
optsz = struct.unpack_from('<H', d, pe + 20)[0]
secs = []
for i in range(nsec):
    so = opt + optsz + i * 40
    name = d[so:so + 8].rstrip(b'\0').decode()
    vsz, va, rsz, ra = struct.unpack_from('<IIII', d, so + 8)
    secs.append((name, va, vsz, ra, rsz))

def rva2off(rva):
    for name, va, vsz, ra, rsz in secs:
        if va <= rva < va + max(vsz, rsz):
            return ra + (rva - va)
    return None

WANT = {'MessageBoxW', 'GetProcAddress', 'GetStartupInfoW', 'GetModuleHandleW'}
off = rva2off(imp_rva)
while off:
    oft, ts, fc, namerva, fthunk = struct.unpack_from('<IIIII', d, off)
    if oft == 0 and namerva == 0:
        break
    no = rva2off(namerva)
    dll = d[no:no + 32].split(b'\0')[0].decode(errors='replace') if no else '?'
    t2 = oft or fthunk
    while True:
        to = rva2off(t2)
        if to is None: break
        v = struct.unpack_from('<Q', d, to)[0]
        if v == 0: break
        if not (v & (1 << 63)):
            no = rva2off(v & 0xffff)
            name = d[no:no + 40].split(b'\0')[0].decode(errors='replace') if no else '?'
            if name in WANT:
                print(dll, name, 'IAT_VA', hex(img + fthunk + (t2 - (oft or fthunk))))
        t2 += 8
    off += 20
