# M153 — Wine 12 Recovery Log

Chronological command log with exit codes; every claim in the root-cause doc traces to a line here.

## 1. Environment recovery
```
cd workspace/miniwin-engineering
git fetch origin && git merge-base HEAD origin/main   # = 242af849 = HEAD -> clone is STALE (ancestor), not diverged
git reset --hard origin/main                           # -> 43f3677 (M152 tip)
```
Inventory: only `wine-dl/wine-9.0-amd64.tar.xz` exists (Kron4ek 9.0). No wine 10/11/12 archives, logs, prefixes or build trees anywhere (`find … -iname "*wine-1[012]*"` → empty). Prior campaigns reused the 9.0 tarball because the original pinned URL (grep: `github.com/Kron4ek/Wine-Builds/releases/download/9.0/wine-9.0-staging-tkg-amd64.tar.xz` in docs/M144_REPORT.md ×3).

## 2. Upstream identification (2026-12-19)
- WineHQ: **12.0-rc3 released 2026-12-18** (web_search evidence).
- Kron4ek/Wine-Builds latest packaged RC: **12.0-rc2** (WebFetch of the releases page; rc3 tarball not yet published there). Assets include `wine-12.0-rc2-amd64.tar.xz` and `wine-12.0-rc2-amd64-wow64.tar.xz`.

## 3. Unified build: download → verify → fail → diagnose
```
curl -sL -o dl12/wine-12.0-rc2-amd64.tar.xz  <…>/12.0-rc2/wine-12.0-rc2-amd64.tar.xz
# 100,876,760 B; sha256 e807265f…  = matches release page
tar -xf … ; ./w12/bin/wine --version           # wine-12.0-rc2, rc=0
./w12/bin/wineserver --version                 # Wine 12.0-rc2, rc=0
WINEPREFIX=w12pfx ./w12/bin/wine wineboot --init   # rc=159 (SIGSYS), core dumped
grep Seccomp /proc/self/status                 # Seccomp: 2, filters: 1  (sandbox filter)
gcc scripts/m153_seccomp_probe.c && /tmp/m153_probe
# 27 candidate syscalls (435..463): ALL return ENOSYS/EFAULT — NONE killed
ulimit -c unlimited; wine wineboot --init      # core written
python3 scripts/m153_siginfo.py core           # (32-bit core, ELF32 parser)
# si_signo=31 SIGSYS, si_code=1 SYS_SECCOMP,
# si_call_addr=0x7d400013 (inside i386-unix/wine-preloader mapping, NT_FILE)
# si_syscall=243, si_arch=0x40000003 AUDIT_ARCH_I386  -> i386 set_thread_area
```

## 4. Wow64 recovery — full acceptance ladder
```
curl -sL -o dl12/wine-12.0-rc2-amd64-wow64.tar.xz …    # 98,535,308 B, sha256 f4b0b25f…
tar -xf … ; mv wine-12.0-rc2-amd64-wow64 w12w
WINEPREFIX=w12wpfx ./w12w/bin/wine --version            # wine-12.0-rc2 rc=0
WINEPREFIX=w12wpfx ./w12w/bin/wine wineboot --init      # rc=0  (benign winemenubuilder noise only)
./w12w/bin/wine reg query "HKLM\Software\Microsoft\Windows NT\CurrentVersion" /v ProductName
#   -> Windows 10 Pro
Xvfb :99 -screen 0 1024x768x24 &  ./w12w/bin/wine notepad &
ffmpeg -f x11grab … -> download/render/w12w_notepad.png  # INSPECTED: menu/edit/scrollbar/status render
```

## 5. State kept
- `wine-dl/w12/` = unified 12.0-rc2 (kept as evidence of the blocked layout; not usable here)
- `wine-dl/w12w/` + `w12wpfx` = the working wine 12
- `wine-dl/wine-9.0-amd64.tar.xz` (+ restored extraction) and `m148pfx` = untouched wine 9 fallback

## 6. Remaining external blocker (honest)
The unified build's i386-unix preloader needs `set_thread_area` (i386 nr 243); the sandbox seccomp policy kills it and cannot be modified from inside (no root). Until the policy changes, wine 12 here = **wow64 build only**.
