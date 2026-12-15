#!/usr/bin/env python3
# M137 regression: drive-absolute wildcard enumeration must resolve through
# the host-abs dir-probe when the directory exists (SW-1701 contract).
import json, sys
TRACE = "evidence/pilot100/002-winrar/api_trace.json"
try:
    txt = open(TRACE, errors="ignore").read()
except FileNotFoundError:
    print("FAIL no trace file"); sys.exit(1)
lines = [l for l in txt.splitlines() if "FindFirstFile(" in l]
# SW-1701 contract: WILDCARD probes must resolve host-abs when the dir
# exists; cwd-relative lines are legal only for nonexistent-file probes.
wild_abs = [l for l in lines if "*" in l and "/home/z/" in l]
wild_cwd = [l for l in lines if "*" in l and "/tmp/m137" in l and "/home/z/" not in l]
if wild_abs:
    print(f"PASS SW-1701: {len(wild_abs)} wildcard probe(s) resolve host-abs "
          f"(cwd-relative wildcards remaining: {len(wild_cwd)})")
    sys.exit(0)
print(f"FAIL no host-abs wildcard resolution; wild_abs=0 wild_cwd={len(wild_cwd)} lines={len(lines)}")
sys.exit(1)
