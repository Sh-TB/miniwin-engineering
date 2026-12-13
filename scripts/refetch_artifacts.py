#!/usr/bin/env python3
"""SWEEP-121: re-fetch all plugin artifacts after sandbox recycle.
Manifests (git-tracked) hold source_url + source_sha256 — download, verify
sha256 against the pin, unpack zips. Order: frame-tools first."""
import hashlib, json, os, subprocess, zipfile, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

ORDER = sys.argv[1:] or None  # plugin names to do first

names = []
for d in sorted(os.listdir('plugins')):
    t = f'plugins/{d}/plugin.tsv'
    if os.path.isfile(t):
        rows = {}
        for ln in open(t, encoding='utf-8', errors='replace'):
            k, _, v = ln.rstrip('\n').partition('\t')
            rows[k] = v
        if rows.get('source_url'): names.append((d, rows))
if ORDER:
    pri = set(ORDER)
    names.sort(key=lambda x: (0 if x[0] in pri else 1, x[0]))
    names = [n for n in names if n[0] in pri] + [n for n in names if n[0] not in pri]

ok, fail, skip = [], [], []
for name, r in names:
    art = r.get('artifact', '')
    if art and os.path.isfile(art) and sha(art) == r['source_sha256']:
        skip.append(name); continue
    raw = f'artifacts/portable/dl/{name}.refetch'
    os.makedirs(os.path.dirname(raw), exist_ok=True)
    try:
        subprocess.run(['curl', '-sL', '--max-time', '90',
                        '-A', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
                        '-o', raw, r['source_url']], timeout=110)
        if not os.path.isfile(raw): fail.append((name, 'fetch')); continue
        if sha(raw) != r['source_sha256']:
            fail.append((name, 'sha-mismatch')); os.remove(raw); continue
        os.makedirs(os.path.dirname(art) or '.', exist_ok=True)
        os.replace(raw, art)
        if r.get('unpack') == 'zip':
            d = os.path.join(os.path.dirname(art), name)
            subprocess.run(['rm', '-rf', d], check=False)
            os.makedirs(d, exist_ok=True)
            with zipfile.ZipFile(art) as z: z.extractall(d)
            if r.get('exe') and not os.path.isfile(os.path.join(d, r['exe'])):
                fail.append((name, 'exe-missing-in-zip')); continue
        ok.append(name)
    except Exception as e:
        fail.append((name, str(e)[:40]))
        if os.path.isfile(raw): os.remove(raw)
print(f'refetch ok={len(ok)} skip={len(skip)} fail={len(fail)}')
if fail: print('FAILS:', fail[:20])
json.dump({'ok': ok, 'fail': fail, 'skip': len(skip)},
          open('evidence/refetch_report.json', 'w'), indent=1)
