#!/usr/bin/env python3
"""M157 Phase 8 — aggregate docs/m157_diff_results.tsv into M157_APPLICATION_MATRIX.md.

Produces the per-app comparison matrix (Wine 9 / Wine 12 / MiniWin) with the
explicit outcome states the harness recorded, plus the campaign scorecard.
States: PROCESS_STARTED / WINDOW_CREATED / UI_RENDERED / CRASHED / BLOCKED.
State ordering: CRASHED < BLOCKED < PROCESS_STARTED < WINDOW_CREATED < UI_RENDERED.
"""
import os, collections

REPO = "/home/z/my-project/workspace/miniwin-engineering"
TSV = f"{REPO}/docs/m157_diff_results.tsv"
OUT = f"{REPO}/docs/M157_APPLICATION_MATRIX.md"
RANK = {"CRASHED": 0, "BLOCKED": 1, "PROCESS_STARTED": 2, "WINDOW_CREATED": 3, "UI_RENDERED": 4}

def main():
    apps = collections.OrderedDict()
    for line in open(TSV, encoding="utf-8", errors="replace"):
        parts = line.rstrip("\n").split("\t")
        if len(parts) < 10 or parts[0] == "app":
            continue
        name, cat, rt, state = parts[0], parts[1], parts[2], parts[3]
        nw, uc = parts[6], parts[7]
        apps.setdefault(name, {"cat": cat, "exe": parts[9], "runs": {}})
        apps[name]["runs"][rt] = (state, nw, uc)

    w9 = collections.Counter(); w12 = collections.Counter(); mw = collections.Counter()
    rows = []
    for name, d in apps.items():
        r = d["runs"]
        s9 = r.get("wine9", ("-",))[0]; s12 = r.get("wine12", ("-",))[0]; smw = r.get("miniwin", ("-",))[0]
        for c, s in ((w9, s9), (w12, s12), (mw, smw)):
            c[s] += 1
        rows.append((name, d["cat"], s9, s12, smw))
    rows.sort(key=lambda x: x[0])

    out = []
    out.append("# M157 — Application Comparison Matrix (Wine 9 / Wine 12 / MiniWin)\n")
    out.append("Outcome states recorded by `scripts/m157_diff.sh` from real runs (rc + screenshot ink/colors + trace census). "
               "A visible-but-incomplete window is WINDOW_CREATED, not success; UI_RENDERED = rendered UI surface with substantial ink/color diversity; "
               "CRASHED = guest or engine fault captured in the log. Screenshots per cell live in `evidence/m157/`.\n")
    out.append("| Application | Category | Wine 9 | Wine 12 | MiniWin |")
    out.append("|---|---|---|---|---|")
    for name, cat, s9, s12, smw in rows:
        out.append(f"| {name} | {cat} | {s9} | {s12} | {smw} |")
    n = len(rows)
    out.append(f"\nTotal apps in the three-runtime matrix: **{n}**\n")
    out.append("## Scorecard\n")
    out.append("| Metric | Wine 9 | Wine 12 | MiniWin |")
    out.append("|---|---|---|---|")
    def pct(c):
        ui = c.get("UI_RENDERED", 0)
        return f"{ui}/{n} ({100*ui/n:.0f}%)" if n else "0"
    out.append(f"| UI_RENDERED | {pct(w9)} | {pct(w12)} | {pct(mw)} |")
    out.append(f"| CRASHED | {w9.get('CRASHED',0)} | {w12.get('CRASHED',0)} | {mw.get('CRASHED',0)} |")
    out.append(f"| WINDOW_CREATED (visible but incomplete) | {w9.get('WINDOW_CREATED',0)} | {w12.get('WINDOW_CREATED',0)} | {mw.get('WINDOW_CREATED',0)} |")
    out.append(f"| PROCESS_STARTED only | {w9.get('PROCESS_STARTED',0)} | {w12.get('PROCESS_STARTED',0)} | {mw.get('PROCESS_STARTED',0)} |")
    # gaps
    gaps = [r for r in rows if RANK.get(r[4], -1) < RANK.get(r[3], -1) - 0]
    out.append(f"\nApps where Wine 12 renders UI but MiniWin crashes/does less: **{len([r for r in rows if RANK.get(r[4],-1) < RANK.get(r[3],-1) and r[3]=='UI_RENDERED'])}** (target of the KE work; per-app root causes in M157_KNOWLEDGE_DATABASE.md / M157_BLOCKER_REGISTER.md)\n")
    # binary phase note
    out.append("Binary-phase note: rows for apps run after `evidence/master/g1/20261219_164813` used the KE-07/08-fixed binary "
               "(their MiniWin state is already the 'after' state); earlier rows are the pre-fix baseline. "
               "The key apps were re-verified explicitly after all fixes — see M157_BEFORE_AFTER_EVIDENCE.md.\n")
    open(OUT, "w").write("\n".join(out))
    print(f"matrix: {n} apps -> {OUT}")
    print("w9:", dict(w9)); print("w12:", dict(w12)); print("mw:", dict(mw))

if __name__ == "__main__":
    main()
