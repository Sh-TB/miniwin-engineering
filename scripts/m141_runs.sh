#!/bin/bash
# M141: two-sided runs with ABSOLUTE binary paths (fixes M140 runner cwd bug).
# Wine side reuses prefix; miniwin side 40s with absolute path; frames copied.
REPO=/home/z/my-project/workspace/miniwin-engineering
EV=$REPO/evidence/pilot100
W9=/home/z/my-project/workspace/wine-dl/wine-9.0-amd64/bin/wine64
LOADER=$REPO/minwin_loader
PFX=/home/z/my-project/workspace/wineprefix

run_slot() { # slot abs_exe  (wine capture only if no wine.png yet)
  local slot="$1" exe="$2" dir="$EV/$slot" N XP BEST=-1 SD SHOT t D
  mkdir -p "$dir"
  if [ ! -s "$dir/wine.png" ]; then
    N=260; while [ -e "/tmp/.X11-unix/X$N" ]; do N=$((N+1)); done
    Xvfb ":$N" -screen 0 1024x768x24 -nolisten tcp >/dev/null 2>&1 & XP=$!
    sleep 2
    for t in 14 26; do
      sleep 12
      SHOT=/tmp/w141_$slot.png
      DISPLAY=":$N" WINEPREFIX="$PFX" WINEDEBUG=-all setsid "$W9" "$exe" /accepteula </dev/null >>"$dir/wine.log" 2>&1 &
      sleep 9
      DISPLAY=":$N" ffmpeg -loglevel error -f x11grab -video_size 1024x768 -i ":$N" -frames:v 1 -y "$SHOT" >/dev/null 2>&1
      SD=$(python3 -I -c "
from PIL import Image, ImageStat
try: print(round(ImageStat.Stat(Image.open('$SHOT').convert('L')).stddev[0],1))
except Exception: print(-1)" 2>/dev/null)
      echo "$slot wine t=$t sd=$SD"
      [ "$(python3 -I -c "print(1 if $SD > $BEST else 0)" 2>/dev/null)" = "1" ] && { BEST=$SD; cp "$SHOT" "$dir/wine.png"; }
      rm -f "$SHOT"
    done
    kill $XP 2>/dev/null
  fi
  D=$(mktemp -d /tmp/w141m_XXXX)
  ( cd "$D" && MW_GUI_EVENTS=1 MINWIN_TRACE_UNLIMITED=1 timeout 40 "$LOADER" "$exe" > mw.log 2>&1 )
  cp "$D/mw.log" "$dir/miniwin.log"
  cp "$D"/miniwin-results/*/screenshots/*.bmp "$dir"/ 2>/dev/null
  local FR=$(ls "$dir"/*.bmp 2>/dev/null | wc -l)
  local CR=$(grep -ac "CRASH" "$D/mw.log" 2>/dev/null)
  echo "MINIWIN $slot frames=$FR crash=$CR exe=$exe"
  rm -rf "$D"
}

A=$REPO/artifacts
run_slot "011-putty"      "$A/pilot100/dl/putty64.exe"
run_slot "019-winmerge"   "$(find $A/sweep50/dl/winmergeu -name WinMergeU.exe | head -1)"
run_slot "016-notepad++"  "$A/pilot100/dl/npp.8.7.8.Installer.x64.exe"
run_slot "020-pspad"      "$A/pilot100/dl/pspad/PSPad.exe"
run_slot "002-peazip"     "$A/pilot100/dl/peazip/peazip_portable-10.4.0.WINDOWS/peazip.exe"
run_slot "015-advip"      "$A/pilot100/dl/Advanced_IP_Scanner_2.5.4594.1.exe"
run_slot "013-tftpd64"    "$A/pilot100/dl/Tftpd64_Installer_v4.70.exe"
run_slot "021-windirstat" "$A/pilot100/dl/windirstat/x64/WinDirStat.exe"
run_slot "024-rammap"     "$(find $A/portable -iname rammap64.exe | head -1)"
run_slot "025-procexp"    "$(find $A/sweep50/dl/procexp64 -name procexp64.exe | head -1)"
run_slot "026-autoruns"   "$(find $A/sweep50/dl/autoruns64 -name Autoruns64.exe | head -1)"
run_slot "027-bginfo"     "$(find $A/portable/dl -iname bginfo64.exe | head -1)"
run_slot "028-disk2vhd"   "$(find $A/portable/dl -iname disk2vhd64.exe | head -1)"
run_slot "030-winobj"     "$(find $A/sweep116/dl -iname winobj64.exe | head -1)"
run_slot "001-7zip"       "$A/pilot100/dl/7z2409-x64.exe"
run_slot "006-doublecmd"  "$(find $A/pilot100/dl/doublecmd -name doublecmd.exe | head -1)"
run_slot "029-everything" "$(find $A -iname "everything*.exe" -size +500k | grep -vi sweep133 | head -1)"
echo "M141_RUNS_DONE"
