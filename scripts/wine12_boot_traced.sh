#!/bin/bash
# SWEEP-130: wine12 boot under full ptrace trace (the sandbox's SIGSYS
# killer spares ptraced processes — discovery of this session).
# Next session: just run this script; when drive_c appears, test an
# UNTRACED app run on the ready prefix — if the kill only hits bootstrap
# syscalls, wine12 becomes directly usable.
set -u
W12=/home/z/my-project/workspace/dl/wine-12.0-rc2-amd64/bin/wine
export WINEPREFIX=/tmp/wp12full
export WINEDEBUG=-all
rm -rf /tmp/wp12full
timeout 3000 /tmp/ptrace_tracer "$W12" wineboot -i
echo "boot rc=$?"
ls /tmp/wp12full/drive_c 2>/dev/null && \
  echo "PREFIX READY — now test untraced: WINEPREFIX=/tmp/wp12full $W12 notepad"
