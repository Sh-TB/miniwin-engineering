# M157 Final Report — Cross-Application Compatibility Breakthrough & Knowledge Transfer

Campaign run 2026-12-19 in `workspace/miniwin-engineering` from HEAD `ca590cb` (M156). Phase-0 manifest: `docs/M157_ENVIRONMENT_MANIFEST.md` (every line command-verified). The ten required answers:

## 1. Which applications could Wine 12 execute that MiniWin could not?

37 apps had three-runtime rows at snapshot (40 at last matrix regen; the background differential was still appending). Standouts where wine12 renders a full UI and MiniWin did less: **wine12's own regedit.exe** (wine12: native; MiniWin before M157: Signal 11 RIP=0, zero windows), Autoruns (wine12 full UI + real entries; MiniWin shell, `lv=0`), WinRAR/Notepad++ full UI vs MiniWin partials, Procexp/TCPView full lists vs MiniWin shells. Full per-app states: `docs/M157_APPLICATION_MATRIX.md`.

## 2. What were the actual root causes (MiniWin side)?

All trace-proven, all wine-source-anchored (details + diffs in commit 5ccd0c0):
1. `IMAGE_DELAYLOAD_DESCRIPTOR` layout shifted one DWORD (missing leading `grAttrs`) — every delay resolution read garbage (KE-07).
2. A self-invented `idx < 0` bail in delay-load resolution — mingw stubs legitimately pass negative offsets (`addr − pIAT = −11` runtime-proven); wine has no such check (KE-07c).
3. `IMAGE_IMPORT_BY_NAME` name offset skipped 4 bytes instead of the 2-byte hint (KE-07d).
4. `shlwapi!SHDeleteKeyW/SHCopyKeyW` missing (the M156-named unresolved pair) (KE-07e).
5. CW_USEDEFAULT on WS_CHILD treated as a real size instead of 0 (wine `fix_cs_coordinates`) (KE-08b).
6. Child `GetClientRect` answered parent-surface coords instead of window-relative — wine regedit's layout math computed `748 − 768 = −20` (KE-08a).
7. No SysTreeView32 painter over the existing SW-978 node model (KE-08c); ASCII-masked ListView/header titles (KE-09); no child-click/WM_NOTIFY path (KE-10).

## 3. Which techniques were learned from external projects?

Wine 12.0-rc2 sources (local tree `workspace/wine-src/wine-12.0-rc2`): loader (`LdrResolveDelayLoadedAPI`, win32u `fix_cs_coordinates`, GetClientRect semantics), shlwapi (`SHDeleteKeyW/SHCopyKeyW`), comctl32 (TREEVIEW_DrawItem, TVIS_EXPANDED), commctrl.h (real `TVN_SELCHANGEDW = TVN_FIRST−51`, `TVM_INSERTITEMW = TV_FIRST+50`, `TVM_GETITEMW = TV_FIRST+62`), and wine's own regedit sources (`framewnd.c`, `childwnd.c`, `treeview.c`) as the executable behavioral spec.

## 4. Which techniques were successfully transferred into MiniWin?

Seven transfers landed and runtime-verified (KE-07, KE-07c, KE-07d, KE-07e, KE-08a, KE-08b, KE-08c + KE-09/KE-10), plus the operational KE-10b (per-prefix wineserver shutdown). Each: smallest correct change, G1 regression-gated, trace + inspected-screenshot evidence.

## 5. How many applications improved?

- **w12_regedit.exe: CRASHED → UI_RENDERED + interactive selection/expansion** (the campaign's verified breakthrough).
- 22 apps UI_RENDERED on MiniWin at snapshot (20 before the KE-08 reruns; the key-app after-pass confirms notepad/winemine/autoruns/rammap alive with frames on the final binary).
- Regressions found and fixed during the campaign: 3 (all self-caught; documented in the blocker register).

## 6. Which applications now work completely?

Honest answer: none reach full FUNCTIONAL classification this campaign (regedit renders its real UI but the value-list refresh is still PARTIAL — blocker B-1). The engine's previously-correct guests stayed correct: G1 12/12 three times, autoruns/notepad/rammap zero-crash after-pass.

## 7. Which remain partially functional?

regedit (value pane — B-1), autoruns/notepadpp/procexp-class (shell UI, no data fill — KE-05/B-4), RAMMap (verdict box — B-5), cports/driverview (KE-11 crashes — B-2/B-3).

## 8. Which blockers remain?

B-1..B-8 with exact next actions: `docs/M157_BLOCKER_REGISTER.md`. Headlines: the regedit silent handler-return (B-1), cports child-handle-as-pointer crash reproduced on the final binary (B-2), the KE-05 child-re-entrancy family (B-4), GitHub REST auth 401 (B-8).

## 9. Measurable improvement over M156?

- M156's KE-06 blocker list: regedit "Signal 11 RIP=0 recurs at the next unresolved import" — **resolved** (the two named imports + the whole delay-load ladder + layout fix).
- M156's wine12-builtin family (notepad ✓ / regedit ❌ / winecfg ❌ / cmd ❌): regedit moved ❌→⚠-with-real-UI (2 of 4 builtins now run: notepad, regedit; winemine renders 90 frames too); winecfg exits rc=0 (changed, still no UI); cmd unchanged (console = optional module decision).
- Corpus: M156 had a 13-guest census + 10-guest matrix; M157 ran a 49-app three-runtime differential (40 apps × 3 runtimes done at snapshot; shortfall vs 49 stated, not papered over — the tail was still executing at push time).

## 10. Next highest-impact engineering task?

**Close B-1 (regedit value-refresh) then generalize KE-10 into the full child-notification family (LVN_/TB_/WM_DRAWITEM) targeting the M155 proof metric (`WinRAR LVM_INSERTITEM>0` from the app itself)** — that single mechanism gates the KE-05 class (Autoruns/Procmon/ProduKey/WinRAR), i.e. the largest remaining UI-rendered-vs-blocked cluster in the matrix.

## Deliverables

`docs/M157_ENVIRONMENT_MANIFEST.md`, `docs/m157_inventory.tsv` (49 apps), `docs/m157_diff_results.tsv`, `docs/M157_APPLICATION_MATRIX.md`, `docs/M157_KNOWLEDGE_DATABASE.md`, `docs/M157_BEFORE_AFTER_EVIDENCE.md`, `docs/M157_BLOCKER_REGISTER.md`, `docs/M157_ISSUE_UPDATES.md` (preserved, not published — API 401), `scripts/m157_*` (harness + generators), `evidence/m157/` (100+ per-runtime screenshots incl. inspected regedit after-shots + after-pass set), G1 pins `evidence/master/g1/{20261219_160050,20261219_164813,20261219_171634}`.
