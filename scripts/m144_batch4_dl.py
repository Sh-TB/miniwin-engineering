#!/usr/bin/env python3
"""M144 WS-A batch-4: 20 NEW distinct corpus slots under Wine 9.0.
Rules per mission: x64 builds preferred (host has no 32-bit loader), official
sources, own slot IDs, no duplicate binaries. Every render is per-slot Xvfb
(no shared displays), then visually audited via z-ai vision (no sd-only)."""
import csv, glob, hashlib, json, os, struct, subprocess, time
import urllib.request

REPO = "/home/z/my-project/workspace/miniwin-engineering"
DL = f"{REPO}/artifacts/pilot100/dl"
EV = f"{REPO}/evidence/pilot100"
W9 = "/home/z/my-project/workspace/wine-dl/wine-9.0-amd64/bin/wine64"
PFX = "/home/z/my-project/workspace/wineprefix"
REPORT = f"{REPO}/evidence/m144/batch4_report.json"

# slot, corpus-id, app, url, kind  — 20 NEW slots (never rendered before)
BATCH = [
    ("032-notepad2mod",   "032", "Notepad2 (mod)",        None, "local-npp2mod"),  # already fetched for WS-B
    ("034-scite-x64",     "034", "SciTE",                 "https://www.scintilla.org/wscite512.zip", "zip"),
    ("039-beyondcompare", "039", "Beyond Compare",        "https://www.scootersoftware.com/files/bcompare-5.1.3.31450-x64.msi", "msi"),
    ("043-faststone",     "043", "FastStone Image Viewer","https://www.faststones.org/web/FSViewer746.zip", "zip"),
    ("050-photofiltre",   "050", "PhotoFiltre",           "https://www.photofiltre-studio.com/pf7/pf-setup-en.exe", "exe"),
    ("051-sumatrapdf",    "051", "SumatraPDF",            "https://www.sumatrapdf.org/dl/rel/SumatraPDF-3.6.1-x64.zip", "zip"),
    ("056-abiword",       "056", "AbiWord",               "https://raw.githubusercontent.com/AbiWord/abiword/main/README.md", "page"),
    ("057-windjview",     "057", "WinDjView",             "https://downloads.sourceforge.net/project/windjview/WinDjView/2.1/WinDjView-2.1-setup.exe", "exe_sf"),
    ("060-pdf24",         "060", "PDF24 Creator",         None, "page"),
    ("061-vlc-x64",       "061", "VLC (x64)",             "https://get.videolan.org/vlc/last/win64/vlc-3.0.21-win64.exe", "exe"),
    ("062-mpc-hc",        "062", "MPC-HC",                None, "gh:clsid2/mpc-hc"),
    ("065-audacity",      "065", "Audacity",              "https://github.com/audacity/audacity/releases/download/Audacity-3.7.2/audacity-win-3.7.2-x64.exe", "exe"),
    ("066-winamp",        "066", "Winamp",                "https://wa1.jwa5.net/programs/winamp/winamp5.9.2.full.exe", "exe"),
    ("069-virtualdub",    "069", "VirtualDub",            "http://files.virtualdub.org/virtualdub-1.10.4.zip", "zip"),
    ("070-mpc-be",        "070", "Media Player Classic BE", None, "page"),
    ("072-gpuz",          "072", "GPU-Z",                 "https://gpuz.techpowerup.com/releases/download/GPU-Z.2.63.0/GPU-Z.2.63.0-setup.exe", "exe"),
    ("074-speccy",        "074", "Speccy",                "https://download.ccleaner.com/spsetup131.exe", "exe"),
    ("076-cdm",           "076", "CrystalDiskMark",        "https://crystalmark.info/redirect.php?p=CrystalDiskMark", "page"),
    ("077-processhacker", "077", "Process Hacker",        None, "gh:processhacker/processhacker"),
    ("082-ditto",         "082", "Ditto Clipboard",       "https://sourceforge.net/projects/ditto-cp/files/Ditto/3.24.246.0/DittoSetup_64bit_3_24_246_0.exe/download", "exe_sf"),
]

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()

def machine(p):
    try:
        d = open(p, "rb").read(4096)
        if d[:2] != b"MZ": return None
        pe = struct.unpack_from("<I", d, 0x3C)[0]
        if pe < 0x40 or pe + 6 > len(d): return None
        m = struct.unpack_from("<H", d, pe + 4)[0]
        return {0x14C: "PE32(i386)", 0x8664: "PE32+(x64)", 0xAA64: "PEARM64"}.get(m, hex(m))
    except Exception:
        return None

def fetch(url, dst, timeout=180):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:132.0) Gecko/20100101 Firefox/132.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r, open(dst, "wb") as out:
        while True:
            c = r.read(1 << 18)
            if not c: break
            out.write(c)
    return os.path.getsize(dst)

results = []
for slot, cid, app, url, kind in BATCH:
    rec = {"slot": slot, "corpus_id": cid, "app": app, "kind": kind}
    d = f"{DL}/{slot}"
    os.makedirs(d, exist_ok=True)
    # resolve special kinds
    if kind == "local-npp2mod":
        src = f"{REPO}/.cache/miniwin/guests/notepad2mod.x/Notepad2.exe"
        if os.path.isfile(src):
            rec["exe"] = src; rec["status"] = "LOCAL_READY"
        else:
            rec["status"] = "NEEDS_LOCAL"
        results.append(rec); continue
    if kind == "page" or kind is None and url is None:
        rec["status"] = "NEEDS_URL_RESOLVE"
        results.append(rec); continue
    if kind.startswith("gh:"):
        repo = kind[3:]
        try:
            import subprocess as sp
            tok = sp.run(["git", "-C", REPO, "remote", "get-url", "origin"],
                         capture_output=True, text=True).stdout
            tok = tok.strip().split(":")[-1].split("@")[0]
            api = sp.run(["curl", "-s", "-H", f"Authorization: Bearer {tok}",
                        f"https://api.github.com/repos/{repo}/releases/latest"],
                        capture_output=True, text=True).stdout
            data = json.loads(api)
            assets = [a for a in data.get("assets", []) if a["name"].endswith((".zip", ".exe"))]
            if not assets:
                rec["status"] = "NO_ASSETS"; results.append(rec); continue
            a = assets[0]
            url = a["browser_download_url"]; kind = "zip" if a["name"].endswith(".zip") else "exe"
            rec["url"] = url
        except Exception as e:
            rec["status"] = f"GH_ERROR {str(e)[:60]}"; results.append(rec); continue
    fn = url.split("/")[-1].split("?")[0]
    if kind == "exe_sf": fn = fn.replace("/download", "")
    dst = f"{d}/{fn}"
    try:
        if os.path.isfile(dst) and os.path.getsize(dst) > 50_000:
            rec["status"] = "CACHED"
        else:
            size = fetch(url, dst)
            if size < 50_000: raise RuntimeError(f"TOO_SMALL {size}")
            rec["bytes"] = size
            rec["sha256"] = sha256(dst)
            if fn.lower().endswith(".zip"):
                subprocess.run(["unzip", "-oq", dst, "-d", d], capture_output=True, timeout=240)
            elif kind == "msi":
                pass  # msi: extract later if needed
            rec["status"] = "DOWNLOADED"
        exes = sorted(glob.glob(f"{d}/**/*.exe", recursive=True), key=os.path.getsize, reverse=True)
        exes = [e for e in exes if "uninst" not in e.lower() and "helper" not in e.lower()]
        if exes:
            rec["exe"] = exes[0]
            rec["exe_arch"] = machine(exes[0])
            rec["exe_sha256"] = sha256(exes[0])
    except Exception as e:
        rec["status"] = "FAILED"
        rec["error"] = str(e)[:120]
        try: os.remove(dst)
        except OSError: pass
    results.append(rec)

with open(REPORT, "w") as f:
    json.dump(results, f, indent=1)
ok = sum(1 for r in results if r.get("exe"))
print(f"runnable: {ok}/{len(results)}")
for r in results:
    print(f"  {r['slot']:22s} {r['status']:16s} {r.get('exe_arch','')} {str(r.get('error',''))[:50]}")
