#!/bin/bash
# M142: WINE BIG CYCLE batch runner — 20+ apps per round, per-slot Xvfb capture,
# /accepteula for Sysinternals EULA gate, sd>=12 = real render (M138 gate).
# Usage: m142_wine_cycle.sh <batch-file>   (lines: slot|abs-exe|extra-args)
REPO=/home/z/my-project/workspace/miniwin-engineering
EV=$REPO/evidence/pilot100
W9=/home/z/my-project/workspace/wine-dl/wine-9.0-amd64/bin/wine64
PFX=/home/z/my-project/workspace/wineprefix
SUMMARY=/tmp/m142_summary.tsv

: > "$SUMMARY"
run_one() {
  local slot="$1" exe="$2" extra="${3:-}"
  local dir="$EV/$slot" N XP t SHOT SD BEST=-1
  mkdir -p "$dir"
  N=300; while [ -e "/tmp/.X11-unix/X$N" ]; do N=$((N+1)); done
  Xvfb ":$N" -screen 0 1024x768x24 -nolisten tcp >/dev/null 2>&1 & XP=$!
  sleep 2
  if [ ! -e "/tmp/.X11-unix/X$N" ]; then
    echo -e "$slot\tXVFB_DIED" >> "$SUMMARY"; kill $XP 2>/dev/null; return
  fi
  # fresh-ish prefix boot if missing
  [ -d "$PFX/drive_c" ] || { WINEPREFIX="$PFX" "$W9" wineboot -u </dev/null >/dev/null 2>&1; sleep 2; }
  echo "[launch $slot (cd $(dirname "$exe"))]" >> "$dir/wine.log"
  ( cd "$(dirname "$exe")" && DISPLAY=":$N" WINEPREFIX="$PFX" WINEDEBUG=-all \
    setsid "$W9" "$(basename "$exe")" $extra </dev/null >>"$dir/wine.log" 2>&1 & )
  for t in 10 22 34; do
    sleep 11
    [ -e "/tmp/.X11-unix/X$N" ] || break
    SHOT=/tmp/m142_shot.png
    DISPLAY=":$N" ffmpeg -loglevel error -f x11grab -video_size 1024x768 \
      -i ":$N" -frames:v 1 -y "$SHOT" >/dev/null 2>&1
    [ -s "$SHOT" ] || continue
    SD=$(python3 -I -c "
from PIL import Image, ImageStat
try: print(round(ImageStat.Stat(Image.open('/tmp/m142_shot.png').convert('L')).stddev[0],1))
except Exception: print(-1)" 2>/dev/null)
    echo "  $slot t=$t sd=$SD"
    if [ "$(python3 -I -c "print(1 if $SD > $BEST else 0)" 2>/dev/null)" = "1" ]; then
      BEST=$SD; cp "$SHOT" "$dir/wine.png"
    fi
    rm -f "$SHOT"
    # app may have exited; if wine processes for this display died, stop early
    pgrep -f "WINEPREFIX=$PFX" >/dev/null || break
  done
  kill $XP 2>/dev/null
  pkill -f "DISPLAY=:$N" 2>/dev/null
  # cleanup guest so next slot starts fresh
  WINEPREFIX="$PFX" "$W9" taskkill /IM dummy /F >/dev/null 2>&1
  pkill -f "$exe" 2>/dev/null
  sleep 1
  echo -e "$slot\t$BEST" >> "$SUMMARY"
  echo "WINE $slot sd=$BEST"
}

while IFS='|' read -r slot exe extra; do
  [ -z "$slot" ] && continue
  case "$slot" in \#*) continue;; esac
  [ -f "$exe" ] || { echo -e "$slot\tNO_EXE" >> "$SUMMARY"; continue; }
  run_one "$slot" "$exe" "$extra"
done < "$1"
echo "M142_CYCLE_DONE"
