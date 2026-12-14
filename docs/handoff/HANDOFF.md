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
