#!/bin/bash
# SWEEP-126: Wine reference tracker — runs a corpus exe under Wine 9.0
# (x64 build), captures the render via ffmpeg x11grab, saves PNG.
# Usage: scripts/wine_tracker.sh <app-without-exe> [seconds]
set -u
cd "$(dirname "$0")/.."
APP="$1"
SECS="${2:-25}"
WL=/home/z/my-project/workspace/wine-dl/wine-9.0-amd64
export WINEPREFIX=/home/z/my-project/workspace/wineprefix
export WINEDEBUG=-all
export DISPLAY=:77
EXE="artifacts/portable/dl/$APP.exe"
if [ ! -f "$EXE" ]; then echo "NOART $APP"; exit 2; fi
mkdir -p evidence/wine "$WINEPREFIX" /tmp/xvfb-fb
# dedicated Xvfb (fbdir trick not needed; ffmpeg grabs)
if ! xdpyinfo -display :77 >/dev/null 2>&1; then
  (Xvfb :77 -screen 0 1024x768x24 -nolisten tcp >/dev/null 2>&1 &)
  sleep 2
fi
# run the app (async); Wine renderer writes to :77
"$WL/bin/wine64" "$EXE" >/tmp/wine_$APP.log 2>&1 &
WPID=$!
sleep "$SECS"
ffmpeg -loglevel error -f x11grab -video_size 1024x768 -i :77 \
  -frames:v 1 -y "evidence/wine/$APP.png" >/dev/null 2>&1
sleep 1
kill $WPID 2>/dev/null
"$WL/bin/wine64" -k >/dev/null 2>&1 || true
sleep 1
python3 -I -c "
from PIL import Image
import os
p = 'evidence/wine/$APP.png'
if os.path.exists(p):
    im = Image.open(p).convert('RGB')
    ex = im.getextrema()
    print('$APP png', im.size, 'extrema', ex)
else:
    print('$APP NO PNG')"
