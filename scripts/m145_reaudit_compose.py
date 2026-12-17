#!/usr/bin/env python3
"""M145 Phase 0 re-audit composites: wine ref (top) vs MiniWin post-fix (bottom),
full resolution, labeled, with SHA256s printed for the evidence record."""
import hashlib, json, os
from PIL import Image, ImageDraw

R = "/home/z/my-project/workspace/miniwin-engineering"
OUT = f"{R}/evidence/m145/reaudit"
os.makedirs(OUT, exist_ok=True)

PAIRS = [
    ("everything", f"{R}/evidence/m144/everything/wine_ref.png",
     f"{R}/evidence/m144/everything/miniwin_last_fix1.png"),
    ("produkey",   f"{R}/evidence/m144/diff/produkey-fresh/wine.png",
     f"{R}/evidence/m144/diff/produkey-fresh/miniwin.png"),
    ("tcpview",    f"{R}/evidence/pilot100/035-tcpview/wine.png",
     f"{R}/evidence/m144/tcpview64/miniwin_last_atlthunk.png"),
    ("npp",        f"{R}/evidence/pilot100/016-notepad++/wine.png",
     f"{R}/evidence/m144/npp/miniwin_last_fix4.png"),
]

rec = {}
for name, wp, mp in PAIRS:
    if not (os.path.isfile(wp) and os.path.isfile(mp)):
        print(f"SKIP {name}: missing {wp if not os.path.isfile(wp) else mp}")
        continue
    w, m = Image.open(wp).convert("RGB"), Image.open(mp).convert("RGB")
    W = max(w.width, m.width)
    H = w.height + m.height + 56
    c = Image.new("RGB", (W, H), (240, 240, 240))
    c.paste(w, (0, 28)); c.paste(m, (0, w.height + 56))
    d = ImageDraw.Draw(c)
    d.text((6, 6), f"{name.upper()} — TOP: WINE 9.0 reference ({w.width}x{w.height})  {os.path.basename(wp)}",
           fill=(0, 0, 0))
    d.text((6, w.height + 34), f"BOTTOM: MINIWIN post-fix ({m.width}x{m.height})  {os.path.basename(mp)}",
           fill=(180, 0, 0))
    out = f"{OUT}/{name}_wine_vs_miniwin.png"
    c.save(out, optimize=True)
    sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]
    rec[name] = {"wine": {"path": wp, "sha256_16": sha(wp), "size": list(w.size)},
                 "miniwin": {"path": mp, "sha256_16": sha(mp), "size": list(m.size)},
                 "composite": out, "composite_sha256_16": sha(out)}
    print(name, "->", out, f"({W}x{H})")
json.dump(rec, open(f"{OUT}/index.json", "w"), indent=1)
print("index written")
