#!/usr/bin/env python3
"""SWEEP-118b P0: harvest every real defect candidate from the diag artifacts
of every run dir (miniwin-results + evidence sandboxes). Output: a deduped,
frequency-ranked candidate table that seeds the 100+ item backlog."""
import json, os, glob, collections

CAND = collections.defaultdict(lambda: {'apps': set(), 'n': 0, 'kind': ''})

def add(kind, key, app):
    if not key: return
    c = CAND[(kind, key)]
    c['apps'].add(app); c['n'] += 1; c['kind'] = kind

def harvest_dir(d):
    base = os.path.basename(d)
    p = os.path.join(d, 'registry_failures.txt')
    if os.path.isfile(p):
        for line in open(p, errors='replace'):
            if 'key=' in line:
                k = line.split('key=', 1)[1].split(' access')[0].strip()
                add('reg', k, base)
    p = os.path.join(d, 'missing_files.txt')
    if os.path.isfile(p):
        for line in open(p, errors='replace'):
            if 'path=' in line:
                k = line.split('path=', 1)[1].split(' access')[0].split(' disp=')[0].strip()
                add('file', k, base)
    p = os.path.join(d, 'resource_failures.txt')
    if os.path.isfile(p):
        for line in open(p, errors='replace'):
            if 'type=' in line:
                add('res', line.strip()[:120], base)
    p = os.path.join(d, 'unresolved_imports.txt')
    if os.path.isfile(p):
        for line in open(p, errors='replace'):
            if line.startswith('UNRESOLVED '):
                add('imp', line.strip(), base)
    p = os.path.join(d, 'runtime_stubs.txt')
    if os.path.isfile(p):
        for line in open(p, errors='replace'):
            if line.startswith('STUB '):
                add('stub', line.strip()[:110], base)
    p = os.path.join(d, 'missing_apis.txt')
    if os.path.isfile(p):
        for line in open(p, errors='replace'):
            if line.startswith('MISSING-AND-CALLED '):
                add('missapi', line.strip()[:110], base)
    rp = os.path.join(d, 'application_load_report.json')
    if os.path.isfile(rp):
        try:
            rep = json.load(open(rp))
            for m in rep.get('modules', []):
                if m.get('class') not in ('SUCCESS', 'UNKNOWN_FAILURE'):
                    add('dllfail', f"{m['name']} class={m['class']} err={m.get('err')}", base)
        except Exception:
            pass

dirs = set(glob.glob('miniwin-results/*/'))
for d in glob.glob('evidence/sweep081/*/sandbox/miniwin-results/*/'):
    dirs.add(d)
for d in sorted(dirs):
    harvest_dir(d.rstrip('/'))

print(f"=== {len(CAND)} unique candidates from {len(dirs)} run dirs\n")
rows = sorted(CAND.items(), key=lambda kv: (-kv[1]['n'], kv[0][0]))
for (kind, key), c in rows[:170]:
    print(f"{kind:<8} n={c['n']:<4} apps={len(c['apps']):<3} {key[:118]}")
