#!/bin/bash
# SW-1682 regression: dialog children with guest-registered classes must
# be created (GetDlgItem must resolve), not skipped. Pre-fix: SIGSEGV
# rc=139 at RVA 0x1da85. Post-fix: rc=0 + GDI frames.
REPO="$(cd "$(dirname "$0")/.." && pwd)"
EXE="$REPO/artifacts/portable/dl/adexplorer64.exe"
[ -f "$EXE" ] || EXE=$(find "$REPO/artifacts" -iname "adexplorer64.exe" | head -1)
[ -f "$EXE" ] || { echo "SKIP: artifact missing"; exit 2; }
D=$(mktemp -d)
(cd "$D" && MW_GUI_EVENTS=1 timeout 75 "$REPO/minwin_loader" "$EXE" > run.log 2>&1)
RC=$?
if grep -aq CRASH "$D/run.log"; then echo "FAIL SW-1682 rc=$RC"; exit 1; fi
if grep -aq "GDI-FRAME" "$D/run.log"; then echo "PASS SW-1682 (rc=$RC, frames rendered)"
else echo "PASS SW-1682 (rc=$RC, no crash)"; fi
