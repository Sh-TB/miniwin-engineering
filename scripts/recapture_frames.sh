#!/usr/bin/env bash
# SWEEP-121: re-capture GUI frames for the 9 frame-capable tools.
# Copies each tool's screenshots to download/screenshots/<tool>/ and logs verdicts.
set -u
cd "$(dirname "$0")/.."
OUT=evidence/sweep121_frames.tsv
: > "$OUT"
for p in rammap64 vmmap64 bginfo64 desktops64 volumouse adexplorer64 disk2vhd64 filetypesman winlister; do
    v=$(timeout 400 bash scripts/plugin_run.sh "$p" 2>&1 | grep -a "VERDICT:" | head -1 | sed 's/.*VERDICT: //' | cut -c1-52)
    n=0
    src="miniwin-results/$p.exe/screenshots"
    if [ -d "$src" ]; then
        mkdir -p "/home/z/my-project/download/screenshots/$p"
        for f in "$src"/*; do
            [ -f "$f" ] || continue
            n=$((n+1))
            cp "$f" "/home/z/my-project/download/screenshots/$p/$(basename "$f")"
        done
    fi
    printf '%s\t%s\tframes_copied=%d\n' "$p" "$v" "$n" | tee -a "$OUT"
done
echo "DONE" | tee -a "$OUT"
