#!/usr/bin/env python3
# M141: recompute dashboard from evidence + generate diff.png for every pair.
import os, json, glob, hashlib, datetime
from PIL import Image, ImageStat, ImageChops
REPO = "/home/z/my-project/workspace/miniwin-engineering"
EV = f"{REPO}/evidence/pilot100"
NAMES = json.load(open(f"{EV}/M140_MISSIONS.json"))["missions"]
NAMES = {m["id"]: m["application"] for m in NAMES}
BLOCKED = {"003","005","007","008","009","010","012","014","017","018","022","023"}
def sd_of(p):
    try: return round(ImageStat.Stat(Image.open(p).convert("L")).stddev[0],1)
    except Exception: return -1.0
def sha16(p):
    try: return hashlib.sha256(open(p,"rb").read()).hexdigest()[:16]
    except Exception: return None
counts = dict(attempted=0, downloaded=0, wine_exec=0, wine_render=0, mw_exec=0,
              mw_render=0, paired=0, matched=0, diverged=0, blocked=0, visually_reviewed=0)
missions = []
for sid, name in sorted(NAMES.items()):
    d = os.path.join(EV, f"{sid}-{name.lower().replace(' ','-').replace('+','plus')}")
    # tolerate earlier dir spellings
    if not os.path.isdir(d):
        cand = [c for c in glob.glob(f"{EV}/{sid}-*") if os.path.isdir(c)]
        d = cand[0] if cand else f"{EV}/{sid}"
    os.makedirs(d, exist_ok=True)
    counts["attempted"] += 1
    if sid in BLOCKED:
        missions.append({"id":sid,"app":name,"status":"BLOCKED","wine":None,"miniwin":None})
        counts["blocked"] += 1; continue
    counts["downloaded"] += 1
    wp, mp = os.path.join(d,"wine.png"), os.path.join(d,"miniwin.png")
    wsd, msd = sd_of(wp), -1.0
    best = -1.0
    for f in glob.glob(d+"/*.bmp"):
        s = sd_of(f)
        if s > best: best = s; Image.open(f).save(mp)
    msd = best if best >= 0 else sd_of(mp)
    log = open(os.path.join(d,"miniwin.log"),errors="ignore").read()[:8000] if os.path.exists(os.path.join(d,"miniwin.log")) else ""
    w = "RENDER_CONFIRMED" if wsd >= 12 else ("EXECUTED_NO_WINDOW" if wsd >= 0 else "NOT_RUN")
    if w != "NOT_RUN": counts["wine_exec"] += 1
    if wsd >= 12: counts["wine_render"] += 1
    mw = "RENDER_CONFIRMED" if msd >= 12 else ("PROCESS_CRASH" if "CRASH" in log else "RENDER_FAILURE")
    if msd >= 0: counts["mw_exec"] += 1
    if msd >= 12: counts["mw_render"] += 1
    pair = wsd >= 12 and msd >= 12
    if pair:
        counts["paired"] += 1
        im1, im2 = Image.open(wp).convert("RGB"), Image.open(mp).convert("RGB")
        im2 = im2.resize(im1.size)
        diff = ImageChops.difference(im1, im2)
        dsd = round(ImageStat.Stat(diff.convert("L")).stddev[0],1)
        side = Image.new("RGB",(im1.size[0]*2+20,im1.size[1]),(24,24,24))
        side.paste(im1,(0,0)); side.paste(im2,(im1.size[0]+20,0))
        side.save(os.path.join(d,"diff.png"))
        verdict = "VISUALLY_DIVERGED" if dsd > 8 else "MATCHED"
        counts["diverged" if verdict=="VISUALLY_DIVERGED" else "matched"] += 1
    else: verdict = "NO_PAIR"
    missions.append({"id":sid,"app":name,"dir":os.path.relpath(d,REPO),
        "wine_sd":wsd,"wine_sha16":sha16(wp),"miniwin_sd":msd,"miniwin_sha16":sha16(mp),
        "wine":w,"miniwin":mw,"pair":pair,"verdict":verdict})
json.dump({"timestamp":datetime.datetime.now(datetime.UTC).isoformat(),
           "counts":counts,"missions":missions},
          open(f"{EV}/M141_MISSIONS.json","w"), indent=1)
print("COUNTS:", json.dumps(counts))
for m in missions:
    if m.get("wine") or m.get("miniwin"):
        print(f"{m['id']} {m['app']:20s} wine={m.get('wine'):18s} sd={m.get('wine_sd')} | mw={m.get('miniwin'):16s} sd={m.get('miniwin_sd')} | {m.get('verdict')}")
