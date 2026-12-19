#!/usr/bin/env python3
# M153: parse NT_SIGINFO out of a Linux core — si_syscall (SIGSYS seccomp kill)
import struct, sys

path = sys.argv[1] if len(sys.argv) > 1 else '/home/z/my-project/workspace/wine-dl/core'
d = open(path, 'rb').read()
assert d[:4] == b'\x7fELF'
is64 = d[4] == 2
# program headers
e_phoff = struct.unpack_from('<Q', d, 0x20)[0]
e_phentsize = struct.unpack_from('<H', d, 0x36)[0]
e_phnum = struct.unpack_from('<H', d, 0x38)[0]
for i in range(e_phnum):
    off = e_phoff + i * e_phentsize
    p_type = struct.unpack_from('<I', d, off)[0]
    p_offset = struct.unpack_from('<Q', d, off + 0x08)[0]
    p_filesz = struct.unpack_from('<Q', d, off + 0x18)[0]
    if p_type != 4:  # PT_NOTE
        continue
    p = p_offset
    end = p_offset + p_filesz
    while p < end:
        namesz, descsz, ntype = struct.unpack_from('<III', d, p)
        name = d[p + 12:p + 12 + namesz].rstrip(b'\0')
        desc = p + 12 + ((namesz + 3) & ~3)
        if ntype == 0x534 and name == b'CORE':  # NT_SIGINFO
            si = d[desc:desc + descsz]
            signo, serrno, code = struct.unpack_from('<iii', si, 0)
            call_addr = struct.unpack_from('<Q', si, 16)[0]
            syscall_n = struct.unpack_from('<i', si, 24)[0]
            arch = struct.unpack_from('<I', si, 28)[0]
            archname = {3: 'i386', 62: 'x86_64'}.get(arch, str(arch))
            print(f'SIGINFO: signo={signo} (SIGSYS=31) code={code} (SYS_SECCOMP=1)')
            print(f'  si_call_addr=0x{call_addr:x}  si_syscall={syscall_n}  si_arch={archname}')
            sys.exit(0)
        p = desc + ((descsz + 3) & ~3)
print('NT_SIGINFO not found')
