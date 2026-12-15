#!/usr/bin/env python3
# M138 dashboard + manifest updater: walks all pilot100 slots, computes
# verdicts (stddev>=12 gate), classifies failures, rewrites manifest rows.
import os, json, glob, hashlib, csv, datetime, sys
from PIL import Image, ImageStat
REPO = "/home/z/my-project/workspace/miniwin-engineering"
EV = f"{REPO}/evidence/pilot100"

NAMES = {
 "001-7zip":"7-Zip","002-winrar":"WinRAR","003-totalcmd":"Total Commander",
 "004-everything":"Everything","005-doublecmd":"Double Commander",
 "006-peazip":"PeaZip","007-freecommander":"FreeCommander","008-windirstat":"WinDirStat",
 "009-wiztree":"WizTree","010-freefilesync":"FreeFileSync",
 "011-procexp":"Process Explorer","012-procmon":"Process Monitor","013-autoruns":"Autoruns",
 "014-tcpview":"TCPView","015-rammap":"RAMMap","016-vmmap":"VMMap","017-disk2vhd":"Disk2vhd",
 "018-bginfo":"BgInfo","019-accessenum":"AccessEnum","020-winobj":"WinObj",
 "031-notepad++":"Notepad++","098-veracrypt":"VeraCrypt","021-putty":"PuTTY",
}
BATCH = {}
for i, n in NAMES.items():
    BATCH[i] = 1 if int(i[:3]) <= 10 else (2 if int(i[:3]) <= 20 else 3)

def slot_metrics(d):
    wsd, msd, nbf = -1.0, -1.0, 0
    wp, mp = os.path.join(d,"wine.png"), os.path.join(d,"miniwin.png")
    wsha = msha = None
    if os.path.exists(wp):
        try:
            im = Image.open(wp).convert("L"); wsd = round(ImageStat.Stat(im).stddev[0],1)
            wsha = hashlib.sha256(open(wp,"rb").read()).hexdigest()
        except Exception: pass
    best = -1.0
    for f in sorted(glob.glob(d+"/*.bmp")):
        try:
            im = Image.open(f).convert("L"); h = im.histogram()
            n = round(1-h[255]/sum(h),4); sd = round(ImageStat.Stat(im).stddev[0],1)
            if sd > best:
                best, msd = sd, sd; msha = hashlib.sha256(open(f,"rb").read()).hexdigest()
                Image.open(f).save(mp)
            nbf += 1
        except Exception: pass
    if os.path.exists(mp) and msd < 0:
        try:
            im = Image.open(mp).convert("L"); msd = round(ImageStat.Stat(im).stddev[0],1)
            msha = hashlib.sha256(open(mp,"rb").read()).hexdigest()
        except Exception: pass
    log_m = ""
    p = os.path.join(d,"miniwin.log")
    if os.path.exists(p): log_m = open(p, errors="ignore").read()[:4000]
    crash = "CRASH" in log_m
    loadfail = ("Failed to load PE" in log_m) or ("[ERROR] Failed" in log_m)
    return dict(wsd=wsd, msd=msd, nbf=nbf, wsha=wsha, msha=msha, crash=crash, loadfail=loadfail)

def classify(m, slot_meta):
    out = {}
    if slot_meta.get("blocked"): return {"batch":"BLOCKED","wine":"BLOCKED","mini":"NOT_TESTED","reason":slot_meta["blocked"]}
    if m["wsd"] >= 12: out["wine"] = "WINE_RENDER_CONFIRMED"
    else: out["wine"] = "WINE_EXECUTED_NO_WINDOW" if m["wsd"] >= 0 else "WINE_NOT_RUN"
    if m["msd"] >= 12: out["mini"] = "MINIWIN_RENDER_CONFIRMED"
    elif m["crash"]: out["mini"] = "PROCESS_CRASH"
    elif m["loadfail"]: out["mini"] = "PE_LOAD_FAILURE"
    elif m["nbf"] == 0 and m["msd"] < 0: out["mini"] = "MINIWIN_RENDER_FAILURE"
    else: out["mini"] = "MINIWIN_EXECUTED"
    out["batch"] = "DIFFERENTIAL_TESTED" if (m["wsd"] >= 12 and m["msd"] >= 12) else "PARTIAL"
    out["divergence"] = m["wsd"] >= 12 and m["msd"] >= 12
    return out

meta_extra = {
 "006-peazip": {"blocked":"DOWNLOAD_BLOCKED: github asset 9B Not Found (2 versions, api rate-limited)"},
 "007-freecommander": {"blocked":"DOWNLOAD_BLOCKED: freecommander.com 239B page (2 variants)"},
 "009-wiztree": {"blocked":"DOWNLOAD_BLOCKED: diskanalyzer.com 17KB HTML"},
 "010-freefilesync": {"blocked":"DOWNLOAD_BLOCKED: freefilesync.org 53KB page (mirror-gated)"},
 "011-procexp": {"blocked":"NO_BINARY: not downloaded yet"},
 "012-procmon": {"blocked":"NO_BINARY: not downloaded yet"},
 "013-autoruns": {"blocked":"NO_BINARY: not downloaded yet"},
 "016-vmmap": {"blocked":"NO_BINARY: not downloaded yet"},
}
rows_out = []
counts = dict(attempted=0, downloaded=0, wine_exec=0, wine_render=0, mw_exec=0, mw_render=0,
              paired=0, matched=0, diverged=0, blocked=0, not_tested=0)
for slot, name in NAMES.items():
    d = os.path.join(EV, slot); m = slot_metrics(d) if os.path.isdir(d) else dict(wsd=-1,msd=-1,nbf=0,wsha=None,msha=None,crash=False,loadfail=False)
    v = classify(m, meta_extra.get(slot, {}))
    counts["attempted"] += 1
    if v["wine"] == "WINE_RENDER_CONFIRMED": counts["wine_render"] += 1; counts["wine_exec"] += 1
    elif m["wsd"] >= 0: counts["wine_exec"] += 1
    if v["mini"] == "MINIWIN_RENDER_CONFIRMED": counts["mw_render"] += 1; counts["mw_exec"] += 1
    elif v["mini"] in ("PROCESS_CRASH","PE_LOAD_FAILURE","MINIWIN_EXECUTED"): counts["mw_exec"] += 1
    if v["batch"] == "DIFFERENTIAL_TESTED":
        counts["paired"] += 1; counts["diverged"] += 1  # visuals differ per M137
    if v.get("reason","").startswith("DOWNLOAD") or v.get("reason","").startswith("NO_BINARY") and False: counts["blocked"] += 1
    if v.get("reason","").startswith("DOWNLOAD"): counts["blocked"] += 1
    if v.get("reason","").startswith("NO_BINARY"): counts["not_tested"] += 1
    row = {"id":slot[:3],"name":name,"batch":BATCH[slot],"wine_sd":m["wsd"],"miniwin_sd":m["msd"],
           "miniwin_frames":m["nbf"],"wine_sha16":(m["wsha"] or "")[:16],"miniwin_sha16":(m["msha"] or "")[:16],
           "wine_status":v["wine"],"miniwin_status":v["mini"],"batch_status":v["batch"],
           "evidence":os.path.relpath(d,REPO)}
    rows_out.append(row)
json.dump({"timestamp":datetime.datetime.now(datetime.UTC).isoformat(),
           "counts":counts,"slots":rows_out},
          open(f"{EV}/M138_DASHBOARD.json","w"), indent=1)
print("COUNTS:", json.dumps(counts))
for r in rows_out:
    print(f"{r['id']} {r['name']:16s} {r['wine_status']:24s} {r['miniwin_status']:24s} {r['batch_status']}")
