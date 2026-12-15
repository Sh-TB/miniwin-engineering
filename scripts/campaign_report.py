#!/usr/bin/env python3
"""SWEEP-133: join wine + engine campaign rows -> campaign_report.csv
with explicit first-divergence per app (stage-model comparison, not looks)."""
import csv, os

WINE = {r["app"]: r for r in csv.DictReader(open("evidence/tracker/wine_campaign.csv"))}
ENG = {}
for line in open("/tmp/campaign_engine.csv"):
    parts = line.rstrip("\n").split(",")
    if len(parts) >= 2 and parts[0] != "WinRAR712.exe":
        ENG[parts[0]] = (parts[1] if len(parts) > 1 else "", parts[2] if len(parts) > 2 else "")

WSTAGE = {
    "WINE_PASS_LAUNCH_RENDER": "launch->paint->alive",
    "WINE_PAINT_THEN_EXIT": "launch->paint->exit",
    "WINE_ALIVE_NO_FRAME": "launch->alive(no window)",
    "WINE_EXIT_NO_FRAME": "launch->silent exit",
    "WINE_NO_PROC": "no guest proc",
    "BLOCKED_ARTIFACT": "artifact missing",
    "BLOCKED_WINE_INFRA": "wine infra",
}
def engine_stage(v):
    v = (v or "").strip()
    if v.startswith("VERDICT: PASS_LAUNCH_RENDER"): return "launch->paint->" + ("frame" if True else "")
    if v.startswith("VERDICT: ALIVE_PUMP"): return "launch->alive(pump)"
    if v.startswith("VERDICT: FRONTIER"): return "crash undecoded instr"
    if v.startswith("VERDICT: EXIT"): return "exit(no frame)"
    if v == "": return "artifact missing"
    return v[:40]

rows = []
seen_sha = {}
for app in sorted(WINE):
    w = WINE[app]
    e = ENG.get(app, ("", ""))
    wv = w["verdict"]
    # wine verdict postprocess: if fresh=no and n1==baseline it is honest ALIVE/EXIT
    div = []
    ws = WSTAGE.get(wv, wv)
    es = engine_stage(e[0])
    if "paint" in ws and "paint" not in es: div.append(f"ours: {es} (wine painted)")
    elif "paint" not in ws and "paint" in es: div.append(f"wine: {ws} (ours painted)")
    elif "crash" in es: div.append(f"ours crashes at decode; wine: {ws}")
    elif "artifact" in ws or "artifact" in es: div.append("artifact missing (infra)")
    elif ws != es: div.append(f"stage differs: wine={ws} ours={es}")
    else: div.append("same stage class (needs frame-level diff)")
    dup = w.get("dup", "") or ("DUP" in line if False else "")
    rows.append({
        "app": app,
        "wine_verdict": wv,
        "wine_paint": w.get("paint_active", ""),
        "wine_cap_sha": (w.get("cap_sha1", "") or "")[:10],
        "engine_verdict": (e[0] or "").replace("VERDICT: ", "").strip()[:44],
        "engine_frame": e[1],
        "first_divergence": "; ".join(div),
        "counted_cycle": "YES" if ("paint" in ws and e[1]) else "NO",
    })

os.makedirs("evidence/tracker", exist_ok=True)
with open("evidence/tracker/campaign_report.csv", "w", newline="") as f:
    wtr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    wtr.writeheader(); wtr.writerows(rows)
n_paint = sum(1 for r in rows if "paint" in r["wine_verdict"].lower() or r["wine_verdict"] == "WINE_PASS_LAUNCH_RENDER")
n_rend = sum(1 for r in rows if r["engine_frame"])
n_crash = sum(1 for r in rows if "crash" in r["engine_verdict"].lower())
print(f"apps={len(rows)} wine_paint={n_paint} engine_frames={n_rend} engine_crash={n_crash}")
for r in rows:
    print(f'{r["app"]:14s} W:{r["wine_verdict"][:28]:28s} E:{r["engine_verdict"][:34]:34s} -> {r["first_divergence"][:60]}')
