#!/usr/bin/env bash
# SWEEP-119: run every SWEEP-119 batch plugin through the standard battery.
# CLI-class tools first (fast exits), then GUI-class (timeout-heavy).
# Appends "name<TAB>verdict" lines to evidence/portable_battery_results.tsv.
set -u
cd "$(dirname "$0")/.."
OUT=evidence/portable_battery_results.tsv
: > "$OUT"
new_plugins=$(grep -l "SWEEP-119" plugins/*/plugin.tsv | xargs -n1 dirname | xargs -n1 basename)
cli=""; gui=""
for p in $new_plugins; do
    if grep -aq "timeout	75" "plugins/$p/plugin.tsv" 2>/dev/null; then cli="$cli $p"; else gui="$gui $p"; fi
done
echo "== CLI-class: $cli" | tee -a "$OUT"
for p in $cli; do
    v=$(timeout 500 bash scripts/plugin_run.sh "$p" 2>&1 | grep -a "VERDICT:" | head -1 | sed 's/.*VERDICT: //' | cut -c1-60)
    printf '%s\t%s\n' "$p" "$v" | tee -a "$OUT"
done
echo "== GUI-class: $gui" | tee -a "$OUT"
for p in $gui; do
    v=$(timeout 500 bash scripts/plugin_run.sh "$p" 2>&1 | grep -a "VERDICT:" | head -1 | sed 's/.*VERDICT: //' | cut -c1-60)
    printf '%s\t%s\n' "$p" "$v" | tee -a "$OUT"
done
echo "== DONE" | tee -a "$OUT"
