#!/usr/bin/env python3
"""M160: compose the 3-runtime comparison mosaic (MiniWin / Wine 9 / Wine 12).
Each row = one application, columns = runtimes; flat cells (no window
content) are flagged honestly instead of hidden."""
from PIL import Image, ImageDraw, ImageFont
import os

ENG = "/home/z/my-project/workspace/miniwin-engineering"
M = f"{ENG}/evidence/m160/mosaic"
APPS = ["regedit", "notepad", "winemine", "winver", "putty", "autoruns",
        "procexp", "rammap", "produkey", "cports", "winrar", "notepadpp"]
LABEL = {"regedit": "regedit (wine)", "notepad": "notepad (wine)",
         "winemine": "winemine (wine)", "winver": "winver (wine)",
         "putty": "PuTTY", "autoruns": "Autoruns (Sysinternals)",
         "procexp": "Process Explorer", "rammap": "RAMMap",
         "produkey": "ProduKey (NirSoft)", "cports": "cports (NirSoft)",
         "winrar": "WinRAR", "notepadpp": "Notepad++"}
COLS = [("MiniWin (this engine)", "mw_%s.bmp"), ("Wine 9", "%s_mww9.png"),
        ("Wine 12", "%s_mww12.png")]
CW, CH = 400, 300          # cell size
LBLW = 190                  # row-label width
HDR = 56                    # header height
RH = 22                     # row-label strip height

def load_cell(path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        im = Image.open(path).convert("RGB")
        g = im.convert("L")
        h = g.histogram()
        nw = 1 - h[254] / sum(h)  # non-near-white ratio
        im.thumbnail((CW, CH))
        return im, nw
    return None, -1

W = LBLW + 3 * (CW + 6) + 12
H = HDR + len(APPS) * (CH + RH + 6) + 8
out = Image.new("RGB", (W, H), (28, 30, 34))
d = ImageDraw.Draw(out)
try:
    fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
    fr = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
except Exception:
    fb = fr = ImageFont.load_default()
d.text((14, 8), "MiniWin vs Wine 9 vs Wine 12 — 12 real Windows applications, actual rendered frames",
       font=fb, fill=(235, 235, 235))
x = LBLW
for title, _ in COLS:
    d.rectangle([x, 30, x + CW, 50], fill=(38, 42, 48))
    d.text((x + 8, 33), title, font=fb,
           fill=(255, 220, 120) if "MiniWin" in title else (140, 220, 255))
    x += CW + 6
flat = []
for r, app in enumerate(APPS):
    y = HDR + r * (CH + RH + 6)
    d.rectangle([6, y, LBLW - 8, y + CH], fill=(34, 38, 44))
    d.text((14, y + CH // 2 - 8), LABEL[app], font=fr, fill=(210, 210, 210))
    for c, (_, pat) in enumerate(COLS):
        cx = LBLW + c * (CW + 6)
        im, nw = load_cell(f"{M}/{pat % app}" if "%s" in pat else pat)
        d.rectangle([cx, y, cx + CW, y + CH], fill=(12, 12, 14))
        if im:
            out.paste(im, (cx + (CW - im.width) // 2, y + (CH - im.height) // 2))
            if nw < 0.02:
                flat.append(f"{app}/{COLS[c][0]}")
                d.text((cx + 6, y + 4), "(flat capture)", font=fr, fill=(255, 90, 90))
        else:
            flat.append(f"{app}/{COLS[c][0]} MISSING")
            d.text((cx + 6, y + 4), "(no render)", font=fr, fill=(255, 90, 90))
outpath = f"{ENG}/evidence/m160/mosaic_m160_12apps.png"
out.save(outpath)
print("saved", outpath, out.size)
print("flat cells:", flat if flat else "none")
