#!/usr/bin/env python3
"""SWEEP-116: post the round evidence on the acceptance issues
(#25 IDM trio / #22 headless GUI). Token comes from the git remote URL,
never printed (same pattern as sweep112_issues.py)."""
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

IMG = "https://raw.githubusercontent.com/Sh-TB/miniwin-engineering/main/evidence/sweep116/renders"

IDM_BODY = f"""**SWEEP-116 — Task 1 «IDM GUI» + engine-generic COM fixes (labels: IMPLEMENTED / TESTED / OBSERVED / PARTIAL / BLOCKED / PENDING)**

**IMPLEMENTED — three engine-generic fixes landed this round (all measured on the rebuilt 2bd3e54 binary):**
1. **32-bit-reachable COM object builder** (`mw32_com_object32`): vtable of arity-exact guest-callable thunks + object block in arena32. The old raw-host-pointer objects truncated/guarded in the PE32 guest (desktop-folder probe → `call eip=0` → clean exit, zero windows — SW-1593b).
2. **Anonymous-thunk slot hygiene**: `cdeclf` came from UNINITIALIZED realloc memory — a garbage `cdeclf` skipped the stdcall pop and every frame after the call drifted (measured: ESP 0x3fefe860 → 0x3fefe87c after the fix).
3. **SW-1559-class 4-byte out-param stores** in `SHGetDesktopFolder`/`SHGetMalloc`/`ParseDisplayName` — the 8-byte host stores zeroed the guest's next stack slot (the SWEEP-111r2 ghost-writer class, reproduced and fixed).

**OBSERVED — the IDM boot chain now runs REAL shell-namespace work (previously 415k steps → zero shell calls):**
- `IShellFolder::ParseDisplayName(hwnd,NULL,name,NULL,&pidl,NULL)` **fires with a real path** (the guest parses its own module path into the shell namespace), returns **S_OK with a real PIDL** (abID = wide path, CoTaskMem-backed), `SHGetPathFromIDListW` decodes the round trip.
- Full sequence: EULA dance → CoInitialize → SHGetFolderPath(Roaming) → CreateDirectoryW → `HKCU\\Software\\DownloadManager\\MCN` created → shell-folder probe.
- Trio re-run ×3: idman **PASS_LAUNCH_RENDER rc=0** (dialog frame below), WinRAR installer **EXIT rc=0**, WinRAR GUI **ALIVE_PUMP** (toolbar frame), NPP **ALIVE_PUMP**.

![IDM installer dialog]({IMG}/idman_installer_dialog.png)

**PARTIAL — the remaining IDM window-creation gate (SW-1593b frontier, BLOCKED on one decode):**
the boot frame's folder-object slot ([ebp-0x18]) reads **0 right after the ParseDisplayName gate returns** — a HOST-side store zeroes it in the gate→callee window (watch timeline: guest setup read = object ptr → gate widen = object ptr → callee entry = 0; interpreter writes ruled out by the MW32_WATCH watchpoint, page-guard too coarse for a stack page, gdb unavailable in the sandbox). Until the writer is named, WinMain still exits 0 without CreateWindowEx. **PENDING**: writer identification (needs a real debugger or a gate-level store log), then the CreateWindowEx/RegisterClass/GetMessage chain.

**PENDING (dynamic dependency check, Task 5):** LoadLibrary-time probes are logged in api_trace; the static census (17 PEs) showed 0 mscoree and 0 vcruntime/msvcp/ucrtbase imports — the dynamic check this round confirmed no guest LoadLibrary'd a redist DLL. Not closed: delayed-import DLLs of the 6.5MB payload (SW-1281b family).
"""

GUI_BODY = f"""**SWEEP-116 — Task 2/3/4/6 results (labels: TESTED / OBSERVED / PARTIAL / BLOCKED / PENDING)**

**Task 2 — WinRAR + Notepad++ beyond ALIVE_PUMP (TESTED + PARTIAL):**
- The full input pipeline is REAL and dispatched: WM_KEYDOWN/WM_CHAR/WM_KEYUP (arrows, Tab, Esc, Alt+F4) + WM_LBUTTONDOWN/UP at menu-bar coordinates — every event dispatched to the guest's own wndproc (api_trace GUI-EVENT lines, dispatch → 0 = guest handled).
- **Notepad++ full chrome renders**: complete menu bar (File/Edit/Search/View/Encoding/Language/Settings/Tools/Macro/Run/Plugins/Window/?), title bar with icon, tab strip:

![Notepad++ full chrome]({IMG}/npp_full_chrome.png)

- **PARTIAL**: typing (VK 77/73/78/87 "MINIWIN") dispatches but the characters do not land visibly in Scintilla's document view yet; WinRAR's menu bar clicks dispatch but popup rendering needs a menu engine (**PENDING SW-1596**).
- Evidence: [npp typing frame 3]({IMG}/npp_typing_frame3.png) · [npp typing frame 5]({IMG}/npp_typing_frame5.png) · [WinRAR GUI toolbar frame]({IMG}/winrar_gui_frame.png) · [NPP small frame]({IMG}/npp_frame.png)

**Task 3 — PsList64 HKPD (IMPLEMENTED + TESTED → new frontier):**
- **IMPLEMENTED** `mw32_thunk_for_host_fn_arity` + generic decode: the crash at RVA 0xa966 = `mov rdx,[rax+rcx*8]` with **RAX=0** — the index→name vector {count≥1, data=0}: the SW-1239 NULL-probe gate (`orig_cap ≥ 0x10000`) keyed on pslist's *arbitrary* main-frame leftover → this run it was < 0x10000 → rc=234 → pslist aborted the name-table load (its `jne 0x140003030` aborts on ANY nonzero rc) → empty vector → crash.
- **IMPLEMENTED** general fix (SW-1594): HKPD NULL-buffer probes now answer **rc=0 + required size unconditionally** (the Perflib two-pass channel contract), not just for huge leftovers.
- **TESTED**: re-run ×3 — the name table now loads (361 bytes, `Counter 009` pass-1 rc=0), the 0xa966 walk **passes**, execution advances to the object phase and crashes further at **0xaa9d** (`cmp qword[rcx],"PERF"` with rcx=0 after the "238" object pass-2 whose buffer alloc path needs the next decode — SW-1595). General, not app-specific: the fix is in the HKPD query contract.

**Task 4 — DriverView (OBSERVED / PARTIAL):**
- The binary is **UPX-packed** (UPX0/UPX1 sections) — the crash decode uses the runtime dump: guest EIP=0x40930b, **EBP=0**, `cmp dword [ebp-4],0` → EA=0xfffffffc. Frame-register loss during a loader→guest re-entry (cpu32_call seeds EBP=cbstack correctly; the pump/wndproc re-entry path is the remaining suspect). Fix = EBP hygiene in the pump path — **PENDING SW-1597** (next round), rerun after.

**Task 6 — TWO NEW programs (TESTED / OBSERVED):**
- **Coreinfo64 4.02** (official live.sysinternals, sha 4be1e87e…): **EXIT rc=0 ×3**, banner renders; the CPU-feature map itself stays silent (its Nt-query classes beyond 0/2/221 need the next decode) — PARTIAL output.
- **WinObj64 3.10** (official live.sysinternals, sha e2a2a818…): first run = **999,205 VirtualQuery(addr=nil) traces** (infinite boot scan). **IMPLEMENTED** general fix (SW-1595): `VirtualQuery` unmapped answers now carry a REAL walking shape (BaseAddress = 64K-aligned region, RegionSize = gap to the next VMA) — the old answer (RegionSize=0) wedged every walker. Re-run: the scan **advances (3 calls)**, WinObj reaches new code and hits the SW-1281-class data-export-as-code frontier — OBSERVED, decode next round.
- CPU-Z itself: cpuid.com direct-zip URLs return 404 from this sandbox (official page reachable, zip links blocked) — **BLOCKED** for download; the user-allowed "similar" substitutes (WinObj/Coreinfo, hardware-info category) were registered with official URLs + hash pins instead.
- Regression gate: G1 12/12 re-run after the shared runtime changes — green.
"""
for num, body in ((25, IDM_BODY), (22, GUI_BODY)):
    try:
        r = gh("POST", f"issues/{num}/comments", {"body": body})
        print(f"commented on #{num}: {r.get('html_url', '')}")
    except Exception as ex:
        print(f"#{num} FAILED: {ex}")
