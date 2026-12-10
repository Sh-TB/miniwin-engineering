#!/usr/bin/env python3
"""SWEEP-117: post the round evidence on the acceptance issues (#25 / #22).
Token comes from the git remote URL, never printed."""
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

PSLIST_TABLE = """**Task 3 — PsList64: COMPLETE (IMPLEMENTED / TESTED) — the first full application workflow of the campaign**

- Root cause chain finished: pslist64's object loader zeroes the buffer pointer AND cbData (`mov [r14],r12` / `mov dword [rsp+0x38],r12d` @0x14000a9d3/a9db), keeps `[r14]=NULL` across the probe, and retries ONLY on rc==234 (`cmp eax,0xea` @0x14000aa10). SWEEP-116's unconditional rc=0 sent it straight to the PERF-signature check on a NULL buffer → crash 0xaa9d.
- **IMPLEMENTED** (SW-1595 final): the HKPD NULL-buffer probe contract now matches MSDN exactly — `lpData=NULL, cbData>0` → **ERROR_SUCCESS + required size** (pslist's Counter 009 probe), `cbData==0` → **ERROR_MORE_DATA + required size** (the classic two-pass dance, pslist's object probes). General engine contract, not app-specific.
- **TESTED ×3**: the full perflib channel now serves every stage — Counter 009 (361B name table) → 238/Processor (304B) → 230/Process (3072B) — and the guest enumerates processes and exits **rc=0, crash=0**:

```
PsList v1.42 - Process information lister
Process information for MINIWIN:
Name           Pid  Pri Thd  Hnd   Priv      CPU Time   Elapsed Time
Idle             0    8    0    0       0   0:00:00.000  0:00:00.000
tini             1   20    1    0    2560  0:00:00.050  ...
caddy            2   20    8    0 1267496  0:00:00.750  ...
python          34   20    1    0       0  0:00:05.790  ...
uv             936   20    2    0  207828  0:00:00.060  ...
zcode-cli    1054   20   11   25       0  0:00:53.510  ...
minwin_loader1986  20    1    4       0  0:00:00.030  ...
```

(The table even contains **minwin_loader itself** — the guest enumerates the real system while running inside it. Full log: `evidence/sweep117/pslist64_complete_output.log`.)

**Task 1 — IDM: ghost-writer RESOLVED (IMPLEMENTED), shell round-trip COMPLETE (TESTED), next gate decoded (OBSERVED)**

- **The SW-1593b ghost-writer was OUR OWN defensive init**: `if (ppidl) *ppidl = NULL;` — an 8-byte host store zeroing ppidl AND the guest's next 4 bytes ([ebp-0x18] = the desktop-folder object slot). The new gate-level `[GHOST] pre/post` snapshot bracket (trace-gated, general) pinpointed the writer inside the fn16 call; the only 8-byte store was that line. **FIXED**: 4-byte stores in 32-bit mode everywhere (the third instance of the SW-1559 class — the bug kept reintroducing itself through new code).
- **TESTED — the shell namespace round-trip now runs end to end**: SHGetDesktopFolder → 32-bit COM obj → `ParseDisplayName(hwnd,NULL,<own path>,NULL,&pidl,NULL)` → S_OK + real PIDL → **SHGetPathFromIDListW decodes 71 chars** → SHGetMalloc (32-bit obj) for the free.
- **OBSERVED**: the boot advances deep into CRT init — creates `GlobalErrors.log`, runs `__security_init_cookie` (GetSystemTimeAsFileTime/GetTimeZoneInformation) — then **fails the /GS cookie check → `__report_gsfailure` → UnhandledExceptionFilter(code=C0000409, eip=0x40279b9f) → TerminateProcess**. The filter now decodes ExceptionCode/Eip and walks the fault-context stack. **PENDING SW-1598**: find the frame whose cookie was clobbered (a later instance of the same 8-byte-store class is the prime suspect — every remaining out-param store gets audited next round).

**Task 6 — TWO NEW programs (TESTED / OBSERVED / FRONTIER)**

- **Autologon64 3.11** (official live.sysinternals, sha 1da6e327…): **ALIVE_PUMP** — a tiny Win32 dialog app runs on the dialog-manager path (DialogBox/GetDlgItem/WndProc). Frames + input probes pending a full battery.
- **ListDLLs64 3.02** (official, sha 64140589…): new frontier — crash RVA 0x660a right after the process enumeration (the module-walk decode is next round's opener; its NtQuerySystemInformation class-5 dependency is the SAME channel pslist64 just proved works).
- Regression: G1 green (evidence/master/g1/20261210_110547), pslist64 re-run rc=0×3 stable after all shared-runtime changes.
"""

IDM_BODY = """**SWEEP-117 — IDM trio follow-up (labels: IMPLEMENTED / TESTED / OBSERVED / PARTIAL / PENDING)**

**IMPLEMENTED — SW-1593b ghost-writer RESOLVED.** The mystery writer zeroing the boot frame's folder-object slot during the ParseDisplayName gate call was **our own defensive `*ppidl = NULL` init** — an 8-byte host store whose HIGH DWORD landed on the guest's next stack slot (the SW-1559 class, third instance). A new trace-gated `[GHOST]` pre/post snapshot bracket inside the API gate brackets every host call and names any writer that touches the caller's frame; it flagged this call immediately. All out-param stores in the shell path are now 4-byte in 32-bit mode.

**TESTED — the complete shell namespace round-trip:**
`SHGetDesktopFolder` → 32-bit COM object (thunk vtable, arena32) → `IShellFolder::ParseDisplayName(hwnd, NULL, <the guest's own module path>, NULL, &pidl, NULL)` → **S_OK + real PIDL** (abID = wide path, CoTaskMem-backed, guest-reachable) → `SHGetPathFromIDListW` decodes **71 chars** → `SHGetMalloc` fetched for the free. The boot no longer exits silently at the shell probe.

**OBSERVED — the new gate (PENDING SW-1598):** the guest then runs deep CRT init (creates `GlobalErrors.log`, `__security_init_cookie` via GetSystemTimeAsFileTime + GetTimeZoneInformation) and **fails the /GS stack-cookie check** → `__report_gsfailure` → `UnhandledExceptionFilter(code=0xC0000409, eip=0x40279b9f)` → `TerminateProcess`. The engine-side filter now decodes the ExceptionRecord code + faulting EIP + walks the fault-context stack for guest-image return addresses (instrumentation stays in for next round's audit). Working hypothesis: one more 8-byte out-param store clobbering a saved-EBP/cookie-adjacent slot — the `mw32_out_handle` helper will be applied to every remaining `*result = handle` shape.

**PARTIAL — main window still not rendered; EXIT=0/cookie-fail is not completion.** The CreateWindowEx/RegisterClass/GetMessage chain sits behind the cookie gate.

**Engine regression:** G1 green after every shared change; pslist64 rc=0×3 stable (see #22 comment for the COMPLETE process-table evidence).
"""
for num, body in ((22, PSLIST_TABLE), (25, IDM_BODY)):
    try:
        r = gh("POST", f"issues/{num}/comments", {"body": body})
        print(f"commented on #{num}: {r.get('html_url', '')}")
    except Exception as ex:
        print(f"#{num} FAILED: {ex}")
