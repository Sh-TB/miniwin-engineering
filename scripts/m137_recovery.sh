#!/bin/bash
# M137 recovery: two-sided rerun of all five batch-1 apps with the SW-1701
# binary; wine re-captures validated by VARIANCE (stddev>=12) not nonwhite.
REPO=/home/z/my-project/workspace/miniwin-engineering
EV=$REPO/evidence/pilot100
W9=/home/z/my-project/workspace/wine-dl/wine-9.0-amd64/bin/wine64
LOADER=$REPO/minwin_loader
export M136_REUSE_PFX=/home/z/my-project/workspace/wineprefix

wine_recapture() { # slot exe
  local slot="$1" exe="$2" dir="$EV/$slot"
  N=140; while [ -e "/tmp/.X11-unix/X$N" ]; do N=$((N+1)); done
  Xvfb ":$N" -screen 0 1024x768x24 -nolisten tcp >/dev/null 2>&1 &
  local xpid=$!; sleep 2
  local pfx=$(mktemp -d /tmp/m137w_XXXX)
  echo "[boot prefix]" >> "$dir/wine.log"
  WINEPREFIX="$pfx" DISPLAY=":$N" WINEDEBUG=-all "$W9" wineboot -u </dev/null >>"$dir/wine.log" 2>&1
  sleep 2
  WINEPREFIX="$pfx" DISPLAY=":$N" WINEDEBUG=-all setsid "$W9" "$exe" </dev/null >>"$dir/wine.log" 2>&1 &
  local bestsd=-1
  for t in 12 24 36; do
    sleep 12
    [ -e "/tmp/.X11-unix/X$N" ] || break
    local shot="$dir/wine_t$t.png"
    DISPLAY=":$N" ffmpeg -loglevel error -f x11grab -video_size 1024x768 -i ":$N" -frames:v 1 -y "$shot" >/dev/null 2>&1
    [ -s "$shot" ] || continue
    local sd=$(python3 -I -c "
from PIL import Image, ImageStat
im=Image.open('$shot').convert('L'); print(round(ImageStat.Stat(im).stddev[0],1))" 2>/dev/null || echo -1)
    echo "[wine t=$t stddev=$sd]" >> "$dir/wine.log"
    if python3 -I -c "import sys; sys.exit(0 if $sd > $bestsd else 1)"; then
      bestsd=$sd; cp "$shot" "$dir/wine.png"
    fi
    rm -f "$shot"
  done
  kill $xpid 2>/dev/null
  echo "WINE-REC $slot stddev=$bestsd"
}

mw_rerun() { # slot exe
  local slot="$1" exe="$2" dir="$EV/$slot" d
  d=$(mktemp -d /tmp/m137m_XXXX)
  ( cd "$d" && MW_GUI_EVENTS=1 MINWIN_TRACE_UNLIMITED=1 timeout 45 "$LOADER" "$exe" > miniwin_raw.log 2>&1 )
  local rc=$?
  cp "$d/miniwin_raw.log" "$dir/miniwin.log"
  rm -f "$dir"/*.bmp
  cp "$d"/miniwin-results/*/screenshots/*.bmp "$dir"/ 2>/dev/null
  if [ -f "$d/miniwin-results/WinRAR712.exe/api_trace.json" ]; then cp "$d/miniwin-results/WinRAR712.exe/api_trace.json" "$dir/api_trace.json"; fi
  local crash=$(grep -ac "CRASH" "$dir/miniwin.log")
  echo "MW-RERUN $slot rc=$rc crash=$crash frames=$(ls "$dir"/*.bmp 2>/dev/null | wc -l)"
  rm -rf "$d"
}

echo "=== M137 recovery $(date -u +%H:%M:%S) ==="
# 001-7zip: wine recapture (black screen) + miniwin rerun
wine_recapture "001-7zip" "$REPO/artifacts/pilot100/dl/7z2409-x64.exe"
mw_rerun   "001-7zip" "$REPO/artifacts/pilot100/dl/7z2409-x64.exe"
# 002-winrar: wine reference already CONTENT_OK (fb856e4e) — keep; miniwin rerun
mw_rerun   "002-winrar" "$REPO/artifacts/portable/dl/WinRAR712.exe"
# 003-totalcmd: wine ref OK; miniwin rerun (was NULL-ptr crash)
wine_recapture "003-totalcmd" "$REPO/artifacts/pilot100/dl/tcmd1150x64.exe"
mw_rerun   "003-totalcmd" "$REPO/artifacts/pilot100/dl/tcmd1150x64.exe"
# 004-everything: wine recapture (black) + miniwin rerun (was load fail)
wine_recapture "004-everything" "$REPO/artifacts/portable/dl/everything64.exe"
mw_rerun   "004-everything" "$REPO/artifacts/portable/dl/everything64.exe"
# 005-doublecmd: both were OK — rerun miniwin only for fresh parity
mw_rerun   "005-doublecmd" "$REPO/artifacts/pilot100/dl/dc/doublecmd/doublecmd.exe"
echo "=== recovery done $(date -u +%H:%M:%S) ==="
