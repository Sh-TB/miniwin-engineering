# M154 — Autoruns Differential Investigation (Phase 1)

Same binary (`Autoruns64.exe`), same host, same procedure. MiniWin trace = `miniwin-results/Autoruns64.exe/api_trace.json` (1316 API lines); Wine 12.0-rc2 (wow64) trace = `WINEDEBUG=+relay,+loaddll` (267 MB).

## Chronological comparison (app thread only)

| stage | Wine 12.0-rc2 | MiniWin (aca5bc8 + M154 exports/thunks) |
|---|---|---|
| reg EULA/seed | RegOpenKey `HKCU\Software\Sysinternals\Autoruns` (+config) | same (65 RegOpenKeyExW, 42 RegSetValueExW; seeds verified) |
| version | `RtlGetVersion` ×2 → 10.x | `RtlGetVersion` ×1 → `10.0.19045` ✓ |
| menu | LoadMenuW | LoadMenuW → HMENU 0x50001 (7 top items) ✓ |
| images | LoadImageW ×2 (toolbar strips 32x32/16x16) | LoadImageW ×2 → HICON 0x62001/0x62002 ✓ |
| class | RegisterClassExW → atom | RegisterClassExW → ATOM 0xc001 ✓ |
| ATL thunks | AtlThunk_* (via LoadLibrary atlthunk) | LoadLibraryA(atlthunk.dll) + 4 GetProcAddress ✓ + AtlThunk_AllocateData ✓ |
| frame | CreateWindowExW(ex=0x40100, cls atom) + WM_CREATE | CreateWindowExW(ex=0x40100 style=0x6cf0000 cls=0xc001) → 0x10001, **WM_CREATE → wndproc → 0** ✓ |
| UI build | **ToolbarWindow32 → ReBarWindow32 → msctls_statusbar32 → tooltips** (SetMenu right before the toolbar, resource/image prep: CopyImage, GetIconInfo, CreateCompatibleDC, GetObjectW, SelectObject) | **NOTHING — 0 CreateWindowExW calls after the frame, 0 child windows** |
| accel | LoadAcceleratorsW **after** the children | LoadAcceleratorsW **immediately after** the frame |
| cwd | RtlSetCurrentDirectory(System32) before ShowWindow | SetCurrentDirectoryW(System32) — same position |
| show/pump | ShowWindow → pump → **own threads created after UI** (first CreateThread at relay 1.47M, after toolbar@1.15M) | pump ARMED → WM_TIMER ticks → park; 0 threads ever created |

## First divergence (precisely)

**Between the frame's WM_CREATE-return and LoadAcceleratorsW**, autoruns runs its UI-build block (children + SetMenu) under Wine; under MiniWin it runs nothing and jumps straight to the accelerator load. Every API the app requested up to that point was served correctly (registry, version plane, menu, icons, class registration, ATL thunks, frame creation, synchronous WM_CREATE with valid CREATESTRUCT). The skipping branch is **app-internal** — no API call exists at the divergence point to fix. This re-classifies the M150 "fill-trigger" instrument for autoruns: the app's WinMain decides to skip UI-build before the first child call.

The scan phase (Service/process/driver enumeration: EnumServicesStatus, CreateToolhelp32Snapshot, WTS — confirmed via relay: **zero** such calls before the UI exists) never starts because the app never builds the UI. Missing ListView entries are therefore not a data/paint problem: the app has not reached its data phase.

## Checklist answers (M154 Phase 1)

- EnumWindows/EnumChildWindows: not reached by the app (0 calls both sides pre-UI).
- LVM_*: 0 in MiniWin (list never created); under wine the list is populated post-UI via LVM_INSERTITEM equivalents (owner-data confirmed: LVN_GETDISPINFO-driven rows — the relay shows list-control callbacks only after the scan threads start).
- Registry enumeration: the app opens `...\CurrentVersion\Run`-family keys only AFTER UI-build (relay: pre-toolbar registry = EULA/config only).
- Service/process/driver enumeration: post-UI (threads 1.47M+).
- Root cause classification: **6. application-specific initialization branch** (not 1-5).

## Smallest implementation path (Phase 2 note)

No engine-side change can insert Autoruns entries without fabricating them ("no fake success"). The sanctioned path remains solving the pre-UI-build guest-internal branch with the SWEEP-111r2 watch instrument (M150-class), then KE-1 (registry Run-key seeding) lands immediately after and would feed the app's own enumeration.
