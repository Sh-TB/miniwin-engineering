# MiniWin — HANDOFF (SWEEP-126, wine-reference campaign live)

## BASE AND SOURCE
- repo github.com/Sh-TB/miniwin-engineering, branch main, base 9173b76,
  working e138c4e (this handoff commits on top).
- Engine: src/loader/loader.c (single-TU x86/x64 PE emulator + GDI/USER32
  engine). Build: `make` (minwin_loader).

## WHAT WAS INVESTIGATED THIS SESSION
1. SW-1625 phase 2: paint-chain fix — DefWindowProcW gained WM_PAINT ->
   mw_engine_paint_children; pump paint-arming composites children of ALL
   child-bearing parents. RESULT: disk2vhd64 license dialog passed, main
   window full real text (first in project history).
2. Wine reference: wine-9.0-amd64 (Kron4ek) runs WITHOUT root via its
   wine64 binary; WINEPREFIX=workspace/wineprefix; Xvfb :77 + ffmpeg
   x11grab captures. 16 apps rendered (12/16 with full EULA dialogs,
   4 black = timing/quick exit).
3. Corpus issues #27-#31 (engine-only) and #32-#47 (dual-image
   wine-vs-ours with sha256 round-trip).

## WHAT WINE DOES THAT WE DON'T (the transferable pattern)
- Wine paints EVERY child window natively (BeginPaint/WM_PAINT routing
  through real window procs). Our engine composites only engine-owned
  controls and only via UpdateWindow / DefWindowProc / pump-arm paths.
- Wine renders RICHEDIT content fully; ours does multiline plain text
  (SW-1625 phase 1) — PARTIAL.
- Per-app first divergence: compare evidence/wine/*.png vs evidence/our/*.png.

## REPRODUCTION
- Wine: `bash scripts/wine_tracker.sh <app> 22` (needs workspace/wine-dl
  + workspace/wineprefix; see script header).
- Engine: `timeout 370 bash scripts/plugin_run.sh <app>`; frames land in
  miniwin-results/<app>.exe/screenshots/.
- Issues: `python3 -I scripts/mk_issue2.py <apps...>` (after push).

## WHAT THE NEXT CODER MUST NOT REPEAT
- Do NOT install wine via apt (no root, dpkg locked). Use the Kron4ek
  build already in workspace/wine-dl (wine64 binary is the runnable one;
  bin/wine is a 32-bit loader stub and CANNOT execute).
- Do NOT re-add issues without checking #1-#47 (duplicate risk).
- plugin_run.sh takes ~370s per app — batch through corpus_batch.sh.

## NEXT ACTIONS (ordered, executable)
1. EULA-dialog replication: the wine frames show every Sysinternals app
   first renders a license RICHEDIT dialog; port that exact flow to the
   engine compositor (SW-1625 phase 3) and verify on disk2vhd64+bginfo64.
2. Re-run the 4 black tiles (adexplorer64/accessenum/regjump/shareenum)
   under wine with 40s+ capture window.
3. Drive #32-#47 findings into SW-tagged backlog items.


## SWEEP-127 (big-app campaign, 2026-12-14)
- Wine 12.0-rc2 downloaded (workspace/dl) but SIGSYS core-dumps on kernel
  5.10.134 — ENVIRONMENT BLOCKER, wine-9.0 is the working build.
- WinRAR 7.12: /S install -> installed -> RUN: full GUI (toolbar, live
  Z: ListView of the sandbox fs, status bar). evidence/wine12/winrar_app.png
- Notepad++ 8.8.2: portable run (installer assets 404) — editor + real
  update dialog. evidence/wine12/npp_app.png
- 7zip/VLC/Notepad3/IDM: silent /S did not complete under wine9 in the
  12s+100s window (setup2 frames captured) — next coder: longer waits +
  per-installer switches (VLC: /S works but slow first run; IDM: /S /v /q).
- Issues #48-#53 (dual-frame, sha256 round-trip), tracker in
  evidence/corpus/README.md. Pattern to port (SW items): GFX-2 fonts,
  SW-1625 phase 3 per-child WM_PAINT, CRT bootstrap (NPP #24), PE32
  (WOW64-1 #19 for IDM).


## SWEEP-128 (SW-1627: the Wine pattern ported into OUR code, 2026-12-14)
- mwb_text8/mwb_textw (the engine default text path used by the control
  compositor: STATIC/LV headers/buttons/dialog labels) now route through
  the SW-1624 FreeType engine (13px GUI sans, CJK fallback, UTF-8,
  guest-state save/restore). font8x8 remains the no-FT fallback.
- This is the direct 'Wine does it -> we now do it' port: real font
  engine, NOT a copy of Wine's code — our own faces/cache/blend.
- VERIFIED on 2 programs: disk2vhd64 (©, title, paths, buttons) +
  bginfo64 (button labels, no regression). Issue #12 comment with frames
  + sha256 round-trip: issuecomment-7711560780. Commit cee33e6.
- Banked: SW-1627a accelerator-& handling; SW-1627b narrow-button
  clipping; SW-1625 phase 3 per-child WM_PAINT (next).


## SWEEP-129 (SW-1627a/b/c/d polish — wine-vs-ours gate, 2026-12-14)
- Same-program gate disk2vhd64: wine9 (EULA stage) vs ours (main stage)
  side-by-side -> shared elements ~80 pct aligned. evidence/wine-vs-ours/.
- Fixed our way: accelerator-& hiding (&&=literal), label clip
  (g_ft_clip_x0/x1 in mwb_ft_blend), UTF-16->UTF-8 labels (real CJK),
  g_ft_force_h height-fit for short buttons, height map 8+5*scale.
- NEW: SysListView32 column headers painted (Volume/Label/Size/Free/...).
- Wine gate FINAL: 12.0-rc2 AND 11.0 (and 10.2) all SIGSYS — Seccomp
  filter on kernel 5.10.134 (no root). wine-9.0 = newest working build.
  Do NOT retry wine>=10 on this sandbox.
- Issue #12 evidence comment: issuecomment-7712100576. Commit a05d6e3.
