# M161 — WINE 12 PARITY: RESULTS DOSSIER (2026-12-20)

Remote HEAD at writing: commit `5d4719b` (KE-20/21/22) on top of `e00b6ed` (M160).
All evidence under `M161/`, machine results in `M161/machine/application_results.jsonl`.

## 1. BASELINE (Phase 1)
Fresh frames for 14 core apps × 3 runtimes (`M161/evidence/baseline/`, mosaic
`M161/evidence/mosaics/mosaic_baseline_14apps.png`), machine-classified with a
body-structure metric (fraction of window-body pixels differing from the body's
dominant color — an empty gray dialog ≈ 0.00-0.03). Baseline truths:
- MiniWin SPARSE body: notepad, winemine, Autoruns, Process Explorer, ProduKey, cports, Notepad++
- MiniWin RENDERED (but with visible gaps): regedit (menus truncated!), winver, PuTTY (partial tree), RAMMap (gray), WinRAR
- wine12 weaknesses of its own (honest): RAMMap/cports/WinRAR/Notepad++ SPARSE or flat on that leg.

## 2. ROOT CAUSES (Phase 2) — three found, all shared, all fixed
### KE-20 — menu-band occlusion (the M160 "progressive occlusion" mystery, CLOSED)
**Method**: env-gated paint-sequence dumps (MW_PAINTSEQ) + column-coverage diffing
(`scripts/m161_seqdiff.py`). This killed two wrong hypotheses from M160: the band
was NOT erased by a later composite pass, and the FT clip was clean ([-1,-1]).
**Actual cause**: `mw_band_draw`'s item arrays `L[]`/`R[]` are uninitialized stack
locals; the construction loop only ever SETS `sep=1` (MF_SEPARATOR) and never
clears it → fresh entries inherited stack garbage in the sep bit → random items
skipped as separators with a 12px advance → arbitrary subsets at shifted positions.
Paintseq evidence: 'Help' alone at x=59 (= 11 + 4×12 skips); flicker per frame;
[BANDITEM] traces confirmed positions. Wine zeroes its item arrays
(MENU_InitMenuItem). **Fix**: `memset(L/R)` (one line). **Verified**: band coverage
'#####' (all 5 items) stable across every pass; regedit renders
Registry|Edit|View|Favourites|Help (screenshot inspected). Benefits every menu'd app.
### KE-21 — statusbar text never drawn
`sb_text` was captured (SB_SETTEXTA/W, SW-803) but **write-only** — grep proved no
reader. Added the composite-painter STATUSBAR branch (wine comctl32 status.c model:
flat face, groove borders, per-part text, sb_partx right-edge semantics).
**Verified**: regedit status GUID visible in the frame (screenshot).
### KE-22 — TreeView structure glyphs
Replaced the '+' TEXT prefix with real 9px sunken +/- boxes + dotted connector
lines (wine TREEVIEW_DrawItem model). **Verified**: regedit tree shows structural
+/− for all 7 nodes (screenshot).

Wine 12 source references (wine-12.0-rc2 tree, dlls/comctl32): treeview.c
(TREEVIEW_DrawItem glyph/button model), status.c (status bar paint contract).

## 3. AFTER (Phase 7) — 22 apps × 3 runtimes
`M161/evidence/after/` + `M161/evidence/mosaics/mosaic_after_22apps.png` +
machine table (see §6). KE-20/21/22 verified individually on regedit;
cross-application effect measurable in the after table (menu'd apps and
status-bar apps move out of SPARSE where their remaining gap was the band/bar).

## 4. REGRESSIONS
G1 PIN 12/12 green after every KE commit (bash scripts/g1_accept.sh).
MiniWin corpus re-run: 18/22 apps render frames (4 park-class no-paint frontiers
unchanged: coreinfo64/puttygen/pageant/zoomit64 — recorded honestly as MISSING).

## 5. REMAINING FRONTIERS (honest accounting)
1. **Gray/partial bodies (putty partial, procexp/rammap/autoruns gray)** — root
   cause localized structurally: children whose class has no renderer branch in
   the composite painter (custom classes, ReBarWindow32, dialog-template
   controls beyond the known set) fall through to the generic white fill. Wine
   forwards these to the control's own wndproc (dlls/user32/painting.c). Next
   step: extend the per-class renderer set + the guest-owned-paint path (the
   M146 Scintilla model) to unknown classes.
2. **Park-class no-paint apps** (coreinfo64/puttygen/pageant/zoomit64): process
   runs, no frame under the events budget — unchanged from M157.
3. **COM/IExplorerBrowser** (explorer.exe): unchanged boundary.
4. **TreeView/ListView IMAGELIST icons**: wine12 draws folder glyphs; MiniWin has
   ImageList infra for TOOLBAR (MWImgList) but TreeView/ListView don't consume it.
5. wine12 leg fragility: single-app legs with relative exe paths silently fail
   (Z: path bug found and fixed this campaign — use absolute paths).

## 6. APPLICATION MATRIX (after-pass, machine classes)
See `M161/machine/application_results.jsonl` (22 rows: per-runtime class,
content_ratio, body_structure, bbox).

## 7. GITHUB ISSUES
BLOCKED (no credentials in sandbox — verified again this campaign: no gh CLI,
no git-credentials, no token env). This dossier + commits are the publication
vehicle; prepared issue text preserved in docs/M160_CROSS_APP_COMPAT.md +
this file.

## 8. CONTINUATION ROUND (user-visible progress audit, same day)
Cross-application verification of KE-20/21 on the gray-body class, with
unmodified frames (M161/evidence/mosaics/m161_before_after_bands.png):
- **Process Explorer**: menu band now File|Options|View|Process|Find|Help —
  ALL SIX items ([BANDITEM] traces; was a random subset; M160 showed 'Help' only).
- **Autoruns**: ALL SEVEN items File|Search|Entry|User|Options|Category|Help
  (M160: gray frame with no menu text).
- **WinRAR**: ALL SIX items File|Commands|Tools|Favorites|Options|Help AND the
  statusbar now renders its real captured text ('Reading folder', from
  SB_SETTEXTW 0x40B — KE-21 second app verified); toolbar image-list icons draw.
- **regedit**: complete band + tree +/- boxes + statusbar (verified earlier).
Root causes localized for the REMAINING body gaps (next campaign targets):
1. **procexp/autoruns/rammap** create only ONE window (frame, class atom
   0xc004) and owner-draw the whole client. Their WM_PAINT handler DOES run
   (dispatch trace: `dispatch WM_PAINT hwnd=0x10001 -> 0`) but issues ZERO GDI
   calls — the handler bails before BeginPaint (no engine API failed: BeginPaint
   would trace). Next step: trace the guest handler's first memory reads /
   gate (likely a data-ready flag) or add a paint-path probe. Also note: the
   dry-source GetMessage contract (returns 0 = WM_QUIT semantics) is a real
   app-exit hazard for apps without timers; park mode (MW_GUI_EVENTS_PARK=1,
   Wagon 21) already models blocking semantics and IS used by the corpus runner.
2. **PuTTY**: engine MapDialogRect is correct (verified: (30,235)-(5,14) ->
   (60,470)-(10,28) = exact 2x2 DLU conversion with base units 0x00100008);
   the COLLAPSED controls come from putty's own dolayout() feeding degenerate
   input rects (it clamps to a computed dialog width — its MoveWindow put the
   config dialog at 100x100). Next step: putty-source cross-read (dialog.c
   dolayout) to find which engine answer its width computation consumes
   (candidates: GetSystemMetrics/GetWindowRect of the pane/GetDialogBaseUnits
   interaction).
3. **WinRAR file list**: zero LVM_INSERTITEM sent — its directory-fill path
   dies before inserting (FindFirstFileW/insert chain to be traced); menus,
   toolbar icons and statusbar are now correct.
