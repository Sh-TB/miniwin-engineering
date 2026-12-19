# M155 — Ecosystem Research: why can other projects run Windows applications that MiniWin cannot?

Method note (honest evidence grading): every claim carries a grade — SOURCE-RUN (we executed it: Wine 9.0, Wine 12.0-rc2 wow64, MiniWin corpus M143–M154), SOURCE-PAGE (project repo/page read this mission: Boxedwine, Win86emu/X86PeRunner, Hangover, WineVDM/otvdm, Winlator, FEX, Box64, QEMU, Unicorn, ReactOS, mingw-w64, v86, Darling, Wine-Staging, Proton front-ends), WEB (secondary sources cited), PRIOR (established knowledge, marked, not re-verified), UNKNOWN (explicitly not filled). Wine internals below are SOURCE-RUN corroborated by our own traces (relay, seccomp probe, core-dump).

## 1. The ecosystem at a glance (30+ projects classified)

Full database: `docs/M155_PROJECT_COMPARISON.csv`. Category A (execution/compat): Wine, Wine-Staging, Proton, CrossOver, ReactOS, Hangover, Boxedwine, Winlator, Mobox, Wine-on-Android (legacy), Win86emu/X86PeRunner, ExaGear (dead), WineVDM/otvdm, v86, Windows-WOW64 (reference), Windows-container approach. Category B (API reimplementation): ReactOS API sets, Wine DLLs, mingw-w64 headers/CRT, api-ms-win-* contract sets, PE parsing libraries (object/pefile crates), Wine's COM/oleaut. Category C (app-specific/minimal): Win86emu, WineVDM, Boxedwine (browser), Mobox, front-ends (Bottles/Lutris/PlayOnLinux/UMU), educational loaders. Category D (alternative architectures): FEX-Emu, Box64/Box86, QEMU user, Unicorn, DOSBox/dosemu2, Darling, Proton-tkg/wine-ge builds.

## 2. The four architectures that actually work

1. **Host-process compatibility layer (Wine family)** — guest PEs run as native unix processes; every Win32 DLL is a reimplementation backed by unix. This is the ONLY architecture with a 10/10 zero-crash record on our corpus, and the only one that rendered Autoruns fully (Wine 12) — first-hand M153/M154.
2. **CPU translation + API forwarding (Box64/FEX/Win86emu/Hangover)** — translate x86 code, then forward every Windows API to SOME host implementation (Linux libc thunks, an Android wine, or even a real Windows host as Win86emu does). Boxedwine = this architecture with its OWN Linux-kernel emulation underneath a real Wine. The decisive pattern: **the API surface is a small set of named dispatch entries — exactly what M154's export-thunk arena implements.**
3. **Full OS reimplementation (ReactOS)** — kernel + user + drivers. Highest fidelity, highest cost; no member of this family was found running our corpus better than Wine at comparable effort.
4. **Full VM/container (Windows containers, WSLg-adjacent)** — real Windows inside. Perfect fidelity, maximal cost/licensing. Defines the pole MiniWin must NOT drift toward.

## 3. Why they succeed where MiniWin stops

The M154 differential isolates it: our failures are NOT loader failures (imports resolve 0-unresolved), NOT registry/data failures (all probed surfaces answer correctly), NOT version-plane failures (PEB/KUSD/RtlGetVersion/VerifyVersionInfo all 10.0 — M152), NOT export-probe failures anymore (M154 exports + in-image thunks). The two remaining blockers are both **in-guest control-flow decisions with no API surface**: autoruns' pre-UI-build branch and RAMMap's tamper-protected verdict. Every successful project handles this class differently:

- **Wine**: the guest's real window procedures really run — child windows are REAL windows whose wndprocs are the app's own code; message routing is complete. MiniWin's dialog/slot children answer engine defaults for the app-private WM_USER band (WinRAR 0x101C evidence) — the app's UI state machine starves.
- **Win86emu**: forwards to a REAL Windows host, so the state machines see genuine host behavior.
- **Boxedwine**: runs a REAL Wine inside, so nothing is stubbed at the state-machine level.

The transferable lesson: **state-machine starvation is the failure mode of every subset runtime** (it is exactly what "window shell without the application interface" means), and the cure is never more stubs — it is executing more of the app's own code (real child-window procedures, real message routing) or exiting honestly.

## 4. What the successful projects do NOT need

None of Wine's successes on our corpus required: a kernel driver (RAMMap reaches its driver box — expected failure — WITHOUT one), a full COM/OLE implementation (Autoruns renders its UI before touching COM), DirectDraw/DirectX (zero corpus hits), shell-namespace COM (WinRAR's wine runs list files without MiniWin's missing SH* calls even being made). The required surface for our 10-guest corpus = USER32 window/message machinery + a correct version plane + registry + a real window-proc dispatch. That is MiniWin's existing charter — the gap is depth of the window machinery, not breadth of subsystems.
