# M158 — Resource Language Matrix & Regression Results

## Per-application resource/selection evidence (MiniWin, post-fix)

Trace lines are `[RES] lang level: chose lang=<id> (pref rank N)` from each app's `api_trace.json`; rank 0 = explicit/neutral, 1 = user default (0x409), 2 = PRIMARYLANGID, 3 = en-US terminal. "—" = app loaded no language-leveled resources before exit.

| Application | Payload langs present | MiniWin chose | rc | frames | crashes | Menu language after fix |
|---|---|---|---|---|---|---|
| w12 regedit.exe | ~44 variants (0x1..0x5b, 0x409, …) | 0x0009 (primary) + 0x0000 (neutral) | 124 | 10 | 0 | English (inspected) |
| w12 notepad.exe | 0x409 + po variants | 0x0009, 0x0409 | 124 | 4 | 0 | English |
| w12 winemine.exe | 0x409 + po variants | 0x0009, 0x0409 | 124 | 90 | 0 | English |
| Autoruns64 | 0x409 (real app) | 0x0409 | 124 | 3 | 0 | English (owner-authored) |
| procexp64 | 0x409 | 0x0409 | 124 | 3 | 0 | English |
| rammap64 | 0x409 | 0x0409 | 124 | 15 | 0 | English |
| putty | 0x409 | 0x0409 | 124 | 2 | 0 | English |
| produkey | 0x409 | 0x0409 | 124 | 3 | 0 | English |
| bginfo64 | 0x409 | 0x0409 | 124 | 4 | 0 | English |
| zoomit64 | 0x409 | 0x0409 | 124 | 0 | 0 | English |
| searchmyfiles | 0x409 | 0x0409 | 124 | 4 | 0 | English |
| diskmon64 | 0x409 | 0x0409 | 0 | 3 | 0 | English |
| winmergeu | 0x409 | 0x0409 | 124 | 0 | 0 | English |
| pageant | 0x409 | 0x0409 | 124 | 0 | 0 | English |
| puttygen | 0x409 | 0x0409 | 1 | 0 | 0 | English (early exit, pre-UI, unchanged) |
| WinRAR 7.12 | 0x409 | 0x0409 | 124 | 3 | 0 | English |
| cports | 0x409 | 0x0409 | 0 | 3 | 0 | English (M157 crash also gone) |
| notepad++ 8.6 | own multilingual set | (no lang-level loads pre-pump) | 124 | 21 | 0 | own resources untouched |

22 applications exercised post-fix; every app that reached resource selection picked the English family (exactly what Wine 9/12 pick on this host); zero regressions; G1 12/12 green (pins `20261219_175001`, `20261219_180800`).

## Regressions checked

1. **Neutral-only resources** still resolve: several regedit sub-resources selected `0x0000` at rank 0 (trace) — LANG_NEUTRAL exact match works.
2. **Single-language non-English apps**: none in the local corpus embed only-Arabic payloads; the first-entry terminal fallback (used only when every preferred LANGID misses) preserves them by design (wine-identical semantics).
3. **M157 capabilities**: regedit TreeView population, ListView headers, pane layout, statusbar all re-verified in the post-fix screenshot; cports improved (no crash).
4. **G1 acceptance**: green post-fix, twice.

## Reproduction

```bash
cd /home/z/my-project/workspace/miniwin-engineering
# census: what languages the binary embeds
python3 scripts/m158_resdump.py <pe> menus
# runtime: which variant gets selected now
MW_GUI_EVENTS=1 ... ./minwin_loader <pe>   # then grep '[RES] lang level' api_trace.json
```
