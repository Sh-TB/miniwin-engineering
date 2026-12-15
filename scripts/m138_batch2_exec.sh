#!/bin/bash
# M138 throughput executor: two-sided runs for a (slot exe) pair list.
# Wine: launch ONCE, captures at 12/22s, sd>=12 gate. MiniWin: 35s run.
REPO=/home/z/my-project/workspace/miniwin-engineering
EV=$REPO/evidence/pilot100
W9=/home/z/my-project/workspace/wine-dl/wine-9.0-amd64/bin/wine64
LOADER=$REPO/minwin_loader
PFX=/home/z/my-project/workspace/wineprefix

pair() { # slot exe_path
  local slot="$1" exe="$2" dir="$EV/$slot" d sd best=-1
  mkdir -p "$dir"
  # --- wine side ---
  local N=200; while [ -e "/tmp/.X11-unix/X$N" ]; do N=$((N+1)); done
  Xvfb ":$N" -screen 0 1024x768x24 -nolisten tcp >/dev/null 2>&1 &
  local xp=$!; sleep 2
  echo "[launch $(basename "$exe")]" >> "$dir/wine.log"
  DISPLAY=":$N" WINEPREFIX="$PFX" WINEDEBUG=-all setsid "$W9" "$exe" </dev/null >>"$dir/wine.log" 2>&1 &
  for t in 12 22; do
    sleep 10
    [ -e "/tmp/.X11-unix/X$N" ] || break
    sd=$(DISPLAY=":$N" ffmpeg -loglevel error -f x11grab -video_size 1024x768 -i ":$N" -frames:v 1 -y /tmp/w138_$slot.png >/dev/null 2>&1; python3 -I -c "
from PIL import Image, ImageStat
try: print(round(ImageStat.Stat(Image.open('/tmp/w138_$slot.png').convert('L')).stddev[0],1))
except Exception: print(-1)")
    echo "[wine t=$t sd=$sd]" >> "$dir/wine.log"
    if python3 -I -c "import sys; sys.exit(0 if $sd > $best else 1)"; then
      best=$sd; cp /tmp/w138_$slot.png "$dir/wine.png"
    fi
    rm -f /tmp/w138_$slot.png
  done
  kill $xp 2>/dev/null
  # --- miniwin side ---
  d=$(mktemp -d /tmp/w138m_XXXX)
  ( cd "$d" && MW_GUI_EVENTS=1 MINWIN_TRACE_UNLIMITED=1 timeout 35 "$LOADER" "$exe" > miniwin_raw.log 2>&1 )
  cp "$d/miniwin_raw.log" "$dir/miniwin.log"
  rm -f "$dir"/*.bmp
  cp "$d"/miniwin-results/*/screenshots/*.bmp "$dir"/ 2>/dev/null
  cp "$d"/miniwin-results/*/api_trace.json "$dir"/ 2>/dev/null
  local mfr=$(ls "$dir"/*.bmp 2>/dev/null | wc -l)
  local mcr=$(grep -ac "CRASH" "$dir/miniwin.log" 2>/dev/null)
  echo "PAIR $slot wine_sd=$best mw_frames=$mfr mw_crash=$mcr"
  rm -rf "$d"
}

find_art() { find "$REPO/artifacts" -iname "$1" -type f 2>/dev/null | head -1; }

pair "008-windirstat"  "$(find_art "WinDirStat.exe" | grep x64 || find_art "WinDirStat.exe")"
pair "014-tcpview"     "$(find_art "tcpview*.exe" || find_art "tcpview.exe")"
pair "015-rammap"      "$(find_art "RAMMap*.exe")"
pair "017-disk2vhd"    "$(find_art "disk2vhd*.exe")"
pair "018-bginfo"      "$(find_art "bginfo*.exe")"
pair "019-accessenum"  "$(find_art "accessenum.exe")"
pair "020-winobj"      "$(find_art "winobj*.exe")"
echo "M138_B2_DONE"
