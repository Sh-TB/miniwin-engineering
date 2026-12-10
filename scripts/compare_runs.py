#!/usr/bin/env python3
"""SWEEP-118 P2.5: cross-run comparison between two miniwin-results run dirs.
Reports: newly resolved imports, newly missing imports, module load changes,
first-failure movement, frontier movement, event-count deltas.
Usage: python3 compare_runs.py <old_dir> <new_dir>"""
import json, os, sys, re

def read_txt(p):
    if not os.path.isfile(p): return []
    return [l.rstrip('\n') for l in open(p, encoding='utf-8', errors='replace') if l.strip()]

def load_report(d):
    rp = os.path.join(d, 'application_load_report.json')
    if os.path.isfile(rp):
        try: return json.load(open(rp))
        except Exception: return {}
    return {}

def unresolved(d):
    names = set()
    for line in read_txt(os.path.join(d, 'unresolved_imports.txt')):
        m = re.search(r'UNRESOLVED ([\w.\-()]+)!(\S+)', line)
        if m: names.add(f"{m.group(1)}!{m.group(2)}")
        else:
            m2 = re.match(r'([\w.\-]+): (\d+) unresolved', line)
            if m2: names.add(f"{m2.group(1)}:{m2.group(2)}")
    return names

def main():
    if len(sys.argv) < 3:
        print(__doc__); return 2
    old, new = sys.argv[1], sys.argv[2]
    ro, rn = load_report(old), load_report(new)
    uo, un = unresolved(old), unresolved(new)
    print(f"=== compare_runs: {old} -> {new}")
    print(f"termination : {ro.get('termination','?')}({ro.get('exit_code','?')})"
          f" -> {rn.get('termination','?')}({rn.get('exit_code','?')})")
    if ro.get('termination') != rn.get('termination') or ro.get('exit_code') != rn.get('exit_code'):
        print("  >> TERMINATION CHANGED — the build moved the frontier")
    print(f"guest_eip   : {ro.get('guest_eip')} -> {rn.get('guest_eip')}"
          + ("  (moved)" if ro.get('guest_eip') != rn.get('guest_eip') else ""))
    print(f"events      : {ro.get('events_written')} -> {rn.get('events_written')}")
    # module deltas
    mo = {m['name']: m['class'] for m in ro.get('modules', [])}
    mn = {m['name']: m['class'] for m in rn.get('modules', [])}
    for name in sorted(set(mo) | set(mn)):
        a, b = mo.get(name), mn.get(name)
        if a != b:
            print(f"  module {name}: {a} -> {b}")
    # import deltas
    gained, lost = uo - un, un - uo
    for g in sorted(gained): print(f"  newly RESOLVED import: {g}")
    for l in sorted(lost): print(f"  NEWLY MISSING import: {l}")
    if not gained and not lost: print("  imports: unchanged")
    # miss counts
    k1, k2 = ro.get('misses', {}), rn.get('misses', {})
    for k in ('files', 'registry', 'resources'):
        a, b = k1.get(k), k2.get(k)
        if a != b: print(f"  misses.{k}: {a} -> {b}")
    return 0

if __name__ == '__main__':
    sys.exit(main())
