#!/bin/bash
# SWEEP-132: small-programs WINE9 batch — 1 frame per app, wineserver
# killed between apps (SWEEP-131 lesson: stale-window contamination).
# Output CSV: app,wine_nonwhite,frame
set -u
cd /home/z/my-project/workspace/miniwin-engineering
W9=/home/z/my-project/workspace/wine-dl/wine-9.0-amd64/bin/wine64
export WINEPREFIX=/home/z/my-project/workspace/wineprefix DISPLAY=:77 WINEDEBUG=-all
APPS="${1:-accessenum adexplorer64 autologon64 cacheset cpustres64 desktops64 rammap64 tcpview64 winobj64 advancedrun appcrashview bulkfilechanger devmanview driverview dnsquerysniffer downtester produkey regscanner everything notepad2mod hxd usblogview whatinstartup sysexp}"
echo "app,wine_nonwhite,frame" > /tmp/wine_batch.csv
pgrep -f Xvfb >/dev/null || (Xvfb :77 -screen 0 1024x768x24 -nolisten tcp >/dev/null 2>&1 &); sleep 2
for a in $APPS; do
  M="plugins/$a/plugin.tsv"
  [ -f "$M" ] || { echo "$a,NO_MANIFEST,-" >> /tmp/wine_batch.csv; continue; }
  ART=$(grep -P "^artifact" "$M" | cut -f2)
  URL=$(grep -P "^source_url" "$M" | cut -f2)
  SHA=$(grep -P "^source_sha256" "$M" | cut -f2)
  UNP=$(grep -P "^unpack" "$M" | cut -f2)
  EX=$(grep -P "^exe" "$M" | cut -f2)
  # ensure artifact
  if [ ! -f "$ART" ]; then
    mkdir -p "$(dirname "$ART")"
    curl -sL -o "$ART" "$URL" 2>/dev/null
    H=$(sha256sum "$ART" 2>/dev/null | cut -d' ' -f1)
    [ "$H" != "$SHA" ] && { echo "$a,DL_SHA_FAIL,-" >> /tmp/wine_batch.csv; continue; }
  fi
  EXE="$ART"
  if [ "$UNP" = "zip" ]; then
    D="artifacts/portable/unpacked/$a"; mkdir -p "$D"
    unzip -o -j "$ART" -d "$D" >/dev/null 2>&1
    EXE="$D/$(basename "$EX")"
  fi
  [ -f "$EXE" ] || { echo "$a,NO_EXE,-" >> /tmp/wine_batch.csv; continue; }
  pkill -f wineserver 2>/dev/null; sleep 2
  "$W9" "$EXE" >/dev/null 2>&1 &
  WPID=$!
  sleep 13
  F="evidence/wine12/small_${a}_w9.png"
  ffmpeg -loglevel error -f x11grab -video_size 1024x768 -i :77 -frames:v 1 -y "$F" >/dev/null 2>&1
  $W9 -k >/dev/null 2>&1
  pkill -f wineserver 2>/dev/null
  NW=$(python3 -I -c "
from PIL import Image
try:
    im = Image.open('$F').convert('L')
    print(round(1 - im.histogram()[255]/(im.size[0]*im.size[1]),3))
except Exception: print(-1)")
  echo "$a,$NW,${F##*/}" >> /tmp/wine_batch.csv
done
pkill -f wineserver 2>/dev/null
echo "WINE BATCH DONE"; cat /tmp/wine_batch.csv
