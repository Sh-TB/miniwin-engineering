#!/usr/bin/env python3
"""SWEEP-118 P5: application loading scorecard from the mw_diag artifacts.
Independent milestones per app; never collapses into one SUCCESS flag.
Usage: python3 scorecard_s118.py"""
import json, os, glob

APPS = [
    ('pslist64',      'artifacts/sweep115/dl/pslist64.exe'),
    ('coreinfo64',    'artifacts/sweep116/dl/coreinfo64.exe'),
    ('winobj64',      'artifacts/sweep116/dl/winobj64.exe'),
    ('listdlls64',    'artifacts/sweep116/dl/listdlls64.exe'),
    ('autoruns64',    'artifacts/sweep118/dl/autoruns64.exe'),
    ('idman',         'artifacts/sweep080/dl/idman642build2.exe'),
    ('nppsetup',      None),
    ('driverview',    None),
    ('autologon64',   None),
]

def run_dir(exe_base):
    base = exe_base if exe_base.endswith('.exe') else exe_base + '.exe'
    for d in (f'miniwin-results/{base}',
              f'evidence/sweep081/{base}/sandbox/miniwin-results/{base}'):
        rp = os.path.join(d, 'application_load_report.json')
        if os.path.isfile(rp):
            return d
    # try any sweep081 sandbox (sandbox exe dir may differ from the plugin name)
    for rp in glob.glob(f'evidence/sweep081/{exe_base}*/sandbox/miniwin-results/*/application_load_report.json'):
        return os.path.dirname(rp)
    # match by plugin manifest exe basename
    tsv = f'plugins/{exe_base}/plugin.tsv'
    if os.path.isfile(tsv):
        for line in open(tsv, encoding='utf-8', errors='replace'):
            parts = line.rstrip('\n').split('\t')
            if parts and parts[0] == 'exe' and len(parts) > 1:
                bn = os.path.basename(parts[1])
                d = f'miniwin-results/{bn}'
                if os.path.isfile(os.path.join(d, 'application_load_report.json')):
                    return d
                for rp in glob.glob(f'evidence/sweep081/{exe_base}*/sandbox/miniwin-results/{bn}/application_load_report.json'):
                    return os.path.dirname(rp)
    return None

def score(base):
    d = run_dir(base)
    if not d:
        return {'app': base, 'state': 'NO_DIAG_RUN', 'milestones': {}}
    try: rep = json.load(open(os.path.join(d, 'application_load_report.json')))
    except Exception:
        return {'app': base, 'state': 'NO_REPORT', 'milestones': {}}
    mods = rep.get('modules', [])
    term = rep.get('termination', '?')
    code = rep.get('exit_code', 0)
    mods_ok = sum(1 for m in mods if m.get('class') == 'SUCCESS')
    m = {
        'PE parsed + image mapped': mods_ok > 0 or term != '?',
        'dependencies resolved':    mods_ok > 0,
        'imports unresolved':       sum(x.get('imports', {}).get('unresolved', 0) for x in mods),
        'module load failures':     sum(1 for x in mods if x.get('class') not in ('SUCCESS', 'UNKNOWN_FAILURE')),
        'clean_exit_rc0':           term == 'exit' and code == 0,
        'crash':                    term == 'crash',
        'fastfail_gs':              term == 'fastfail',
    }
    state = ('LOAD_COMPLETE' if m['clean_exit_rc0'] and m['module load failures'] == 0
             else 'CRASHED' if m['crash'] else 'PARTIAL')
    return {'app': base, 'state': state, 'termination': f'{term}({code})',
            'dir': d, 'milestones': m}

print(f"{'app':<16} {'state':<18} {'modules':<8} {'unres':<6} {'fails':<6} term")
rows = []
for base, _ in APPS:
    r = score(base)
    mm = r.get('milestones', {})
    unres = mm.get('imports unresolved', '-')
    fails = mm.get('module load failures', '-')
    nmod = sum(mm.get(k, 0) for k in ()) or '-'
    print(f"{r['app']:<16} {r['state']:<18} {mm.get('dependencies resolved','-')!s:<8} {unres!s:<6} {fails!s:<6} {r.get('termination','-')}")
    rows.append(r)
json.dump(rows, open('evidence/sweep081/scorecard_s118.json', 'w'), indent=1)
print("-> evidence/sweep081/scorecard_s118.json")
