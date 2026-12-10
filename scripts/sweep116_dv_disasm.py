#!/usr/bin/env python3
"""SWEEP-116 T4: disassemble DriverView.exe around the crash frame
(guest EIP=0x40930b, EBP=0, cmp [ebp-4],0 at 0x409307)."""
try:
    import pefile
except ImportError:
    import subprocess, sys
    subprocess.run([sys.executable, "-m", "pip", "install", "pefile", "capstone", "-q"])
    import pefile
from capstone import *

PE = "/home/z/my-project/workspace/miniwin-engineering/artifacts/sweep115/dl/driverview.x/DriverView.exe"
pe = pefile.PE(PE)
base = pe.OPTIONAL_HEADER.ImageBase
data = pe.__data__

def rva_to_off(rva):
    for s in pe.sections:
        va = s.VirtualAddress
        if va <= rva < va + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - va), s.Name
    return None, None

off, name = rva_to_off(0x4092a0)
if off is None:
    print("no section"); raise SystemExit(1)
md = Cs(CS_ARCH_X86, CS_MODE_32)
print(f"=== {name} RVA 0x4092a0 ===")
for i in md.disasm(data[off:off + 0x100], base + 0x4092a0):
    mark = " <<<" if i.address == base + 0x409307 else ""
    print(f"{i.address:x}  {i.mnemonic} {i.op_str}{mark}")
    if i.address > base + 0x409330: break
