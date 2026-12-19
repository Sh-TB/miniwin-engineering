# M157 — Blocker Register

Live blockers with their exact technical form, evidence, and the next concrete action. Statuses follow the KE DB vocabulary.

| # | Blocker | Evidence | Why it blocks | Next action |
|---|---|---|---|---|
| B-1 | regedit value-list refresh silently returns after TVN_SELCHANGEDW | run16 trace: `[M157] tree click row=6 -> sel=0x70007 TVN_SELCHANGEDW -> parent 0x30001 proc=0x140002970 id=2002 -> 0` with NO SendMessageW side effects; disasm `0x30a0: cmp r8,0x7d2 → je 0x3170` proves the guard passes and the tree-notify branch is entered | `RefreshListView` never enumerates (`RegEnumValueW` count = 0), so the right pane stays empty on selection | single-step the inlined `treeview_notify` at RVA 0x3170 with the code value verified in-guest; suspect a second inner guard (e.g. `g_pChildWnd->nFocusPanel` path or an unhandled sub-structure field read) |
| B-2 | cports.exe crash: child-handle `0x60004` dereferenced as a pointer after `OpenProcess(pid=34)` | `/tmp/m157_mw_cports.log`: `Signal 11` si_addr=0x60004, RAX=0, crash RIP inside the engine (old binary; re-run on final build first) | guest treats an engine child HWND like a function/object pointer — the M155 WM_USER-band/child-re-entrancy class | re-run on the final binary; if it reproduces, trace the exact API that returned the child handle and what the app stored in it (GetWindowLongPtr subclass channel?) |
| B-3 | driverview.exe crash (engine-region RIP) | `/tmp/m157_mw_driverview.log` (old-binary RIP 0x210ef48 — addresses shifted after rebuild) | unknown until re-run | re-run on final binary; resolve RIP against the current map |
| B-4 | KE-05 class unchanged: Autoruns/Procmon/WinRAR/ProduKey app-internal pre-UI divergence | M154 differential + M157 differential rows (autoruns64: MiniWin UI shell with `lv=0` census, wine12 full UI) | the deciding gap is child-window re-entrancy (M155 conclusion); KE-10 landed the mechanism but the Sysinternals-class apps gate on app-internal state machines with zero API surface | extend KE-10: deliver the full notification family (LVN_, TB_, WM_DRAWITEM) to app procs and prove with the M155 metric (`WinRAR LVM_INSERTITEM>0 from the app itself`) |
| B-5 | RAMMap verdict box persists | M154 KE-04; M157 differential row rammap64 MiniWin PARTIAL (probe chain fixed, verdict unchanged) | tamper-protected import names (verified M154) | unchanged decision: BLOCKED at API level |
| B-6 | menu band partial glyph coverage | wine12 regedit menu band shows some `?` glyphs (inspected) | KE-02/09 cover captions/labels/headers; the band accelerator path has an unmapped Unicode range | map the remaining range through the FT fallback in the band measure/draw loops |
| B-7 | XP games + puzzles seeds | fetch BLOCKED (SEED-mode; upstream puzzles SHA mismatch) | license-restricted binaries cannot be downloaded | only relevant if a seed dir is provided; corpus excludes them |
| B-8 | GitHub REST API auth | `repos/Sh-TB/miniwin-engineering/issues` → 401 Bad credentials (curl, verified this session); gh CLI absent | issue updates cannot be published from this sandbox | updates preserved verbatim in M157_ISSUE_UPDATES.md; push via git works (verified) |

## Regressions found and fixed this campaign (for the record)

1. TVM_EXPAND hItem-in-LPARAM dereference (SIGSEGV@0x70001) — caught by the rerun discipline, fixed same session.
2. Stale-binary false result during the fork-EAGAIN chaos — caught by rerun; led to the separate `minwin_loader_m157` build discipline.
3. wineserver/winedevice process leak exhausting the process table at differential app #12 — fixed with per-prefix `-k` + straggler reaping (KE-10b).
