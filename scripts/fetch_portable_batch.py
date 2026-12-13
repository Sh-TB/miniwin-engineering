#!/usr/bin/env python3
"""SWEEP-119 P0: batch-fetch a big list of REAL portable Windows tools,
sha256-pin each artifact, and generate plugins/<name>/plugin.tsv manifests.
Nothing invented: any URL that fails/invalid gets dropped into the MISS list.
Kinds:
  sysi-cli   https://live.sysinternals.com/<exe>            (single exe, CLI)
  sysi-gui   https://live.sysinternals.com/<exe>            (single exe, GUI)
  nir-zip    https://www.nirsoft.net/utils/<zip>            (zip, pick main exe)
  gh-rel     github <owner>/<repo> latest asset matching <pat>
  url        direct <url>                                   (exe or zip)
Usage: python3 -I scripts/fetch_portable_batch.py            (fetch+register)
       python3 -I scripts/fetch_portable_batch.py --report   (print table)
"""
import hashlib, json, os, re, subprocess, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
DL = 'artifacts/portable/dl'
CANDS = [
    # --- Sysinternals (single-exe, live.sysinternals.com) ---
    ('accesschk64',  'sysi-cli', 'accesschk64.exe'),
    ('accessenum',   'sysi-cli', 'accessenum.exe'),
    ('adexplorer64', 'sysi-gui', 'adexplorer64.exe'),
    ('adinsight',    'sysi-gui', 'adinsight.exe'),
    ('adrestore',    'sysi-cli', 'adrestore.exe'),
    ('automon',      'sysi-cli', 'automon.exe'),
    ('bginfo64',     'sysi-gui', 'bginfo64.exe'),
    ('cacheset',     'sysi-gui', 'cacheset.exe'),
    ('clockres64',   'sysi-cli', 'clockres64.exe'),
    ('contig64',     'sysi-cli', 'contig64.exe'),
    ('cpustres64',   'sysi-gui', 'cpustres64.exe'),
    ('debugview64',  'sysi-gui', 'debugview64.exe'),
    ('desktops64',   'sysi-gui', 'desktops64.exe'),
    ('disk2vhd64',   'sysi-gui', 'disk2vhd64.exe'),
    ('diskext64',    'sysi-cli', 'diskext64.exe'),
    ('du64',         'sysi-cli', 'du64.exe'),
    ('efsdump64',    'sysi-cli', 'efsdump64.exe'),
    ('handle64',     'sysi-cli', 'handle64.exe'),
    ('hex2dec64',    'sysi-cli', 'hex2dec64.exe'),
    ('junction64',   'sysi-cli', 'junction64.exe'),
    ('livekd64',     'sysi-cli', 'livekd64.exe'),
    ('loadorder',    'sysi-cli', 'loadorder.exe'),
    ('logonsessions64', 'sysi-cli', 'logonsessions64.exe'),
    ('movefile64',   'sysi-cli', 'movefile64.exe'),
    ('pendmoves64',  'sysi-cli', 'pendmoves64.exe'),
    ('pipelist64',   'sysi-cli', 'pipelist64.exe'),
    ('portmon',      'sysi-gui', 'portmon.exe'),
    ('psexec64',     'sysi-cli', 'psexec64.exe'),
    ('psfile64',     'sysi-cli', 'psfile64.exe'),
    ('psgetsid64',   'sysi-cli', 'psgetsid64.exe'),
    ('psinfo64',     'sysi-cli', 'psinfo64.exe'),
    ('pskill64',     'sysi-cli', 'pskill64.exe'),
    ('psloggedon64', 'sysi-cli', 'psloggedon64.exe'),
    ('psloglist64',  'sysi-cli', 'psloglist64.exe'),
    ('pspasswd64',   'sysi-cli', 'pspasswd64.exe'),
    ('psping64',     'sysi-cli', 'psping64.exe'),
    ('psservice64',  'sysi-cli', 'psservice64.exe'),
    ('psshutdown64', 'sysi-cli', 'psshutdown64.exe'),
    ('pssuspend64',  'sysi-cli', 'pssuspend64.exe'),
    ('rammap64',     'sysi-gui', 'rammap64.exe'),
    ('regdelnull64', 'sysi-cli', 'regdelnull64.exe'),
    ('regjump',      'sysi-cli', 'regjump.exe'),
    ('sdelete64',    'sysi-cli', 'sdelete64.exe'),
    ('shareenum',    'sysi-gui', 'shareenum.exe'),
    ('shellrunas',   'sysi-gui', 'shellrunas.exe'),
    ('sigcheck64',   'sysi-cli', 'sigcheck64.exe'),
    ('streams64',    'sysi-cli', 'streams64.exe'),
    ('strings64',    'sysi-cli', 'strings64.exe'),
    ('sync64',       'sysi-cli', 'sync64.exe'),
    ('testlimit64',  'sysi-cli', 'testlimit64.exe'),
    ('vmmap64',      'sysi-gui', 'vmmap64.exe'),
    ('volumeid64',   'sysi-cli', 'volumeid64.exe'),
    ('whois64',      'sysi-cli', 'whois64.exe'),
    # --- NirSoft (zip, www.nirsoft.net) ---
    ('nircmd',            'nir-zip', 'nircmd.zip'),
    ('advancedrun',       'nir-zip', 'advancedrun.zip'),
    ('openedfilesview',   'nir-zip', 'openedfilesview-x64.zip'),
    ('sysexp',            'nir-zip', 'sysexp-x64.zip'),
    ('bulkfilechanger',   'nir-zip', 'bulkfilechanger-x64.zip'),
    ('adapterwatch',      'nir-zip', 'adapterwatch.zip'),
    ('dnsquerysniffer',   'nir-zip', 'dnsquerysniffer-x64.zip'),
    ('countrytraceroute', 'nir-zip', 'countrytraceroute-x64.zip'),
    ('networktrafficview','nir-zip', 'networktrafficview-x64.zip'),
    ('winlogonview',      'nir-zip', 'winlogonview-x64.zip'),
    ('macaddressview',    'nir-zip', 'macaddressview.zip'),
    ('wirelessnetview',   'nir-zip', 'wirelessnetview.zip'),
    ('usbloggerview',     'nir-zip', 'usbloggerview-x64.zip'),
    ('networkcountersview','nir-zip', 'networkcountersview-x64.zip'),
    ('netresview',        'nir-zip', 'netresview.zip'),
    ('shellmenuview',     'nir-zip', 'shellmenuview-x64.zip'),
    ('regscanner',        'nir-zip', 'regscanner-x64.zip'),
    ('searchmyfiles',     'nir-zip', 'searchmyfiles-x64.zip'),
    ('appcrashview',      'nir-zip', 'appcrashview.zip'),
    ('whatinstartup',     'nir-zip', 'whatinstartup.zip'),
    ('servicewin',        'nir-zip', 'serviwin.zip'),
    ('volumouse',         'nir-zip', 'volumouse-x64.zip'),
    ('downtester',        'nir-zip', 'downfree.zip'),
    # --- GitHub releases (latest asset by pattern) + direct URLs ---
    ('rufus',        'gh-rel', 'pbatard/rufus', '^rufus-\\d+\\.\\d+\\.exe$'),
    ('simplewall',   'gh-rel', 'henrypp/simplewall', '^simplewall-\\d+\\.\\d+\\.\\d+-bin\\.zip$'),
    ('memreduct',    'gh-rel', 'henrypp/memreduct', '^memreduct-\\d+\\.\\d+\\.\\d+-bin\\.zip$'),
    ('sumatrapdf',   'gh-rel', 'sumatrapdfreader/sumatrapdf', '^SumatraPDF-.*-64\\.zip$'),
    ('explorerpp',   'gh-rel', 'explorerplusplus/explorerplusplus', '.*x64.*\\.zip$'),
    ('doublecmd',    'gh-rel', 'doublecmd/doublecmd', '^doublecmd-\\d+.*x86_64-windows\\.zip$'),
    ('winmerge',     'gh-rel', 'WinMerge/winmerge', '^WinMerge-\\d+\\.\\d+\\.\\d+-x64-Portable\\.zip$'),
    ('grepwin',      'gh-rel', 'stefankueng/grepWin', '^grepWin-\\d+.*x64.*\\.zip$'),
    ('systeminformer','gh-rel', 'winsiderst/system-informer', '^systeminformer-.*-bin\\.zip$'),
    ('mpc-hc',       'gh-rel', 'clsid2/mpc-hc', '^MPC-HC\\.\\d+\\.x64\\.zip$'),
    ('winscp',       'url', 'https://winscp.net/download/WinSCP-6.3.6-Portable.zip'),
    ('filezilla',    'url', 'https://download.filezilla-project.org/client/FileZilla_3.68.1_win64.zip'),
    ('telegram',     'url', 'https://telegram.org/dl/desktop/tportable.x64.zip'),
]

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def fetch(url, out, timeout=120):
    try:
        subprocess.run(['curl', '-sL', '--max-time', str(timeout), '-o', out, url],
                       check=True, timeout=timeout + 30)
        return True
    except Exception:
        if os.path.isfile(out): os.remove(out)
        return False

def valid_exe(p):
    try: return open(p, 'rb').read(2) == b'MZ'
    except Exception: return False

def valid_zip(p):
    try: return open(p, 'rb').read(2) == b'PK'
    except Exception: return False

def gh_latest(repo, pat):
    try:
        out = subprocess.run(['curl', '-sL', '--max-time', '60',
                              f'https://api.github.com/repos/{repo}/releases/latest'],
                             capture_output=True, text=True, timeout=90).stdout
        assets = json.loads(out).get('assets', [])
        for a in assets:
            if re.match(pat, a.get('name', '')):
                return a.get('browser_download_url'), a.get('name')
    except Exception:
        pass
    return None, None

def pick_main_exe(d):
    """largest .exe in the unpacked tree (the tool), preferring name-matched"""
    cands = []
    for dp, _, fns in os.walk(d):
        for fn in fns:
            if fn.lower().endswith('.exe'):
                p = os.path.join(dp, fn)
                cands.append((os.path.getsize(p), fn.lower(), p))
    if not cands: return None
    cands.sort(reverse=True)
    return cands[0][2]

def register(name, kind, art, url, sha, exe, unpack, args, keys, mouse, timeout, note):
    d = f'plugins/{name}'
    os.makedirs(d, exist_ok=True)
    rows = [('name', name), ('arch', 'x64'), ('desc', f'{name} (SWEEP-119 batch portable, {kind})'),
            ('source_url', url), ('source_sha256', sha), ('artifact', art),
            ('unpack', unpack), ('exe', exe), ('args', args), ('runs', '3'),
            ('timeout', str(timeout)), ('keys', keys), ('mouse', mouse),
            ('known', 'NEW'), ('note', note)]
    with open(f'{d}/plugin.tsv', 'w', encoding='utf-8') as f:
        for k, v in rows: f.write(f'{k}\t{v}\n')

def main():
    have, miss = [], []
    aname = None
    for row in CANDS:
        if row[1] == 'gh-rel':
            name, kind, repo, pat = row
            url, aname = gh_latest(repo, pat)
            if not url: miss.append((name, 'no-asset')); continue
        else:
            name, kind, target = row
            url = target if kind == 'url' else (
                f'https://live.sysinternals.com/{target}' if kind.startswith('sysi')
                else f'https://www.nirsoft.net/utils/{target}')
        os.makedirs(DL, exist_ok=True)
        raw = f'{DL}/{name}.raw'
        if not fetch(url, raw):
            miss.append((name, 'fetch-fail')); continue
        if valid_zip(raw):
            d = f'{DL}/{name}'
            subprocess.run(['rm', '-rf', d], check=False)
            os.makedirs(d, exist_ok=True)
            try:
                with zipfile.ZipFile(raw) as z: z.extractall(d)
            except Exception as e:
                miss.append((name, f'zip-bad({e})')); os.remove(raw); continue
            main_exe = pick_main_exe(d)
            if not main_exe:
                miss.append((name, 'no-exe-in-zip')); os.remove(raw); continue
            rel = os.path.relpath(main_exe, f'{DL}/{name}/')
            sha = sha256(raw)
            register(name, kind, raw, url, sha, rel, 'zip', '', '37,38,39,40,13', '150,150',
                     90, f'zip: {aname or os.path.basename(url)}; main exe {rel} sha={sha256(main_exe)[:16]}')
            have.append((name, 'zip', url, sha[:16]))
        elif valid_exe(raw):
            art = f'{DL}/{name}.exe'
            os.replace(raw, art)
            sha = sha256(art)
            gui = kind.endswith('gui')
            register(name, kind, art, url, sha, art, 'none', '',
                     '37,38,39,40,13' if gui else '', '150,150' if gui else '',
                     90 if gui else 75, f'single exe sha={sha[:16]}')
            have.append((name, 'exe', url, sha[:16]))
        else:
            miss.append((name, 'not-pe/zip')); os.remove(raw)
    print(f"HAVE {len(have)}:")
    for h in have: print('  ', *h)
    print(f"MISS {len(miss)}:")
    for m in miss: print('  ', *m)
    json.dump({'have': have, 'miss': miss}, open('evidence/portable_batch.json', 'w'), indent=1)

if __name__ == '__main__':
    if '--report' in sys.argv:
        j = json.load(open('evidence/portable_batch.json'))
        print('HAVE', len(j['have'])); print('MISS', j['miss'])
    else:
        main()
