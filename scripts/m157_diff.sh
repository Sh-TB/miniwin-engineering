#!/bin/bash
# M157 Phase 1 — three-runtime differential harness.
# For each inventory row: run the same exe under
#   A) Wine 9.0   (Xvfb :77, prefix workspace/wineprefix)
#   B) Wine 12.0-rc2 wow64 (Xvfb :99, prefix workspace/w12wpfx)
#   C) MiniWin    (engine, MW battery env, trace + frames)
# and append one TSV row per runtime to docs/m157_diff_results.tsv with an
# explicit outcome state. rc=0 alone is NEVER success; screenshots are
# analyzed for real UI (non-white ratio + unique colors), MiniWin runs get a
# trace census (window / children / content markers).
#
# Usage: bash scripts/m157_diff.sh [N_APPS] [START]
set -u
REPO=/home/z/my-project/workspace/miniwin-engineering
W9=/home/z/my-project/workspace/wine-dl/wine-9.0-amd64/bin/wine64
W9PFX=/home/z/my-project/workspace/wineprefix
W12=/home/z/my-project/workspace/wine-dl/wine-12.0-rc2-amd64-wow64/bin/wine
W12PFX=/home/z/my-project/workspace/w12wpfx
INV="$REPO/docs/m157_inventory.tsv"
OUT="$REPO/docs/m157_diff_results.tsv"
EV=$REPO/evidence/m157
NAPPS="${1:-999}"
START="${2:-1}"
mkdir -p "$EV"
cd "$REPO" || exit 1

# header once
[ -f "$OUT" ] || echo -e "app\tcategory\truntime\tstate\trc\tframes_or_shot\tnonwhite\tuniq_colors\tcrash_hits\tcensus\texe" > "$OUT"

export WINEDEBUG=-all

shot_metrics() { # png -> "nonwhite uniq"
    python3 -I - "$1" <<'PYEOF'
import sys
try:
    from PIL import Image
    im = Image.open(sys.argv[1]).convert("RGB")
    im.thumbnail((512, 512))
    px = list(im.getdata())
    nw = sum(1 for p in px if p != (255, 255, 255) and p != (0, 0, 0))
    print(f"{nw/len(px):.4f} {len(set(px))}")
except Exception:
    print("NA NA")
PYEOF
}

mw_census() { # trace_file -> census flags string
    local t="$1"
    [ -f "$t" ] || { echo "notrace"; return; }
    local cw ch lv tb menu paint reg ff msg
    cw=$(grep -ac "CreateWindowExW" "$t" 2>/dev/null)
    ch=$(grep -acE "WM_CREATE" "$t" 2>/dev/null)
    lv=$(grep -acE "LVM_INSERTITEM|LVN_GETDISPINFO" "$t" 2>/dev/null)
    tb=$(grep -acE "TB_ADDBUTTON|TB_ADDBITMAP" "$t" 2>/dev/null)
    menu=$(grep -acE "SetMenu|WM_INITMENUPOPUP" "$t" 2>/dev/null)
    paint=$(grep -acE "WM_PAINT" "$t" 2>/dev/null)
    reg=$(grep -acE "RegEnumKeyExW|RegQueryInfoKeyW" "$t" 2>/dev/null)
    ff=$(grep -acE "FindFirstFileW|NtQueryDirectoryFile" "$t" 2>/dev/null)
    msg=$(grep -acE "GetMessageW" "$t" 2>/dev/null)
    echo "cw=$cw wmcreate=$ch lv=$lv tb=$tb menu=$menu paint=$paint reg=$reg ff=$ff getmsg=$msg"
}

run_row() { # name category exe
    local name="$1" cat="$2" exe="$3"
    local base=$(basename "$exe")
    local AP; AP=$(readlink -f "$exe")
    local row="$name	$cat"

    # ---- MiniWin ----
    rm -rf "miniwin-results/$base"
    MW_GUI_EVENTS=1 MW_GUI_EVENTS_BUDGET=220 MW_GUI_EVENTS_PARK=1 \
    MW_GUI_KEYS="37,38,39,40,13,32,9" MW_GUI_KEY_EVERY=7 MW_GUI_KEYUP=1 \
    MINWIN_MOUSE="150,150" MINWIN_MOUSE_EVERY=6 \
    timeout 90 ./minwin_loader "$AP" > /tmp/m157_mw_$name.log 2>&1
    local mwrc=$?
    local mwcrash=$(grep -ac '\[CRASH\]' /tmp/m157_mw_$name.log)
    local sdir="miniwin-results/$base/screenshots"
    local mwframes=$(ls "$sdir"/frame_*.bmp 2>/dev/null | wc -l)
    local census=$(mw_census "miniwin-results/$base/api_trace.json")
    local mwlast=""
    if [ "$mwframes" -gt 0 ]; then
        mwlast=$(ls -1 "$sdir"/frame_*.bmp | tail -1)
        python3 -I -c "
from PIL import Image
im = Image.open('$mwlast').convert('RGB')
im.thumbnail((800,800)); im.save('$EV/${name}_mw.png')"
    fi
    local mwnw mwc
    if [ -n "$mwlast" ]; then read -r mwnw mwc <<< "$(shot_metrics "$EV/${name}_mw.png")"; else mwnw="NA"; mwc="NA"; fi
    local mwstate="PROCESS_STARTED"
    if [ "$mwcrash" -gt 0 ]; then mwstate="CRASHED"
    elif [ "$mwframes" -gt 0 ] && [ "$mwnw" != "NA" ]; then
        # window+paint census -> UI_RENDERED; frames but thin content -> WINDOW_CREATED
        local paintc=$(echo "$census" | grep -o 'paint=[0-9]*' | cut -d= -f2)
        if [ "${paintc:-0}" -gt 0 ]; then mwstate="UI_RENDERED"; else mwstate="WINDOW_CREATED"; fi
    fi
    echo -e "$row	miniwin	$mwstate	$mwrc	$mwframes	$mwnw	$mwc	$mwcrash	\"$census\"	$exe" >> "$OUT"

    # ---- Wine 9 ----
    wineserver_kill 77 $W9PFX "$W9"
    pgrep -f "Xvfb :77" >/dev/null || { Xvfb :77 -screen 0 1024x768x24 -nolisten tcp >/tmp/m157_xvfb77.log 2>&1 & sleep 2; }
    ( DISPLAY=:77 WINEPREFIX=$W9PFX timeout 16 "$W9" "Z:$AP" > /tmp/m157_w9_$name.log 2>&1 ) &
    local w9pid=$!
    sleep 13
    ffmpeg -loglevel error -y -f x11grab -video_size 1024x768 -i :77 -frames:v 1 "$EV/${name}_w9.png" >/dev/null 2>&1
    wait $w9pid 2>/dev/null; local w9rc=$?
    wineserver_kill 77 $W9PFX "$W9"
    local w9nw w9c w9crash w9state
    if [ -s "$EV/${name}_w9.png" ]; then read -r w9nw w9c <<< "$(shot_metrics "$EV/${name}_w9.png")"; else w9nw=NA; w9c=NA; fi
    w9crash=$(grep -aciE "unhandled exception|segmentation fault|access violation" /tmp/m157_w9_$name.log 2>/dev/null)
    w9state=$(wine_state "$w9rc" "$w9nw" "$w9c" "$w9crash")
    echo -e "$row	wine9	$w9state	$w9rc	shot	$w9nw	$w9c	$w9crash	-	$exe" >> "$OUT"

    # ---- Wine 12 ----
    wineserver_kill 99 $W12PFX "$W12"
    pgrep -f "Xvfb :99" >/dev/null || { Xvfb :99 -screen 0 1024x768x24 -nolisten tcp >/tmp/m157_xvfb99.log 2>&1 & sleep 2; }
    ( DISPLAY=:99 WINEPREFIX=$W12PFX timeout 16 "$W12" "Z:$AP" > /tmp/m157_w12_$name.log 2>&1 ) &
    local w12pid=$!
    sleep 13
    ffmpeg -loglevel error -y -f x11grab -video_size 1024x768 -i :99 -frames:v 1 "$EV/${name}_w12.png" >/dev/null 2>&1
    wait $w12pid 2>/dev/null; local w12rc=$?
    wineserver_kill 99 $W12PFX "$W12"
    local w12nw w12c w12crash w12state
    if [ -s "$EV/${name}_w12.png" ]; then read -r w12nw w12c <<< "$(shot_metrics "$EV/${name}_w12.png")"; else w12nw=NA; w12c=NA; fi
    w12crash=$(grep -aciE "unhandled exception|segmentation fault|access violation" /tmp/m157_w12_$name.log 2>/dev/null)
    w12state=$(wine_state "$w12rc" "$w12nw" "$w12c" "$w12crash")
    echo -e "$row	wine12	$w12state	$w12rc	shot	$w12nw	$w12c	$w12crash	-	$exe" >> "$OUT"

    echo "done $name: mw=$mwstate w9=$w9state w12=$w12state"
}

wine_state() { # rc nonwhite uniq crash
    local rc=$1 nw=$2 uniq=$3 crash=$4
    if [ "$crash" -gt 0 ] 2>/dev/null; then echo "CRASHED"; return; fi
    if [ "$nw" = "NA" ]; then echo "PROCESS_STARTED"; return; fi
    # threshold: real UI has many colors and visible ink; blank/black crash screens don't
    local ok=$(python3 -I -c "
print(1) if float('$nw') > 0.02 and int('$uniq' or 0) > 60 else print(0)" 2>/dev/null)
    if [ "$ok" = "1" ]; then echo "UI_RENDERED"; else echo "WINDOW_CREATED"; fi
}

wineserver_kill() { # display prefix winebin
    # M157: graceful shutdown per prefix (a wrong-prefix -k never reaps the
    # guest service tree: winedevice/services/svchost/explorer leak per run
    # and exhaust the process table — observed live at app #12).
    DISPLAY=:$1 WINEPREFIX=$2 timeout 8 "$3" -k >/dev/null 2>&1
    sleep 1
    pkill -9 -f "winedevice" 2>/dev/null
    pkill -9 -f "services.exe" 2>/dev/null
    pkill -9 -f "svchost" 2>/dev/null
    pkill -9 -f "rpcss" 2>/dev/null
    pkill -9 -f "plugplay" 2>/dev/null
    pkill -9 -f "explorer.exe /desktop" 2>/dev/null
    pkill -9 -f "wine64-preloader" 2>/dev/null
    pkill -9 -f "wine-preloader" 2>/dev/null
    pkill -9 wineserver 2>/dev/null
    sleep 1
}

# ---- main ----
i=0
tail -n +"$((START+1))" "$INV" | head -n "$NAPPS" | while IFS=$'\t' read -r name arch cat exe _bytes; do
    [ -f "$exe" ] || { echo "SKIP $name (exe gone)"; continue; }
    echo "=== [$name] $cat"
    run_row "$name" "$cat" "$exe"
done
echo "=== M157 differential complete: $(grep -c '' "$OUT") rows"
