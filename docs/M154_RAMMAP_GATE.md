# M154 — RAMMap Gate Investigation (Phase 3)

Symptom: MiniWin shows "RamMap requires Windows Vista or higher" (verified: `miniwin-results/RAMMap64.exe/screenshots/messagebox_1.bmp` → PNG inspected); Wine 12 shows "Unable to connect to the Marksys driver… run as administrator" (driver box — expected: no kernel driver in a container).

## Eliminated surfaces (each verified from fresh traces)

| surface | evidence | verdict |
|---|---|---|
| version APIs | 0 runtime calls of RtlGetVersion/GetVersionExW/VerifyVersionInfoW/RtlVerifyVersionInfo/GetProductInfo | not the gate |
| PEB64 OS identity | `[PE64] PEB OS identity seeded: 10.0 b19045` (M152) | correct |
| KUSER_SHARED_DATA | `KUSD: mapped 0x7ffe0000 (… ver 10.0 [MINWIN_OSVER]` — NtMajor/Minor @ +0x26c/0x270 follow the unified plane | correct |
| export probes #1 | `GetProcAddress(ntdll, NtSetSystemInformation)` → **NULL** pre-fix | REAL DEFECT — fixed (see below) |
| export probes #2 | `GetProcAddress(kernel32, SetSystemFileCacheSize)` → **NULL** pre-fix | REAL DEFECT — fixed |
| comctl version | `GetProcAddress(comctl32, DllGetVersion)` → special path → `DllGetVersion -> 6.10 (Win10 model)` ✓ (both calls) | correct |
| export pointers in-image | M154 thunk arena: 18 export-thunks created inside the 0xdea00000 pseudo-image slots (trace `export-thunk: pseudo slot N stub M`) | fixed — probes now return in-image pointers |
| runtime calls of probed APIs | the app never CALLS NtSetSystemInformation/SetSystemFileCacheSize (gate = probe only); NtQuerySystemInformation never invoked | gate is pre-call |

## Implemented fixes (committed with this mission)

1. `mw_NtSetSystemInformation` (ntdll) — typed honest: returns `STATUS_NOT_IMPLEMENTED` for every class (wine's stub behaves the same), export exists for probes. + ENTRY row + arg-count row.
2. `mw_SetSystemFileCacheSize` / `mw_GetSystemFileCacheSize` (kernel32) — typed honest: deny with `ERROR_ACCESS_DENIED` (both require SeIncreaseQuotaPrivilege; the container has no tunable file cache); exports exist for probes. + ENTRY rows + arg-count rows.
3. **Export-thunk arena inside every pseudo-module image** (`mw_pseudo_export_stub`): GetProcAddress on system modules now returns a 12-byte `mov rax,imm64; jmp rax` thunk INSIDE the 0xdea00000 image (one exec page per slot), so any guest that validates export pointers in-image gets valid ones. This is the standard export-thunk technique; 18 thunks were created in the RAMMap run alone.

## Residual (honest, BLOCKED)

After every traceable surface passes, the box still fires (`MessageBoxW(type=0x10) caption='RamMap'` right after `GetStartupInfoW`). The deciding computation has **no API surface** — RAMMap64.exe is a tamper-protected binary (static import names are corrupted on disk: the import descriptor names point into code bytes, verified by parsing the import table; the same "packer/tamper-check family" the loader already serves via the M152 signature-scan path). Static disassembly of the verdict branch is unreliable on a scrambled binary, and runtime tracing shows no guest→API transition at the decision point. Remaining hypotheses (in-image PE resource parsing, anti-tamper environment heuristics) require the SWEEP-111r2 guest-watch instrument; classified BLOCKED for API-level missions.

End-state after the fixes: same visible box on MiniWin (pre-dismiss click → exit 0), wine12 = driver box. No regression elsewhere (build clean; autoruns/procmon/winrar re-ran on the same build below).
