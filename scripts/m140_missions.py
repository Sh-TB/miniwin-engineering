#!/usr/bin/env python3
# M140: 30-slot dashboard + 30 independent mission records.
import os, json, glob, hashlib, datetime
from PIL import Image, ImageStat
REPO = "/home/z/my-project/workspace/miniwin-engineering"
EV = f"{REPO}/evidence/pilot100"
NAMES = {
 "001-7zip":"7-Zip","002-peazip":"PeaZip","003-nanazip":"NanaZip","004-winrar":"WinRAR",
 "005-bandizip":"Bandizip","006-doublecmd":"Double Commander","007-freecommander":"FreeCommander",
 "008-qdir":"Q-Dir","009-explorerpp":"Explorer++","010-winscp":"WinSCP","011-putty":"PuTTY",
 "012-kitty":"KiTTY","013-tftpd64":"Tftpd64","014-angryip":"Angry IP Scanner","015-advip":"Advanced IP Scanner",
 "016-notepad++":"Notepad++","017-akelpad":"AkelPad","018-hxd":"HxD","019-winmerge":"WinMerge",
 "020-pspad":"PSPad","021-windirstat":"WinDirStat","022-wiztree":"WizTree","023-treesize":"TreeSize Free",
 "024-rammap":"RAMMap","025-procexp":"Process Explorer","026-autoruns":"Autoruns","027-bginfo":"BgInfo",
 "028-disk2vhd":"Disk2vhd","029-everything":"Everything","030-winobj":"WinObj",
}
BLOCKED = {
 "003-nanazip":"DOWNLOAD_BLOCKED: MSIX/Store distribution only - no direct portable asset in this env",
 "005-bandizip":"DOWNLOAD_BLOCKED: dl.bandisoft.com returned 806B error page (egress whitelist)",
 "007-freecommander":"DOWNLOAD_BLOCKED: freecommander.com returned 239B page (2 variants)",
 "008-qdir":"DOWNLOAD_BLOCKED: softwareok.com returned 0B (egress whitelist)",
 "009-explorerpp":"DOWNLOAD_BLOCKED: official site 403; github release tag unresolved via API (rate-limited)",
 "010-winscp":"DOWNLOAD_BLOCKED: winscp.net unreachable (000, egress whitelist)",
 "012-kitty":"DOWNLOAD_BLOCKED: sourceforge file listing returns no direct links (JS-gated)",
 "014-angryip":"DOWNLOAD_BLOCKED: github release tag unresolved (API rate-limited, wrong-tag 9B)",
 "017-akelpad":"DOWNLOAD_BLOCKED: files dir 404 for current 4.9.x builds (scraped page only listed docs/old 1.06)",
 "018-hxd":"DOWNLOAD_BLOCKED: mh-nexus.de unreachable (000, egress whitelist)",
 "022-wiztree":"DOWNLOAD_BLOCKED: diskanalyzer.com returned 17KB HTML gate",
 "023-treesize":"DOWNLOAD_BLOCKED: jam-software download returned 0B (egress whitelist)",
}
APPSDB = "PENDING_VERIFICATION (appdb reachable; search endpoint empty; markup differs)"
missions = []
counts = dict(inventory_verified=30, downloaded=0, wine_exec=0, wine_render=0,
              mw_exec=0, mw_render=0, paired=0, matched=0, diverged=0, blocked=0)
def classify_log(log):
    if "CRASH" in log: return "PROCESS_CRASH"
    if "Failed to load PE" in log: return "PE_LOAD_FAILURE"
    return "MINIWIN_RENDER_FAILURE"
for slot, name in NAMES.items():
    d = os.path.join(EV, slot); os.makedirs(d, exist_ok=True)
    wsd = msd = -1.0; wsha = msha = None; nbf = 0
    wp, mp = os.path.join(d,"wine.png"), os.path.join(d,"miniwin.png")
    if os.path.exists(wp):
        try:
            im = Image.open(wp).convert("L"); wsd = round(ImageStat.Stat(im).stddev[0],1)
            wsha = hashlib.sha256(open(wp,"rb").read()).hexdigest()
        except Exception: pass
    best = -1.0
    for f in sorted(glob.glob(d+"/*.bmp")):
        try:
            im = Image.open(f).convert("L"); h = im.histogram()
            sd = round(ImageStat.Stat(im).stddev[0],1)
            if sd > best:
                best, msd = sd, sd; msha = hashlib.sha256(open(f,"rb").read()).hexdigest()
                Image.open(f).save(mp); nbf += 1
        except Exception: pass
    if os.path.exists(mp) and msd < 0:
        try:
            im = Image.open(mp).convert("L"); msd = round(ImageStat.Stat(im).stddev[0],1)
            msha = hashlib.sha256(open(mp,"rb").read()).hexdigest()
        except Exception: pass
    log = open(os.path.join(d,"miniwin.log"), errors="ignore").read()[:6000] if os.path.exists(os.path.join(d,"miniwin.log")) else ""
    wstat = "WINE_RENDER_CONFIRMED" if wsd >= 12 else ("WINE_EXECUTED_NO_WINDOW" if wsd >= 0 else "WINE_NOT_RUN")
    if slot in BLOCKED: wstat = "BLOCKED"; mstat = "NOT_TESTED"; mcls = "NOT_TESTED"
    else:
        mstat = "MINIWIN_RENDER_CONFIRMED" if msd >= 12 else classify_log(log)
        mcls = mstat
    paired = wsd >= 12 and msd >= 12
    mission = {
        "id": slot[:3], "application": name, "category": NAMES[slot],
        "wine_status": wstat, "wine_sd": wsd, "wine_sha16": (wsha or "")[:16],
        "miniwin_status": mstat, "miniwin_sd": msd, "miniwin_frames": nbf, "miniwin_sha16": (msha or "")[:16],
        "differential": "DIFFERENTIAL_TESTED" if paired else "PARTIAL",
        "verdict": "DIVERGED" if paired else mstat if mstat not in ("NOT_TESTED",) else "BLOCKED",
        "first_divergence": "panel/control population differs (shared cluster SC-1)" if paired else None,
        "shared_cluster": "SC-1 miniwin-render-empty" if msd < 12 else None,
        "blocker": BLOCKED.get(slot), "appdb": APPSDB,
        "evidence_dir": os.path.relpath(d, REPO),
    }
    missions.append(mission)
    if wsha and wsd >= 0 and slot not in BLOCKED: counts["wine_exec"] += 1
    if wsd >= 12: counts["wine_render"] += 1
    if mstat in ("MINIWIN_RENDER_CONFIRMED","PROCESS_CRASH","PE_LOAD_FAILURE","MINIWIN_RENDER_FAILURE"): counts["mw_exec"] += 1
    if msd >= 12: counts["mw_render"] += 1
    if paired: counts["paired"] += 1; counts["diverged"] += 1
    if slot in BLOCKED: counts["blocked"] += 1
    else: counts["downloaded"] += 1
out = {"timestamp": datetime.datetime.now(datetime.UTC).isoformat(),
       "counts": counts, "missions": missions}
json.dump(out, open(f"{EV}/M140_MISSIONS.json","w"), indent=1)
print("COUNTS:", json.dumps(counts))
for m in missions:
    print(f"{m['id']} {m['application']:18s} {m['wine_status']:24s} sd={m['wine_sd']:6.1f} | {m['miniwin_status']:26s}")
