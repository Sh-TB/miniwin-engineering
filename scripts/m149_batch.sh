#!/bin/bash
# M149 Phase 7: the priority-app batch with the full fix stack, honest verdicts.
set -u
cd /home/z/my-project/workspace/miniwin-engineering || exit 1
OUT=artifacts/m149/batch; mkdir -p "$OUT"
ENV="MINWIN_WINEPREFIX=/home/z/my-project/workspace/m148pfx MINWIN_OSVER=10.0 MW_GUI_EVENTS=1 MW_GUI_EVENTS_BUDGET=220 MW_GUI_EVENTS_PARK=1 MW_GUI_KEYS=68,79,67 MW_GUI_KEY_EVERY=7"
run() {
    local name="$1" guest="$2"
    rm -rf "miniwin-results/${name}.exe"
    env $ENV timeout 50 ./minwin_loader "$guest" > "$OUT/$name.out" 2>&1
    local rc=$?
    local T="miniwin-results/${name}.exe/api_trace.json"
    cp "$T" "$OUT/$name.trace.json" 2>/dev/null
    local fr=$(ls miniwin-results/${name}.exe/screenshots/ 2>/dev/null | wc -l)
    local crash=$(grep -cE "CRASH|SIGSEGV" "$OUT/$name.out" 2>/dev/null || echo 0)
    echo "$name rc=$rc frames=$fr crash=$crash"
}
run WinRAR  "$(pwd)/artifacts/app3/winrar/WinRAR.exe"
run Everything "$(pwd)/artifacts/sweep050/stage/everything/Everything.exe"
run putty   "$(pwd)/artifacts/sweep50/dl/putty/putty.exe"
run Bginfo64 "$(pwd)/artifacts/sweep50/dl/bginfo64/Bginfo64.exe"
run RAMMap64 "$(pwd)/artifacts/sweep50/dl/rammap64/RAMMap64.exe"
