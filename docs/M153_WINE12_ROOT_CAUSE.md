# M153 — Wine 12 Root Cause Investigation

**Verdict (evidence-backed): Wine 12 was never previously obtained — and when it is, the unified (non-wow64) build is killed by the sandbox seccomp filter on one specific syscall; the wow64 build runs.**

## Phase 0 — recovered environment inventory (evidence)

| artifact | state |
|---|---|
| repo | local clone was 3 commits BEHIND origin/main (merge-base = HEAD itself → stale, not diverged); reset to `43f3677` (M152 tip) |
| wine installations | ONLY `workspace/wine-dl/wine-9.0-amd64.tar.xz` (Kron4ek Wine-Builds 9.0) + partial extraction; NO wine 10/11/12 archives anywhere in the project |
| wine 12 build logs | none exist |
| wine 12 failed-execution logs | none exist |
| prefixes | `m148pfx` (wine 9, seeded EULA, intact), `wineprefix` (legacy) |
| prior attempts / workarounds that forced wine 9 | the original download command pinned `Kron4ek/Wine-Builds/releases/download/9.0/wine-9.0-staging-tkg-amd64.tar.xz` (grep evidence: docs/M144_REPORT.md, 3 hits). Every later campaign (M143–M152) reused that tarball. |

**Why "Wine 12 does not run" was never diagnosed before: there was nothing to run.** No download, no build, no prefix, no log ever existed for Wine 10/11/12 in this environment. (Empty-result evidence: `find /home/z/my-project -maxdepth 5 -iname "*wine-1[012]*"` → 0 artifacts.)

## Phase 1 — the actual failure, layer by layer (wine 12.0-rc2 unified build)

Upstream state verified 2026-12-19: WineHQ released **12.0-rc3 on 2026-12-18**; Kron4ek/Wine-Builds' newest packaged RC = **12.0-rc2** (12.0-rc3 tarball not yet published there).

### A. Binary integrity
- `wine-12.0-rc2-amd64.tar.xz` (100,876,760 B) downloaded from github.com/Kron4ek/Wine-Builds/releases/download/12.0-rc2 — **sha256 prefix `e807265f` matches the release page**.
- `./w12/bin/wine --version` → `wine-12.0-rc2`, **rc=0** — the binary executes, identity correct, no mixed-version files.

### C. Runtime infrastructure — where it actually dies
| step | result |
|---|---|
| `wineserver --version` | rc=0 |
| `wine --version` | rc=0 |
| `wine wineboot --init` | **rc=159 (SIGSYS "Bad system call"), core dumped** |
| `wine reg query` | rc=159 (same) |
| `wine notepad` | rc=159 (same) |

### The precise root cause (from the core dump, not a guess)
`wineboot` died with SIGSYS; the core (ELF32, `i386-unix/wine-preloader` per NT_FILE) was parsed directly:
- `si_signo=31 (SIGSYS)`, `si_code=1 (SYS_SECCOMP)`
- `si_call_addr=0x7d400013` — inside the mapped `w12/lib/wine/i386-unix/wine-preloader`
- `si_syscall=243`, `si_arch=0x40000003 (AUDIT_ARCH_I386)` → **i386 syscall 243 = `set_thread_area`**

The sandbox runs one seccomp filter (`/proc/self/status`: Seccomp=2). A fork-per-syscall probe (`scripts/m153_seccomp_probe.c`) proved that every syscall NEW to kernels 5.11–6.7 (clone3…futex_waitv, epoll_pwait2, map_shadow_stack, futex_wake/wait/requeue…) **returns ENOSYS/EFAULT — none are killed**. The filter kills a specific KNOWN syscall: `set_thread_area` on the 32-bit side.

### Why Wine 9 runs and Wine 12 does not
- Wine 9.0 (Kron4ek `-amd64` build) ships only 64-bit unix components (`wine64`, `wine64-preloader`); its 64-bit preloader uses `arch_prctl(ARCH_SET_GS)` — never touches `set_thread_area`.
- Wine 12's unified build spawns the **i386-unix preloader** for its 32-bit support layer, whose first TEB setup call is `set_thread_area` → instant SIGSYS.
- NOT a Wine 12 bug: an environment/sandbox × build-layout conflict, with a documented escape hatch.

## Phase 2 — recovery (verified, not just installed)

`wine-12.0-rc2-amd64-wow64.tar.xz` (98,535,308 B, sha256 prefix `f4b0b25f`) — Wine's **wow64 mode runs 32-bit Windows code inside pure 64-bit unix processes**, eliminating the i386-unix preloader and the killed syscall.

| acceptance step | result |
|---|---|
| `./w12w/bin/wine --version` | `wine-12.0-rc2`, rc=0 |
| `wine wineboot --init` (fresh `w12wpfx`) | **rc=0** (only benign `winemenubuilder` noise) |
| registry identity | `ProductName = Windows 10 Pro` |
| `wine notepad` on Xvfb :99 | window created + rendered; screenshot `download/render/w12w_notepad.png` inspected: menu bar, edit client, scrollbars, `Ln 1, Col 1` status bar |
| isolation | separate tree (`wine-dl/w12w/`), separate prefix (`w12wpfx`); wine 9 tarball + `m148pfx` preserved untouched |

**Wine 12 is recovered and independently verified.** The remaining external limitation is recorded: only the wow64 build can run here; the unified build needs a sandbox policy change (allow i386 `set_thread_area`) that this environment cannot make.
