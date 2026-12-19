# M158 — Before/After Evidence

All screenshots visually inspected before any claim. Reproduction commands included.

## regedit.exe (wine-12.0-rc2 builtin, sha256 prefix 115dc0cebd6968c7)

**MiniWin (both rows):**
```bash
cd /home/z/my-project/workspace/tracka
MW_GUI_EVENTS=1 MW_GUI_EVENTS_BUDGET=120 MW_GUI_EVENTS_PARK=1 \
MW_GUI_KEYS="37,38,39,40,13,32" MW_GUI_KEY_EVERY=7 MW_GUI_KEYUP=1 \
MINWIN_MOUSE="45,200" MINWIN_MOUSE_EVERY=6 \
timeout 60 ../miniwin-engineering/minwin_loader <regedit.exe path>
```

| Runtime | Screenshot (inspected) | Menu text observed | Trace marker |
|---|---|---|---|
| MiniWin BEFORE (M157 build) | `evidence/m158/regedit_minwin_before_arabic.png` | Arabic caption + Arabic menu band with `?` glyph gaps; Arabic tree root | — (first language entry taken silently) |
| MiniWin AFTER (KE-12) | `evidence/m158/regedit_minwin_after.png` | **English**: caption `Registry Editor`, menus `File Edit View Favourites Help`, tree `My Computer` + 6 hives, headers `Name Type Data` | `[RES] lang level: chose lang=0x0009 (pref rank 2)` |
| Wine 9 | `evidence/m158/regedit_w9.png` | English `Registry Edit View Favorites Help` (US spelling), same tree/headers | — |
| Wine 12 | `evidence/m158/regedit_w12.png` | English `Registry Edit View Favourites Help` (GB spelling), same tree/headers | — |

Wine reproduction:
```bash
W12=/tmp/my-project/workspace/wine-dl/wine-12.0-rc2-amd64-wow64/bin/wine
WINEPREFIX=<prefix> WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:81 $W12 regedit.exe   # Xvfb + ffmpeg x11grab
W9=/home/z/my-project/workspace/wine-dl/wine-9.0-amd64/bin/wine64
WINEPREFIX=/home/z/my-project/workspace/wineprefix DISPLAY=:77 $W9 regedit.exe
```

## Cross-application after-state (22 apps, zero crashes, G1 ×2)

Full table: `docs/M158_REGRESSION_RESULTS.md`. Highlights: notepad/winemine English with frames (4/90), autoruns/procexp/rammap/putty/produkey/bginfo/WinRAR/WinMerge/searchmyfiles/diskmon/cports all `0x0409` exact rank-1; cports additionally no longer crashes (M157 KE-11 symptom gone on this app); notepad++ keeps its own multilingual resources untouched.

## What did NOT change (checked)

- FT glyph rendering path (KE-01/02) — untouched; both scripts still render.
- M157 layout/interaction fixes — verified in the after screenshot (tree populated, panes laid out).
- Single-language and Arabic-resource apps — covered by the same ranked walk (LANG_NEUTRAL + first-entry fallback), wine-identical semantics.
- G1 acceptance: 12/12 green at `evidence/master/g1/20261219_175001` and `20261219_180800` (both post-fix).
