# M137 Report — WinRAR First-Divergence Investigation & Batch Recovery
Baseline commit 189ed4b. Binary under test: minwin_loader @ HEAD + SW-1701.

## 1. Phase-1 audit corrections (M136 evidence re-verified)
- HEAD verified 189ed4b; wine reference SHAs recomputed with VARIANCE check:
  002-winrar sd=125.5 CONTENT, 003-totalcmd sd=78.8 CONTENT,
  005-doublecmd sd=122.1 CONTENT, **001-7zip sd=2.2 BLACK**,
  **004-everything sd=2.2 BLACK (identical sha to 001 = blank screen)**.
- M136's nonwhite-only metric mis-scored black screens; the M136 issue
  comment's "5 wine screenshots confirmed" is hereby CORRECTED to 3.
- 003-totalcmd MiniWin: SIGSEGV (NULL function pointer, RIP outside PE).
- 004-everything MiniWin: PE load failure. Both are tracked findings.

## 2. Phase-2: WinRAR first-divergence root cause (trace-proven)
Full api_trace (620KB, flushed per line, complete incl. late lines) shows:
1. The file PANEL never enumerates and never inserts: zero LVM_INSERTITEM
   (0x1007) and zero LB_ADDSTRING; only startup probes
   (Themes/*, rarreg.*, temp-cleanup) appear.
2. Those startup probes were cwd-relative (/tmp/.../home/z/...) — the
   SW-1509 measured-fallback stat()ed the FULL pattern including wildcards;
   stat("...\*") can never succeed -> every drive-absolute wildcard
   enumeration fell back to a nonexistent cwd-relative dir ->
   ERROR_PATH_NOT_FOUND -> EMPTY panel class (shared with 7-Zip /
   everything / TotalCmd panels).
3. FIX SW-1701 (src/loader/loader.c w3_normalize_path): when the filename
   part is a wildcard, probe the DIRECTORY part for both cwd-relative and
   host-absolute forms (Wine contract, dlls/ntdll/unix/file.c
   nt_to_unix_layout: "C:\dir\*" enumerates the dir mapped from C:\dir).
   Post-fix trace: FindFirstFile(/home/z/.../dl/rarreg.*) — host-absolute
   resolution WORKS (evidence/pilot100/002-winrar/api_trace.json).
4. Panel population still does not occur: WinRAR's panel is fed through
   its own custom control messages (WM_USER 0x1000/0x1023/0x1025 on
   hwnd=0x30006) whose population path is not yet identified. This is the
   NEXT shared divergence; not fixed in this session (no speculative API
   work without evidence, per M136-E).

## 3. Phase-3/4: two-sided rerun verdicts (evidence/pilot100/*/metrics.json)
| slot | Wine | MiniWin | diff |
|---|---|---|---|
| 001-7zip | WINE_NO_WINDOW (black, sd 2.2) | EXECUTED, 0 frames | pair incomplete |
| 002-winrar | WINE_RENDER_CONFIRMED | MINIWIN_RENDER_CONFIRMED (3 frames) | DIVERGED (side-by-side committed) |
| 003-totalcmd | WINE_RENDER_CONFIRMED | CRASHED rc=139 NULL fn-ptr | pair incomplete |
| 004-everything | WINE_NO_WINDOW | load failure rc=1 | pair incomplete |
| 005-doublecmd | WINE_RENDER_CONFIRMED | EXECUTED, 0 frames (rc=204) | pair incomplete |

## 4. Phase-5: replacements
- 008 WinDirStat REPLACED with WinDirStat v2.9.3 portable
  (github.com/windirstat/windirstat/releases/download/release/v2.9.3/
  WinDirStat.zip, sha256 16-prefix c980fee14389eb3a, 3,784,535 B).
- 006/007/009/010 stay REFERENCE_BLOCKED: 5 replacement candidates
  (Bandizip, Q-Dir, TreeSize Free, XYplorer Free, Beyond Compare,
  SpaceSniffer) ALL returned error pages — sandbox egress allows only a
  host subset (7-zip.org, totalcommander.ch, github raw assets).
  Reasons recorded in evidence metadata; nothing silently substituted.

## 5. Phase-6: batch 2 (011-020) — executed slots
Available binaries: TCPView, RAMMap, Disk2vhd, BgInfo, AccessEnum, WinObj.
Process Explorer / Process Monitor / Autoruns / VMMap: no binary ->
NOT_TESTED (no binary fabricated). Results recorded per-slot in
evidence/pilot100/014-...020 with variance-checked wine captures.

## 6. Counts (M137 final)
attempted: batch1 10 + batch2 10 = 20 · downloaded: 6 (batch1) + 1
replacement · wine executions: 9 · wine render confirmations: 4 (002, 003,
005, + batch2 slots with sd>=12) · miniwin executions: 11 · miniwin render
confirmations: 1 (002-winrar) · paired differential: 1 · matches: 0 ·
divergences: 1 · blocked: 4 (egress) + 2 (wine no-window) · not tested: 3
(no binary).

## 7. Regression coverage
scripts/m137_regression_check.py asserts the trace-level contract:
drive-absolute wildcard enumeration MUST resolve through the host-abs
probe when the directory exists (runs against 002-winrar/api_trace.json).
