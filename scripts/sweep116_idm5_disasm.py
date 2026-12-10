#!/usr/bin/env python3
"""SWEEP-116 T1: disassemble IDM5.tmp exit-path region (eip-hist tail
0x4004828b) + locate the boot-decision branches. Saved under scripts/
per persistence rule."""
try:
    import pefile
except ImportError:
    import subprocess, sys
    subprocess.run([sys.executable, "-m", "pip", "install", "pefile", "capstone", "-q"])
    import pefile
from capstone import *

PE = "/home/z/my-project/workspace/miniwin-engineering/evidence/sweep081/idman/sandbox/Windows/Temp/IDM_Setup_Temp/IDM5.tmp"
pe = pefile.PE(PE)
base = pe.OPTIONAL_HEADER.ImageBase
data = pe.__data__

def rva_to_off(rva):
    for s in pe.sections:
        va = s.VirtualAddress
        if va <= rva < va + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - va), s.Name
    return None, None

for target in (0x48240, 0x48200):
    off, name = rva_to_off(target)
    if off is None:
        print("no section for", hex(target)); continue
    code = data[off:off + 0x180]
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    print(f"=== {name} RVA 0x{target:x} ===")
    for i in md.disasm(code, base + target):
        print(f"{i.address:x}  {i.mnemonic} {i.op_str}")
        if i.address > base + target + 0x120: break
