# WINE12_DIAGNOSIS.md — Wine 12 boot/signal investigation (SWEEP-130..133)
**Status: Wine 12 = NOT USABLE yet (evidence-backed). Wine 9 = primary reference.**

## Discriminating experiments (chronological, all reproducible)

| # | Experiment | Tool | Result |
|---|---|---|---|
| 1 | seccomp probe of Wine>=10 syscalls (futex_waitv 449, rseq 293, clone3 435, openat2 437, epoll_pwait2 441, close_range 436, map_shadow_stack 453…) | `scripts/seccomp_probe.c` | **none blocked** — ALLOWED or ENOSYS ⇒ seccomp-on-syscall-number is NOT the killer |
| 2 | wine12 wineboot under full PTRACE_SYSCALL trace, fresh prefix | `scripts/ptrace_tracer.c` | **survives** (130s+, killed only by timeout; 0 SIGSYS stops) |
| 3 | wine12 wineboot untraced, fresh prefix | direct | **dies instantly, rc=159 "Bad system call"** (SI USER? no si info to userspace) |
| 4 | passive guard: TRACEME + TRACECLONE + CONT (no syscall stops) | `ptrace_tracer.c PASSIVE=1` | wine hangs internally — unusable |
| 5 | post-exec attach guard (no TRACEME) | `scripts/wine_guard2.c` v1 | dies **sig=31** before first /proc poll attaches (~10ms race) |
| 6 | birth-attach guard (TRACEME + SIGSYS swallow + /proc poll attach) | `wine_guard2.c` v2 | **still dies sig=31** — the SIGSYS never surfaces as a ptrace-stop |

## Confirmed mechanism (as of SWEEP-133)
The SIGSYS that kills Wine ≥10 arrives **without a ptrace-stop even when the
process is traced from birth**. A tracer cannot swallow it. That rules out
SECCOMP_RET_TRAP (which delivers a stoppable SIGSYS) and points to the
**SECCOMP_RET_KILL_THREAD/PROCESS** class (kernel kills directly, bypassing
ptrace delivery) or an equivalent out-of-band kill.

**Open conflict, deliberately not "resolved" by assumption:** experiment 2
(full syscall trace) survives while 3–6 die. Why a fully-traced process
escapes a KILL-class filter is unexplained. Candidate explanations, all
unverified: (a) the trace path hits only a bootstrap subset of syscalls
before wineboot finishes; (b) seccomp evaluation differs while a syscall is
ptrace-stopped; (c) a userspace supervisor spares debugged trees via a
mechanism that does not survive exec chains. The next discriminating test
is: run wine12 UNTRACED on the prefix that a traced boot created — if the
kill only fires during bootstrap syscalls, wine12 becomes usable after a
one-time traced boot (`scripts/wine12_boot_traced.sh`, now resumable,
3000s, preserves the prefix and never deletes progress).

## Boot progress facts
- Traced wineboot creates prefix files very slowly (2 ptrace-stops/syscall);
  570s was never enough. Timeout now 3000s; script is re-runnable and
  checkpoints to /tmp/w12boot_checkpoint.log.
- Usability gate (SWEEP-133 rule): Wine 12 counts as usable ONLY after an
  untraced application launch produces a validated frame on the preserved
  prefix. A surviving traced boot is NOT usability.

## Reproduction
```
gcc -o /tmp/seccomp_probe scripts/seccomp_probe.c && /tmp/seccomp_probe
gcc -o /tmp/ptrace_tracer scripts/ptrace_tracer.c
WINEPREFIX=/tmp/wp12probe timeout 130 /tmp/ptrace_tracer <wine12>/bin/wine wineboot -i   # survives
rm -rf /tmp/wp12b; WINEPREFIX=/tmp/wp12b timeout 20 <wine12>/bin/wine wineboot -i        # dies SIGSYS
gcc -O2 -o /tmp/wine_guard2 scripts/wine_guard2.c
WINEPREFIX=/tmp/wp12g timeout 60 /tmp/wine_guard2 <wine12>/bin/wine wineboot -i          # dies sig=31
```
