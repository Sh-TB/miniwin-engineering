#!/bin/bash
# M159 Phase 3 corpus runner — per-app MiniWin record.
# Usage: m159_corpus.sh <app-name> <exe-path>
ENG=/home/z/my-project/workspace/miniwin-engineering/minwin_loader
BASE=/home/z/my-project/workspace/miniwin-engineering
name="$1"; exe=$(readlink -f "$2")
cd /home/z/my-project/workspace/tracka
rm -rf "miniwin-results/$(basename "$exe")"
MW_GUI_EVENTS=1 MW_GUI_EVENTS_BUDGET=100 MW_GUI_EVENTS_PARK=1 timeout 38 "$ENG" "$exe" > "/tmp/m159_c_$name.log" 2>&1
rc=$?
res="/home/z/my-project/workspace/tracka/miniwin-results/$(basename "$exe")"
tr=$(grep -ao "chose lang=0x[0-9a-f]*\|first entry fallback" "$res/api_trace.json" 2>/dev/null | sort -u | tr '\n' ';')
fb=$(ls "$res/screenshots/" 2>/dev/null | wc -l)
crash=$(grep -ac "CRASH" "/tmp/m159_c_$name.log")
ls1=$(grep -ao "LoadStringW(id=[0-9]*) -> [0-9]* chars \"[^\"]*\"" "/tmp/m159_c_$name.log" 2>/dev/null | head -2 | tr '\n' ';')
printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\n" "$name" "$rc" "$crash" "$fb" "${tr:-none}" "${ls1:-none}" "$(basename "$exe")"
