#!/usr/bin/env python3
"""M160: dump an RT_MENU resource and parse it as BOTH v1 MENU template and
MENUEX format to identify what wine12's regedit actually stores."""
import struct, sys

def rd32(b, o): return struct.unpack_from("<I", b, o)[0]

def find_menu_data(b, menu_id, want_lang=0x0009):
    WANT = [want_lang]
    e = struct.unpack_from("<I", b, 0x3C)[0]
    nsec = struct.unpack_from("<H", b, e + 6)[0]
    opt = e + 24
    rsrc_rva = struct.unpack_from("<I", b, opt + 0x70 + 16)[0]
    sec0 = opt + struct.unpack_from("<H", b, e + 20)[0]
    def r2o(r):
        for i in range(nsec):
            s = sec0 + i * 40
            vsz, va, rsz, roff = struct.unpack_from("<IIII", b, s + 8)
            if va <= r < va + max(vsz, rsz, 1):
                return roff + (r - va)
        raise SystemExit("unmapped")
    lvl0 = r2o(rsrc_rva)
    def walk(off, depth):
        if depth >= 3: return
        named, ided = struct.unpack_from("<HH", b, off + 12)
        for i in range(named + ided):
            nm, of = struct.unpack_from("<II", b, off + 16 + i * 8)
            if depth == 0 and nm != 4:  # RT_MENU
                continue
            if depth == 1 and nm != menu_id:
                continue
            if of & 0x80000000:
                r = walk(r2o(rsrc_rva + (of & 0x7FFFFFFF)), depth + 1)
                if r: return r
            elif depth == 2:
                if (nm & 0xFFFF) not in WANT: continue
                de = r2o(rsrc_rva + of)
                data_rva, size = rd32(b, de), struct.unpack_from("<I", b, de + 4)[0]
                return r2o(data_rva), size, nm
                de = r2o(rsrc_rva + of)
                data_rva, size = rd32(b, de), struct.unpack_from("<I", b, de + 4)[0]
                return r2o(data_rva), size, nm
        return None
    return walk(lvl0, 0)

def parse_v1(b, o, size):
    ver, off = struct.unpack_from("<HH", b, o)
    p = o + 4 + off
    end = o + size
    out = []
    def items(p):
        while p < end:
            opt = struct.unpack_from("<H", b, p)[0]; p += 2
            txt = ""
            if not (opt & 0x10):
                p += 2  # id
            while p < end:
                c = struct.unpack_from("<H", b, p)[0]; p += 2
                if c == 0: break
                txt += chr(c)
            out.append(("POPUP" if opt & 0x10 else "item", hex(opt), txt))
            if opt & 0x80: return p
        return p
    items(p)
    return ver, out

def parse_menutex(b, o, size):
    ver, off = struct.unpack_from("<HH", b, o)
    p = o + 4 + off
    end = o + size
    out = []
    def items(p, depth):
        while p + 4 <= end:
            dwtype, dwstate = struct.unpack_from("<II", b, p); p += 8
            if dwtype == 0:  # popup or item
                pass
            ulong = struct.unpack_from("<I", b, p)[0] if p + 4 <= end else 0; p += 4  # id (present unless POPUP)
            txt = ""
            while p + 2 <= end:
                c = struct.unpack_from("<H", b, p)[0]; p += 2
                if c == 0: break
                txt += chr(c)
            # MENUEX: DWORD help id follows each item
            p += 4
            out.append(("  " * depth + ("POPUP" if dwtype & 1 else "item"), hex(dwtype), txt))
            if dwtype & 1:
                p = items(p, depth + 1)
            if dwstate == 0x80 or (dwtype == 0 and p >= end): pass
        return p
    items(p, 0)
    return ver, out

b = open(sys.argv[1], "rb").read()
mid = int(sys.argv[2], 0)
lang = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x0009
r = find_menu_data(b, mid, lang)
if not r:
    print("RT_MENU not found"); raise SystemExit(1)
o, size, nm = r
print(f"menu id {nm}: {size} bytes at {o:#x}")
v1v, v1 = parse_v1(b, o, size)
print(f"v1 template parse (ver={v1v}):")
for t, opt, txt in v1[:14]: print("  ", t, opt, repr(txt))
xv, xx = parse_menutex(b, o, size)
print(f"MENUEX parse attempt (ver={xv}):")
for t, opt, txt in xx[:14]: print("  ", t, opt, repr(txt))
