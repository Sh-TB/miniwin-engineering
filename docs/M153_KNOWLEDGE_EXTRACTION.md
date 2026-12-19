# M153 — Knowledge extraction from Wine 12 for MiniWin

Method: for every observed wine12 behavior, name the Windows API/subsystem, the wine12 evidence, the MiniWin state (trace-census, fresh runs), and the smallest implementation. No subsystem copying — only behaviors demonstrated necessary by the corpus.

## KE-1 — Registry autoruns seed plane (from the Autoruns wine12 render)
- **Subsys:** Registry (HKCU/HKLM `…\CurrentVersion\Run`, RunOnce, Services) + SysListView32.
- **Wine12 evidence:** Autoruns' list shows real entries — `HKLM\SYSTEM\…\Winlogon\Shell = Explorer.exe`, `HKCU\…\Run = grapefruit.exe (Wine uninstaller)` — wine seeds a self-describing Run entry, and the lister displays it.
- **MiniWin state (fresh census):** autoruns reaches the frame + menus but creates **0 child windows, 0 threads, 0 LVM calls** (trace: `miniwin-results/Autoruns64.exe/api_trace.json`, 1316 API lines, thread count 1). The stall is BEFORE the enumeration phase.
- **Smallest impl:** seed `HKCU\…\Run` ("Wine uninstaller"→grapefruit.exe analog) + `HKLM\…\Run` in `mw_reg_seed_windows` — 10 lines. **Blocked by KE-3**, not yet implementable with measurable impact.

## KE-2 — First-run wizard surface (from WinRAR wine12)
- **Subsys:** Property-sheet dialogs (comctl TabControl + buttons + edit) on first run when `HKCU\Software\WinRAR` is absent.
- **Wine12 evidence:** fresh w12wpfx → WinRAR renders the full Options dialog IN ADDITION to the panels; wine9's configured prefix renders only the panels + nag.
- **MiniWin state:** WinRAR parks in the pump before any enumeration (M150 fill-trigger instrument; CreateThread ×2 does run — the engine's threading works).
- **Lesson:** MiniWin's dialog engine must survive property sheets on FIRST-RUN states; the corpus prefixes should stay pre-configured to keep comparisons app-behavior-focused, not config-noise-focused.

## KE-3 — THE BLOCKER (re-confirmed with fresh evidence, cross-guest)
- Autoruns/Procmon/ProduKey/SearchMyFiles all stall after frame+menu paint with **0 child windows, 0 threads, 0 list messages** — the same M150-class init divergence WinRAR showed (there, threads did start).
- This is a guest-internal control-flow divergence invisible to API-level tracing; solving it needs the SWEEP-111r2 watch tooling (M150/M151 instrument), which is outside M153's charter ("no unrelated MiniWin development").
- Consequently **P5 measured impact this mission = 0 implemented improvements**; the quantified progress is the wine12 recovery + the 30-row matrix. The KE-1 seed and the listview paint path (M152's renderer already draws headers) are ready-to-land the moment the stall instrument is solved.

## KE-4 — Version-plane confirmations (no change needed)
- Wine 12 prefix: `ProductName=Windows 10 Pro` (reg query). MiniWin's unified osver plane (10.0 b19045, M152 PEB/VerifyVersionInfo work) matches wine12's plane; RAMMap under BOTH wines hits the driver-connection box, i.e. MiniWin's residual "requires Vista" gate is engine-specific and remains the one version-plane defect to chase.

## KE-5 — Wow64-mode lesson for MiniWin's architecture
- Wine 12's wow64 mode = 32-bit guests execute inside a pure 64-bit unix process (single syscall surface). MiniWin already embodies the equivalent choice (guest x64 code interpreted/emulated on one host process with a 32-bit arena for WOW64 data structures) — wine12 validates the architecture rather than changing it.

## Quantified extraction summary
| candidate | guests it would touch | landable now? |
|---|---|---|
| KE-1 registry Run-seed | autoruns, procmon, winrar (list content) | blocked by KE-3 |
| KE-2 first-run property-sheet robustness | winrar | needs KE-3-class init path |
| KE-4 version plane | rammap | done in M152; residual gate = separate hunt |
