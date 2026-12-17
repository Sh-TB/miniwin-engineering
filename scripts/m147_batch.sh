#!/bin/bash
# M147 Phase 2 batch (verified paths). Usage: m147_batch.sh
REPO=/home/z/my-project/workspace/miniwin-engineering
cd "$REPO"
ENV="MW_GUI_EVENTS=1 MW_GUI_EVENTS_BUDGET=220 MW_GUI_EVENTS_PARK=1 MW_GUI_KEYS=37,38,39,40,13,32,9,9 MW_GUI_KEY_EVERY=7 MW_GUI_KEYUP=1 MINWIN_MOUSE=45,45;90,90;135,135 MINWIN_MOUSE_EVERY=6"
run() { # name exe
  local name="$1" exe="$2"
  [ -f "$exe" ] || { echo "$name: EXE MISSING $exe"; return; }
  rm -rf "miniwin-results/$name"
  echo "=== $name ($(date +%H:%M:%S)) ==="
  env $ENV timeout 50 ./minwin_loader "$(pwd)/$exe" > "/tmp/m147_b_$name.log" 2>&1
  echo "$name: $(ls miniwin-results/$name/screenshots/ 2>/dev/null | wc -l) frames"
}
run winmerge   "artifacts/sweep50/dl/winmergeu/WinMergeU.exe"
run putty      "artifacts/sweep50/dl/putty/putty.exe"
run rammap     "artifacts/sweep50/dl/rammap64/RAMMap64.exe"
run procexp    "artifacts/sweep50/dl/procexp64/procexp64.exe"
run autoruns   "artifacts/sweep50/dl/autoruns64/Autoruns64.exe"
run bginfo     "artifacts/sweep50/dl/bginfo64/Bginfo64.exe"
run zoomit     "artifacts/sweep50/dl/zoomit64/ZoomIt64.exe"
run coreinfo   "artifacts/sweep50/dl/coreinfoex64/Coreinfo64.exe"
run cports     "artifacts/sweep50/dl/cports/cports.exe"
run keepassxc  "artifacts/pilot100/dl/124-keepassxc/KeePassXC-2.8.0-x64/KeePassXC.exe"
run mpchc      "artifacts/pilot100/dl/123-mpchc-x64/MPC-HC.1.7.13.x64/mpc-hc64.exe"
run diskmon    "artifacts/sweep50/dl/diskmon64/Diskmon64.exe"
echo "BATCH DONE"
