#!/bin/bash
# SWEEP-127: Wine install+run tracker (Wine 12 blocked by sandbox kernel
# SIGSYS — falls back to the working wine-9.0-amd64 build).
# Usage: scripts/wine12_install_run.sh <name> <setup.exe> <installed-exe-rel> [switch]
# Captures TWO frames per app: the installer window and the installed app.
set -u
cd "$(dirname "$0")/.."
NAME="$1"; SETUP="$2"; INSTALLED="$3"; SWITCH="${4:-/S}"
WL=$(ls -d /home/z/my-project/workspace/wine-dl/wine-9.0*/bin | head -1)
WB="$WL/wine64"; [ -x "$WB" ] || WB="$WL/wine"
# wine-12 core dumps (kernel 5.10 SIGSYS) even though --version probes OK —
# the working build is wine-9.0; do NOT auto-prefer 12 here (SWEEP-127 note).
export WINEPREFIX=/home/z/my-project/workspace/wineprefix
export WINEDEBUG=-all
export DISPLAY=:78
mkdir -p evidence/wine12 /tmp/xvfb78
if ! xdpyinfo -display :78 >/dev/null 2>&1; then
  (Xvfb :78 -screen 0 1024x768x24 -nolisten tcp >/dev/null 2>&1 &)
  sleep 2
fi
CAP() { ffmpeg -loglevel error -f x11grab -video_size 1024x768 -i :78 \
  -frames:v 1 -y "$1" >/dev/null 2>&1; }
echo "=== INSTALL $NAME (wine: $WB)"
"$WB" "/home/z/my-project/workspace/dl/$SETUP" $SWITCH >/tmp/w12inst_$NAME.log 2>&1 &
sleep 12
CAP "evidence/wine12/${NAME}_setup.png"
# wait for the installed exe to appear (max 100s)
for i in $(seq 1 25); do
  [ -f "$WINEPREFIX/drive_c/$INSTALLED" ] && break
  sleep 4
done
wait 2>/dev/null
if [ ! -f "$WINEPREFIX/drive_c/$INSTALLED" ]; then
  echo "INSTFAIL $NAME (no $INSTALLED)"; CAP "evidence/wine12/${NAME}_setup2.png"
  exit 2
fi
echo "installed: $INSTALLED — launching app"
"$WB" "C:\\$INSTALLED" >/tmp/w12run_$NAME.log 2>&1 &
sleep 24
CAP "evidence/wine12/${NAME}_app.png"
"$WB" -k >/dev/null 2>&1 || true
sleep 1
python3 -I -c "
from PIL import Image
import os
for p in ['evidence/wine12/${NAME}_setup.png','evidence/wine12/${NAME}_app.png']:
    if os.path.exists(p):
        im = Image.open(p).convert('RGB')
        nw = 1 - im.convert('L').histogram()[255] / (im.size[0]*im.size[1])
        print('$NAME', os.path.basename(p), 'size', im.size, 'nonwhite', round(nw,3))
    else:
        print('$NAME', p, 'MISSING')"
