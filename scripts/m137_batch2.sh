#!/bin/bash
# M137 batch-2 (011-020 Sysinternals): two-sided runs for the six available
# binaries (011 procexp, 012 procmon, 013 autoruns, 016 vmmap: no binary ->
# honest NOT_TESTED). Wine side reuses the existing prefix (booted, EULA
# states); capture validated by stddev.
REPO=/home/z/my-project/workspace/miniwin-engineering
EV=$REPO/evidence/pilot100
W9=/home/z/my-project/workspace/wine-dl/wine-9.0-amd64/bin/wine64
LOADER=$REPO/minwin_loader
export M136_REUSE_PFX=/home/z/my-project/workspace/wineprefix

find_art() { find "$REPO/artifacts" -iname "$1*.exe" -type f 2>/dev/null | head -1; }

wine_shoot() { # slot exe
  local slot="$1" exe="$2" dir="$EV/$slot"
  mkdir -p "$dir"
  N=160; while [ -e "/tmp/.X11-unix/X$N" ]; do N=$((N+1)); done
  Xvfb ":$N" -screen 0 1024x768x24 -nolisten tcp >/dev/null 2>&1 &
  local xpid=$!; sleep 2
  echo "[wine launch $(basename "$exe")]" >> "$dir/wine.log"
  WINEPREFIX=/home/z/my-project/workspace/wineprefix DISPLAY=":$N" WINEDEBUG=-all setsid "$W9" "$exe" </dev/null >>"$dir/wine.log" 2>&1 &
  local bestsd=-1
  for t in 12 24; do
    sleep 12
    [ -e "/tmp/.X11-unix/X$N" ] || break
    local shot="$dir/wine_t$t.png"
    DISPLAY=":$N" ffmpeg -loglevel error -f x11grab -video_size 1024x768 -i ":$N" -frames:v 1 -y "$shot" >/dev/null 2>&1
    [ -s "$shot" ] || continue
    local sd=$(python3 -I -c "
from PIL import Image, ImageStat
print(round(ImageStat.Stat(Image.open('$shot').convert('L')).stddev[0],1))" 2>/dev/null || echo -1)
    echo "[wine t=$t stddev=$sd]" >> "$dir/wine.log"
    if python3 -I -c "import sys; sys.exit(0 if $sd > $bestsd else 1)"; then bestsd=$sd; cp "$shot" "$dir/wine.png"; fi
    rm -f "$shot"
  done
  kill $xpid 2>/dev/null
  echo "WINE-B2 $slot stddev=$bestsd"
}

mw_shoot() { # slot exe
  local slot="$1" exe="$2" dir="$EV/$slot" d
  mkdir -p "$dir"; d=$(mktemp -d /tmp/m137b2_XXXX)
  ( cd "$d" && MW_GUI_EVENTS=1 MINWIN_TRACE_UNLIMITED=1 timeout 40 "$LOADER" "$exe" > miniwin_raw.log 2>&1 )
  cp "$d/miniwin_raw.log" "$dir/miniwin.log"
  rm -f "$dir"/*.bmp; cp "$d"/miniwin-results/*/screenshots/*.bmp "$dir"/ 2>/dev/null
  echo "MW-B2 $slot rc=$? frames=$(ls "$dir"/*.bmp 2>/dev/null | wc -l)"
  rm -rf "$d"
}

DL=$REPO/artifacts/portable/dl
run_pair() { # slot name pattern fallback-path
  local slot="$1" pat="$2" alt="$3"
  local exe=$(find_art "$pat")
  [ -z "$exe" ] && exe="$alt"
  if [ -z "$exe" ] || [ ! -f "$exe" ]; then echo "SKIP $slot (no binary)"; return; fi
  wine_shoot "$slot" "$exe"
  mw_shoot   "$slot" "$exe"
}
run_pair "014-tcpview"    "tcpview*"  ""
run_pair "015-rammap"     "rammap*"   ""
run_pair "017-disk2vhd"   "disk2vhd*" ""
run_pair "018-bginfo"    "bginfo*"   ""
run_pair "019-accessenum" "accessenum*" ""
run_pair "020-winobj"    "winobj*"   ""
echo "=== batch2 exec done $(date -u +%H:%M:%S) ==="
