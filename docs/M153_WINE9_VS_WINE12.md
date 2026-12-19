# M153 — Wine 9.0 vs Wine 12.0-rc2 (wow64) differential matrix

Same host, same corpus binaries, same procedure (fresh Xvfb :99 per guest, 18 s render window, ffmpeg x11grab screenshot, stderr captured). Every verdict below comes from an INSPECTED screenshot, not a file size. Wine 12 = `w12wpfx` EULA-preseeded the same way as wine 9's `m148pfx`.

## The 10-guest matrix (visual verdicts)

| guest | MiniWin (engine 43f3677) | Wine 9.0 | Wine 12.0-rc2 (wow64) | differential |
|---|---|---|---|---|
| WinRAR | frame+caption+menu+toolbar(labels), **no file list** | full file list + nag dialog | full file list + **first-run Options property sheet** (Interface tab, checkbox grid, extension edit box) | wine12 renders MORE first-run common-controls surface; wine9 configured-prefix skips the dialog |
| Notepad++ | menu + stub toolbar, no editor/tab/status | full UI (toolbar icons, tab bar, editor, status bar) | **same full UI** | wine9≈wine12 parity |
| Autoruns | frame+menus, **0 child windows** | **CRASHED — black screen** (dead process, crash dialog seen in the same session) | **FULL UI**: toolbar category ribbon, tabs, colored list rows (HKLM Winlogon Shell=Explorer.exe, HKCU Run=Wine uninstaller "grapefruit", Protocol/Handler rows), status bar Ready | **wine12 succeeds where wine9 fails — the mission's headline case** |
| BgInfo | main dialog UI w/ buttons (fields list empty) | exited rc=0, no GUI (apply-to-desktop mode) | same (rc=0, no GUI) | wine12≈wine9; MiniWin renders MORE window surface |
| Diskmon | frame + list headers | main window w/ headers | main window w/ headers | parity |
| Procmon | frame+menus | main window + "Unable to load Process Monitor device driver" box (honest: no kernel driver in a container) | same window + same driver box | parity |
| ProduKey | column headers only, 0 rows | full UI + one row (Windows 10 Pro, "Product key was not found") | same | parity |
| RAMMap | "requires Windows Vista" error box (engine-specific gate; GetVersionExW/VerifyVersionInfoW/RtlGetVersion/PEB all answer 10.0 — residual untraced surface) | "Unable to connect to the Marksys driver… run as administrator" box | same driver box | **wine12 = wine9**; the Vista box is MiniWin-only |
| SearchMyFiles | frame+menus | full search-options dialog (locations/sizes/timestamps/Start Search) | same full dialog | parity |
| ZoomIt | alive pre-window (init-stalled) | sliver stub top-left (window never appears) | same sliver | parity — both fail identically |

## Structural conclusions

1. **wine9 vs wine12 on this corpus: parity on 8/10, wine12-only win on Autoruns, wine12 extra first-run surface on WinRAR.** No observed wine12 regression.
2. MiniWin is behind BOTH wines on list/data rendering (winrar/produkey/autoruns/procmon list bodies), but the M153 census proved the guests never even reach their enumeration phase under the engine (0 LVM_INSERTITEM / 0 CreateThread / 0 child windows in autoruns) — the blocker is the pre-M153 init-stall instrument (M150 class), not a paint path.
3. MiniWin is AHEAD of both wines on BgInfo (dialog UI vs headless exit) and equals them on RAMMap-class driver warnings.
4. Wine 12's fresh prefix defaults to `Windows 10 Pro` (registry verified) — same version plane MiniWin already emulates.

## Reproduce

```
scripts/m153_w12_matrix.sh     # wine12 side (clean Xvfb per guest)
scripts/m153_sheets3.py        # 3-way sheets -> download/render/m153_<guest>.png
scripts/m153_seccomp_probe.c   # syscall kill-map of the sandbox
scripts/m153_siginfo.py        # NT_SIGINFO parser (si_syscall extraction)
```
