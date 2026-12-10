#!/usr/bin/env python3
"""SWEEP-116 T3: disassemble pslist64 around the crash RVA 0xa966
(mov rdx,[rax+rcx*8], RAX=0) and the caller loop to identify the
name-array walk contract. Also RVA 0xa800-0xaa00 context."""
try:
    import pefile
except ImportError:
    import subprocess, sys
    subprocess.run([sys.executable, "-m", "pip", "install", "pefile", "capstone", "-q"])
    import pefile
from capstone import *

PE = "/home/z/my-project/workspace/miniwin-engineering/artifacts/sweep115/dl/pslist64.exe"
pe = pefile.PE(PE)
base = pe.OPTIONAL_HEADER.ImageBase
data = pe.__data__

def rva_to_off(rva):
    for s in pe.sections:
        va = s.VirtualAddress
        if va <= rva < va + max(s.Misc_VirtualSize, s.SizeOfRawData):
            return s.PointerToRawData + (rva - va), s.Name
    return None, None

off, name = rva_to_off(0xa800)
md = Cs(CS_ARCH_X86, CS_MODE_64)
code = data[off:off + 0x300]
print(f"=== {name.decode().strip(chr(0))} RVA 0xa800 (crash at 0xa966) ===")
for i in md.disasm(code, base + 0xa800):
    mark = " <<<" if i.address == base + 0xa966 else ""
    print(f"{i.address:x}  {i.mnemonic} {i.op_str}{mark}")
    if i.address > base + 0xaa80: break
