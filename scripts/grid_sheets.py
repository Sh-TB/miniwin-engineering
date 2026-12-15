#!/usr/bin/env python3
"""SWEEP-132: build side-by-side grid sheets (wine9 | ours) per app row.
Inputs: /tmp/wine_batch.csv, /tmp/engine_batch.csv. Output: evidence/wine-vs-ours/small_grid_N.png"""
import csv, glob, os
from PIL import Image, ImageDraw

WINE = {r["app"]: r for r in csv.DictReader(open("/tmp/wine_batch.csv"))}
ENG = {r["app"]: r for r in csv.DictReader(open("/tmp/engine_batch.csv"))}
TH = (320, 240)
PER_SHEET = 8
apps = [a for a in WINE if a in ENG and a not in ("app",)]
apps.sort()
sheets = []
for s in range(0, len(apps), PER_SHEET):
    chunk = apps[s:s + PER_SHEET]
    sheet = Image.new("RGB", (TH[0] * 2 + 12, (TH[1] + 22) * len(chunk) + 6), (18, 18, 18))
    d = ImageDraw.Draw(sheet)
    for i, a in enumerate(chunk):
        y = i * (TH[1] + 22) + 4
        d.text((6, y + TH[1] + 4), f"{a}  |  wine={WINE[a]['wine_nonwhite']}  ours={ENG[a]['verdict'][:28]}", fill=(230, 230, 120))
        wf = f"evidence/wine12/small_{a}_w9.png"
        if os.path.exists(wf):
            im = Image.open(wf).convert("RGB"); im.thumbnail(TH); sheet.paste(im, (0, y + 2))
        for pat in (f"miniwin-results/{a}.exe/screenshots/frame_*.bmp",
                    f"miniwin-results/{a}.exe/screenshots/messagebox_*.bmp"):
            fs = sorted(glob.glob(pat))
            if fs:
                im = Image.open(fs[-1]).convert("RGB"); im.thumbnail(TH)
                sheet.paste(im, (TH[0] + 12, y + 2)); break
    out = f"evidence/wine-vs-ours/small_grid_{len(sheets)}.png"
    sheet.save(out); sheets.append(out)
print("\n".join(sheets))
print("apps:", len(apps))
