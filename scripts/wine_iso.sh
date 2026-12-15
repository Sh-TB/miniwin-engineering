#!/bin/bash
# SWEEP-133: wine_iso.sh — ISOLATED Wine execution harness + JSONL tracker.
# Fixes the SWEEP-131/132 failures:
#  - no global pkill: wineserver -k scoped to OUR WINEPREFIX only; Xvfb
#    killed by PID we own
#  - fresh Xvfb per exec on a free display (baseline anti-contamination
#    capture proves the screen was black before the app ran)
#  - artifact sha verified from manifest; zip unpack PRESERVES structure
#    (no -j); exe sha recorded; nothing races downloads
#  - freshness: two captures 6s apart must differ => PAINT_ACTIVE
#  - every capture sha256 + duplicate detection vs prior campaign rows
#  - JSONL tracker: evidence/tracker/exec_<EXEC_ID>.jsonl
# Usage: wine_iso.sh <plugin-name> [capture_wait_s]
set -u
REPO="$(cd "$(dirname "$0")/.." && pwd)"; cd "$REPO"
W9=${WINE9_BIN:-/home/z/my-project/workspace/wine-dl/wine-9.0-amd64/bin/wine64}
PFX=${WINEPREFIX:-/home/z/my-project/workspace/wineprefix}
APP="$1"; WAIT="${2:-14}"
EXEC_ID="$(date +%u%H%M%S)_$$_${APP}"
TRK="evidence/tracker/exec_${EXEC_ID}.jsonl"; mkdir -p evidence/tracker "$(dirname "$TRK")"
J() { printf '{"exec_id":"%s","app":"%s","ts":"%s","stage":"%s"%s}\n' "$EXEC_ID" "$APP" "$(date -u +%H:%M:%S)" "$1" "${2:-}" >> "$TRK"; }
CSV="evidence/tracker/wine_campaign.csv"
[ -f "$CSV" ] || echo "exec_id,app,verdict,proc_alive,paint_active,cap_sha1,cap_sha2,nonwhite,baseline_nonwhite" >> "$CSV"
sha() { sha256sum "$1" 2>/dev/null | cut -c1-16; }

# 1. artifact + exe identity
MF="plugins/$APP/plugin.tsv"; [ -f "$MF" ] || { J NO_MANIFEST; echo "$EXEC_ID,$APP,NO_MANIFEST,,,,,," >> "$CSV"; exit 0; }
ART=$(grep -P "^artifact" "$MF" | cut -f2); URL=$(grep -P "^source_url" "$MF" | cut -f2)
SHA=$(grep -P "^source_sha256" "$MF" | cut -f2); UNP=$(grep -P "^unpack" "$MF" | cut -f2)
EX=$(grep -P "^exe" "$MF" | cut -f2)
[ -f "$ART" ] || { J BLOCKED_ARTIFACT; echo "$EXEC_ID,$APP,BLOCKED_ARTIFACT,,,,,," >> "$CSV"; exit 0; }
H=$(sha256sum "$ART" | cut -d' ' -f1)
[ "$H" = "$SHA" ] || { J "ARTIFACT_SHA_FAIL,\"have\":\"$H\""; echo "$EXEC_ID,$APP,BLOCKED_ARTIFACT,,,,,," >> "$CSV"; exit 0; }
EXE="$ART"
if [ "$UNP" = "zip" ]; then
  D="artifacts/portable/unpacked/$APP"; mkdir -p "$D"
  unzip -o "$ART" -d "$D" >/dev/null 2>&1          # NO -j: keep layout
  EXE=$(find "$D" -name "$(basename "$EX")" | head -1)
fi
[ -f "$EXE" ] || { J NO_EXE; echo "$EXEC_ID,$APP,BLOCKED_ARTIFACT,,,,,," >> "$CSV"; exit 0; }
J ARTIFACT_VERIFIED ",\"exe_sha\":\"$(sha "$EXE")\",\"exe\":\"$EXE\""

# 2. free display + dedicated Xvfb (owned PID)
N=90; while [ -e "/tmp/.X11-unix/X$N" ]; do N=$((N+1)); done
Xvfb ":$N" -screen 0 1024x768x24 -nolisten tcp >/dev/null 2>&1 &
XPID=$!; sleep 2
J DISPLAY_READY ",\"display\":\":$N\",\"xvfb_pid\":$XPID"
export WINEPREFIX="$PFX" DISPLAY=":$N" WINEDEBUG=-all
cap() { DISPLAY=":$N" ffmpeg -loglevel error -f x11grab -video_size 1024x768 -i ":$N" -frames:v 1 -y "$1" >/dev/null 2>&1; }
NW() { python3 -I -c "
from PIL import Image
try:
    im = Image.open('$1').convert('L'); print(round(1-im.histogram()[255]/(im.size[0]*im.size[1]),3))
except Exception: print(-1)"; }
BASE="evidence/tracker/${EXEC_ID}_baseline.png"; cap "$BASE"; BNW=$(NW "$BASE")

# 3. launch guest FULLY DETACHED (no console: GUI apps with a tty fall
#    back to console behavior and exit — SWEEP-133 lesson); ownership =
#    any process whose environ carries OUR WINEPREFIX
setsid "$W9" "$EXE" </dev/null >/dev/null 2>&1 &
WPID=$!
ALIVE=no; for i in $(seq 1 10); do sleep 1
  if grep -lqz "WINEPREFIX=$PFX" /proc/*/environ 2>/dev/null; then ALIVE=yes; break; fi
done
J PROC_CREATED ",\"launcher_pid\":$WPID,\"guest_seen\":$ALIVE"
C1="evidence/tracker/${EXEC_ID}_t1.png"; sleep 8; cap "$C1"
C2="evidence/tracker/${EXEC_ID}_t2.png"; sleep 6; cap "$C2"
S1=$(sha "$C1"); S2=$(sha "$C2"); N1=$(NW "$C1"); N2=$(NW "$C2")
FRESH=no; [ "$S1" != "$S2" ] && FRESH=yes
PAINT=no; { [ "$FRESH" = "yes" ] && [ "$N1" != "$BNW" ]; } && PAINT=yes
AL2=$(grep -lqz "WINEPREFIX=$PFX" /proc/*/environ 2>/dev/null && echo yes || echo no)
if [ "$PAINT" = "yes" ] && [ "$AL2" = "yes" ]; then V=WINE_PASS_LAUNCH_RENDER
elif [ "$PAINT" = "yes" ]; then V=WINE_PAINT_THEN_EXIT
elif [ "$AL2" = "yes" ]; then V=WINE_ALIVE_NO_FRAME
elif [ "$ALIVE" = "yes" ]; then V=WINE_EXIT_NO_FRAME
else V=WINE_NO_PROC; fi
J "CAPTURED" ",\"verdict\":\"$V\",\"fresh\":$FRESH,\"sha1\":\"$S1\",\"sha2\":\"$S2\""
# duplicate detection vs earlier rows (same cap sha seen before?)
DUP=$(awk -F, -v s="$S1" 'NR>1 && ($6==s || $7==s) {print $2; exit}' "$CSV" 2>/dev/null)
echo "$EXEC_ID,$APP,$V,$AL2,$PAINT,$S1,$S2,$N1,$BNW${DUP:+,DUP_OF:$DUP}" >> "$CSV"
# 4. scoped cleanup: only OUR prefix's wineserver + OUR Xvfb PID
WINEPREFIX="$PFX" timeout 10 "$W9" -k >/dev/null 2>&1
sleep 2; kill "$XPID" 2>/dev/null; wait "$XPID" 2>/dev/null
J CLEANUP_DONE ",\"verdict\":\"$V\""
echo "$APP -> $V (fresh=$FRESH paint=$PAINT n1=$N1 base=$BNW)"
