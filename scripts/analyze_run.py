#!/usr/bin/env python3
"""SWEEP-118 P2.4: automatic failure analysis for one miniwin-results run dir.
Reads the mw_diag artifacts (application_load_report.json, loader_events.jsonl,
execution_frontier.txt) and prints a verdict with CONFIRMED vs SUSPECTED
labels, confidence, missing capability and the recommended next experiment.
Usage: python3 analyze_run.py miniwin-results/<exe> [--json]"""
import json, os, sys, glob

def load_events(d):
    evs = []
    p = os.path.join(d, 'loader_events.jsonl')
    if os.path.isfile(p):
        for line in open(p, encoding='utf-8', errors='replace'):
            line = line.strip()
            if line:
                try: evs.append(json.loads(line))
                except Exception: pass
    return evs

def main():
    if len(sys.argv) < 2:
        print(__doc__); return 2
    d = sys.argv[1]
    if not os.path.isdir(d):
        print(f"no run dir: {d}"); return 2
    report = {}
    rp = os.path.join(d, 'application_load_report.json')
    if os.path.isfile(rp):
        try: report = json.load(open(rp))
        except Exception: report = {}
    evs = load_events(d)
    term = report.get('termination', '?')
    code = report.get('exit_code', 0)
    out = {}
    # ---- classification ----
    if term == 'exit' and code == 0:
        out['verdict'] = 'EXIT_OK'
        out['root_cause'] = None
    elif term == 'crash':
        out['verdict'] = f'CRASH (signal {code})'
    elif term == 'fastfail':
        out['verdict'] = f'FAST_FAIL (code {code}) — /GS cookie family'
    else:
        out['verdict'] = f'{term} (code {code})'
    # ---- first failure + last success from the event stream ----
    # SW-1610 (R9): registry probes with access=00000000 are the SEED'S OWN
    # Open->Create probes (benign, pre-load); only real-access misses count.
    def _real_fail(e):
        if e.get('status') in ('ok', 'SUCCESS', 'passed', ''): return False
        if e.get('err', 0) == 0: return False
        d = e.get('detail', '')
        if e.get('cat') == 'registry' and 'access=00000000' in d: return False
        return True
    first_fail = next((e for e in evs if _real_fail(e)), None)
    last_ok = next((e for e in reversed(evs) if e.get('status') in ('ok', 'SUCCESS')), None)
    out['first_failure'] = first_fail
    out['last_success'] = last_ok
    out['stop'] = report.get('guest_eip')
    # ---- missing capabilities (evidence-labeled) ----
    missing = []
    up = os.path.join(d, 'unresolved_imports.txt')
    if os.path.isfile(up):
        for line in open(up, encoding='utf-8', errors='replace'):
            if line.strip(): missing.append(('UNRESOLVED_IMPORT', line.strip()))
    fp = os.path.join(d, 'missing_files.txt')
    if os.path.isfile(fp):
        for line in open(fp, encoding='utf-8', errors='replace'):
            if 'err=2' in line: missing.append(('FILE_NOT_FOUND', line.strip()))
    rp2 = os.path.join(d, 'resource_failures.txt')
    if os.path.isfile(rp2):
        for line in open(rp2, encoding='utf-8', errors='replace'):
            if line.strip(): missing.append(('RESOURCE_MISS', line.strip()))
    out['missing_capabilities'] = missing[:24]
    # ---- module load outcome ----
    mods = report.get('modules', [])
    bad_mods = [m for m in mods if m.get('class') not in ('SUCCESS', 'UNKNOWN_FAILURE')]
    out['modules_total'] = len(mods)
    out['modules_failed'] = bad_mods
    # ---- confidence + recommendation ----
    rec, conf = [], 'low'
    if term == 'fastfail':
        rec.append('CONFIRMED family: /GS __report_gsfailure — decode cookie-slot '
                   'write origin from the last [API32] block before FASTFAIL')
        conf = 'high'
    elif term == 'crash':
        if evs and first_fail and first_fail.get('cat') == 'registry':
            rec.append('SUSPECTED: guest walked data derived from a registry miss '
                       '(err=2/3); seed the key in the MWREG snapshot and rerun')
            conf = 'medium'
        if report.get('guest_eip'):
            rec.append(f'CONFIRMED stop RIP=0x{report.get("guest_eip"):x} — decode the '
                       'instruction bytes in evidence/<app>/run*.log against the PE map')
            conf = 'medium' if conf == 'low' else conf
    if bad_mods:
        rec.append('CONFIRMED: module load failures — see loader_summary.txt '
                   'failure classes (A-O)')
        conf = 'high'
    if not missing and term == 'exit' and code == 0:
        rec.append('No missing capability observed; run functional validation next')
    out['confidence'] = conf
    out['recommendations'] = rec
    if '--json' in sys.argv:
        print(json.dumps(out, indent=1))
    else:
        print(f"=== analyze_run: {d}")
        print(f"verdict      : {out['verdict']}")
        print(f"confidence   : {conf}")
        if first_fail:
            print(f"first_failure: [{first_fail.get('cat')}] {first_fail.get('module','')}"
                  f" {first_fail.get('op','')} -> {first_fail.get('status','')} "
                  f"(err={first_fail.get('err')}) {first_fail.get('detail','')[:90]}")
        if last_ok:
            print(f"last_success : [{last_ok.get('cat')}] {last_ok.get('module','')}"
                  f" {last_ok.get('op','')}")
        if out['stop']:
            print(f"guest_eip    : 0x{out['stop']:x}")
        if bad_mods:
            for m in bad_mods[:8]:
                print(f"module_fail  : {m.get('name')} class={m.get('class')} err={m.get('err')}")
        for t, line in missing[:12]:
            print(f"missing[{t}]: {line[:100]}")
        for r in rec:
            print(f"next: {r}")
        print(f"events={len(evs)} modules={len(mods)}")
    return 0

if __name__ == '__main__':
    sys.exit(main())
