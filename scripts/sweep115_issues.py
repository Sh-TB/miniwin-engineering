#!/usr/bin/env python3
"""SWEEP-115: post the round evidence on the acceptance issues
(#25 IDM trio / #22 headless GUI frontier). Token comes from the git
remote URL, never printed (same pattern as sweep112_issues.py)."""
import json, subprocess, urllib.request

REPO = "Sh-TB/miniwin-engineering"
TOKEN = subprocess.run(
    ["git", "-C", "/home/z/my-project/workspace/miniwin-engineering",
     "remote", "get-url", "origin"],
    capture_output=True, text=True).stdout.strip()
TOKEN = TOKEN.split("https://Sh-TB:")[1].split("@")[0]

def gh(method, path, body=None):
    url = f"https://api.github.com/repos/{REPO}/{path}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": f"token {TOKEN}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        txt = r.read().decode()
    return json.loads(txt) if txt else None

IDM_BODY = """**SWEEP-115 — the user-named trio re-run on the fresh base + IDM line-by-line (stale-local recovery: local was ff-merged 242af84 → aec9cb1 SWEEP-114, binary rebuilt from source, artifacts re-fetched by hash)**

Trio verdicts ×3 cold runs on the rebuilt binary:

| program | verdict | evidence |
|---|---|---|
| idman 6.42b2 | **PASS_LAUNCH_RENDER rc=0 ×3** (artifact sha 276aa7e4 re-verified from the guest cache — both official mirrors now serve re-signed builds: mirror2=7ae9a65a, mirror1=80c3fe2a) | messagebox dialog frame |
| winrar installer | **EXIT rc=0 ×3** end-to-end (extract + Program Files + registry) | — |
| WinRAR.exe GUI | **ALIVE_PUMP rc=124 ×3**, toolbar frame renders | evidence/sweep115/renders/winrar_gui_frame.png |
| npp64 | **ALIVE_PUMP rc=124**, 5 frames | evidence/sweep115/renders/npp_frame.png |

**IDM payload (IDM5.tmp = IDMan, 6,490,992 B, x86 interpreter lane) line-by-line:**
- pefile census: 519 named imports + **COMCTL32 ordinal 17** — the x86 lane's private ordinal mini-map lacked it (the x64 map had it since SW-1204b). IAT got the shared `#ordinal` stub → 0 → guest bailed at 415,964 steps with zero window calls.
- **FIX landed**: `{ "comctl32.dll", 17, "InitCommonControls" }` in the x86 ord32 table (wine comctl32.spec source, SW-1593).
- After the fix the guest reaches CoInitialize → SHGetFolderPath(0x1a Roaming) → CreateDirectoryW → `HKCU\\Software\\DownloadManager\\MCN` created → shell-folder probe → clean rc=0. Window creation still not reached — registered as the next frontier.

**Runtime discovery scan (user ask: «شاید دات نت می خواد شاید c++»):**
pefile import census over 17 staged PEs (corpus + trio + WinRAR payload DLLs + Notepad++ x2 + IDM):
- **0 managed-code guests** (no mscoree/mscoreei anywhere)
- **0 C++ redistributable imports** (no vcruntime140/msvcp140/msvcr*/ucrtbase/API-set CRT) — Notepad++ imports 21 DLLs, ALL of them system DLLs already served FULL by the shims; IDM = 4 imports; the trio needs neither .NET nor any redist download.
- evidence: `evidence/sweep115_runtime_scan.tsv` + `scripts/sweep115_runtime_scan.py`
"""

GUI_BODY = """**SWEEP-115 — TWO NEW programs registered and decoded (user rule: «هر سری دو تا مورد جدید») + trio GUI states**

**NEW #1 — Sysinternals PsList 3.53 x64 (CLI, live.sysinternals.com official, sha fb512731…):**
- FIRST CONTACT: banner prints, EULA dance served (RegCreateKey EulaAccepted), `Perflib\\Last Counter` = 952 (DWORD, correct), HKPD `Counter 009` names-table pass-1 = 361 bytes (20 pairs), then **SIGSEGV in guest at RVA 0xa966**: `mov rdx,[rax+rcx*8]` with RAX=0 — the guest's index→name pointer array walk takes a NULL entry (10-byte alloc is the last before the fault). rc=139 ×3 deterministic.
- Next decode: guest names-array terminator contract vs our 20-pair table (SW-1239 plane is live; the table may need to grow to Last Counter coverage or pad the terminator exactly like real Perflib).
- Engine side: `NtQuerySystemInformation(SystemProcessInformation)` class 5 **implemented for real** this round (classic x64 layout, 232B header + 80B/thread, /proc fill, two-pass 0xC0000004 contract) — pslist's table does not use it (HKPD path) but the class is now honest for every future guest.

**NEW #2 — NirSoft DriverView 1.45 x86 (GUI, nirsoft.net official, sha fe82b8ff…):**
- FIRST CONTACT: 798,840 interpreted steps, then SIGSEGV: guest computed EA `0xfffffffc` ([reg−4], reg=0) inside the interpreter read path; driver-enumeration NULL chain — decode pending (SW-1595 candidate).

**Trio GUI states re-verified on the rebuilt binary:** WinRAR.exe ALIVE_PUMP 1 frame (toolbar renders), npp64 ALIVE_PUMP 5 frames, IDM installer PASS_LAUNCH_RENDER. IDM5 GUI window creation = next frontier after the ordinal-17 fix (now reaching CoInitialize/registry/SHGetFolderPath, rc=0 clean exit).

Renders: `evidence/sweep115/renders/{winrar_gui_frame,npp_frame,idman_installer_dialog}.png`
"""

for num, body in ((25, IDM_BODY), (22, GUI_BODY)):
    try:
        r = gh("POST", f"issues/{num}/comments", {"body": body})
        print(f"commented on #{num}: {r.get('html_url', '')}")
    except Exception as ex:
        print(f"#{num} FAILED: {ex}")
