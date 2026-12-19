#!/usr/bin/env python3
"""m157_delay_iat.py <pe> <rva_hex...> — name import slots (static IAT + delay IAT).

Parses the PE64 import directory and delay-load directory, then for each
queried RVA prints the owning DLL and the import name/ordinal at that slot
(or the whole table when no RVA is given).
"""
import struct, sys

def u16(b, o): return struct.unpack_from('<H', b, o)[0]
def u32(b, o): return struct.unpack_from('<I', b, o)[0]
def u64(b, o): return struct.unpack_from('<Q', b, o)[0]

def main():
    path = sys.argv[1]
    rvas = [int(x, 16) for x in sys.argv[2:]]
    b = open(path, 'rb').read()
    e = u32(b, 0x3C)
    nsec = u16(b, e + 6)
    opt = e + 24
    magic = u16(b, opt)
    dd = opt + (0x70 if magic == 0x20b else 0x60)
    sec0 = opt + u16(b, e + 20)
    secs = []
    for i in range(nsec):
        s = sec0 + i * 40
        name = b[s:s+8].rstrip(b'\0').decode(errors='replace')
        vsz, va, rsz, roff = struct.unpack_from('<IIII', b, s + 8)
        secs.append((va, vsz, roff, name))
    def r2o(r):
        for va, vsz, roff, n in secs:
            if va <= r < va + max(vsz, 0x10):
                return roff + (r - va), n
        return None, '?'
    def cstr(o):
        e2 = b.find(b'\0', o)
        return b[o:e2].decode(errors='replace')

    tables = {}
    # static imports
    imp_rva, imp_sz = struct.unpack_from('<II', b, dd + 8)  # dir 1
    if imp_rva:
        o, _ = r2o(imp_rva)
        while True:
            ilt, ts, fc, name_rva, iat = struct.unpack_from('<IIIII', b, o)
            if name_rva == 0: break
            dll = cstr(r2o(name_rva)[0])
            slots = {}
            # walk INT/IAT in lockstep
            io, _ = r2o(ilt if ilt else iat)
            ao, _ = r2o(iat)
            k = 0
            while True:
                ent = u64(b, io + 8 * k) if ilt else u64(b, ao + 8 * k)
                if ent == 0: break
                if ent & (1 << 63):
                    nm = f"ordinal {ent & 0xffff}"
                else:
                    nm = cstr(r2o(ent)[0] + 2)
                slots[iat + 8 * k] = nm
                k += 1
            tables[dll] = slots
            o += 20
    # delay imports (ImgDelayDescr: grAttrs,szName,phmod,pIAT,pINT,pBnd,pUnload,ts)
    dly_rva, dly_sz = struct.unpack_from('<II', b, dd + 13 * 8)  # dir 13
    if dly_rva:
        o, _ = r2o(dly_rva)
        while True:
            gr, name_rva, phmod, iat, int_rva, bnd, unld, ts = struct.unpack_from('<8I', b, o)
            if name_rva == 0 and iat == 0: break
            attrs_rva = gr & 1  # dlattrRva
            def d2o(r):
                # grAttrs==dlattrRva: fields are RVAs; otherwise VAs == RVA+imgbase
                return r2o(r)[0]
            dll = cstr(d2o(name_rva))
            slots = {}
            k = 0
            while True:
                ent = u64(b, d2o(int_rva) + 8 * k)
                if ent == 0: break
                if ent & (1 << 63):
                    nm = f"ordinal {ent & 0xffff}"
                else:
                    nm = cstr(d2o(ent) + 2)
                slots[iat + 8 * k] = nm
                k += 1
            tables[f"(delay) {dll}"] = slots
            o += 32

    if not rvas:
        for dll, slots in tables.items():
            for a, n in sorted(slots.items()):
                print(f"{a:#x}  {dll}!{n}")
        return
    for r in rvas:
        hit = None
        for dll, slots in tables.items():
            if r in slots: hit = (dll, slots[r])
        print(f"RVA {r:#x}: {hit[0]}!{hit[1]}" if hit else f"RVA {r:#x}: NOT AN IMPORT SLOT")

if __name__ == '__main__':
    main()
