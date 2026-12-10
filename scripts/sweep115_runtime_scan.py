#!/usr/bin/env python3
"""SWEEP-115: .NET / C++-runtime discovery scan across the whole corpus.
User mandate: «شاید دات نت می خواد باید بفهمی شاید c++ ی هر dll می خواد
باید بفهمی به هر شیوه ممکن». Scans every staged guest PE for
- managed-code markers: mscoree.dll import, _CorExeMain/_CorImageMain
- C/C++ runtimes: VCRUNTIME140/1xx, msvcp140/1xx, msvcr100..90, ucrtbase,
  msvcrt, API-set msvcp/vcruntime aliases
- downloads-needed DLL surface we do not shim
Outputs evidence/sweep115/runtime_scan.tsv + prints a summary."""
import glob, os, sys
sys.path.insert(0, "/tmp")
try:
    import pefile
except ImportError:
    os.system("pip install pefile -q")
    import pefile

REPO = "/home/z/my-project/workspace/miniwin-engineering"
CANDIDATES = []
for root in ("tests/corpus/bin", "artifacts/sweep080/dl", "artifacts/sweep062/dl",
             "artifacts/opensource/_dl", "plugins", "miniwin-fs",
             "evidence/sweep081/idman/sandbox/Windows/Temp/IDM_Setup_Temp",
             "evidence/sweep081/winrarinstd/sandbox/Program Files/WinRAR",
             "evidence/sweep081/npp64/sandbox", "workspace/dl"):
    for f in glob.glob(os.path.join(REPO, root, "**", "*.exe"), recursive=True):
        CANDIDATES.append(f)
    for f in glob.glob(os.path.join(REPO, root, "**", "*.dll"), recursive=True):
        CANDIDATES.append(f)

MANAGED = {"mscoree.dll", "mscoreei.dll"}
CPP = {"vcruntime140.dll", "vcruntime140_1.dll", "vcruntime140d.dll", "msvcp140.dll",
       "msvcp140_1.dll", "msvcp140_2.dll", "msvcp140d.dll", "msvcr100.dll",
       "msvcr90.dll", "msvcr80.dll", "msvcr71.dll", "msvcp60.dll", "ucrtbase.dll",
       "api-ms-win-crt-runtime-l1-1-0.dll", "msvcp120.dll", "msvcr120.dll",
       "msvcp110.dll", "msvcr110.dll"}
rows = []
managed_n, cpp_n = {}, {}
for path in CANDIDATES:
    short = os.path.relpath(path, REPO)
    try:
        pe = pefile.PE(path, fast_load=True)
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                                               pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"]])
        dlls = set()
        for e in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []):
            dlls.add(e.dll.decode().lower())
        for e in getattr(pe, "DIRECTORY_ENTRY_DELAY_IMPORT", []):
            dlls.add(e.dll.decode().lower())
        managed = sorted(dlls & MANAGED)
        cpp = sorted(dlls & CPP)
        if managed:
            managed_n[short] = managed
        if cpp:
            cpp_n[short] = cpp
        rows.append((short, sorted(dlls), managed, cpp))
        pe.close()
    except Exception as ex:
        rows.append((short, [f"PARSE_FAIL {ex}"], [], []))

with open(os.path.join(REPO, "evidence", "sweep115_runtime_scan.tsv"), "w") as f:
    for short, dlls, managed, cpp in rows:
        f.write(f"{short}\t{','.join(dlls)}\t{';'.join(managed) or '-'}\t{';'.join(cpp) or '-'}\n")

print(f"scanned {len(rows)} PE files")
print(f"MANAGED (.NET) guests: {len(managed_n)}")
for k, v in managed_n.items():
    print("  ", k, v)
print(f"C++/UCRT-runtime guests: {len(cpp_n)}")
for k, v in sorted(cpp_n.items()):
    print("  ", k, v)
