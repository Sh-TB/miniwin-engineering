# M160 — Cross-Application Compatibility (implementation campaign, continued)

Labels: IMPLEMENTED / TESTED / OBSERVED / PARTIAL / BLOCKED / PENDING.

## Implemented this campaign (commit 1258793 + follow-ups)
- **KE-15** `wine_get_version`: wine builtins (winver, explorer) probe GetProcAddress(ntdll,"wine_get_version") and deref the result; the anonymous optional stub returned 0 -> SIGSEGV. IMPLEMENTED: real function returning static "9.0". winver: SIGSEGV -> rc=1.
- **KE-16** ShellAboutA/W: ShellAbout IS winver's whole body; auto-dismiss made it exit(1) invisibly. IMPLEMENTED: real dialog render (M148 model) with Windows/wine version footer. winver now rc=0 with a VISIBLE About dialog (messagebox_1.bmp) — screenshot inspected.
- **KE-17** explorer/win32u bootstrap: ntdll LdrDisableThreadCalloutsForDll / LdrGetDllHandle / NtQueryVirtualMemory (honest STATUS_INVALID_INFO_CLASS) / RtlFindExportedRoutineByName (callable stub) + shell APIs PaintDesktop/SetShellWindow/CreateDesktopW/DrawCaptionTempW/EnumDisplaySettingsExW/SetThreadDescription. explorer now reaches its REAL frontier: IExplorerBrowser COM (not faked).
- **KE-19** children cannot paint NC menu-band rows.

## Mosaic (user deliverable)
`evidence/m160/mosaic_m160_12apps.png` — 12 apps x 3 runtimes (MiniWin / Wine 9 / Wine 12), actual rendered frames:
regedit, notepad, winemine, winver, PuTTY, Autoruns, Process Explorer, RAMMap, ProduKey, cports, WinRAR, Notepad++.
OBSERVED: winver MiniWin dialog renders MORE modern than wine's; regedit/notepad/produkey/winemine/cports MiniWin show real window structure (menus, headers, columns); gaps visible and honest: PuTTY partial (tree only), procexp/rammap gray bodies, no TreeView icons, statusbar text absent.
Wine12 leg script + the infra discovery: **wineserver -9 kills leave stale /tmp/.wine-1000/server-* sockets that make every later wine process die silently (flat captures)**; graceful `wine -k` + socket rm fixed the wine12 column. 191 leaked wine processes were found and swept (threads-max=925 saturation caused fork EAGAIN storms).

## New frontiers recorded (TESTED/OBSERVED, not faked)
1. regedit menu band: LoadMenuW parse is CORRECT (5 top items, m160_menudump.py dual-format proof); glyph coverage instrumented — all 5 items land on the surface at draw time; a LATER composite pass erases the left items progressively (frame0 'Help' -> frame9 'Favourites Help'). Next step: per-pass surface diff.
2. TreeView/ListView imagelist icons missing (wine12 draws folder glyphs).
3. Statusbar child exists (CreateStatusWindowW HWND) but SB_SETTEXT text not drawn.
4. explorer.exe = COM object model (IExplorerBrowser) — out of scope, honest.
5. PuTTY partial render; procexp/rammap gray bodies.

## GitHub issues (Phase 6)
BLOCKED — no credentials material in this sandbox (no gh CLI, no ~/.git-credentials, no GITHUB_TOKEN); the mosaic + this document are committed and pushed; publication PENDING credentials.
