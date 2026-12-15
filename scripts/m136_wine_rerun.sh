#!/bin/bash
# M136 wine-side hardened rerun: wineboot first, Xvfb health-check per shot,
# per-shot ffmpeg log. Usage: m136_wine_rerun.sh <slot-dir> <exe> <ver>
REPO=/home/z/my-project/workspace/miniwin-engineering
W9=/home/z/my-project/workspace/wine-dl/wine-9.0-amd64/bin/wine64
dir="$1"; exe="$2"; ver="$3"
file "$exe" | cut -c1-80
N=120; while [ -e "/tmp/.X11-unix/X$N" ]; do N=$((N+1)); done
Xvfb ":$N" -screen 0 1024x768x24 -nolisten tcp >/tmp/m136_xvfb_$N.log 2>&1 &
xpid=$!; sleep 2
[ -e "/tmp/.X11-unix/X$N" ] || { echo "XVFB_DIED"; cat /tmp/m136_xvfb_$N.log | head -3; exit 1; }
pfx="${M136_REUSE_PFX:-$(mktemp -d /tmp/m136w_XXXX)}"
export WINEPREFIX="$pfx" DISPLAY=":$N" WINEDEBUG=-all
if [ -z "${M136_REUSE_PFX:-}" ]; then
  echo "[boot prefix]" >> "$dir/wine.log"
  "$W9" wineboot -u </dev/null >>"$dir/wine.log" 2>&1   # prefix creation + boot
  sleep 3
else
  echo "[reuse prefix $pfx]" >> "$dir/wine.log"
fi
echo "[launch $ver]" >> "$dir/wine.log"
setsid "$W9" "$exe" </dev/null >>"$dir/wine.log" 2>&1 &
bestn=-1
for t in 12 22 32; do
  sleep 10
  [ -e "/tmp/.X11-unix/X$N" ] || { echo "[xvfb dead at t=$t]" >>"$dir/wine.log"; break; }
  shot="$dir/wine_t$t.png"
  DISPLAY=":$N" ffmpeg -loglevel warning -f x11grab -video_size 1024x768 -i ":$N" -frames:v 1 -y "$shot" >/tmp/m136_ff.log 2>&1
  [ -s "$shot" ] || { echo "[ffmpeg fail t=$t] $(tail -1 /tmp/m136_ff.log)" >>"$dir/wine.log"; continue; }
  n=$(python3 -I -c "
from PIL import Image
im=Image.open('$shot').convert('L'); h=im.histogram()
print(round(1-h[255]/sum(h),4))" 2>/dev/null || echo -1)
  echo "[wine t=$t nonwhite=$n]" >>"$dir/wine.log"
  bc_ok=$(python3 -I -c "print(1 if $n > $bestn else 0)" 2>/dev/null)
  [ "$bc_ok" = "1" ] && { bestn=$n; cp "$shot" "$dir/wine.png"; }
  rm -f "$shot"
done
alive=no; grep -lqz "WINEPREFIX=$pfx" /proc/*/environ 2>/dev/null && alive=yes
echo "{\"side\":\"wine\",\"alive_after_boot\":\"$alive\",\"best_nonwhite\":$bestn,\"wine_version\":\"$("$W9" --version 2>/dev/null | head -1)\",\"prefix\":\"$pfx\",\"boot\":\"wineboot -u before launch\",\"capture\":\"x11grab 1024x768\"}" > "$dir/wine_meta.json"
kill $xpid 2>/dev/null; winepkill() { grep -lqz "WINEPREFIX=$pfx" /proc/*/environ 2>/dev/null | while read f; do p=${f#/proc/}; p=${p%/environ}; kill "$p" 2>/dev/null; done; }; winepkill
echo "WINE-OK $dir alive=$alive nonwhite=$bestn"
