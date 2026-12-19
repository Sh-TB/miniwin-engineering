#!/usr/bin/env python3
"""M159 Phase 1 causality experiment — relabel LANGUAGE IDs in a PE's .rsrc.

Walks the resource directory tree in the RAW bytes and rewrites the 2-byte
LANGID of depth-2 (language-level) directory entries, preserving order and
all payload bytes. Used to prove that MiniWin's displayed menu language is
caused by resource SELECTION: relabeling the English-family variants
(0x409 exact + 0x0009 wine-po primary entry) to absent LANGIDs forces the
ranked preference walk to miss and fall back to the first entry (0x1 =
wine's Arabic po variant) — the display must flip to Arabic with the text
bytes byte-identical.

Usage: m159_relabel.py <in-pe> <out-pe> <old1:new1> [old2:new2 ...]
Example: m159_relabel.py regedit.exe regedit_noenglish.exe 0x409:0x0429 0x9:0x0409
"""
import struct, sys

def main():
    src, dst = sys.argv[1], sys.argv[2]
    pairs = []
    for a in sys.argv[3:]:
        old, new = a.split(":")
        pairs.append((int(old, 0) & 0xFFFF, int(new, 0) & 0xFFFF))
    b = bytearray(open(src, "rb").read())
    e = struct.unpack_from("<I", b, 0x3C)[0]
    nsec = struct.unpack_from("<H", b, e + 6)[0]
    opt = e + 24
    res_rva, _ = struct.unpack_from("<II", b, opt + 0x70 + 16)
    sec0 = opt + struct.unpack_from("<H", b, e + 20)[0]
    def r2o(r):
        for i in range(nsec):
            s = sec0 + i * 40
            vsz, va, rsz, roff = struct.unpack_from("<IIII", b, s + 8)
            if va <= r < va + max(vsz, rsz, 1):
                return roff + (r - va)
        raise SystemExit(f"rva {r:#x} unmapped")

    changed = []
    def walk(off, level):
        if level >= 3:
            return
        nname, nid = struct.unpack_from("<HH", b, off + 12)
        for i in range(nname + nid):
            ent = off + 16 + i * 8
            nm, of = struct.unpack_from("<II", b, ent)
            if level == 2:  # language level: Name field low 16 bits = LANGID
                cur = nm & 0xFFFF
                for old, new in pairs:
                    if cur == old:
                        struct.pack_into("<I", b, ent, (nm & 0xFFFF0000) | new)
                        changed.append((old, new))
                        break
            elif of & 0x80000000:
                walk(r2o(res_rva + (of & 0x7FFFFFFF)), level + 1)
    walk(r2o(res_rva), 0)
    open(dst, "wb").write(bytes(b))
    import collections
    c = collections.Counter((o, n) for o, n in changed)
    for (o, n), k in sorted(c.items()):
        print(f"relabeled {k} entries {o:#06x} -> {n:#06x}")
    print(f"total {len(changed)} language entries relabeled; wrote {dst}")

if __name__ == "__main__":
    main()
