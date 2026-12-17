#!/usr/bin/env python3
"""M147 Phase 5 — cross-application typography conformance matrix.

For each app with a Wine reference and a current MiniWin render: locate the
same UI region (caption / menu band / toolbar labels), measure ink extents
(text bounding box) and baseline rows in both, record the delta. Plus the
M146 engine-model 12-case matrix (measure-vs-draw). Output:
evidence/m147/typography/font_conformance.json
"""
import json, os, glob
from PIL import Image

REPO = "/home/z/my-project/workspace/miniwin-engineering"
OUT = f"{REPO}/evidence/m147/typography"
os.makedirs(OUT, exist_ok=True)

def ink_metrics(im):
    iw, x0, bl = caption_row_extent(im)
    return {"ink_w": iw, "ink_x0": x0, "baseline": bl, "band_h": im.height}

# region presets: (wine crop box, miniwin crop box) in full-frame coords.
# MiniWin frames are the raw 1024x768 surface (caption inside); wine refs are
# 1024x768 x11grab shots (window at some offset — the self-locating helper
# scans the top strip for the caption text row).
def caption_row_extent(im, y0=0, y1=90):
    """peak text row in the top strip: return (ink_w, x0, baseline_rel) of the
    single densest row's text run — borders/edges saturate whole-band metrics,
    a single text row is comparable across engines"""
    g = im.convert("L").crop((0, y0, 1000, y1))
    px = g.load(); w, h = g.size
    counts = [sum(1 for x in range(w) if px[x, y] < 140) for y in range(h)]
    peak = max(range(h), key=lambda y: counts[y]) if max(counts) > 6 else -1
    if peak < 0: return (0, -1, -1)
    # text run around the peak row: contiguous ink columns within +-2 rows
    cols = []
    for x in range(w):
        ink = any(px[x, yy] < 140 for yy in range(max(0, peak - 2), min(h, peak + 3)))
        cols.append(ink)
    # longest contiguous run
    best, bs, cur, cs = 0, 0, 0, 0
    for x, c in enumerate(cols + [False]):
        if c:
            if cur == 0: cs = x
            cur += 1
            if cur > best: best, bs = cur, cs
        else: cur = 0
    return (best if best > 3 else 0, bs if best > 3 else -1, peak)

APPS = [
    # (label, wine_ref_path, miniwin_results_dir)
    ("putty",    f"{REPO}/evidence/pilot100/011-putty/wine.png",      "putty.exe"),
    ("winmerge", f"{REPO}/evidence/pilot100/019-winmerge/wine.png",    "WinMergeU.exe"),
    ("rammap",   f"{REPO}/evidence/pilot100/024-rammap/wine.png",     "RAMMap64.exe"),
    ("procexp",  f"{REPO}/evidence/pilot100/025-procexp/wine.png",    "procexp64.exe"),
    ("autoruns", f"{REPO}/evidence/pilot100/026-autoruns/wine.png",   "Autoruns64.exe"),
    ("everything", f"{REPO}/evidence/m144/everything/wine_ref.png",  "everything.exe"),
    ("npp",      f"{REPO}/evidence/pilot100/016-notepadplusplus/wine.png", "notepad++.exe"),
    ("produkey", f"{REPO}/evidence/m144/diff/produkey-fresh/wine.png","ProduKey.exe"),
    ("winrar",   None,                                                 "WinRAR.exe"),  # wine ref pending
]

rec = {"created": "2026-12-17", "method": "ink-extent + baseline of the self-located caption/menu band, wine vs miniwin, same app version",
       "engine_model_matrix": "see m146 harness (12 cases, worst |delta| 1.06px) — baseline, re-run below"}
apps = []
for label, wref, mdir in APPS:
    fs = sorted(glob.glob(f"{REPO}/miniwin-results/{mdir}/screenshots/*.bmp"))
    if not fs: continue
    m = Image.open(fs[-1]).convert("RGB")
    mm = ink_metrics(m)
    row = {"app": label, "miniwin": mm, "miniwin_frame": len(fs)}
    if wref and os.path.isfile(wref):
        w = Image.open(wref).convert("RGB")
        row["wine"] = ink_metrics(w)
        row["ink_delta_px"] = (mm["ink_w"] - row["wine"]["ink_w"]) if (mm["ink_w"] and row["wine"]["ink_w"]) else None
        row["baseline_delta_px"] = (mm["baseline"] - row["wine"]["baseline"]) if (mm["baseline"] >= 0 and row["wine"]["baseline"] >= 0) else None
        row["note"] = "ink_w comparable only when both engines show the same text row (caption vs menu band differ by design: MiniWin menu text 13px vs wine ~11px)"
    else:
        row["wine"] = "PENDING (wine ref not yet available)"
    apps.append(row)
rec["applications"] = apps

# re-run the engine measurement model matrix (M146 harness import)
import importlib.util
spec = importlib.util.spec_from_file_location("m146", f"{REPO}/scripts/m146_text_metrics.py")
m146 = importlib.util.module_from_spec(spec)
try:
    spec.loader.exec_module(m146)
    rec["engine_model"] = m146.measurement_conformance()
except Exception as e:
    rec["engine_model"] = {"status": "ERROR", "reason": str(e)[:120]}

json.dump(rec, open(f"{OUT}/font_conformance.json", "w"), indent=1)
print(f"{'app':12s} {'mw ink':>7s} {'wine ink':>8s} {'dInk':>5s} {'dBase':>6s}")
for r in apps:
    wi = r["wine"]["ink_w"] if isinstance(r["wine"], dict) else "-"
    di = r.get("ink_delta_px", "-")
    db = r.get("baseline_delta_px", "-")
    print(f"{r['app']:12s} {r['miniwin']['ink_w']:>7d} {str(wi):>8s} {str(di):>5s} {str(db):>6s}")
print("engine model:", rec["engine_model"].get("verdict", rec["engine_model"].get("status")))
