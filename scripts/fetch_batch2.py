#!/usr/bin/env python3
"""SWEEP-120 batch#2: second portable wave — missing Sysinternals classics
(procdump/procexp/autorunsc/procmon), new NirSoft zips, GitHub direct tags.
Same rules as fetch_portable_batch.py: sha256 pin, PE/zip validation, honest MISS."""
import hashlib, json, os, re, subprocess, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
DL = 'artifacts/portable/dl'
CANDS = [
    ('procdump64',    'https://live.sysinternals.com/procdump64.exe'),
    ('procexp64',     'https://live.sysinternals.com/procexp64.exe'),
    ('autorunsc64',   'https://live.sysinternals.com/autorunsc64.exe'),
    ('procmon64',     'https://live.sysinternals.com/procmon64.exe'),
    ('diskusage64',   'https://live.sysinternals.com/du.exe'),
    ('procfeat',      'https://live.sysinternals.com/procfeat64.exe'),
    ('filetypesman',  'https://www.nirsoft.net/utils/filetypesman-x64.zip'),
    ('iconsext',      'https://www.nirsoft.net/utils/iconsext.zip'),
    ('specialfoldersview', 'https://www.nirsoft.net/utils/specialfoldersview.zip'),
    ('wol',           'https://www.nirsoft.net/utils/wol.zip'),
    ('winlister',     'https://www.nirsoft.net/utils/winlister.zip'),
    ('runasdate',     'https://www.nirsoft.net/utils/runasdate-x64.zip'),
    ('regfileexport', 'https://www.nirsoft.net/utils/regfileexport.zip'),
    ('regdllview',    'https://www.nirsoft.net/utils/regdllview.zip'),
    ('installedcodec','https://www.nirsoft.net/utils/installedcodec.zip'),
    ('networkcountersview', 'https://www.nirsoft.net/utils/networkcountersview.zip'),
    ('openedfilesview', 'https://www.nirsoft.net/utils/openedfilesview.zip'),
    ('usblogview',    'https://www.nirsoft.net/utils/usblogview.zip'),
    ('qdir',          'https://www.softwareok.com/Download/Q-Dir_Portable_x64.zip'),
    ('treesizefree',  'https://www.jam-software.com/treesize_free/TreeSizeFree-Portable_x64.zip'),
    ('simplewall',    'https://github.com/henrypp/simplewall/releases/download/v3.8.1/simplewall-3.8.1-bin.zip'),
    ('memreduct',     'https://github.com/henrypp/memreduct/releases/download/v3.4.1/memreduct-3.4.1-bin.zip'),
    ('systeminformer','https://github.com/winsiderst/system-informer/releases/download/v3.1.1/systeminformer-3.1.1-bin.zip'),
    ('winmerge',      'https://github.com/WinMerge/winmerge/releases/download/2.16.48/WinMerge-2.16.48-x64-Portable.zip'),
    ('doublecmd',     'https://github.com/doublecmd/doublecmd/releases/download/v1.1.28/doublecmd-1.1.28.x64.x86_64-windows.zip'),
    ('licecap',       'https://www.cockos.com/licecap/licecap135.zip'),
]

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def fetch(url, out):
    try:
        r = subprocess.run(['curl', '-sL', '--max-time', '90',
                            '-A', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
                            '-o', out, url], timeout=110)
        return r.returncode == 0 and os.path.isfile(out)
    except Exception:
        return False

def valid(p):
    try: return open(p, 'rb').read(2) in (b'MZ', b'PK')
    except Exception: return False

def pick(d):
    c = [(os.path.getsize(os.path.join(dp, fn)), os.path.join(dp, fn))
         for dp, _, fs in os.walk(d) for fn in fs if fn.lower().endswith('.exe')]
    c.sort(reverse=True)
    return c[0][1] if c else None

def register(name, url, raw, kind):
    s = sha(raw)
    if kind == 'zip':
        d = f'{DL}/{name}'
        os.makedirs(d, exist_ok=True)
        with zipfile.ZipFile(raw) as z: z.extractall(d)
        m = pick(d)
        if not m: return False
        rel = os.path.relpath(m, f'{DL}/{name}/')
        rows = [('name', name), ('arch', 'x64'),
                ('desc', f'{name} (SWEEP-120 batch#2 portable)'),
                ('source_url', url), ('source_sha256', s), ('artifact', raw),
                ('unpack', 'zip'), ('exe', rel), ('args', ''), ('runs', '3'),
                ('timeout', '90'), ('keys', '37,38,39,40,13'), ('mouse', '150,150'),
                ('known', 'NEW'), ('note', f'batch2 zip main={rel} sha={sha(m)[:16]}')]
    else:
        rows = [('name', name), ('arch', 'x64'),
                ('desc', f'{name} (SWEEP-120 batch#2 portable)'),
                ('source_url', url), ('source_sha256', s), ('artifact', raw),
                ('unpack', 'none'), ('exe', raw), ('args', ''), ('runs', '3'),
                ('timeout', '75'), ('keys', ''), ('mouse', ''),
                ('known', 'NEW'), ('note', f'batch2 single exe sha={s[:16]}')]
    os.makedirs(f'plugins/{name}', exist_ok=True)
    with open(f'plugins/{name}/plugin.tsv', 'w') as f:
        for k, v in rows: f.write(f'{k}\t{v}\n')
    return True

have, miss = [], []
for name, url in CANDS:
    raw = f'{DL}/{name}.b2'
    if fetch(url, raw) and valid(raw) and register(name, url, raw,
                                                   'zip' if url.endswith('.zip') else 'exe'):
        have.append(name)
    else:
        miss.append(name)
        if os.path.isfile(raw): os.remove(raw)
print('B2-HAVE', len(have), have)
print('B2-MISS', len(miss), miss)
json.dump({'have': have, 'miss': miss}, open('evidence/portable_batch2.json', 'w'), indent=1)
