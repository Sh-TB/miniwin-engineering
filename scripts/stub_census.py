#!/usr/bin/env python3
"""SWEEP-118b S1: dispatch-table honesty census. Parses ENTRY(...) rows in
src/loader/loader.c, classifies each (real / honest-stub / unresolved-stub /
notimpl-marker) and emits a per-DLL machine-readable census to
evidence/sweep081/stub_census.json + a stderr summary."""
import json, os, re, collections

SRC = 'src/loader/loader.c'
OUT = 'evidence/sweep081/stub_census.json'

# --- body-scan classification (S1 v2): a name alone cannot see behavior ---
BODIES = None
def load_bodies():
    global BODIES
    txt = open(SRC, encoding='utf-8', errors='replace').read()
    lines = txt.split('\n')
    BODIES = {}
    for i, l in enumerate(lines):
        for pat in ('__attribute__((ms_abi))', 'static '):
            m = re.match(r'.*?(?:__attribute__\(\(ms_abi\)\)|static).*?\b(\w+)\s*\(', l)
            if m:
                fn = m.group(1)
                if fn in ('if', 'for', 'while', 'switch', 'return'): continue
                # capture the next 30 lines as the body sample
                BODIES.setdefault(fn, '\n'.join(lines[i:i+30]))
                break

def classify(fn, dll):
    if 'unresolved_import_stub' in fn: return 'UNRESOLVED'
    body = (BODIES or {}).get(fn, '')
    markers = 0
    for w in ('honest', 'stub', 'no cert store', 'cannot', 'absent', 'refused',
              'NOT_IMPLEMENTED', 'no such', 'no remote', 'no debug-buffer',
              'struct store absent', 'no symbol'):
        if w.lower() in body.lower(): markers += 1
    # tiny constant-only body = honest stub shape
    short = len([x for x in body.split('\n') if x.strip() and not x.strip().startswith(('*', '/*'))]) <= 8
    if markers >= 2 or (markers >= 1 and short): return 'STUB'
    if 'notimpl' in fn.lower(): return 'NOTIMPL'
    return 'REAL'

def main():
    load_bodies()
    txt = open(SRC, encoding='utf-8', errors='replace').read()
    rows = re.findall(r'ENTRY\(\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,\s*([A-Za-z0-9_]+)\s*\)', txt)
    per = collections.defaultdict(lambda: collections.Counter())
    names = collections.defaultdict(list)
    for dll, name, fn in rows:
        k = classify(fn, dll)
        per[dll.upper()][k] += 1
        per[dll.upper()]['TOTAL'] += 1
        if k != 'REAL':
            names[dll.upper()].append(f"{name}={fn}({k})")
    out = {}
    print(f"{'DLL':<22}{'real':>7}{'stub':>7}{'notimpl':>9}{'unres':>7}{'total':>7}  real%")
    for dll in sorted(per, key=lambda d: -per[d]['TOTAL']):
        c = per[dll]
        real = c['REAL']; tot = c['TOTAL']
        pct = 100 * real / tot if tot else 0
        print(f"{dll:<22}{real:>7}{c['STUB']:>7}{c['NOTIMPL']:>9}{c['UNRESOLVED']:>7}{tot:>7}  {pct:5.1f}")
        out[dll] = dict(c)
    json.dump({'per_dll': out, 'stub_apis': {k: v for k, v in names.items() if v}},
              open(OUT, 'w'), indent=1)
    total = sum(per[d]['TOTAL'] for d in per)
    real = sum(per[d]['REAL'] for d in per)
    print(f"\nTOTAL {total} entries, real={real} ({100*real/total:.1f}%) -> {OUT}")

if __name__ == '__main__':
    main()
