#!/bin/bash
# M141b: FIXED inline runner — no functions, per-slot absolute dirs, unique frame names.
REPO=/home/z/my-project/workspace/miniwin-engineering
EV=$REPO/evidence/pilot100
W9=/home/z/my-project/workspace/wine-dl/wine-9.0-amd64/bin/wine64
LOADER=$REPO/minwin_loader
PFX=/home/z/my-project/workspace/wineprefix
A=$REPO/artifacts

one() { # slot exe
  SLOT="$1"; EXE="$2"; DIR="$EV/$SLOT"
  mkdir -p "$DIR"
  if [ ! -s "$DIR/wine.png" ]; then
    N=280; while [ -e "/tmp/.X11-unix/X$N" ]; do N=$((N+1)); done
    Xvfb ":$N" -screen 0 1024x768x24 -nolisten tcp >/dev/null 2>&1 & XP=$!
    sleep 2
    BEST=-1
    for t in 14 26; do
      sleep 12
      DISPLAY=":$N" WINEPREFIX="$PFX" WINEDEBUG=-all setsid "$W9" "$EXE" /accepteula </dev/null >>"$DIR/wine.log" 2>&1 &
      sleep 9
      DISPLAY=":$N" ffmpeg -loglevel error -f x11grab -video_size 1024x768 -i ":$N" -frames:v 1 -y /tmp/w141b_$SLOT.png >/dev/null 2>&1
      SD=$(python3 -I -c "
from PIL import Image, ImageStat
try: print(round(ImageStat.Stat(Image.open('/tmp/w141b_$SLOT.png').convert('L')).stddev[0],1))
except Exception: print(-1)" 2>/dev/null)
      echo "wine $SLOT t=$t sd=$SD"
      if [ "$SD" \> "$BEST" ]; then BEST=$SD; cp /tmp/w141b_$SLOT.png "$DIR/wine.png"; fi
      rm -f /tmp/w141b_$SLOT.png
    done
    kill $XP 2>/dev/null
  fi
  WD=$(mktemp -d /tmp/w141b2_XXXX)
  ( cd "$WD" && MW_GUI_EVENTS=1 MINWIN_TRACE_UNLIMITED=1 timeout 40 "$LOADER" "$EXE" > mw.log 2>&1 )
  cp "$WD/mw.log" "$DIR/miniwin.log"
  for f in "$WD"/miniwin-results/*/screenshots/*.bmp; do
    [ -f "$f" ] && cp "$f" "$DIR/$(basename "$f" .bmp)_${SLOT}.bmp"
  done
  ls "$DIR"/*_${SLOT}.bmp 2>/dev/null | wc -l > "$DIR/frame_count.txt"
  echo "MW $SLOT frames=$(cat "$DIR/frame_count.txt")"
  rm -rf "$WD"
}

one "011-putty"     "$A/pilot100/dl/putty64.exe"
one "019-winmerge"  "$(find $A/sweep50/dl/winmergeu -name WinMergeU.exe | head -1)"
one "016-notepad++" "$A/pilot100/dl/npp.8.7.8.Installer.x64.exe"
one "020-pspad"     "$A/pilot100/dl/pspad/PSPad.exe"
one "006-doublecmd" "$(find $A/pilot100/dl/doublecmd -name doublecmd.exe | head -1)"
one "029-everything" "$(find $A -iname 'everything*.exe' -size +500k 2>/dev/null | grep -vi sweep133 | head -1)"
echo "M141B_DONE"
