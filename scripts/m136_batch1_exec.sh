#!/bin/bash
# M136 batch-1 execution: run each real binary in Wine (fresh prefix, Xvfb
# screenshot) and MiniWin (minwin_loader frames), emit the seven mandatory
# evidence files per app under evidence/pilot100/NNN-<name>/
REPO=/home/z/my-project/workspace/miniwin-engineering
DL=$REPO/artifacts/pilot100/dl
EV=$REPO/evidence/pilot100
W9=/home/z/my-project/workspace/wine-dl/wine-9.0-amd64/bin/wine64
LOADER=$REPO/minwin_loader
WINEVER=$("$W9" --version 2>/dev/null | head -1)
mkdir -p "$EV"

wine_run() { # NN-name exe_path app_version
  local slot="$1" exe="$2" ver="$3"
  local dir="$EV/$slot" pfx disp log best bestn
  mkdir -p "$dir"; log="$dir/wine.log"
  N=90; while [ -e "/tmp/.X11-unix/X$N" ]; do N=$((N+1)); done
  Xvfb ":$N" -screen 0 1024x768x24 -nolisten tcp >/dev/null 2>&1 &
  local xpid=$!; sleep 2
  pfx=$(mktemp -d /tmp/m136w_XXXX); disp=":$N"
  DISPLAY="$disp" WINEPREFIX="$pfx" WINEDEBUG=-all setsid "$W9" "$exe" </dev/null >>"$log" 2>&1 &
  local lpid=$!
  bestn=-1
  for t in 10 20 30; do
    sleep 10
    local shot="$dir/wine_t$t.png"
    DISPLAY="$disp" ffmpeg -loglevel error -f x11grab -video_size 1024x768 -i "$disp" -frames:v 1 -y "$shot" >>"$log" 2>&1
    local n=$(python3 -I -c "
from PIL import Image
try:
    im=Image.open('$shot').convert('L'); h=im.histogram()
    print(round(1-h[255]/sum(h),4))
except Exception: print(-1)")
    echo "[wine $slot t=$t nonwhite=$n]" >>"$log"
    [ "$(echo "$n > $bestn" | bc 2>/dev/null)" = "1" ] && { bestn=$n; cp "$shot" "$dir/wine.png"; }
    rm -f "$shot"
  done
  kill $xpid 2>/dev/null
  local alive=no
  grep -lqz "WINEPREFIX=$pfx" /proc/*/environ 2>/dev/null && alive=yes
  echo "{\"slot\":\"$slot\",\"side\":\"wine\",\"alive_after_30s\":\"$alive\",\"best_nonwhite\":$bestn,\"wine_version\":\"$WINEVER\",\"prefix\":\"$pfx\",\"capture_t\":\"10-30s x11grab\"}" > "$dir/wine_meta.json"
  echo "WINE $slot alive=$alive nonwhite=$bestn"
}

mw_run() { # NN-name exe_path
  local slot="$1" exe="$2"
  local dir="$EV/$slot" d
  d=$(mktemp -d /tmp/m136m_XXXX)
  ( cd "$d" && MW_GUI_EVENTS=1 MINWIN_TRACE_UNLIMITED=1 timeout 45 "$LOADER" "$exe" > miniwin_raw.log 2>&1 )
  cp "$d/miniwin_raw.log" "$dir/miniwin.log"
  cp "$d"/miniwin-results/*/screenshots/*.bmp "$dir"/ 2>/dev/null
  local frames=$(ls "$dir"/*.bmp 2>/dev/null | wc -l)
  python3 -I - "$dir" "$frames" "$slot" <<'PY'
import sys, json, hashlib, glob
from PIL import Image
d, frames, slot = sys.argv[1], sys.argv[2], sys.argv[3]
best, bsha, bw, bh = -1, None, 0, 0
for f in sorted(glob.glob(d + "/*.bmp")):
    try:
        im = Image.open(f).convert("L")
        h = im.histogram()
        n = round(1 - h[255]/sum(h), 4)
        if n > best:
            best = n; bsha = hashlib.sha256(open(f,"rb").read()).hexdigest()
            bw, bh = im.size
            Image.open(f).save(d + "/miniwin.png")
    except Exception: pass
json.dump({"slot": slot, "side": "miniwin", "frames_captured": int(frames),
           "best_nonwhite": best, "sha256": bsha, "width": bw, "height": bh,
           "engine": "minwin_loader @ a2ac056 + SW-1693", "capture": "GDI-FRAME internal"},
          open(d + "/miniwin_meta.json", "w"))
print(f"MW {slot} frames={frames} nonwhite={best}")
PY
  rm -rf "$d"
}

diff_run() { # NN-name  (side-by-side + pixel diff stats)
  local slot="$1" dir="$EV/$slot"
  python3 -I - "$dir" "$slot" <<'PY'
import sys, json, hashlib, os
from PIL import Image, ImageChops
d, slot = sys.argv[1], sys.argv[2]
res = {"slot": slot}
def meta(side):
    try:
        im = Image.open(f"{d}/{side}.png")
        return {"sha256": hashlib.sha256(open(f"{d}/{side}.png","rb").read()).hexdigest(),
                "width": im.size[0], "height": im.size[1], "nonwhite": None}
    except Exception:
        return None
w, m = meta("wine"), meta("miniwin")
res["wine"], res["miniwin"] = w, m
try:
    wi, mi = Image.open(d+"/wine.png").convert("RGB"), Image.open(d+"/miniwin.png").convert("RGB")
    H = 768
    wi = wi.resize((1024, H)); mi = mi.resize((1024, H))
    combo = Image.new("RGB", (2048, H), (30,30,30))
    combo.paste(wi, (0,0)); combo.paste(mi, (1024,0))
    combo.save(d + "/diff.png")
    diff = ImageChops.difference(wi, mi).convert("L")
    dh = diff.histogram()
    changed = sum(dh[16:]) / (dh and sum(dh))
    res["diff"] = {"mode": "side_by_side + absdiff", "pixels_differing_gt16": round(changed,4),
                   "sha256": hashlib.sha256(open(d+"/diff.png","rb").read()).hexdigest()}
except Exception as e:
    res["diff"] = {"error": str(e)[:80]}
for s in ("wine","miniwin"):
    if res.get(s):
        try:
            im = Image.open(f"{d}/{s}.png").convert("L"); h = im.histogram()
            res[s]["nonwhite"] = round(1 - h[255]/sum(h), 4)
        except Exception: pass
json.dump(res, open(d + "/metrics.json", "w"), indent=1)
print("DIFF", slot, json.dumps(res.get("diff",{}))[:100])
PY
}

meta_run() { # NN-name app_name exe_path ver extra_json
  local slot="$1" name="$2" exe="$3" ver="$4"
  python3 -I - "$EV/$slot" "$slot" "$name" "$exe" "$ver" <<'PY'
import sys, json, hashlib, os, datetime
d, slot, name, exe, ver = sys.argv[1:6]
sha = hashlib.sha256(open(exe,"rb").read()).hexdigest() if os.path.exists(exe) else None
meta = {"slot": slot, "app_name": name, "exe_sha256": sha, "exe_version": ver,
        "architecture": "x64", "batch": 1, "capture_timestamp_utc": datetime.datetime.utcnow().isoformat()+"Z",
        "wine_env": "wine-9.0-amd64 fresh prefix + Xvfb 1024x768x24",
        "miniwin_env": "minwin_loader @ a2ac056 (+SW-1682/SW-1693), GDI-FRAME capture",
        "workflow": "identical binary first-run/installer stage both sides"}
json.dump(meta, open(d + "/metadata.json", "w"), indent=1)
print("META", slot, "ok")
PY
}

echo "=== batch1 execution $(date -u +%H:%M:%S) ==="
meta_run "001-7zip"            "7-Zip"           "$DL/7z2409-x64.exe"            "24.09"
wine_run "001-7zip"            "$DL/7z2409-x64.exe"              "24.09"
mw_run   "001-7zip"            "$DL/7z2409-x64.exe"
diff_run "001-7zip"
meta_run "002-winrar"          "WinRAR"          "$REPO/artifacts/portable/dl/WinRAR712.exe" "7.12"
wine_run "002-winrar"          "$REPO/artifacts/portable/dl/WinRAR712.exe" "7.12"
mw_run   "002-winrar"          "$REPO/artifacts/portable/dl/WinRAR712.exe"
diff_run "002-winrar"
meta_run "003-totalcmd"        "Total Commander" "$DL/tcmd1150x64.exe"           "11.50"
wine_run "003-totalcmd"        "$DL/tcmd1150x64.exe"             "11.50"
mw_run   "003-totalcmd"        "$DL/tcmd1150x64.exe"
diff_run "003-totalcmd"
meta_run "004-everything"      "Everything"      "$REPO/artifacts/portable/dl/everything64.exe" "1.4.1"
wine_run "004-everything"      "$REPO/artifacts/portable/dl/everything64.exe" "1.4.1"
mw_run   "004-everything"      "$REPO/artifacts/portable/dl/everything64.exe"
diff_run "004-everything"
meta_run "005-doublecmd"       "Double Commander" "$DL/dc/doublecmd/doublecmd.exe" "1.1.30"
wine_run "005-doublecmd"       "$DL/dc/doublecmd/doublecmd.exe"  "1.1.30"
mw_run   "005-doublecmd"       "$DL/dc/doublecmd/doublecmd.exe"
diff_run "005-doublecmd"
echo "=== batch1 exec done $(date -u +%H:%M:%S) ==="
