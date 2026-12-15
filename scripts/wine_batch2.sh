#!/bin/bash
# SWEEP-132c: wine batch v2 — FRESH Xvfb per app (kills the stale-frame
# contamination: leftover windows persist in the X framebuffer after
# wineserver death). 11s capture. Output: /tmp/wine_batch2.csv
set -u
cd /home/z/my-project/workspace/miniwin-engineering
W9=/home/z/my-project/workspace/wine-dl/wine-9.0-amd64/bin/wine64
export WINEPREFIX=/home/z/my-project/workspace/wineprefix WINEDEBUG=-all
APPS="${1:-accessenum adexplorer64 autologon64 cacheset cpustres64 desktops64 rammap64 tcpview64 winobj64 advancedrun appcrashview bulkfilechanger devmanview driverview dnsquerysniffer downtester produkey regscanner everything notepad2mod hxd usblogview whatinstartup sysexp}"
echo "app,wine_nonwhite,frame" > /tmp/wine_batch2.csv
for a in $APPS; do
  M="plugins/$a/plugin.tsv"
  [ -f "$M" ] || { echo "$a,NO_MANIFEST,-" >> /tmp/wine_batch2.csv; continue; }
  ART=$(grep -P "^artifact" "$M" | cut -f2)
  URL=$(grep -P "^source_url" "$M" | cut -f2)
  SHA=$(grep -P "^source_sha256" "$M" | cut -f2)
  UNP=$(grep -P "^unpack" "$M" | cut -f2)
  EX=$(grep -P "^exe" "$M" | cut -f2)
  if [ ! -f "$ART" ]; then
    mkdir -p "$(dirname "$ART")"
    curl -sL -o "$ART" "$URL" 2>/dev/null
    H=$(sha256sum "$ART" 2>/dev/null | cut -d' ' -f1)
    [ "$H" != "$SHA" ] && { echo "$a,DL_SHA_FAIL,-" >> /tmp/wine_batch2.csv; continue; }
  fi
  EXE="$ART"
  if [ "$UNP" = "zip" ]; then
    D="artifacts/portable/unpacked/$a"; mkdir -p "$D"
    unzip -o -j "$ART" -d "$D" >/dev/null 2>&1
    EXE="$D/$(basename "$EX")"
  fi
  [ -f "$EXE" ] || { echo "$a,NO_EXE,-" >> /tmp/wine_batch2.csv; continue; }
  # FRESH Xvfb — black screen, no leftovers
  pkill -f wineserver 2>/dev/null; pkill Xvfb 2>/dev/null; sleep 1
  Xvfb :78 -screen 0 1024x768x24 -nolisten tcp >/dev/null 2>&1 &
  XPID=$!; sleep 2
  DISPLAY=:78 "$W9" "$EXE" >/dev/null 2>&1 &
  sleep 11
  F="evidence/wine12/small_${a}_w9.png"
  DISPLAY=:78 ffmpeg -loglevel error -f x11grab -video_size 1024x768 -i :78 -frames:v 1 -y "$F" >/dev/null 2>&1
  $W9 -k >/dev/null 2>&1; pkill -f wineserver 2>/dev/null; kill $XPID 2>/dev/null
  NW=$(python3 -I -c "
from PIL import Image
try:
    im = Image.open('$F').convert('L')
    print(round(1 - im.histogram()[255]/(im.size[0]*im.size[1]),3))
except Exception: print(-1)")
  echo "$a,$NW,${F##*/}" >> /tmp/wine_batch2.csv
done
pkill -f wineserver 2>/dev/null; pkill Xvfb 2>/dev/null
echo "WINE BATCH2 DONE"; cat /tmp/wine_batch2.csv
