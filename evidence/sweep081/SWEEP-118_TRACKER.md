# SWEEP-118 Campaign Tracker — Loader Intelligence, Failure Forensics, Application Expansion

**Base:** SWEEP-117 verified remote HEAD `d6797af`. **Date:** 2026-12-10.
**Sandbox note:** the session started in a recycled sandbox (HEAD = SWEEP-030);
restored via `git reset --hard origin/main` (verified d6797af) + re-download of
every hash-pinned artifact + full replay of the SWEEP-118 changes (replay
scripts persisted under /home/z/my-project/scripts/s118_replay_*.py).

## 1. Existing functionality preserved (regression-verified)

| App | Before | After | Evidence |
|---|---|---|---|
| pslist64 | EXIT rc=0 | EXIT rc=0 (x3 discipline) | G1 pin + battery; SW-1600 (renamed from SW-1595 — SW-1595 was already the WinObj VirtualQuery issue in #22) HKPD two-pass contract untouched |
| coreinfo64 | EXIT rc=0 | EXIT rc=0 | battery |
| G1 corpus | 12/12 | 12/12 | evidence/master/g1/20261210_144417, binary sha b844c3d5 |

## 2. New capability: mw_diag loader intelligence system (IMPLEMENTED + TESTED)

`src/loader/loader.c` — self-contained diagnostics core + 13 wiring points:
- **Event stream** `loader_events.jsonl` (seq/ts/cat/module/op/status/err/detail),
  buffered, failure events flushed immediately; NORMAL/DIAGNOSTIC/FORENSIC
  modes via `MINWIN_DIAG`; logger self-test at init.
- **15 load-failure classes** (A–O): FILE_NOT_FOUND … SUCCESS — every DLL load
  attempt classified; NEVER merged into a generic message.
- **Per-module manifest**: resolved/unresolved/ordinal/forwarded/stub import
  counts, arch, image size, DllMain rc, TLS callback count.
- **Per-API aggregates**: O(1) gate counters (diagp cached in MwApi32Slot),
  stub-backed call counts, last_rc; unresolved-call tracking via
  mw_stubname_lookup for the x64 native path.
- **Miss recorders**: CreateFile (FILE_NOT_FOUND vs ACCESS_DENIED distinct),
  RegOpenKeyExW (PATH_NOT_FOUND vs FILE_NOT_FOUND distinct), FindResource
  A/W/ExW (err 1814 with type/name/lang).
- **13 artifacts** at every termination path (atexit / ExitProcess /
  FASTFAIL / crash): loader_summary, dll_manifest, unresolved_imports,
  missing_files, missing_apis, resource_failures, registry_failures,
  runtime_stubs, execution_frontier, failure_timeline (last 48 events),
  module_dependency_graph.json, application_load_report.json, events.jsonl.
- **Analyzer** `scripts/analyze_run.py` — first failure, last success,
  CONFIRMED vs SUSPECTED labels, confidence, recommended next experiment.
- **Cross-run comparison** `scripts/compare_runs.py` — termination movement,
  module/import deltas, miss deltas.
- **Scorecard** `scripts/scorecard_s118.py` — independent milestones, no
  single SUCCESS flag.

## 3. Confirmed defects + fixes (all TESTED, evidence in evidence/sweep081/)

| ID | Defect | Root cause (decoded) | Fix | Result |
|---|---|---|---|---|
| SW-1601 | ListDLLs64 crash 0x660a | our SPI records used a pre-1607 layout; ListDLLs hard-reads ImageName.Length@0x38 / Buffer@0x40 / PID@0x50 → took pid-low-word as length and InheritedFrom(0) as buffer | Win10-1607+ layout in the class-5 fill + SW-1601b chain-cap (never write past the measured `total`; /proc changes between passes) | banner + license print; per-pid enumeration runs |
| SW-1602 | OpenProcess(pid) NULL for every enumerated pid | only the self pid was accepted while SPI returns real /proc pids | /proc-live handles 0x000C0000\|pid | OpenProcess succeeds; ListDLLs walks all pids |
| SW-1603 | EnumerateLoadedModules64 stub-0 → guest error path → odd list-head deref | imagehlp core API unimplemented | REAL enumeration over /proc/<pid>/maps exec-mapped files, coalescing contiguous mappings, guest callback invoked per module (ANSI name, base, size); SymSetOptions/CertGetNameStringA honest | imagehlp/crypt32 unresolved = 0 |
| SW-1604 (PENDING) | ListDLLs64 0x65fa walk crash remains | walk = NtQuerySystemInformation(5) retry loop; rbx = its CRT malloc'd buffer; RBX low 12 bits constant 0x67F across runs (mid-block pointer) | — | next: dump the guest global 0x451C0 + buffer head at crash; check UCRT heap header interplay |
| SW-1605 | Sysinternals tools see HKLM\...\CurrentVersion err=3 before the lazy seed | seed ran on first API trigger, tools probe earlier | mw_reg_seed_windows() before load_pe in main | first-failure noise removed for the family |
| SW-1606 | WinObj64: 6 kernel32 + 1 comctl32 unresolved (MapViewOfFileEx, VirtualProtectEx, VirtualAllocEx, CreateRemoteThreadEx, Get/WritePrivateProfileStructW, DestroyPropertySheetPage) | Ex-family absent | self-target delegates + honest foreign-process refusals | unresolved = 0 |
| SW-1607 | WinObj64 0x202c590 ACCERR: guest VirtualProtect(PAGE_READWRITE) on OUR fn-thunk page (host .text 0x2006000-0x2125000) stripped PROT_EXEC | loader image span not armed on the x64 path + no exec floor for host pages | host-span guard + R\|W\|X floor for host-image pages; mw32_host_span_init() in main | **WinObj64 crash=1 → ALIVE_PUMP_AT_TIMEOUT ×3** (message pump + input dispatch live) |
| SW-1609 | ALIVE_PUMP battery runs lost their diag artifacts at timeout-kill | runner kills with SIGTERM; no handler | sigaction(SIGTERM) -> mw_diag_finalize("terminated") -> _exit(143) | winobj64 battery artifacts now materialize (terminated(15), 37 events); pslist regression green |
| SW-1608 | 7zr crash mw32_api_gate+0x55 `add [rax+0x10],1`; idman/nppsetup died at 14–25 steps | PE32 slot array realloc left MwApi32Slot.diagp GARBAGE → diag aggregate write through a wild pointer (diagnostics corrupted the runtime — the exact failure mode the design forbids) | zero the growth region on every realloc; old_cap captured | **idman: FASTFAIL death → PASS_LAUNCH_RENDER rc=0 frames=1 (real message box!)**, nppsetup EXIT rc=0 |

## 4. Application scorecard (independent milestones)

| App | State | Detail |
|---|---|---|
| pslist64 | LOAD_COMPLETE | exit(0), 142 imports resolved, 0 unresolved, 8/8 modules SUCCESS |
| coreinfo64 | LOAD_COMPLETE | exit(0) |
| **idman (PE32)** | **GUI_RENDERED** | PASS_LAUNCH_RENDER, messagebox_1.bmp; SW-1598 milestone "installer GUI rendered" reached |
| winobj64 | ALIVE_PUMP (INITIALIZATION_COMPLETE) | pump + WM dispatch ×3, no crash; frames capture pending |
| nppsetup | INITIALIZATION_COMPLETE | exit(0) |
| autoruns64 | PARTIAL (LOAD_COMPLETE, GUI attempted) | 17 modules, CreateWindowExW+DialogBox family fired; winhttp.dll absent; rc=1 CLI-teardown |
| listdlls64 | CRASHED at 0x65fa (was 0x660a) | SW-1601/1602/1603 landed; SW-1604 pending |
| 7z installer (7zFM path) | SEH frontier 0x211b655 (mw32_i386_seh_call_handler+0x3b5) + oleacc/clbcatq FILE_NOT_FOUND | SW-1524 updated |
| driverview / autologon64 | unchanged frontiers (pump-EBP / DialogBox→compositor) | no regression |

## 5. Next execution frontier (ranked)

1. SW-1604: dump guest global 0x451C0 + SPI-buffer head at the ListDLLs 0x65fa crash (banked evidence).
2. WinObj64 frame capture (ALIVE_PUMP → first frame); then data-export decode.
3. Autoruns64 GUI: the DialogBoxParamW family (shares SW-1599's compositor work).
4. 7z installer SEH decode (0x211b655) → 7zFM extraction → 7zFM battery.
5. ~~diag finalize on SIGTERM~~ **DONE (SW-1609)**: SIGTERM handler finalizes; winobj battery verdict terminated(15), 37 events + 16 modules banked.
6. Registry: seed HKCU\Software\Sysinternals\<tool> sub-values WinObj/ListDLLs probe (registry_failures.txt lists them).

## 6. Honesty labels

IMPLEMENTED/TESTED: sections 2–3. OBSERVED: autoruns GUI calls, winobj pump.
PARTIAL: 7zFM (not yet extracted), autoruns GUI. BLOCKED: none.
PENDING: SW-1604, frame capture, SIGTERM finalize.
