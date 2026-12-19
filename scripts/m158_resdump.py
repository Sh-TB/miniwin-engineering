#!/usr/bin/env python3
"""M158 — PE resource language forensics (pefile-backed).

Usage:
  m158_resdump.py <pe> menus                 # RT_MENU strings per (name, lang)
  m158_resdump.py <pe> strings <langid_hex>  # RT_STRING block for a language
  m158_resdump.py <pe> allstrings            # per-language STRING summary
  m158_resdump.py <pe> dialog <langid_hex>   # RT_DIALOG captions per lang
"""
import struct, sys
import pefile

TYPE = {4: "MENU", 5: "DIALOG", 6: "STRING", 16: "VERSION", 11: "MSGTABLE"}

def utf16z(b, o):
    e = o
    while b[e:e+2] != b"\0\0":
        e += 2
    return b[o:e].decode("utf-16-le", "replace"), e + 2

def menu_items(b, do, dsz):
    """Classic MENURESOURCE template -> list of (depth, text)."""
    ver, off = struct.unpack_from("<HH", b, do)
    o = do + (4 if off else 4)
    items = []
    def walk(o, depth):
        while True:
            mt = struct.unpack_from("<H", b, o)[0]; o += 2
            if mt & 0x80:
                t, o = utf16z(b, o)
                items.append((depth, t))
                o = walk(o, depth + 1)
            else:
                t, o = utf16z(b, o)
                if t:
                    items.append((depth, t))
            if mt & 0x40:
                return o
    walk(o, 0)
    return items

def main():
    pe_path, mode = sys.argv[1], sys.argv[2]
    pe = pefile.PE(pe_path)
    b = open(pe_path, "rb").read()

    if mode == "menus":
        seen = set()
        for t in pe.DIRECTORY_ENTRY_RESOURCE.entries:
            if t.id != 4:
                continue
            for nm in t.directory.entries:
                for le in nm.directory.entries:
                    key = (str(nm.name) if nm.name else nm.id, le.id)
                    if key in seen:
                        continue
                    seen.add(key)
                    do = le.data.struct.OffsetToData
                    dsz = le.data.struct.Size
                    rva = pe.get_offset_from_rva(do)
                    print(f"== MENU name={key[0]} lang={le.id:#06x} size={dsz}")
                    try:
                        for depth, s in menu_items(b, rva, dsz)[:60]:
                            print("   " + "  " * depth + s)
                    except Exception as ex:
                        print(f"   <parse fail: {ex}>")
        return

    if mode == "strings":
        want = int(sys.argv[3], 0)
        for t in pe.DIRECTORY_ENTRY_RESOURCE.entries:
            if t.id != 6:
                continue
            for nm in t.directory.entries:
                for le in nm.directory.entries:
                    if le.id != want:
                        continue
                    rva = pe.get_offset_from_rva(le.data.struct.OffsetToData)
                    base = (nm.id - 1) * 16
                    o = rva
                    for i in range(16):
                        slen = struct.unpack_from("<H", b, o)[0]
                        if slen:
                            s = b[o + 2:o + 2 + slen * 2].decode("utf-16-le", "replace")
                            print(f"id {base + i}: {s}")
                        o += 2 + slen * 2
        return

    if mode == "allstrings":
        langs = {}
        for t in pe.DIRECTORY_ENTRY_RESOURCE.entries:
            if t.id != 6:
                continue
            for nm in t.directory.entries:
                for le in nm.directory.entries:
                    langs.setdefault(le.id, 0)
                    langs[le.id] += 1
        for l, c in sorted(langs.items()):
            print(f"lang {l:#06x}: {c} STRING blocks")

    if mode == "dialog":
        want = int(sys.argv[3], 0)
        for t in pe.DIRECTORY_ENTRY_RESOURCE.entries:
            if t.id != 5:
                continue
            for nm in t.directory.entries:
                for le in nm.directory.entries:
                    if le.id != want:
                        continue
                    rva = pe.get_offset_from_rva(le.data.struct.OffsetToData)
                    # DLGTEMPLATEEX: sig 0xFFFF, dlgver; or classic DLGTEMPLATE
                    sig = struct.unpack_from("<H", b, rva)[0]
                    if sig == 0xFFFF:
                        o = rva + 8 + 16  # skip header+font/fontsize of EX? minimal: scan utf16z runs
                    # classic: WORD dlgVer? keep generic: scan first utf16z after header
                    print(f"== DIALOG name={nm.name if nm.name else nm.id} lang={le.id:#06x} sig={sig:#x}")
                    # crude: dump first 6 utf16z strings after 18 bytes
                    o = rva + 18
                    for i in range(6):
                        s, o = utf16z(b, o)
                        if s:
                            print(f"   '{s}'")

if __name__ == "__main__":
    main()
