#!/usr/bin/env bash
# SW-1619 (T6): pslist64 functional assertion — real process enumeration must
# appear in the run output AND the diag report must show a clean load.
# args: <run_log> <results_dir>
set -u
log="$1"; dir="$2"
[ -f "$dir/application_load_report.json" ] || { echo "no diag report"; exit 1; }
python3 -I - "$dir" "$log" <<'PY'
import json, sys, re
d, log = sys.argv[1], sys.argv[2]
rep = json.load(open(f"{d}/application_load_report.json"))
ok = rep.get('termination') == 'exit' and rep.get('exit_code') == 0
mods = rep.get('modules', [])
ok = ok and any(m['name'] == 'pslist64.exe' and m['class'] == 'SUCCESS' for m in mods)
out = open(log, errors='replace').read()
# real enumeration: at least 4 process rows (pid digits + a name) in the output
# SWEEP-118b: pslist rows = name + pid pri thd hnd priv + CPU time + elapsed
rows = re.findall(r'^\s*[A-Za-z0-9_.\[\]-]{2,20}\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+:\d\d:\d\d\.\d+\s', out, re.M)
ok = ok and len(rows) >= 4
print(f"pslist64 check: exit0+SUCCESS={'y' if ok else 'n'} rows={len(rows)}")
sys.exit(0 if ok else 1)
PY
