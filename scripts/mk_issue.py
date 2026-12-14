#!/usr/bin/env python3
"""SWEEP-125: corpus campaign issue factory.

Creates one GitHub issue per program with the rendered frame embedded.
The image must already be committed and pushed (raw.githubusercontent URL).
Token comes from the origin remote URL (never printed).
Usage: python3 -I scripts/mk_issue.py <app1> [app2 ...]
"""
import json
import subprocess
import sys
import urllib.request

REPO = "Sh-TB/miniwin-engineering"


def token():
    url = subprocess.run(["git", "remote", "get-url", "origin"],
                         capture_output=True, text=True).stdout.strip()
    # https://USER:TOKEN@github.com/...
    mid = url.split("@")[0]
    mid = mid.replace("https://", "").replace("http://", "")
    return mid.split(":", 1)[1]


def api(path, body=None, method="GET"):
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        data=json.dumps(body).encode() if body else None,
        headers={
            "Authorization": f"Bearer {token()}",
            "Accept": "application/vnd.github+json",
        },
        method=method)
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def read_results(app):
    """Collect per-app verdict from the batch log (=== RUN <app> section)
    + PNG existence. Verdict mapping must be per-app, not global-last."""
    out = {"verdict": "no verdict captured", "frames": "?", "png": None}
    try:
        with open("/tmp/corpus_last_run.log", encoding="utf-8",
                  errors="replace") as f:
            cur = None
            for line in f:
                if line.startswith("=== RUN "):
                    cur = line.split("=== RUN ")[1].split()[0]
                elif "VERDICT" in line and cur == app:
                    out["verdict"] = line.strip().split("VERDICT:")[1].strip()[:70]
                    if "frames=" in line:
                        out["frames"] = line.split("frames=")[-2].split()[0]
                elif line.startswith("NOFRAMES") and cur == app:
                    out["frames"] = 0
                elif line.startswith("PNG evidence") and cur == app:
                    out["png"] = f"evidence/corpus/{app}.png"
    except OSError:
        pass
    if not out["png"]:
        import os
        if os.path.exists(f"evidence/corpus/{app}.png"):
            out["png"] = f"evidence/corpus/{app}.png"
    return out


def main(apps):
    for app in apps:
        res = read_results(app)
        body = f"""## Corpus run — `{app}`

| field | value |
|---|---|
| verdict | `{res['verdict']}` |
| frames | {res['frames']} |
| build | SW-1625 phase 2 (paint-chain fix), SWEEP-125 batch 1 |

"""
        if res["png"]:
            img = f"https://raw.githubusercontent.com/{REPO}/main/{res['png']}"
            body += f"""### Rendered frame (last captured)
![{app} render]({img})

"""
        body += """### Read
- Engine-owned control compositing is live (SW-1625): STATIC/EDIT full
  text, RICHEDIT multiline, SysListView32 headers+rows, dialog face.
- EXIT rc=1 / rc=86 with 0 frames = lifecycle/driver-class gap — filed
  honestly as-is; next hop is per-app triage against
  `evidence/sweep081/SWEEP-118b_BACKLOG.md`.

_SWEEP-125 corpus campaign — auto-filed batch 1; frame committed to the
repo (evidence/corpus/)._"""
        try:
            iss = api(f"/repos/{REPO}/issues",
                      {"title": f"[corpus] {app}: {res['verdict']}",
                       "body": body, "labels": ["corpus"]}, "POST")
            print(f"ISSUE {app} -> {iss['html_url']}")
        except Exception as e:  # noqa: BLE001 — batch must continue
            print(f"FAIL {app}: {e}")


if __name__ == "__main__":
    main(sys.argv[1:])
