# M154 — Intended GitHub Issue Updates (PRESERVED — gh CLI unavailable)

`gh` is not installed in this sandbox (verified: `gh: command not found`, M153 + M154). No GitHub issue was created or updated; the exact intended comments are preserved below verbatim for a future session with GitHub access. Labels proposed per issue.

---

**→ Issue #48 (render defects / guest UI depth)** — label: OBSERVED
M154 Autoruns differential (docs/M154_AUTORUNS_DIFFERENTIAL.md): under Wine 12.0-rc2 autoruns builds its UI (ToolbarWindow32→ReBarWindow32→msctls_statusbar32) between frame-WM_CREATE and LoadAccelerators; under MiniWin it runs NOTHING in that window and jumps to accel — 0 children, 0 threads, UI-build skipped by an app-internal branch. Every served API verified correct up to the divergence (RtlGetVersion 10.0.19045, EULA seeds, LoadMenu, LoadImage ×2, ATL thunks, synchronous WM_CREATE). The missing list entries are NOT a paint/data defect — the app never reaches enumeration. Test: relay 267MB at /tmp evidence + miniwin-results/Autoruns64.exe/api_trace.json.

**→ Issue #54 (RAMMap / version-gate)** — label: PARTIAL / TESTED
Root chain found: RAMMap probes ntdll!NtSetSystemInformation + kernel32!SetSystemFileCacheSize by GetProcAddress (→ NULL pre-fix), and comctl32!DllGetVersion (→ works, 6.10). Landed: both Vista+ exports as typed-honest entries (STATUS_NOT_IMPLEMENTED / ERROR_ACCESS_DENIED) + export-thunk arena so probe pointers live INSIDE the pseudo-module image (18 thunks in the RAMMap run). PEB/KUSD/registry surfaces all verified 10.0. RESIDUAL: the verdict still fires with zero API surface at the decision point; RAMMap64.exe = tamper-protected (static import names corrupted on disk — verified by import-table parse). BLOCKED at API level; needs the SWEEP-111r2 watch instrument. Evidence: docs/M154_RAMMAP_GATE.md.

**→ Issue (WinRAR fill-trigger, M150 instrument)** — label: OBSERVED
Sharper instrument: child 0x30006 (slot 5) receives the app-private WM_USER band — 0x1000→-1, 0x1023/0x1025→0xFF000000, 0x101C(WM_USER+28)→0 ×7 — answered by engine defaults instead of a real child-class proc; WinRAR's UI state machine never reaches its enumerate branch (FindFirstFileW/GetLogicalDriveStringsW = 0 calls). 0x101C is NOT Common Dialog (CDM_FIRST = WM_USER+100). Evidence: docs/M154_WINRAR_0x101C.md.

**→ Issue #26/#48 (differential evidence)** — label: TESTED
M154 regression matrix (docs/M154_REGRESSION_MATRIX.csv): MiniWin executes wine12's OWN x64 notepad.exe (inspected real window; non-ASCII title mojibake = codepage gap = new small defect). bginfo: MiniWin renders more window surface than wine12 (headless apply). Honest: rc=0 disambiguated from functional success throughout.

**→ Issue (sandbox/seccomp)** — label: OBSERVED (from M153, confirmed M154)
Wine 12 wow64 = the only runnable layout here; unified build dies on i386 set_thread_area (seccomp kill). Kron4ek rc3 assets still 404 as of M154 (identity discipline: we ship rc2, SHA e807265f/f4b0b25f).
