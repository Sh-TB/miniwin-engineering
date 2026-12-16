#!/usr/bin/env python3
# M142 batch-1 downloader: fetch the 20 directly-downloadable apps from the
# M140 inventory into artifacts/pilot100/dl/<slot>/, verify sha256 where the
# manifest recorded one, and unzip the portable zips. Skips what exists.
import csv, os, sys, hashlib, subprocess, glob, urllib.request

REPO = "/home/z/my-project/workspace/miniwin-engineering"
DL = f"{REPO}/artifacts/pilot100/dl"

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

rows = list(csv.DictReader(open(f"{REPO}/docs/M140_INVENTORY.csv")))
manifest = {r["id"]: r for r in csv.DictReader(open(f"{REPO}/docs/PILOT_100_MANIFEST.csv"))}

ok, fail, skip = [], [], []
for r in rows:
    sid, name, url = r["id"], r["application"], r["direct_download_url"]
    if "(MSIX" in url or "searchTerm" in url or not url.startswith("http"):
        fail.append((sid, name, "NO_DIRECT_URL")); continue
    slot = f"{sid}-{name.lower().replace(' ', '-').replace('+', 'plus')}"
    d = f"{DL}/{slot}"
    os.makedirs(d, exist_ok=True)
    # already downloaded?
    exes = glob.glob(f"{d}/**/*.exe", recursive=True) + glob.glob(f"{d}/*.exe")
    if exes:
        skip.append((sid, name)); continue
    fn = url.split("/")[-1].split("?")[0]
    dst = f"{d}/{fn}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"})
        with urllib.request.urlopen(req, timeout=90) as resp, open(dst, "wb") as out:
            while True:
                chunk = resp.read(1 << 18)
                if not chunk: break
                out.write(chunk)
    except Exception as e:
        fail.append((sid, name, str(e)[:60])); continue
    size = os.path.getsize(dst)
    if size < 100_000:
        fail.append((sid, name, f"TOO_SMALL {size}")); continue
    # unzip if it is a zip
    if fn.lower().endswith(".zip"):
        r = subprocess.run(["unzip", "-oq", dst, "-d", d], capture_output=True)
        if r.returncode != 0:
            fail.append((sid, name, "UNZIP_FAIL")); continue
    # sha verify against manifest when recorded
    m = manifest.get(sid, {})
    want = m.get("sha256", "") or ""
    got = ""
    if want and not fn.lower().endswith(".zip"):
        got = sha256(dst)
        if want != got:
            fail.append((sid, name, f"SHA_MISMATCH")); continue
    exes = sorted(glob.glob(f"{d}/**/*.exe", recursive=True), key=os.path.getsize, reverse=True)
    ok.append((sid, name, fn, len(exes)))

print("=== DOWNLOADED OK:")
for t in ok: print(" ", t)
print("=== SKIPPED (exists):", len(skip))
for t in skip: print(" ", t[0], t[1])
print("=== FAIL:")
for t in fail: print(" ", t)
print(f"SUMMARY ok={len(ok)} skip={len(skip)} fail={len(fail)}")
