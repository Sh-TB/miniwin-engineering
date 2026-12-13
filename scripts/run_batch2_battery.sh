#!/usr/bin/env bash
# SWEEP-120: battery for batch#2 plugins + args-retest of the rc=255 usage family.
set -u
cd "$(dirname "$0")/.."
OUT=evidence/portable_batch2_results.tsv
: > "$OUT"
echo "== batch2 battery ==" | tee -a "$OUT"
for p in procdump64 procexp64 autorunsc64 procmon64 diskusage64 filetypesman iconsext specialfoldersview winlister runasdate regfileexport regdllview installedcodec usblogview qdir; do
    v=$(timeout 500 bash scripts/plugin_run.sh "$p" 2>&1 | grep -a "VERDICT:" | head -1 | sed 's/.*VERDICT: //' | cut -c1-52)
    printf '%s\t%s\n' "$p" "$v" | tee -a "$OUT"
done
echo "== args-retest (usage family) ==" | tee -a "$OUT"
declare -A ARGS=(
  [hex2dec64]="0x41" [du64]="-nobanner ." [junction64]="." [contig64]="-a -nobanner ."
  [adrestore]="-nobanner" [efsdump64]="." [logonsessions64]="-nobanner" [pendmoves64]="-nobanner"
  [regdelnull64]="-nobanner HKCU" [regjump]="HKCU" [psgetsid64]="-nobanner" [handle64]="-nobanner -a"
  [accesschk64]="-nobanner" [psexec64]="-nobanner" [psping64]="-nobanner" [psshutdown64]="-nobanner"
  [pspasswd64]="-nobanner" [pssuspend64]="-nobanner"
  [strings64]="-nobanner artifacts/portable/dl/strings64.exe"
  [sigcheck64]="-nobanner artifacts/portable/dl/sigcheck64.exe"
)
for p in "${!ARGS[@]}"; do
    sed -i "s/^args\t.*/args\t${ARGS[$p]//|/\\|}/" "plugins/$p/plugin.tsv"
    v=$(timeout 500 bash scripts/plugin_run.sh "$p" 2>&1 | grep -a "VERDICT:" | head -1 | sed 's/.*VERDICT: //' | cut -c1-52)
    printf '%s\t%s\targs=[%s]\n' "$p" "$v" "${ARGS[$p]}" | tee -a "$OUT"
done
echo "== DONE" | tee -a "$OUT"
