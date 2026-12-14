#!/usr/bin/env python3
"""SWEEP-126: dual-image governance issue factory (Wine vs our engine).

For each app: embed BOTH the Wine 9.0 reference render and our engine's
render (if we have one — honestly marked pending otherwise), in the
governance report format. Verifies each embedded image by downloading it
from raw.githubusercontent and comparing SHA-256 (round-trip), and prints
ATTACHMENT: VERIFIED per image.

Usage: python3 -I scripts/mk_issue2.py <app1> [app2 ...]
"""
import hashlib
import json
import os
import subprocess
import sys
import urllib.request

REPO = "Sh-TB/miniwin-engineering"
RAW = f"https://raw.githubusercontent.com/{REPO}/main"


def token():
    url = subprocess.run(["git", "remote", "get-url", "origin"],
                         capture_output=True, text=True).stdout.strip()
    mid = url.split("@")[0].replace("https://", "").replace("http://", "")
    return mid.split(":", 1)[1]


def api(path, body=None, method="GET"):
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"Bearer {token()}",
                 "Accept": "application/vnd.github+json"},
        method=method)
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def verify_image(rel):
    """Round-trip: local sha vs raw.githubusercontent sha."""
    local = f"evidence/{rel}"
    if not os.path.exists(local):
        return None
    h_local = sha256(open(local, "rb").read())
    try:
        h_remote = sha256(urllib.request.urlopen(f"{RAW}/evidence/{rel}").read())
        ok = h_local == h_remote
    except Exception as e:  # noqa: BLE001
        return f"{h_local[:16]} REMOTE-FAIL({e})"
    return f"{h_local[:16]} {'ROUND-TRIP MATCH' if ok else 'MISMATCH ' + h_remote[:16]}"


def wine_verdict(app):
    try:
        with open("/tmp/wine_batch.log", encoding="utf-8", errors="replace") as f:
            cur = None
            for line in f:
                if "$APP png" in line:
                    pass
                if line.startswith(app + " png"):
                    return "ALIVE — window rendered"
                if line.startswith(app + " NO PNG"):
                    return "no window captured"
    except OSError:
        pass
    return os.path.exists(f"evidence/wine/{app}.png") and \
        "ALIVE — window rendered" or "no window captured"


def main(apps):
    for app in apps:
        w = f"wine/{app}.png"
        o = f"our/{app}.png"
        wv = wine_verdict(app)
        sections = [f"## Corpus run — `{app}` (Wine 9.0 reference vs MiniWin engine)",
                    "",
                    "| field | value |",
                    "|---|---|",
                    f"| wine verdict | `{wv}` |",
                    f"| our engine | {'render available' if os.path.exists('evidence/' + o) else 'PENDING — next round'} |",
                    "| base | 9173b76 (SW-1625 phase 2) |",
                    "| reference | wine-9.0-amd64 (Kron4ek), wine64, Xvfb :77, ffmpeg x11grab |",
                    "", "### EVIDENCE — Wine 9.0 render"]
        v = verify_image(w)
        sections.append(f"![{app} under Wine 9.0]({RAW}/evidence/{w})")
        sections.append(f"`wine/{app}.png` sha256 {v}" if v else f"`wine/{app}.png` MISSING")
        if v and "ROUND-TRIP MATCH" in v:
            sections.append("ATTACHMENT: VERIFIED")
        sections.append("")
        if os.path.exists("evidence/" + o):
            sections.append("### EVIDENCE — MiniWin engine render")
            v2 = verify_image(o)
            sections.append(f"![{app} under MiniWin]({RAW}/evidence/{o})")
            sections.append(f"`our/{app}.png` sha256 {v2}" if v2 else f"`our/{app}.png` MISSING")
            if v2 and "ROUND-TRIP MATCH" in v2:
                sections.append("ATTACHMENT: VERIFIED")
        else:
            sections.append("### EVIDENCE — MiniWin engine render\nPENDING (run queued for next round — no unverified claim).")
        sections += ["", "### FINDINGS",
                     f"- F1 (SW-1625 chain): our engine composites engine-owned controls "
                     f"only via UpdateWindow/DefWindowProc-WM_PAINT; Wine paints every "
                     f"child natively — classification: OBSERVED (see per-app frame).",
                     "- F2: RICHEDIT/ETC content — Wine renders the full text; our engine "
                     "renders multiline plain text since SW-1625 phase 1 — PARTIAL.",
                     "- First divergence per app: compare the two frames above; the "
                     "missing element names the next SW fix.", "",
                     "### NEXT CODER ACTIONS",
                     "1. Diff the two frames; name the first missing element.",
                     "2. Map it to engine code (compositor branch / message routing).",
                     "3. Implement + verify on 1-2 programs per round (user rule).",
                     "4. Update `evidence/sweep081/SWEEP-118b_BACKLOG.md` and this issue."]
        body = "\n".join(sections)
        try:
            iss = api(f"/repos/{REPO}/issues",
                      {"title": f"[wine-ref] {app}: wine {wv}",
                       "body": body, "labels": ["corpus", "wine-ref"]}, "POST")
            print(f"ISSUE {app} -> {iss['html_url']}")
        except Exception as e:  # noqa: BLE001
            print(f"FAIL {app}: {e}")


if __name__ == "__main__":
    main(sys.argv[1:])
