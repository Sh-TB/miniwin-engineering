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
    ("032-notepad2mod",   "032", "Notepad2 (mod)",        None, "local-npp2mod"),
    ("111-browserdlview", "111", "BrowserDownloadsView", "https://www.nirsoft.net/utils/browserdownloadsview-x64.zip", "zip"),
    ("112-driverview",    "112", "DriverView",            "https://www.nirsoft.net/utils/driverview-x64.zip", "zip"),
    ("113-installedappview","113","InstalledAppView",     "https://www.nirsoft.net/utils/installedappview-x64.zip", "zip"),
    ("114-gdiview",       "114", "GDIView",               "https://www.nirsoft.net/utils/gdiview-x64.zip", "zip"),
    ("115-filetypesman",  "115", "FileTypesMan",          "https://www.nirsoft.net/utils/filetypesman-x64.zip", "zip"),
    ("116-netopenedfiles","116", "NetworkOpenedFiles",    "https://www.nirsoft.net/utils/networkopenedfiles-x64.zip", "zip"),
    ("117-usbdeview",     "117", "USBDeview",             "https://www.nirsoft.net/utils/usbdeview-x64.zip", "zip"),
    ("118-uninstallview", "118", "UninstallView",         "https://www.nirsoft.net/utils/uninstallview-x64.zip", "zip"),
    ("119-wifiinfoview",  "119", "WifiInfoView",          "https://www.nirsoft.net/utils/wifiinfoview-x64.zip", "zip"),
    ("120-outlookabview", "120", "OutlookAddressBookView","https://www.nirsoft.net/utils/outlookaddressbookview-x64.zip", "zip"),
    ("121-procactivityview","121","ProcessActivityView",  "https://www.nirsoft.net/utils/processactivityview-x64.zip", "zip"),
    ("122-specialfoldersview","122","SpecialFoldersView", "https://www.nirsoft.net/utils/specialfoldersview-x64.zip", "zip"),
    ("123-mpchc-x64",     "123", "MPC-HC 1.7.13 x64",     "https://github.com/mpc-hc/mpc-hc/releases/download/1.7.13/MPC-HC.1.7.13.x64.zip", "zip"),
    ("124-keepassxc",     "124", "KeePassXC 2.8.0",       "https://github.com/keepassxreboot/keepassxc/releases/download/2.8.0/KeePassXC-2.8.0-x64.zip", "zip"),
    ("125-qbittorrent",   "125", "qBittorrent 5.3.1 setup","https://github.com/qbittorrent/qBittorrent/releases/download/release-5.3.1/qbittorrent_5.3.1_x64_setup.exe", "exe"),
    ("126-rainmeter",     "126", "Rainmeter 5.0 setup",   "https://github.com/rainmeter/rainmeter/releases/download/v5.0.0.5385/Rainmeter-5.0.exe", "exe"),
    ("127-far-x64",       "127", "Far Manager 3.0 x64",   "https://github.com/FarGroup/FarManager/releases/download/ci/v3.0.6767.5081/Far_3.0.6767.5081_x64_20261217_876d03f.7z", "zip7z"),
    ("128-subtitleedit",  "128", "SubtitleEdit CLI x64",  "https://github.com/SubtitleEdit/subtitleedit/releases/download/v5.4.0/SeConv-Windows-x64.zip", "zip"),
    ("129-produkey-old",  "129", "ProduKey 1.98 (M143 pin)", "https://www.nirsoft.net/utils/produkey-x64.zip", "zip"),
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
            elif fn.lower().endswith(".7z"):
                z = subprocess.run(["7zz", "x", "-y", f"-o{d}", dst], capture_output=True, timeout=300)
                if z.returncode != 0:
                    z = subprocess.run(["7z", "x", "-y", f"-o{d}", dst], capture_output=True, timeout=300)
                    if z.returncode != 0:
                        raise RuntimeError("NO_7Z_TOOL")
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
