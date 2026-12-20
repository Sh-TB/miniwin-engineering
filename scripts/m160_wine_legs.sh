#!/bin/bash
# M160 mosaic — Wine 9 / Wine 12 screenshot legs.
# Usage: m160_wine_legs.sh <runtime: w9|w12>
ENG=/home/z/my-project/workspace/miniwin-engineering
OUT=$ENG/evidence/m160/mosaic
case "$1" in
  w9)  WINE=$ENG/wine-dl/wine-9.0-amd64/bin/wine64; PFX=/home/z/my-project/workspace/wineprefix; TAG=mww9 ;;
  w12) WINE=$ENG/wine-dl/wine-12.0-rc2-amd64-wow64/bin/wine; PFX=/home/z/my-project/workspace/w12pfx_m158; TAG=mww12
       export WINEDLLOVERRIDES="mscoree,mshtml=" ;;
  *) exit 1 ;;
esac
export WINEPREFIX=$PFX WINEDEBUG=-all
DISP=${2:-$((RANDOM % 30 + 90))}; pkill -9 Xvfb 2>/dev/null; pkill -9 wine 2>/dev/null; sleep 2
run_one() { # name exe
  
  Xvfb :$DISP -screen 0 1024x768x24 >/dev/null 2>&1 &
  sleep 1
  ( DISPLAY=:$DISP timeout 18 "$WINE" "Z:$2" >/dev/null 2>&1 ) &
  sleep 15
  ffmpeg -loglevel error -y -f x11grab -video_size 1024x768 -i :$DISP -frames:v 1 "$OUT/${1}_${TAG}.png" >/dev/null 2>&1
  # retry once with a fresh display if the capture looks flat (window not yet mapped)
  if [ ! -s "$OUT/${1}_${TAG}.png" ] || [ $(stat -c%s "$OUT/${1}_${TAG}.png") -lt 30000 ]; then
    sleep 2; ffmpeg -loglevel error -y -f x11grab -video_size 1024x768 -i :$DISP -frames:v 1 "$OUT/${1}_${TAG}.png" >/dev/null 2>&1
  fi
  pkill wineserver 2>/dev/null; pkill Xvfb 2>/dev/null
  sleep 1
  [ -s "$OUT/${1}_${TAG}.png" ] && echo "$1: OK" || echo "$1: MISSING"
}
W12B=$ENG/wine-dl/wine-12.0-rc2-amd64-wow64/lib/wine/x86_64-windows
# M160: single-app retry mode — m160_wine_legs.sh w12 <disp> <name> <exe>
if [ -n "$3" ]; then run_one "$3" "$4"; echo "done single $3"; exit 0; fi
S=$ENG/artifacts/sweep50/dl
A3=$ENG/artifacts/app3
run_one regedit   $ENG/wine-dl/w12builtins/regedit.exe
run_one notepad   $ENG/wine-dl/w12builtins/notepad.exe
run_one winemine  $W12B/winemine.exe
run_one clock     $W12B/clock.exe
run_one winver    $W12B/winver.exe
run_one putty     $S/putty/putty.exe
run_one autoruns  $S/autoruns64/Autoruns64.exe
run_one procexp   $S/procexp64/procexp64.exe
run_one rammap    $S/rammap64/RAMMap64.exe
run_one produkey  $S/produkey/ProduKey.exe
run_one searchmyfiles $S/searchmyfiles/SearchMyFiles.exe
run_one diskmon   $S/diskmon64/Diskmon64.exe
run_one cports    $S/cports/cports.exe
run_one winrar    "$A3/winrar/WinRAR.exe"
run_one notepadpp "$A3/notepadpp/notepad++.exe"
echo "done $TAG"
