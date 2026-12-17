# M149 — Continuation Report: contract restoration + the NT directory contract

**Commits:** `6e3e169` (branch `m149-sweep-port` — the M148-contract port to the SWEEP base, preserved) and `fd618c7` on origin/main (the NT directory trio + re-verification). Base lineage: origin/main restored to `2b726c9` = the M148 final.

## Phase 0 — lineage recovery (the defining event of this milestone)

The sandbox recycle handed a repo whose origin had been reset to the **SWEEP-030 lineage** (`242af84`): the M148 commits were gone (not even in the object store), the 55k-line M148 loader.c was replaced by the 26k-line SWEEP loader (no compositor, no M148 contracts), and the WinRAR/Everything/PuTTY M14x guest set was missing. Within the same session the origin moved AGAIN: a fetch brought back `2b726c9` (my full M148 line). Actions taken:

- `m149-sweep-port` branch preserves the contracts port (Bginfo64 EULA click verified end-to-end on that line: `dialog child id=1 clicked → WM_COMMAND → EndDialog(result=1) → 5 children retired`).
- Continued M149 on the restored M148 line; the M148 contracts re-verified there (nag-close chain intact, 5 frames).
- Lost guests documented: `artifacts/app3/winrar` was restored by the checkout; **Everything/procexp staging (`artifacts/sweep050/stage/`) is absent** — the M149 "Everything typed-DOC re-verification" is BLOCKED on the missing guest, not on engine code.

## M149 A — the NT directory contract (landed, wine-verified)

The wine-9.0 relay of WinRAR 7.12 (`/tmp/m149_relay.log`, 1.43M relay lines) settled the M148 open question **what feeds the file pane**: WinRAR enumerates by DIRECT NT calls — `RtlDosPathNameToNtPathName_U(L"C:\...") → NtOpenFile(FILE_LIST_DIRECTORY) → NtQueryDirectoryFile(FileBothDirectoryInformation) ×50` — with **zero** `FindFirstFileExW` calls. v1's engine had no NT path model (`NtOpenFile` answered `STATUS_OBJECT_NAME_NOT_FOUND`; the other two exports absent), so WinRAR's fill aborted before any traceable call — the empty file pane's proximate cause.

Landed in `fd618c7`:
- `RtlDosPathNameToNtPathName_U` builds the `\??\` NT form into the caller's `UNICODE_STRING` (wine dlls/ntdll/path.c).
- `NtOpenFile` parses `OBJECT_ATTRIBUTES`, strips the prefix, maps to the host via `w3_normalize_path`, stats, and mints a directory handle (new `MW_NTFD_BASE` namespace) carrying a `readdir` cursor.
- `NtQueryDirectoryFile` enumerates with the `FileMask` filter, honors `RestartScan`/`ReturnSingleEntry`, fills x64 layouts (FileName @ 64/68/118 for classes 1/2/3), per-entry stat timestamps (Unix→FILETIME via the 11644473600s epoch), 8-aligned `NextEntryOffset` chains, `STATUS_NO_MORE_FILES` at exhaustion.

**Remaining (M150):** WinRAR's fill *trigger* still diverges — the app never calls the NT path under MiniWin (wine fills from the CWD; the MiniWin run never enumerates). The trio is now available; the decision-path comparison (relay vs trace, step-by-step around the fill branch) is the next instrument.

## PuTTY sizing (M150, evidence collected)

`GetTextMetricsA` answers 8×8 (the engine's fixed metrics); PuTTY computes its config window from the dialog font metrics → `CreateWindowExA(100x100)` with its Open button outside. Wine's GUI font is ~16 px → roughly twice the height. Fixing needs a corpus-focused metrics run (the 8×8 answer was a deliberate SWEEP-013 choice) — queued for M150, not patched blind.

## Regression and governance

- G1 12/12 pinned three times this milestone (SWEEP-port line, restored line, NT trio).
- The M148 contract probes re-verified on the restored line (nag-close chain, 5 frames).
- `2b726c9..fd618c7 main -> main` — pushed cleanly once the origin reconcile settled.

## M150 priorities

1. WinRAR fill-trigger comparison (relay vs trace around the enumeration decision).
2. Restore the Everything/procexp staging + re-run the typed-DOC and virtual-list probes.
3. The GUI-font metrics plane (PuTTY's 100x100).
4. The INITMENUPOPUP lazy-populate gate + menu cascading (carried from M148).
