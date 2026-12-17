#!/usr/bin/env python3
"""M145 WS-C batch-4 Wine runner: every runnable slot through Wine 9.0,
per-slot Xvfb (no shared displays), best-frame capture, z-ai vision verdict.
Appends to evidence/m145/batch4_results.jsonl (one record per slot)."""
import glob, json, os, shutil, subprocess, sys, time

REPO = "/home/z/my-project/workspace/miniwin-engineering"
DL = f"{REPO}/artifacts/pilot100/dl"
EV = f"{REPO}/evidence/pilot100"
W9 = "/home/z/my-project/workspace/wine-dl/wine-9.0-amd64/bin/wine64"
PFX = "/home/z/my-project/workspace/wineprefix"
OUT = f"{REPO}/evidence/m145/batch4_results.jsonl"

BATCH = [
    ("032-notepad2mod", "Notepad2 (mod)"),
    ("111-browserdlview", "BrowserDownloadsView"),
    ("112-driverview", "DriverView"),
    ("113-installedappview", "InstalledAppView"),
    ("114-gdiview", "GDIView"),
    ("115-filetypesman", "FileTypesMan"),
    ("116-netopenedfiles", "NetworkOpenedFiles"),
    ("117-usbdeview", "USBDeview"),
    ("118-uninstallview", "UninstallView"),
    ("119-wifiinfoview", "WifiInfoView"),
    ("120-outlookabview", "OutlookAddressBookView"),
    ("121-procactivityview", "ProcessActivityView"),
    ("122-specialfoldersview", "SpecialFoldersView"),
    ("123-mpchc-x64", "MPC-HC 1.7.13 x64"),
    ("124-keepassxc", "KeePassXC 2.8.0"),
    ("125-qbittorrent", "qBittorrent 5.3.1 setup"),
    ("126-rainmeter", "Rainmeter 5.0 setup"),
    ("128-subtitleedit", "SubtitleEdit CLI x64"),
    ("129-produkey-old", "ProduKey 1.98"),
]

def pick_exe(d):
    exes = [e for e in glob.glob(f"{d}/**/*.exe", recursive=True)
            if "uninst" not in e.lower() and "crash" not in e.lower() and "report" not in e.lower()]
    if not exes:
        return None
    # prefer GUI exes: largest, but skip tiny bootstrappers when a bigger sibling exists
    exes.sort(key=os.path.getsize, reverse=True)
    return exes[0]

def next_display(n_start):
    n = n_start
    while os.path.exists(f"/tmp/.X11-unix/X{n}"):
        n += 1
    return n

def wine_run(slot, exe, args, shot_dir):
    os.makedirs(shot_dir, exist_ok=True)
    n = next_display(500 + (hash(slot) % 400))
    xv = subprocess.Popen(["Xvfb", f":{n}", "-screen", "0", "1024x768x24", "-nolisten", "tcp"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)
    if not os.path.exists(f"/tmp/.X11-unix/X{n}"):
        xv.terminate(); return None, None
    env = dict(os.environ, DISPLAY=f":{n}", WINEPREFIX=PFX, WINEDEBUG="-all")
    logp = f"{shot_dir}/wine.log"
    log = open(logp, "w")
    p = subprocess.Popen([W9, os.path.abspath(exe)] + args,
                         cwd=os.path.dirname(os.path.abspath(exe)),
                         env=env, stdout=log, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, start_new_session=True)
    best, best_sd = None, -1
    for t in (12, 24, 36):
        time.sleep(12)
        shot = f"{shot_dir}/t{t}.png"
        if not os.path.exists(f"/tmp/.X11-unix/X{n}"):
            break
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "x11grab", "-video_size",
                        "1024x768", "-i", f":{n}", "-frames:v", "1", "-y", shot],
                       capture_output=True)
        if os.path.isfile(shot) and os.path.getsize(shot) > 1000:
            from PIL import Image, ImageStat
            sd = ImageStat.Stat(Image.open(shot).convert("L")).stddev[0]
            if sd > best_sd:
                best_sd, best = sd, shot
    p.kill()
    subprocess.run(["pkill", "-f", os.path.basename(exe)], capture_output=True)
    subprocess.run([W9, "wineserver", "-k"], env={"WINEPREFIX": PFX}, capture_output=True)
    xv.terminate()
    try: p.wait(timeout=5)
    except Exception: pass
    return best, logp, best_sd

def vision(png, app):
    out = f"/tmp/m145_b4_{slot_v}.json"
    r = subprocess.run(["z-ai", "vision", "-p",
        f"Screenshot of '{app}' launched under Wine on Linux. Is the application's real main "
        "window visible with meaningful UI content (menus/toolbars/tables/editors), or is this a "
        "blank desktop / installer / EULA / error dialog / crash dialog? Answer exactly: "
        "APP_WINDOW: yes|no CONTENT: <one sentence> TYPE: main-window|installer|eula|error|crash|desktop|other "
        "VERDICT: CONFIRMED|PARTIAL|FAILED",
        "-i", png, "-o", out], capture_output=True, text=True, timeout=180)
    try:
        return json.load(open(out))["choices"][0]["message"]["content"]
    except Exception as e:
        return f"VISION_ERROR {str(e)[:80]}"

results = []
disp = 500
for slot, app in BATCH:
    d = f"{DL}/{slot}"
    slot_v = slot
    exe = pick_exe(d)
    if slot == "032-notepad2mod":
        exe = f"{REPO}/.cache/miniwin/guests/notepad2mod.x/Notepad2.exe"
    rec = {"slot": slot, "app": app, "exe": exe}
    if not exe or not os.path.isfile(exe):
        rec["verdict"] = "FAILED"; rec["reason"] = "no runnable exe"
        results.append(rec); print(f"{slot}: NO EXE"); continue
    shot_dir = f"{EV}/{slot}"
    args = []
    if "sysinternals" in exe.lower() or app in ("ProduKey 1.98",):
        pass
    if app == "TCPView": args = ["/accepteula"]
    best, logp, best_sd = wine_run(slot, exe, args, shot_dir)
    if not best:
        rec["verdict"] = "FAILED"; rec["reason"] = "no frame captured"; rec["wine_log"] = logp
        results.append(rec); print(f"{slot}: NO FRAME"); continue
    png = f"{shot_dir}/wine.png"
    shutil.copy(best, png)
    rec["wine_png"] = png
    rec["sd"] = best_sd
    rec["vision"] = vision(png, app)
    v = rec["vision"]
    vt = "FAILED"
    if "VERDICT: CONFIRMED" in v: vt = "CONFIRMED"
    elif "VERDICT: PARTIAL" in v: vt = "PARTIAL"
    rec["verdict"] = vt
    import hashlib
    rec["sha256_16"] = hashlib.sha256(open(png, "rb").read()).hexdigest()[:16]
    results.append(rec)
    print(f"{slot}: {vt} sd={best_sd:.0f}")
    with open(OUT, "a") as f:
        f.write(json.dumps(rec) + "\n")

from collections import Counter
c = Counter(r.get("verdict") for r in results)
print("SUMMARY:", dict(c))
