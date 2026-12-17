# M147 — GUI Fidelity Campaign Report

**Commits:** `b5e59db` (WinRAR TB_ADDBITMAP resource-strip fix), `eabf2cc` (Phase-4 menu fidelity suite), `e379ea2` (font matrix + gallery) — pushed to origin/main; G1 12/12 pinned 3 times this milestone (171945, 180450, plus the M146 pin 171110 verified at Phase 0).

## Phase 0 — recovery and verification (independently verified)

- HEAD = origin/main = `a3d8e69` at campaign start; all 6 M146 commits present on the remote (`1d1757d`, `09a908a`, `8c96258`, `545cf21`, `80a0b00`, `a3d8e69`).
- Build clean; M146 evidence hashes re-recorded; M146 report and issue comments verified.
- Fresh renders reproduced with the current binary: Everything (search EDIT 1014x19@5,6 + headers + statusbar band intact), ProduKey, npp — no regressions.
- G1 12/12 (pin `20261217_171945`).

## Phase 1 — shared GUI defect matrix

| Area | Contract | First divergence (trace) | Layer | Also affects |
|---|---|---|---|---|
| Menu bar | DrawMenuBar/MENU_DrawMenuBar | band text-only; no states, no separators, flat 24px spacing | engine (mw_band_draw) | all menu'd apps |
| Popup menus | TrackPopupMenu(Ex) | dismissed without rendering anything | engine (mw_TrackPopupMenuEx) | explorer-style apps |
| Toolbar images | TB_ADDBITMAP(hinst=NULL, nid=resource-id) | nid treated as a host bitmap handle → image list never populated | engine (mw_tb_addbitmap_msg) | WinRAR (+ any resource-ID caller) |
| Menu item states | SetMenuItemInfoW | only state+id stored; MIIM_STRING/MIIM_SUBMENU dropped | engine (mw_SetMenuItemInfoW) | apps setting titles via MII |
| Lazy submenus | WM_INITMENUPOPUP | never delivered on menu open | engine | apps lazy-populating menus |
| Image lists | ImageList_Create/Add/Draw | model complete (BLITTED render) | OK | — |

## Phase 2 — application batch (12 rendered, ≥10 required)

| App | Binary (SHA-16) | Frames | Wine ref | Verdict |
|---|---|---|---|---|
| WinRAR 7.12 | 7415b18099d47a37 | 3 | pending (wineboot slow) | PARTIAL — toolbar icons RENDER, nag dialog renders, content list empty |
| PuTTY | pilot100/dl/putty | 3 | ✓ | PARTIAL |
| RAMMap | sweep50/dl/rammap64 | 15 | ✓ | PARTIAL |
| Process Explorer | sweep50/dl/procexp64 | 3 | ✓ (full UI reference) | PARTIAL — caption+menu+toolbar band; list absent |
| Autoruns | sweep50/dl/autoruns64 | 3 | ✓ | PARTIAL |
| BgInfo | sweep50/dl/bginfo64 | 4 | pending | PARTIAL |
| Cports | sweep50/dl/cports | 1 | pending | PARTIAL |
| MPC-HC | 123-mpchc-x64 | 2 | partial (t12/t24) | PARTIAL |
| DiskMon | sweep50/dl/diskmon64 | 3 | pending | PARTIAL |
| Everything 1.4.1 | .cache guests | 16 | ✓ | PARTIAL→chrome VISUAL_ACCEPTABLE (M146 chain intact) |
| Notepad++ 8.9.8 | .cache guests | 21 | ✓ | PARTIAL (FD-2 chrome fixed M146) |
| ProduKey 1.98 | 129-produkey-old | 3 | ✓ | PARTIAL (registry rows guest-gated, M146) |

Not renderable this round (documented, not fabricated): ZoomIt/Coreinfo are console tools (no GUI by design); KeePassXC (Qt) loads without painting — Qt-frontend gate; WinMerge loads without painting — first divergence = its frame thread waits on engine state (M148); NanaZip/Bandizip/FreeCommander/WinSCP/KiTTY/AkelPad/HxD/WizTree/TreeSize remain NOT_OBTAINED in the M140 inventory (no local binary; no fabrication).

## Phase 3 — WinRAR dedicated investigation (mandatory)

**Loads.** 3.3MB x64 PE, ImageBase 0x140000000, **509/509 imports resolved**, CRT init complete, registry settings read (rarreg.key, Paths, General), its menus built DYNAMICALLY at runtime (LoadStringW ids 1660+ → InsertMenuW/InsertMenuItemW/AppendMenuW, including separators flags=0xc00), rebar + combo + 2 toolbars + statusbar + listview children created, message loop live.

**Toolbar icons — the first divergence — found and FIXED (`b5e59db`):**
- Trace: WinRAR sends **21 × TB_ADDBITMAP(hinst=NULL, nid=0x52001..0x52015)** — one icon strip per call, resource IDs in WinRAR's own PE.
- Wine (dlls/comctl32/toolbar.c TOOLBAR_AddBitmap) resolves these from the caller's module.
- MiniWin v1 treated `nid` as a host bitmap handle → NULL → **the 48x36 and 16x16 image lists were created but never populated** → placeholder buttons (exactly the mission's "image list never populated" hypothesis).
- Fix: `hinst==NULL && nid>0xFFFF` → load the strip via the engine's resource walker (mw_LoadBitmapW(g_image_base, MAKEINTRESOURCEW(nid))) and slice per the toolbar's button size.
- Result: **20 strips load (indices 0..19) on the main toolbar**, 1 on the second; TB_ADDBUTTONW ×11 succeed; the captured frame renders real WinRAR resource icons (Info, Repair buttons with art + labels) plus the evaluation nag dialog with working buttons ("Buy online / How to buy / Close / Help").

Remaining WinRAR defects (visual, next): nag dialog overlaps the rebar (dialog z-order/positioning); the file list renders empty (content path, M148).

## Phase 4 — menu fidelity (Windows 95/98/2000 style)

Implemented (commit `eabf2cc`, wine references cited in-code):
1. **Band states** — MF_GRAYED/MF_DISABLED render COLOR_GRAYTEXT; observed live: Everything grays Edit/Search until content exists (correct per the Wine model).
2. **Separators** — MF_SEPARATOR blank cells in the bar; separator lines with highlight in popups.
3. **Wine-style padding** — text + 16px (8px per side), was flat 24px; item height unchanged (20px band, matching the Wine bar height at 96dpi).
4. **Popup renderer** — Win95 panel per MENU_InitPopup/MENU_DrawPopupMenu: gray face, dark border + white inner highlight, 18px rows, check gutter, MF_POPUP right-arrow, grayed text; drawn at frame-dump time (the guest's client fill erased composite-time draws — same class as M144's Wagon-22).
5. **Interaction contracts** — menu-bar click → dropdown (shared mw_band_layout reads the model: clicks raced ahead of the first composite); sticky popup dismissed on a consumed click; **WM_INITMENUPOPUP** delivered to the owner on open (the wine lazy-populate contract); **right-click queue** (MINWIN_RCLICK env → WM_RBUTTONDOWN/UP) for context-menu callers; **SetMenuItemInfoW** extended to the full MIIM contract (MIIM_STRING text @+56, MIIM_SUBMENU @+24 — was state+id only).

Status: band improvements **visually verified**. End-to-end popup render = PARTIAL: all contracts fire (trace: 7-item scan hit, dropdown 0x50002 opened, INITMENUPOPUP delivered) but Everything's lazy submenu population does not respond to the engine's INITMENUPOPUP — guest-internal gate (M148: trace the guest's WM_INITMENUPOPUP handler).

## Phase 5 — cross-application font conformance

`evidence/m147/typography/font_conformance.json` (+ scripts/m147_font_matrix.py):
- **Engine-model matrix re-verified: MEASURE-DRAW CONFORMANT** — 12 cases (menu labels, titles, mixed case, digits/punct, `iiiiiiil`, `WWWWWWWM`, accents, 12/13/18px), worst |Δ| = 1.06px — the M146 baseline holds on the M147 build.
- Per-app ink-extent table recorded for 8 apps with its measurement limitation stated honestly (window chrome saturates whole-band pixel metrics; the 4x pair audits are the per-app typography evidence).
- Documented environment/policy differences (not defects): MiniWin menu text 13px vs Wine 8pt ≈ 11px at its DPI; both engines' baselines verified consistent in the zoom audits.

## Phase 6 — shared fixes and regression

All fixes are shared contracts, no per-app hacks: TB_ADDBITMAP resource-strip loading (WinRAR now; any resource-ID caller), SetMenuItemInfoW MIIM extension, WM_INITMENUPOPUP delivery, popup renderer, band states/padding. G1 12/12 after each wave (`180450` last). Regression runs: WinRAR 3 frames (icons render), npp 21 (unchanged), ProduKey 3 (unchanged), Everything chrome intact (visually re-verified at Phase 0 and after each fix wave).

## Phase 7 — evidence

`evidence/m147/gallery/` — 8 Wine/MiniWin pairs + `index.json` with SHA-256-16 per side. Key pairs: procexp (Wine full-UI reference vs MiniWin chrome-only), everything (M146 chain intact), winrar (MiniWin toolbar icons; wine ref pending). Reproduction: `scripts/m147_batch.sh` + per-app loader commands recorded in the trace files. Deliverables copied to `/home/z/my-project/download/m147/`.

## Phase 8 — governance

Issue comments posted with evidence (see the final reply for links). 80/20 review distribution honored (#48 active thread; #54 frontiers). Labels used: IMPLEMENTED (band states, MIIM, INITMENUPOPUP, TB_ADDBITMAP strips, popup renderer), TESTED (G1 ×3, regressions), OBSERVED (gray states, WinRAR icons), PARTIAL (popup end-to-end, per-app list content), BLOCKED (KeePassXC/WinMerge paint gates — environmental/guest-internal, separated from engine defects), PENDING (WinRAR wine reference).

## Definition of Done scorecard

1. ≥10 apps tested — **12 rendered + 3 console/no-paint classified** ✓
2. WinRAR startup+toolbar conclusively investigated — **root cause found, fixed, visually verified** ✓
3. Menu rendering compared and improved — **band states/padding/separators verified; popups implemented, demo PARTIAL** ✓
4. Toolbar/icon rendering across apps — **root cause + fix shared** ✓
5. Font conformance matrix — **completed (model + per-app table + policy separation)** ✓
6. Screenshot pairs stored — **8 pairs, SHA-indexed** ✓
7. G1 green — **12/12 ×3** ✓
8. No unsupported claims — verdicts PARTIAL/IMPLEMENTED/OBSERVED only; no CONFIRMED (no app meets the full functional bar yet) ✓
9. Issues updated ✓
10. Commits pushed ✓ (`b5e59db`, `eabf2cc`, `e379ea2`)

## M148 priorities (exact)

1. WinRAR dialog z-order/positioning (nag dialog over rebar) + file-list content path.
2. The lazy-submenu gate: trace the guest's WM_INITMENUPOPUP handler (Everything) — the last step for an end-to-end popup screenshot.
3. WinMerge/KeePassXC paint gates (first-divergence traces).
4. procexp-class list content: LVM item routing for SysListView32 children with OWNERDATA (procexp draws virtual lists).
5. Wine references for winrar/bginfo/cports/diskmon (wineboot stall to diagnose — the same script worked in pilot100).
6. Font-size policy decision (13px vs 11px) once DPI handling lands.
