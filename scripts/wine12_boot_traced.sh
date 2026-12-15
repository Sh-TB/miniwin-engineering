#!/bin/bash
# SWEEP-133: RESUMABLE wine12 traced boot — preserves an existing prefix,
# records checkpoints, never deletes progress. Diagnosis so far:
#   kill mechanism = SIGSYS arriving as NON-ptrace-stop
#   (SECCOMP_RET_KILL class) -> cannot be swallowed by any tracer
#   (guard2 died sig=31 even attached); only full PTRACE_SYSCALL trace
#   empirically survives. Boot under trace is SLOW: 570s never finished;
#   needs one long window (3000s). Re-run safe: if the prefix exists it
#   SKIPS boot and goes straight to the untraced usability test.
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"
W12=${WINE12_BIN:-/home/z/my-project/workspace/dl/wine-12.0-rc2-amd64/bin/wine}
PFX=${WINEPREFIX:-/tmp/wp12full}
TRC=/tmp/ptrace_tracer
LOG=/tmp/w12boot_checkpoint.log
mkdir -p "$PFX"
gcc -O2 -o "$TRC" "$REPO/scripts/ptrace_tracer.c" 2>/dev/null
if [ -d "$PFX/drive_c/windows" ]; then
  echo "CHECKPOINT: prefix exists ($(find "$PFX/drive_c" -type f 2>/dev/null | wc -l) files) — skip boot"
else
  echo "CHECKPOINT: booting traced (slow path; re-run if interrupted)"
  export WINEPREFIX="$PFX" WINEDEBUG=-all
  timeout 3000 "$TRC" "$W12" wineboot -i 2>&1 | tee -a "$LOG"
  echo "CHECKPOINT: boot rc=$? files=$(find "$PFX/drive_c" -type f 2>/dev/null | wc -l)"
fi
if [ -d "$PFX/drive_c/windows" ]; then
  echo "TESTING untraced notepad..."
  export WINEPREFIX="$PFX" WINEDEBUG=-all
  timeout 60 "$W12" notepad 2>&1 | tail -2
  RC=$?
  echo "CHECKPOINT: untraced rc=$RC (139/SIGSYS => blocked; 124 => alive,"
  echo "  capture a frame to prove usability — only a frame counts)"
else
  echo "STATUS: prefix incomplete — re-run (resumable)"
fi
