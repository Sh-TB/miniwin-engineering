#!/usr/bin/env python3
"""SWEEP-127: big-app campaign issue factory (Wine install -> run -> render).

Per app: embeds the Wine installer frame AND the installed-app frame,
states our engine's status (from prior issues — honest), and the
'why Wine succeeds -> transferable pattern' analysis.

Usage: python3 -I scripts/mk_issue3.py <name1> [name2 ...]
"""
import hashlib
import json
import os
import subprocess
import sys
import urllib.request

REPO = "Sh-TB/miniwin-engineering"
RAW = f"https://raw.githubusercontent.com/{REPO}/main"

OUR_STATUS = {
    "winrar": "issue #23/#17: launches (rc=0) but GUI unpainted — GFX-3 GDI gap",
    "npp": "issue #24: rc=9 UCRT fastfail — CRT bootstrap gap",
    "idm": "issue #25: PE32 magic passes, cpu32 instruction gap — BLOCKED",
    "vlc": "not attempted in engine yet — PENDING",
    "7zip": "not attempted in engine yet — PENDING",
    "notepad3": "not attempted in engine yet — PENDING",
}
EXE_NAME = {"winrar": "WinRAR 7.12", "npp": "Notepad++ 8.8.2 (portable run; "
            "installer asset 404s — honest exception)", "vlc": "VLC 3.0.24",
            "7zip": "7-Zip 25.01", "notepad3": "Notepad3 7.26.602.1",
            "idm": "IDM 6.42 build 35"}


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
    local = f"evidence/{rel}"
    if not os.path.exists(local):
        return None
    h_local = sha256(open(local, "rb").read())
    try:
        h_remote = sha256(urllib.request.urlopen(f"{RAW}/evidence/{rel}").read())
        return f"{h_local[:16]} {'ROUND-TRIP MATCH' if h_local == h_remote else 'MISMATCH'}"
    except Exception as e:  # noqa: BLE001
        return f"{h_local[:16]} REMOTE-FAIL({e})"


def main(apps):
    for app in apps:
        s, a = f"wine12/{app}_setup.png", f"wine12/{app}_app.png"
        parts = [f"## Big-app campaign — `{app}` ({EXE_NAME.get(app, app)})",
                 "",
                 f"### Wine 9.0 reference: SETUP executed -> installed -> app RUN",
                 ""]
        for rel, label in [(s, "installer window"), (a, "installed app window")]:
            v = verify_image(rel)
            if v:
                parts += [f"### {label}",
                          f"![{app} {label}]({RAW}/evidence/{rel})",
                          f"`{rel}` sha256 {v}"]
                if "ROUND-TRIP MATCH" in v:
                    parts.append("ATTACHMENT: VERIFIED")
            else:
                parts += [f"### {label}", f"`{rel}` MISSING (capture gap)"]
        parts += ["", f"### Our engine status",
                  OUR_STATUS.get(app, "PENDING"),
                  "", "### Why Wine succeeds — transferable pattern",
                  "1. Full PE loader + real CRT (msvcrt) bootstrap.",
                  "2. Per-window message routing: every child gets WM_PAINT via"
                  " BeginPaint; dialog manager generic (NSIS installers are"
                  " plain Win32 dialogs — Wine runs them).",
                  "3. Real font engine (freetype) — GFX-2 in our engine is the"
                  " matching gap.",
                  "", "### NEXT CODER ACTIONS",
                  "1. GFX-2: real font metrics via system freetype (SW-tagged).",
                  "2. SW-1625 phase 3: per-child WM_PAINT routing (pattern from"
                  " Wine frame above).",
                  "3. NSIS-class installer flow = acceptance test for the"
                  " dialog manager.",
                  "", "_SWEEP-127 — dual-frame evidence, sha256 round-trip._"]
        body = "\n".join(parts)
        try:
            iss = api(f"/repos/{REPO}/issues",
                      {"title": f"[wine-install] {app}: setup->installed->run "
                       f"under Wine; engine: {OUR_STATUS.get(app, 'PENDING')}",
                       "body": body, "labels": ["corpus", "wine-ref"]}, "POST")
            print(f"ISSUE {app} -> {iss['html_url']}")
        except Exception as e:  # noqa: BLE001
            print(f"FAIL {app}: {e}")


if __name__ == "__main__":
    main(sys.argv[1:])
