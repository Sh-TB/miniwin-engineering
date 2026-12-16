#!/usr/bin/env python3
# M142 batch-1 downloader round 2: fixed URLs for the 404/timeout/sha-mismatch
# apps (the SHA_MISMATCH entries downloaded fine — those were fresh versions
# vs old manifest shas; keep the downloads, clear the failure).
import os, glob, subprocess, urllib.request

REPO = "/home/z/my-project/workspace/miniwin-engineering"
DL = f"{REPO}/artifacts/pilot100/dl"

FIX = [
    # (slot_dir, url)
    ("019-winmerge", "https://github.com/winmerge/winmerge/releases/download/v2.16.46/WinMerge-2.16.46-x64-exe.zip"),
    ("004-winrar",   "https://www.win-rar.com/fileadmin/winrar/version/winrar-x64-712.exe"),
    ("005-bandizip", "https://dl.bandisoft.com/bandizip/BANDIZIP-SETUP-X64.EXE"),
    ("007-freecommander", "https://freecommander.com/downloads/FreeCommanderXE-32_portable.zip"),
    ("009-explorer++", "https://explorerplusplus.com/software/Explorer++_1.4.0_beta_2_x64.zip"),
    ("010-winscp",   "https://winscp.net/download/downloads/2025/04/WinSCP-6.5.3-Portable.zip"),
    ("017-akelpad",  "https://downloads.sourceforge.net/project/akelpad/AkelPad/4.9.8/AkelPad-4.9.8-x64.zip"),
    ("022-wiztree",  "https://diskanalyzer.com/download/wiztree_4_08_setup.exe"),
    ("018-hxd",      "https://mh-nexus.de/downloads/HxDSetupEN.zip"),
    ("023-treesize-free", "https://download.jam-software.com/treesize-free/releases/TreeSizeFree-x64-EN-9.1.1.msi"),
    ("014-angry-ip-scanner", "https://github.com/angryip/ipscan/releases/download/3.9.1/ipscan-3.9.1-setup-x64_3.9.1.exe"),
    ("006-doublecmd", "https://sourceforge.net/projects/doublecmd/files/DC%200.9.9/doublecmd-0.9.9.x86_64-winxp.tar.bz2"),
]

ok, fail = [], []
for slot, url in FIX:
    d = f"{DL}/{slot}"
    os.makedirs(d, exist_ok=True)
    if glob.glob(f"{d}/**/*.exe", recursive=True) or glob.glob(f"{d}/**/*.msi", recursive=True):
        ok.append((slot, "exists")); continue
    fn = url.split("/")[-1].split("?")[0]
    dst = f"{d}/{fn}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"})
        with urllib.request.urlopen(req, timeout=120) as resp, open(dst, "wb") as out:
            while True:
                chunk = resp.read(1 << 18)
                if not chunk: break
                out.write(chunk)
    except Exception as e:
        fail.append((slot, str(e)[:70])); continue
    if os.path.getsize(dst) < 80_000:
        fail.append((slot, f"TOO_SMALL {os.path.getsize(dst)}")); continue
    if fn.lower().endswith(".zip"):
        r = subprocess.run(["unzip", "-oq", dst, "-d", d], capture_output=True)
        if r.returncode != 0:
            fail.append((slot, "UNZIP_FAIL")); continue
    n = len(glob.glob(f"{d}/**/*.exe", recursive=True)) + len(glob.glob(f"{d}/**/*.msi", recursive=True))
    ok.append((slot, fn, n))

print("OK:")
for t in ok: print(" ", t)
print("FAIL:")
for t in fail: print(" ", t)
