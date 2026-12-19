#!/bin/bash
# M153 Phase 3 — Wine 12.0-rc2 (wow64) matrix over the M152 10-guest corpus.
# Clean Xvfb per guest; screenshot via ffmpeg x11grab; rc + status captured.
set -u
REPO=/home/z/my-project/workspace/miniwin-engineering
W12=/home/z/my-project/workspace/wine-dl/w12w/bin/wine
PFX=/home/z/my-project/workspace/w12wpfx
OUT=/home/z/my-project/download/render/wine12
mkdir -p "$OUT"
cd "$REPO" || exit 1

export WINEPREFIX=$PFX WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:99

# fair-comparison EULA preseed (same set as wine9's m148pfx)
cat > /tmp/m153_eula.reg <<'EOF'
REGEDIT4
[HKEY_CURRENT_USER\Software\Sysinternals\Autoruns]
"EulaAccepted"=dword:00000001
[HKEY_CURRENT_USER\Software\Sysinternals\BgInfo]
"EulaAccepted"=dword:00000001
[HKEY_CURRENT_USER\Software\Sysinternals\Diskmon]
"EulaAccepted"=dword:00000001
[HKEY_CURRENT_USER\Software\Sysinternals\Process Monitor]
"EulaAccepted"=dword:00000001
[HKEY_CURRENT_USER\Software\Sysinternals\RAMMap]
"EulaAccepted"=dword:00000001
[HKEY_CURRENT_USER\Software\Sysinternals\ZoomIt]
"EulaAccepted"=dword:00000001
[HKEY_CURRENT_USER\Software\Sysinternals\ADExplorer]
"EulaAccepted"=dword:00000001
[HKEY_CURRENT_USER\Software\Sysinternals\Procexp]
"EulaAccepted"=dword:00000001
EOF
"$W12" regedit /S /tmp/m153_eula.reg >/dev/null 2>&1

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

for G in "${GUESTS[@]}"; do
  EXE="${G%%|*}"; NAME="${G##*|}"
  AP=$(readlink -f "$EXE")
  wineserver -k 2>/dev/null; pkill -f "Xvfb :99" 2>/dev/null; sleep 1
  Xvfb :99 -screen 0 1024x768x24 >/tmp/xvfb12.log 2>&1 &
  sleep 2
  timeout 30 "$W12" "Z:$AP" >/tmp/w12_${NAME}.log 2>&1 &
  WPID=$!
  sleep 18
  ffmpeg -y -f x11grab -video_size 1024x768 -i :99 -frames:v 1 "$OUT/${NAME}.png" >/dev/null 2>&1
  wait $WPID 2>/dev/null
  RC=$?
  # crash evidence in the stderr log (wine crash dialog / unhandled exception)
  CRASH=$(grep -ciE "unhandled exception|segmentation fault|crash" /tmp/w12_${NAME}.log)
  echo "w12 ${NAME}: shot $( [ -s "$OUT/${NAME}.png" ] && echo OK || echo FAIL ) rc=$RC log-crash-hits=$CRASH"
done
wineserver -k 2>/dev/null; pkill -f "Xvfb :99" 2>/dev/null
echo "=== wine12 matrix done"
