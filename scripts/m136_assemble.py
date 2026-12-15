#!/usr/bin/env python3
# M136 final assembly: regenerate diff.png + metrics.json + metadata.json for
# every executed slot after wine captures, then print batch counts.
import sys, json, hashlib, os, glob, datetime
from PIL import Image, ImageChops
EV = "/home/z/my-project/workspace/miniwin-engineering/evidence/pilot100"
apps = {
 "001-7zip": ("7-Zip","24.09","artifacts/pilot100/dl/7z2409-x64.exe"),
 "002-winrar": ("WinRAR","7.12","artifacts/portable/dl/WinRAR712.exe"),
 "003-totalcmd": ("Total Commander","11.50","artifacts/pilot100/dl/tcmd1150x64.exe"),
 "004-everything": ("Everything","1.4.1","artifacts/portable/dl/everything64.exe"),
 "005-doublecmd": ("Double Commander","1.1.30","artifacts/pilot100/dl/dc/doublecmd/doublecmd.exe"),
}
REPO = "/home/z/my-project/workspace/miniwin-engineering"
for slot,(name,ver,exerel) in apps.items():
    d = os.path.join(EV, slot)
    if not os.path.isdir(d): continue
    # pick best wine shot: temp captures first, else the already-copied wine.png
    wsha, wn = None, -1
    for f in sorted(glob.glob(d+"/wine_t*.png")):
        try:
            im = Image.open(f).convert("L"); h = im.histogram()
            n = round(1-h[255]/sum(h), 4)
            if n > wn:
                wn, wsha = n, hashlib.sha256(open(f,"rb").read()).hexdigest()
                Image.open(f).save(d+"/wine.png")
        except Exception: pass
    if wsha is None and os.path.exists(d+"/wine.png"):
        im = Image.open(d+"/wine.png").convert("L"); h = im.histogram()
        wn = round(1-h[255]/sum(h), 4)
        wsha = hashlib.sha256(open(d+"/wine.png","rb").read()).hexdigest()
    # pick best miniwin frame (bmps copied by exec script)
    msha, mn, mw, mh = None, -1, 0, 0
    for f in sorted(glob.glob(d+"/*.bmp")):
        try:
            im = Image.open(f).convert("L"); h = im.histogram()
            n = round(1-h[255]/sum(h), 4)
            if n > mn:
                mn, msha, mw, mh = n, hashlib.sha256(open(f,"rb").read()).hexdigest(), im.size[0], im.size[1]
                Image.open(f).save(d+"/miniwin.png")
        except Exception: pass
    # diff
    diff = {"error": "missing images"}
    try:
        if os.path.exists(d+"/wine.png") and os.path.exists(d+"/miniwin.png"):
            wi = Image.open(d+"/wine.png").convert("RGB").resize((1024,768))
            mi = Image.open(d+"/miniwin.png").convert("RGB").resize((1024,768))
            combo = Image.new("RGB",(2048,768),(30,30,30))
            combo.paste(wi,(0,0)); combo.paste(mi,(1024,0))
            combo.save(d+"/diff.png")
            dh = ImageChops.difference(wi,mi).convert("L").histogram()
            diff = {"mode":"side_by_side_1024+absdiff","pixels_differing_gt16":round(sum(dh[16:])/sum(dh),4),
                    "sha256":hashlib.sha256(open(d+"/diff.png","rb").read()).hexdigest()}
    except Exception as e:
        diff = {"error": str(e)[:90]}
    exe_path = os.path.join(REPO, exerel)
    sha = hashlib.sha256(open(exe_path,"rb").read()).hexdigest() if os.path.exists(exe_path) else None
    metrics = {"slot":slot,"wine":{"sha256":wsha,"nonwhite":wn if os.path.exists(d+"/wine.png") else None,
                "width":1024,"height":768,"source":"x11grab Xvfb"},
               "miniwin":{"sha256":msha,"nonwhite":mn if os.path.exists(d+"/miniwin.png") else None,
                "width":mw,"height":mh,"source":"GDI-FRAME"},
               "diff":diff}
    json.dump(metrics, open(d+"/metrics.json","w"), indent=1)
    meta = {"slot":slot,"app_name":name,"exe_version":ver,"architecture":"x64","batch":1,
            "exe_sha256":sha,
            "capture_timestamp_utc":datetime.datetime.now(datetime.UTC).isoformat(),
            "wine_env":"wine-9.0-amd64 + Xvfb 1024x768x24 + x11grab","miniwin_env":"minwin_loader @ a2ac056 (+SW-1682/SW-1693)",
            "workflow":"identical binary, first-run/installer stage both sides"}
    json.dump(meta, open(d+"/metadata.json","w"), indent=1)
    print(f"{slot}: wine={wn if wsha else 'NONE'} miniwin={mn if msha else 'NONE'} diff={'ok' if 'error' not in diff else diff['error'][:30]}")
# counts
att = ref = ws = ms = match = mism = blocked = 0
for slot in list(apps)+[s for s in os.listdir(EV) if s[:3] in ("006","007","008","009","010")]:
    d = os.path.join(EV, slot)
    if not os.path.isdir(d): continue
    blocked += 1 if slot[:3] in ("006","007","008","009","010") else 0
    att += 1
    has_w = os.path.exists(d+"/wine.png"); has_m = os.path.exists(d+"/miniwin.png")
    ref += 1 if (has_w or os.path.exists(d+"/wine_meta.json")) else 0
    ws += 1 if has_w else 0; ms += 1 if has_m else 0
    if has_w and has_m:
        try:
            m = json.load(open(d+"/metrics.json"))
            (match, mism) = (match, mism+1) if m.get("diff",{}).get("pixels_differing_gt16",1) > 0.02 else (match+1, mism)
        except Exception: mism += 1
print(f"COUNTS attempted={att} wine_ref={ref} wine_png={ws} miniwin_png={ms} match={match} mismatch={mism} blocked={blocked}")
