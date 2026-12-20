#!/usr/bin/env python3
"""M161 Phase 1: machine-readable baseline analysis + baseline mosaic.
Classifies every app x runtime frame honestly (blank windows are NOT success).
Usage: m161_baseline.py [baseline|after]"""
import json, glob, os, sys
from PIL import Image

ENG = "/home/z/my-project/workspace/miniwin-engineering"
PH = sys.argv[1] if len(sys.argv) > 1 else "baseline"
BASE = f"{ENG}/M161/evidence/{PH}"

# key: (miniwin bmp stem, wine png stem, label)
APPS = [("regedit", "regedit", "regedit (wine)"), ("notepad", "notepad", "notepad (wine)"),
        ("winemine", "winemine", "winemine (wine)"), ("winver", "winver", "winver (wine)"),
        ("putty", "putty", "PuTTY"), ("autoruns64", "autoruns", "Autoruns"),
        ("procexp64", "procexp", "Process Explorer"), ("rammap64", "rammap", "RAMMap"),
        ("produkey", "produkey", "ProduKey"), ("searchmyfiles", "searchmyfiles", "SearchMyFiles"),
        ("diskmon64", "diskmon", "DiskMon"), ("cports", "cports", "cports"),
        ("winrar", "winrar", "WinRAR"), ("notepadpp", "notepadpp", "Notepad++"),
        ("clock", "clock", "clock (wine)"), ("bginfo64", "bginfo64", "BgInfo"),
        ("coreinfo64", "coreinfo64", "Coreinfo (console)"), ("puttygen", "puttygen", "PuTTYgen"),
        ("pageant", "pageant", "Pageant"), ("zoomit64", "zoomit64", "ZoomIt"),
        ("winmergeu", "winmergeu", "WinMerge"), ("idman", "idman", "IDM installer")]
COLS = [("MiniWin", "M161/evidence/{ph}/mw_{mw}.bmp"), ("Wine 9", "evidence/m160/mosaic/{w}_mww9.png"),
        ("Wine 12", "evidence/m160/mosaic/{w}_mww12.png")]

def analyze(path):
    """Return (classification, nonwhite_ratio, bbox_or_None)."""
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return "MISSING", 0.0, None
    im = Image.open(path).convert("RGB")
    g = im.convert("L")
    hist = g.histogram()
    nw = 1 - (hist[249] + hist[255]) / sum(hist)  # non-near-white AND non-black handled below
    # window bbox: pixels differing from the dominant border color
    px = g.load()
    w, h = g.size
    borders = [px[2, 2], px[w - 3, 2], px[2, h - 3], px[w - 3, h - 3]]
    bg = max(set(borders), key=borders.count)
    x0, y0, x1, y1 = w, h, 0, 0
    step = 4
    for yy in range(0, h, step):
        for xx in range(0, w, step):
            if abs(px[xx, yy] - bg) > 40:
                if xx < x0: x0 = xx
                if xx > x1: x1 = xx
                if yy < y0: y0 = yy
                if yy > y1: y1 = yy
    bbox = (x0, y0, x1, y1) if x1 > x0 and y1 > y0 else None
    # classify: tiny bbox or tiny content = blank/partial
    content = 1.0 if not bbox else (bbox[2] - bbox[0]) * (bbox[3] - bbox[1]) / (w * h)
    # body structure: inside the bbox, what fraction differs from the body's
    # dominant color? An empty gray dialog body is ~0.00-0.03; a real app
    # interface (lists, toolbars, text) is much higher.
    body = 0.0
    if bbox:
        crop = g.crop(bbox)
        cp = crop.load()
        ch_ = crop.histogram()
        dom = max(range(256), key=lambda v: ch_[v])
        total = crop.size[0] * crop.size[1]
        diff = sum(ch_) - ch_[dom]
        body = diff / total
    if nw < 0.005 and content < 0.02:
        cls = "BLANK"
    elif body < 0.04:
        cls = "EMPTY_BODY"
    elif content < 0.06 or nw < 0.02 or body < 0.12:
        cls = "SPARSE"
    else:
        cls = "RENDERED"
    return cls, round(nw, 4), (bbox, round(body, 3))

def mw_meta(app):
    """MiniWin run metadata from the runner log + results dir."""
    out = {}
    log = f"{ENG}/M161/evidence/logs/mw_{app}.log"
    if os.path.exists(log):
        txt = open(log, errors="replace").read()
        for line in txt.splitlines():
            if "unresolved" in line and "imports" in line:
                out["unresolved_imports"] = line.strip()[:80]
        import re
        m = re.search(r"\[CRASH\] Signal (\d+)", txt)
        if m:
            out["crash_signal"] = int(m.group(1))
    res = f"/home/z/my-project/workspace/tracka/miniwin-results"
    n_frames = 0
    for pat in (f"{res}/*.exe", f"{res}/*"):
        pass
    # frames counted by the runner earlier; skip heavy scan, use bmp presence
    return out

results = []
for mw, w, label in APPS:
    row = {"app": label, "key": mw}
    cls0, nw0, bbox0 = analyze(f"{ENG}/M161/evidence/{PH}/mw_{mw}.bmp")
    row["miniwin"] = {"class": cls0, "content_ratio": nw0, "body_structure": bbox0[1] if bbox0 else 0.0,
                      "bbox": bbox0[0] if bbox0 else None, **mw_meta(mw)}
    for rt, pat in (("wine9", "evidence/m160/mosaic/{w}_mww9.png"),
                    ("wine12", "evidence/m160/mosaic/{w}_mww12.png")):
        cls1, nw1, bbox1 = analyze(f"{ENG}/{pat.format(w=w)}")
        row[rt] = {"class": cls1, "content_ratio": nw1, "body_structure": bbox1[1] if bbox1 else 0.0,
                   "bbox": bbox1[0] if bbox1 else None}
    results.append(row)

os.makedirs(f"{ENG}/M161/machine", exist_ok=True)
with open(f"{ENG}/M161/machine/application_results.jsonl", "w") as f:
    for r in results:
        f.write(json.dumps(r) + "\n")

# summary table
print(f"{'app':<22} {'MiniWin':<10} {'Wine 9':<10} {'Wine 12':<10}")
for r in results:
    print(f"{r['app']:<22} {r['miniwin']['class']:<10} {r['wine9']['class']:<10} {r['wine12']['class']:<10}")

# mosaic
from PIL import ImageDraw, ImageFont
CW, CH, LBLW, HDR, RH = 400, 300, 195, 56, 22
W = LBLW + 3 * (CW + 6) + 12
H = HDR + len(APPS) * (CH + RH + 6) + 8
out = Image.new("RGB", (W, H), (28, 30, 34))
d = ImageDraw.Draw(out)
try:
    fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
    fr = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
except Exception:
    fb = fr = ImageFont.load_default()
d.text((14, 8), f"M161 {PH.upper()} — 22 real Windows applications x 3 runtimes, unmodified frames",
       font=fb, fill=(235, 235, 235))
x = LBLW
for title, color in (("MiniWin", (255, 220, 120)), ("Wine 9", (140, 220, 255)), ("Wine 12", (140, 255, 180))):
    d.rectangle([x, 30, x + CW, 50], fill=(38, 42, 48))
    d.text((x + 8, 33), title, font=fb, fill=color)
    x += CW + 6
for r, (mw, w, label) in enumerate(APPS):
    y = HDR + r * (CH + RH + 6)
    d.rectangle([6, y, LBLW - 8, y + CH], fill=(34, 38, 44))
    d.text((14, y + CH // 2 - 8), label, font=fr, fill=(210, 210, 210))
    cells = [f"{ENG}/M161/evidence/{PH}/mw_{mw}.bmp",
             f"{ENG}/evidence/m160/mosaic/{w}_mww9.png",
             f"{ENG}/evidence/m160/mosaic/{w}_mww12.png"]
    for c, path in enumerate(cells):
        cx = LBLW + c * (CW + 6)
        d.rectangle([cx, y, cx + CW, y + CH], fill=(12, 12, 14))
        if os.path.exists(path) and os.path.getsize(path) > 0:
            im = Image.open(path).convert("RGB")
            im.thumbnail((CW, CH))
            out.paste(im, (cx + (CW - im.width) // 2, y + (CH - im.height) // 2))
        else:
            d.text((cx + 6, y + 4), "(no render)", font=fr, fill=(255, 90, 90))
mos = f"{ENG}/M161/evidence/mosaics/mosaic_{PH}_22apps.png"
out.save(mos)
print("mosaic:", mos, out.size)
