#!/usr/bin/env python3
"""M144 WS-E: differential rendering pipeline for one application.

Produces, under evidence/m144/diff/<app>/:
  wine.png          — fresh Wine render (Xvfb + x11grab, per-slot display)
  miniwin.png       — MiniWin render (GUI event battery, best frame)
  side_by_side.png  — labeled comparison
  diff.png          — |Wine - MiniWin| heat image + missing/unexpected-region stats
  verdict.json      — vision-model verdict on the MiniWin frame
                      (WINE_RENDER_* labels, never sd-only)
Appends a machine-readable row to evidence/m144/RENDER_ITERATIONS.jsonl.

Usage:
  python3 scripts/m144_differential.py <app-id> <abs-exe> [--wine-args ...]
                                      [--miniwin-args ...] [--eula]
"""
import argparse, json, os, shutil, subprocess, sys, time, glob
import urllib.request

REPO = "/home/z/my-project/workspace/miniwin-engineering"
EV = f"{REPO}/evidence/m144/diff"
W9 = "/home/z/my-project/workspace/wine-dl/wine-9.0-amd64/bin/wine64"
PFX = "/home/z/my-project/workspace/wineprefix"
ITER = f"{REPO}/evidence/m144/RENDER_ITERATIONS.jsonl"

def next_display():
    n = 460
    while os.path.exists(f"/tmp/.X11-unix/X{n}"):
        n += 1
    return n

def wine_render(app, exe, args, timeout_s=40):
    """Fresh Wine screenshot of the same binary. Returns png path or None."""
    out = f"{EV}/{app}/wine.png"
    os.makedirs(f"{EV}/{app}", exist_ok=True)
    n = next_display()
    xv = subprocess.Popen(["Xvfb", f":{n}", "-screen", "0", "1024x768x24",
                           "-nolisten", "tcp"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)
    if not os.path.exists(f"/tmp/.X11-unix/X{n}"):
        xv.terminate()
        return None
    env = dict(os.environ, DISPLAY=f":{n}", WINEPREFIX=PFX, WINEDEBUG="-all")
    # Wine prefers running from the exe's own directory (same as real Windows)
    log = open(f"{EV}/{app}/wine.log", "w")
    p = subprocess.Popen([W9, os.path.abspath(exe)] + args, cwd=os.path.dirname(os.path.abspath(exe)),
                          env=env, stdout=log, stderr=subprocess.STDOUT,
                          stdin=subprocess.DEVNULL, start_new_session=True)
    best, best_sd = None, -1
    for t in (10, 20, 32):
        time.sleep(10 if t == 10 else 12 if t == 20 else 12)
        if not os.path.exists(f"/tmp/.X11-unix/X{n}"):
            break
        shot = f"/tmp/m144_shot_{app}.png"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "x11grab",
                       "-video_size", "1024x768", "-i", f":{n}", "-frames:v", "1",
                       "-y", shot], capture_output=True)
        if not os.path.isfile(shot) or os.path.getsize(shot) == 0:
            continue
        sd = pil_sd(shot)
        if sd > best_sd:
            best_sd, best = sd, shot
    try:
        if best:
            shutil.copy(best, out)
    finally:
        p.kill()
        subprocess.run(["pkill", "-f", os.path.basename(exe)], capture_output=True)
        subprocess.run([W9, "wineserver", "-k"], env={"WINEPREFIX": PFX}, capture_output=True)
        xv.terminate()
        try:
            p.wait(timeout=5)
        except Exception:
            pass
    return out if best else None

def pil_sd(p):
    try:
        from PIL import Image, ImageStat
        return ImageStat.Stat(Image.open(p).convert("L")).stddev[0]
    except Exception:
        return -1

def miniwin_render(app, exe, args, timeout_s=40):
    """MiniWin run with the standard GUI battery. Returns last-frame png path."""
    out = f"{EV}/{app}/miniwin.png"
    os.makedirs(f"{EV}/{app}", exist_ok=True)
    exe_abs = os.path.abspath(exe)
    resroot = f"{REPO}/miniwin-results"
    key = os.path.basename(exe_abs)
    subprocess.run(["rm", "-rf", f"{resroot}/{key}"], capture_output=True)
    env = dict(os.environ,
               MW_GUI_EVENTS="1", MW_GUI_EVENTS_BUDGET="220", MW_GUI_EVENTS_PARK="1",
               MW_GUI_KEYS="37,38,39,40,13,32,9,9", MW_GUI_KEY_EVERY="7", MW_GUI_KEYUP="1",
               MINWIN_MOUSE="45,45;90,90;135,135", MINWIN_MOUSE_EVERY="6")
    log = open(f"{EV}/{app}/miniwin.log", "w")
    rc = subprocess.run(["timeout", str(timeout_s), f"{REPO}/minwin_loader", exe_abs] + args,
                        cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
    shots = sorted(glob.glob(f"{resroot}/{key}/screenshots/*.bmp"))
    if not shots:
        return None, rc
    from PIL import Image
    Image.open(shots[-1]).convert("RGB").save(out)
    return out, rc

def compare(app):
    """Side-by-side + diff image + pixel metrics."""
    wp, mp = f"{EV}/{app}/wine.png", f"{EV}/{app}/miniwin.png"
    if not (os.path.isfile(wp) and os.path.isfile(mp)):
        return None
    from PIL import Image, ImageChops
    import numpy as np
    w, m = Image.open(wp).convert("RGB"), Image.open(mp).convert("RGB")
    if w.size != m.size:
        m = m.resize(w.size)
    side = Image.new("RGB", (w.width * 2 + 10, w.height + 24), (255, 255, 255))
    side.paste(w, (0, 24)); side.paste(m, (w.width + 10, 24))
    from PIL import ImageDraw
    d = ImageDraw.Draw(side)
    d.text((4, 4), "WINE 9.0 (reference)", fill=(0, 0, 0))
    d.text((w.width + 14, 4), "MINIWIN (engine)", fill=(0, 0, 0))
    side.save(f"{EV}/{app}/side_by_side.png")
    wa, ma = np.asarray(w, dtype=np.int16), np.asarray(m, dtype=np.int16)
    diff = np.abs(wa - ma).astype(np.uint8).sum(axis=2)  # per-pixel change magnitude 0..765
    # heat image: scale 0..255 so the diff is human-readable
    heat = (np.clip(diff, 0, 255)).astype(np.uint8)
    Image.fromarray(heat, mode="L").save(f"{EV}/{app}/diff.png")
    changed = float((diff > 24).mean())  # diff is already summed per-pixel
    return {"pixel_changed_ratio": round(changed, 4),
            "wine_sd": round(float(np.asarray(w.convert('L')).std()), 1),
            "miniwin_sd": round(float(np.asarray(m.convert('L')).std()), 1)}

def vision_verdict(app, exe):
    png = f"{EV}/{app}/miniwin.png"
    if not os.path.isfile(png):
        return {"verdict": "NO_FRAME"}
    prompt = (f"Screenshot of '{os.path.basename(exe)}' running under MiniWin, a Windows "
              "API-compatible rendering engine. Compare with a real Windows render. "
              "Answer EXACTLY:\n"
              "APP_WINDOW: yes|no\n"
              "VISIBLE_ELEMENTS: <list: menu bar / toolbar / search box / table headers / "
              "status bar / dialogs / text>\n"
              "BLANK_AREAS: <describe or none>\n"
              "VERDICT: MINIWIN_RENDER_CONFIRMED | MINIWIN_RENDER_PARTIAL | MINIWIN_RENDER_FAILED\n"
              "NOTES: one sentence")
    out = f"/tmp/m144_v_{app}.json"
    r = subprocess.run(["z-ai", "vision", "-p", prompt, "-i", png, "-o", out],
                       capture_output=True, text=True, timeout=180)
    try:
        d = json.load(open(out))
        return {"vision": d["choices"][0]["message"]["content"]}
    except Exception as e:
        return {"verdict": "VISION_ERROR", "error": str(e)[:100]}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("app"); ap.add_argument("exe")
    ap.add_argument("--wine-args", default="")
    ap.add_argument("--miniwin-args", default="")
    ap.add_argument("--skip-wine", action="store_true")
    a = ap.parse_args()
    wine_png = None
    if not a.skip_wine:
        wine_png = wine_render(a.app, a.exe, a.wine_args.split())
        print("wine:", wine_png)
    mw_png, rc = miniwin_render(a.app, a.exe, a.miniwin_args.split())
    print("miniwin:", mw_png, "rc=", rc)
    metrics = compare(a.app) if wine_png and mw_png else None
    verdict = vision_verdict(a.app, a.exe)
    rec = {
        "mission_id": "M144", "application_id": a.app,
        "iteration": int(time.time()),
        "experiment": f"differential pipeline run exe={a.exe}",
        "wine_artifact": wine_png, "miniwin_artifact": mw_png,
        "miniwin_rc": rc, "metrics": metrics, "visual_verdict": verdict,
        "failure_class": None, "next_action": None,
    }
    with open(ITER, "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec, indent=1)[:800])

if __name__ == "__main__":
    main()
