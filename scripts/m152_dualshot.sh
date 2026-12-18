#!/bin/bash
# M152 Phase 2 — dual-side render matrix: 10 guests on MiniWin engine AND Wine 9.0/Xvfb.
# MiniWin side: engine's own renderer saves BMP screenshots per results dir.
# Wine side: Xvfb :99 1024x768x24, existing m148pfx prefix, ffmpeg x11grab screenshot.
set -u
REPO=/home/z/my-project/workspace/miniwin-engineering
WINE=/home/z/my-project/workspace/wine-dl/wx/wine-9.0-amd64/bin/wine64
PFX=/home/z/my-project/workspace/m148pfx
OUT=/home/z/my-project/download/render
SHOTDIR=/home/z/my-project/workspace/wine-dl/wine_shots
mkdir -p "$OUT/miniwin" "$OUT/wine" "$SHOTDIR"
cd "$REPO" || exit 1

# 10 guests: exe path + result dir name
declare -a GUESTS=(
  "artifacts/app3/winrar/WinRAR.exe|winrar"
  "artifacts/app3/notepadpp/notepad++.exe|notepadpp"
  "artifacts/sweep50/dl/autoruns64/Autoruns64.exe|autoruns"
  "artifacts/sweep50/dl/bginfo64/Bginfo64.exe|bginfo"
  "artifacts/sweep50/dl/diskmon64/Diskmon64.exe|diskmon"
  "artifacts/sweep50/dl/procmon64/Procmon64.exe|procmon"
  "artifacts/sweep50/dl/produkey/ProduKey.exe|produkey"
  "artifacts/sweep50/dl/rammap64/RAMMap64.exe|rammap"
  "artifacts/sweep50/dl/searchmyfiles/SearchMyFiles.exe|searchmyfiles"
  "artifacts/sweep50/dl/zoomit64/ZoomIt64.exe|zoomit"
)

# ---------- Wine side ----------
export WINEPREFIX=$PFX WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:99
pkill -f "Xvfb :99" 2>/dev/null; sleep 1
Xvfb :99 -screen 0 1024x768x24 >/tmp/xvfb.log 2>&1 &
sleep 2
"$WINE" wineboot --init >/dev/null 2>&1; sleep 2

for G in "${GUESTS[@]}"; do
  EXE="${G%%|*}"; NAME="${G##*|}"
  # absolute exe path for wine (Z: drive maps /)
  AP=$(readlink -f "$EXE")
  wineserver -k 2>/dev/null; sleep 1
  timeout 30 "$WINE" "Z:$AP" >/tmp/wine_${NAME}.log 2>&1 &
  WPID=$!
  sleep 18   # let it render
  ffmpeg -y -f x11grab -video_size 1024x768 -i :99 -frames:v 1 "$OUT/wine/${NAME}.png" >/dev/null 2>&1
  wait $WPID 2>/dev/null
  echo "wine ${NAME}: shot $( [ -s "$OUT/wine/${NAME}.png" ] && echo OK || echo FAIL ) rc-wait=$?"
done
wineserver -k 2>/dev/null; pkill -f "Xvfb :99" 2>/dev/null

# ---------- MiniWin side ----------
for G in "${GUESTS[@]}"; do
  EXE="${G%%|*}"; NAME="${G##*|}"
  # engine results dir: miniwin-results/<exe basename with .exe>/
  R="miniwin-results/$(basename "$EXE")"
  rm -rf "$R"
  MINWIN_WINEPREFIX=$PFX MINWIN_OSVER=10.0 MW_GUI_EVENTS=1 MW_GUI_EVENTS_BUDGET=220 \
    MW_GUI_EVENTS_PARK=1 MW_GUI_KEY_EVERY=7 MINWIN_MOUSE="360,88;300,88" MINWIN_MOUSE_EVERY=5 \
    timeout 45 ./minwin_loader "$(readlink -f "$EXE")" >/tmp/mw_${NAME}.log 2>&1
  RC=$?
  # engine screenshot: newest BMP in results screenshots/
  BMP=$(ls -t "$R"/screenshots/*.bmp 2>/dev/null | head -1)
  [ -n "$BMP" ] && python3 -c "from PIL import Image; im=Image.open('$BMP'); im.save('$OUT/miniwin/${NAME}.png')"
  CR=$(grep -cE CRASH /tmp/mw_${NAME}.log)
  TL=$( [ -f "$R/api_trace.json" ] && grep -vE "  \[" "$R/api_trace.json" | wc -l || echo 0)
  echo "miniwin ${NAME}: rc=$RC trace=$TL crash=$CR shot $( [ -s "$OUT/miniwin/${NAME}.png" ] && echo OK || echo NO-BMP )"
done
echo "=== done: $OUT/miniwin + $OUT/wine"
