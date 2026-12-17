# M145 — Visual Quality Recovery Report

**Commits:** `7527b9b` (typography wave), `9f30940` (band fix + batch-4) — both on remote main, G1 green after each wave (12/12, pins `20261217_152047`, `_153248`, `_153608`, `_155249`).

## 1. Phase 0 — Recovery & independent verification

- HEAD verified `ec4d38f` = origin/main; M144 commits `32847d6`/`ec4d38f` confirmed remote. Issue #48 last comment = M144 report; #54 open.
- Wine 9.0 + **wine-mono 9.4.0** properly installed this session (`share/wine/mono` + msiexec under Xvfb — the M144 msiexec attempt had silently failed on path resolution; `drive_c/windows/mono/mono-2.0` now exists).
- Loader builds clean; **G1 12/12 pinned four times** during M145.
- Full evidence inventory: all M144 PNGs/logs located; re-audit composites built with SHA-256 index (`evidence/m145/reaudit/index.json`).

## 2. M144 visual re-audit (independent, full-resolution) — verdicts RECLASSIFIED

| App | M144 label | M145 verdict (full-res inspection) | Evidence |
|---|---|---|---|
| Everything 1.4.1.1028 | PARTIAL | **VISUAL_PARTIAL** — menu+search render, but NO column headers, NO statusbar (children at y=0 collision) | reaudit/everything_wine_vs_miniwin.png |
| ProduKey | CONFIRMED | **VISUAL_PARTIAL** — headers+table chrome only; ZERO data rows where Wine shows the Windows 10 Pro row | reaudit/produkey_wine_vs_miniwin.png |
| TCPView 3.11 | PARTIAL | **VISUAL_PARTIAL** — window+menu only; note: Wine 9.0 itself crashes this app (its reference is a crash dialog) | reaudit/tcpview_wine_vs_miniwin.png |
| Notepad++ 8.9.8.1 | PARTIAL | **VISUAL_PARTIAL** — menu bar + tab stubs; Scintilla edit surface missing; duplicated blue strip (LD-2, since fixed) | reaudit/npp_wine_vs_miniwin.png |

**No M144 verdict survives promotion to VISUAL_CONFIRMED.** The typography defects visible in every composite made the earlier labels inflated; they are corrected here.

## 3. Visual defect inventory (7 defects, evidence/sha-indexed)

`evidence/m145/VISUAL_DEFECT_INVENTORY.json` — highlights:

- **TD-1 typography BLOCKER — FIXED (`7527b9b`).** One-sign glyph baseline bug in `mw_ft_text_utf8`: blend anchor was `pen_y = y - asc` + `pen_y + bitmap_top` (double sign error). Every glyph was displaced vertically by its own height-above-baseline → mixed "Every-thi-ng" baselines, menu letters split/missing ("Fi e", "Searc h", "bookmar ks", "Connect_on"), scattered caption dots — ONE bug explained ALL of it. Fix: `baseline = y + asc`, blend at `baseline - bitmap_top` (wine win32u/text.c contract; `mw_ft_text_at` already modeled it — its header output was the clean control). Verified at 4× zoom across 4 apps: complete words, consistent baselines. **This is the highest-impact visual fix of the mission so far** — it repairs typography for every guest text drawn through the guest-font path.
- **LD-2 layout MAJOR — FIXED (`9f30940`).** Wagon-22 NC band re-render drew at surface y=23 (assumed g_surf contains the caption — it does not), duplicating the menu row 23px below the real band (npp's empty accent-blue strip). Fix: by=0. npp now shows ONE clean menu row; produkey regression clean; G1 12/12.
- Remaining (documented, not fixed): LD-1 Everything column-headers/statusbar layout (CRITICAL), FD-1 ProduKey zero rows (CRITICAL), FD-2 npp Scintilla surface (CRITICAL, issue #54 frontier), RD-1 Everything search-EDIT chrome (MAJOR), XD-1 wine-crash note on tcpview (environmental).

## 4. WS-C — batch-4 corpus expansion (18 slots executed, vision-audited)

19 slots defined; 127-far-x64 = BLOCKED (no 7z tool on host — honest). 18 exes run through Wine 9.0, per-slot Xvfb, full-res PNG + wine.log + z-ai vision verdict:

- **12 CONFIRMED**: notepad2mod, BrowserDownloadsView, DriverView, InstalledAppView, GDIView, FileTypesMan, NetworkOpenedFiles, USBDeview, ProcessActivityView, SpecialFoldersView, MPC-HC 1.7.13 x64, ProduKey 1.98
- **2 PARTIAL**: WifiInfoView, OutlookAddressBookView
- **5 FAILED (honest)**: qBittorrent setup + Rainmeter setup (installers — desktop only), SubtitleEdit (console CLI by design), KeePassXC (exe pick took the wrong-arch binary — next-batch fix), (Far = BLOCKED above)

**Corpus manifest now 123 rows: 34 CONFIRMED / 6 PARTIAL / 17 FAILED / 1 BLOCKED / 65 PENDING** (was 22 CONFIRMED at M143). Contact sheet: `evidence/m145/batch4_contact_sheet.png`; machine records: `evidence/m145/batch4_results.jsonl`.

## 5. WS-D — issue #54 frontiers

- **ATL OnCreate children (tcpview): diagnosed to guest-internal state.** Evidence chain: (1) thunk installed by the guest itself (`SetWindowLongPtrW(0x10001,-4,thunk_code)`); (2) instrumented dispatch proves the engine routes every pump message to the thunk; (3) wine-9.0 `dlls/atlthunk/atlthunk.c` fetched — contract is "thunk replaces the first argument and jumps to proc" — our emitted `mov rcx,this; mov rax,proc; jmp rax` matches exactly; (4) disassembly of the guest's member proc (RVA 0xfe60) proves it reads `rcx`=object, `edx`=message — `ProcessWindowMessage(this, msg, …)`. The ABI is correct; the member proc runs but makes zero API calls — the gate is inside the guest's message-map/object state (likely m_hWnd/GWLP_USERDATA wiring that ATL normally sets during WM_NCCREATE, which the static StartWindowProc consumed with lpCreateParams=NULL). **Documented as PARTIAL frontier with full evidence** (3+ distinct diagnostics). Note: MiniWin's tcpview result (window+menu) **exceeds wine 9.0's own** (crash dialog).
- Scintilla (FD-2) and Everything layout (LD-1): reproduced, inventoried, next-milestone targets.

## 6. WS-H — resource measurements (minimal-runtime law)

| | MiniWin | Wine 9.0 (same app) |
|---|---|---|
| Runtime on disk | 5.5 MB loader (+ system libs: libc/libm/sqlite3/png16/**freetype**) | 622 MB install |
| RSS during GUI run | ~1 MB (early-run sample; single process) | ~110 MB (all wine processes summed) |
| Wine dependency | **none** (architectural law holds) | is Wine |

Per-app plugin/profile accounting: the dispatch-table export registry is already module-keyed (`ENTRY("atlthunk.dll", …)`), i.e. subsystems resolve on demand — no broad subsystem was imported wholesale in M145; the three fixes are small, app-driven contracts.

## 7. Scorecard (acceptance gates)

1. Phase 0 verified ✅ 2. M144 screenshots re-audited ✅ 3. Defect inventory exists ✅ 4. Typography investigated with real reproductions ✅ 5. High-severity visual defect fixed + visually verified ✅ (TD-1 BLOCKER + LD-2 MAJOR) 6. Batch-4 attempted & accounted ✅ (19 slots) 7. Real Wine evidence preserved ✅ 8. #54 frontier investigated & documented ✅ (ATL) 9. G1 green ✅ (×4 pins) 10. App-specific visual regression evidence ✅ 11. Profiles evidence-based ✅ (trace-driven) 12. No unnecessary global subsystem ✅ 13. Resource measurements recorded ✅ 14. Issues + remote main updated ✅ 15. No false visual labels ✅ (all 4 M144 apps downgraded honestly)

## 8. Final questions answered

1. **Did M145 materially improve visual quality?** Yes — two root-cause fixes (glyph baseline sign, duplicated band) changed every menu'd app from visibly broken text to clean typography; verified at 4× zoom, not just screenshot counts.
2. **Are fonts readable and properly laid out?** Yes for captions, menu bands, headers, button labels (all FreeType-rendered through the fixed path). Line spacing inside the 20px band is correct; remaining polish: menu-item spacing vs Wine (Wine ~8.5px font vs our 13px), statusbar/header layout (LD-1).
3. **Which applications are genuinely usable?** At reference level: none yet reach full Wine usability — content data (list rows, editor surface) is the remaining frontier. Chrome-level: everything/produkey/npp show correct menus+headers.
4. **What is still primitive?** Everything's headers/statusbar (LD-1), Scintilla (FD-2), ProduKey rows (FD-1), TCPView children (ATL frontier).
5. **Minimal architecture preserved?** Yes — three small fixes + one 4-export subsystem (atlthunk); no Wine-subsystem imports; measurements recorded.
6. **Footprint?** Loader 5.5MB / ~1MB RSS sample vs Wine 622MB / ~110MB.
7. **Fixes improving multiple apps?** TD-1 (ALL guest text), LD-2 (ALL menu'd windows) — both regression-gated, zero G1 failures.

## 9. Next mission (M146) — exact targets

1. **LD-1/FD-1**: implement the guest WM_SIZE relayout model (children rects from the app's layout math instead of raw SetWindowPos storage) → Everything headers/statusbar; seed ProduKey's registry rows.
2. **FD-2**: Scintilla WM_PAINT path (npp edit surface + gutter + caret).
3. **ATL m_hWnd wiring**: give the SW-1380 WM_NCCREATE path a real lpCreateParams channel for apps that pass NULL (guests that wire `this` via the AtlThunk handle), then re-test tcpview children.
4. Batch-5: fix the KeePassXC exe-pick heuristic, add Far 7z tooling, +15 slots.
