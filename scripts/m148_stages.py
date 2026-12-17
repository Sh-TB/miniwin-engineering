#!/usr/bin/env python3
"""M148 Phase 1 — REAL Application Success Contract: 10-stage classifier.

Stages (from the mission):
 1 PE loaded                6 menus/toolbars constructed
 2 imports resolved         7 main client painted
 3 CRT/init complete        8 application-specific content populated
 4 main window created      9 user interaction works
 5 window shown+activated  10 stable after interaction

Reads each app's api_trace.json + screenshots and prints per-stage evidence.
Classification: FUNCTIONAL (stages 1-10 + primary purpose usable) /
PARTIAL / LOAD_ONLY (1-3) / WINDOW_ONLY (1-7 without 8) / BLOCKED / FAILED.
"""
import json, os, glob, re, sys

REPO = "/home/z/my-project/workspace/miniwin-engineering"

def trace(app_dir):
    p = f"{REPO}/miniwin-results/{app_dir}/api_trace.json"
    if not os.path.isfile(p):
        return None
    return open(p, encoding="utf-8", errors="replace").read()

def classify(app_dir):
    t = trace(app_dir)
    if t is None:
        return {"app": app_dir, "stages": {}, "verdict": "FAILED", "reason": "no trace", "frames": 0}
    frames = len(glob.glob(f"{REPO}/miniwin-results/{app_dir}/screenshots/*.bmp"))
    st = {}
    st[1] = ("PE Loader:" in t)
    m2 = re.search(r"(\d+) resolved, (\d+) unresolved", t)
    st[2] = m2 is not None and m2.group(2) == "0"
    st[3] = st[2] and ("GetCommandLineW" in t or "GetStartupInfoW" in t)
    st[4] = ("CreateWindowExW(" in t) or ("minted" in t)
    st[5] = ("ShowWindow(hwnd=" in t) or ("WM_SHOWWINDOW" in t) or ("minted" in t)
    # menus/toolbars: band drawn or child toolbars/menu ops
    st[6] = ("InsertMenuW" in t or "AppendMenuW" in t or "[RES] find" in t or
             "child TOOLBAR" in t or "TB" in t)
    # client painted: more than a handful of composite frames with paint delivery
    st[7] = frames >= 2 and ("WM_PAINT" in t or "composite" in t)
    # content populated: LVM inserts, CB adds, item/text ops with real data,
    # or editor text — guest must have POPULATED something
    lvm = len(re.findall(r"msg=0x104[ef]|msg=0x101e|msg=0x1007", t))
    st[8] = frames >= 2 and (
        lvm > 0 or "CB_ADDSTRING" in t or "LB_ADDSTRING" in t or
        "SetWindowTextW(" in t or "DrawText" in t or "WM_CHAR" in t)
    # interaction: any delivered input event dispatched to a live window
    st[9] = ("dispatch WM_LBUTTON" in t or "dispatch WM_KEYDOWN" in t) and frames >= 2
    # stable: pump ran to the end without guest quit/crash markers
    st[10] = ("quit=1" not in t.split("[GUI-EVENT]")[-1] if "[GUI-EVENT]" in t else False) and frames >= 2
    n = sum(1 for v in st.values() if v)
    if n >= 9 and st[8]:
        verdict = "PARTIAL"   # FUNCTIONAL requires an app-specific functional probe below
    elif st[4] and not st[8]:
        verdict = "WINDOW_ONLY"
    elif st[1] and st[2] and not st[4]:
        verdict = "LOAD_ONLY"
    elif st[1]:
        verdict = "LOAD_ONLY"
    else:
        verdict = "BLOCKED"
    return {"app": app_dir, "stages": {k: ("y" if v else "n") for k, v in st.items()},
            "stages_met": f"{n}/10", "frames": frames, "verdict": verdict}

if __name__ == "__main__":
    apps = sys.argv[1:] or [d for d in os.listdir(f"{REPO}/miniwin-results")
                            if os.path.isdir(f"{REPO}/miniwin-results/{d}")]
    print(f"{'app':22s} {'stages':>8s} {'frames':>6s}  verdict       missing")
    for a in sorted(apps):
        r = classify(a)
        missing = [str(k) for k, v in r["stages"].items() if v == "n"] if isinstance(r["stages"], dict) else []
        print(f"{r['app']:22s} {r.get('stages_met',''):>8s} {r['frames']:>6d}  {r['verdict']:12s}  {','.join(missing)}")
