# M155 — API Implementation Map: how each project implements the Win32 surface

Companion to `M155_PROJECT_COMPARISON.csv` (per-project grades). Focus: the subsystems where our corpus actually breaks.

## PE loader

| project | technique | note for MiniWin |
|---|---|---|
| Wine | own PE loader maps guest images at real VAs, builtin DLLs = .so with spec-derived dispatch | same shape as MiniWin's dispatch table (646 kernel32 entries — our loader.c) |
| Box64/Box86 | ELF loader + guest-section mapping; wine loads PEs on top | two-stage: ELF then PE — MiniWin = single stage, correct for CPU-first |
| Win86emu | manual x86 PE loader inside the emulator | closest sibling; source archived (Sources.7z) — patterns inferred from behavior, marked UNKNOWN |
| ReactOS | kernel NT loader | full reimpl; unnecessary for MiniWin |
| MiniWin (ours) | own PE64 loader + M152 signature-scan fallback for packed/tampered images; imports 0-unresolved on the whole corpus | loader is NOT the failure surface (M154 evidence) |

## GetProcAddress / export surface (the M154 battleground)

- Wine: exports live in real in-image ELF-backed PE images → probes validate trivially.
- MiniWin pre-M154: name resolved to HOST .text pointers (outside the 0xdea00000 pseudo-image) → in-image validation fails. **M154 fix: export-thunk arena inside each pseudo-image (mov rax,imm64;jmp rax), 18 thunks taken in the RAMMap run.** The same technique = FEX/Box64 "custom thunks" and wine's spec-generated stubs — converged design across all projects.

## Window management / message routing (THE deciding subsystem)

- Wine: every window = a real window with the app's wndproc; child controls = real windows (user32 implements CreateWindow/Edit/Toolbar as real message receivers). App-private WM_USER bands work because the app's own proc answers.
- Win86emu: forwards to the host Windows — real procs again.
- Boxedwine: real wine inside — real procs again.
- MiniWin: frame windows get the app proc; template/slot children answer engine defaults for the app-private band (WinRAR 0x101C evidence; autoruns never creates children). **All three successful architectures route messages to real app-owned procedures; MiniWin is the outlier.** This is the highest-value implementation target.

## Registry / filesystem / threads / SEH / COM

- Registry: wine = per-prefix .reg files; MiniWin = in-process seed+write (M148) — equivalent for our corpus; no observed failure.
- Filesystem: wine = prefix mapping; MiniWin = direct host fs with Z: — no observed corpus failure (winrar never even calls FindFirstFile — blocked upstream).
- Threads: wine = host pthreads + wineserver; MiniWin = host threads (WinRAR created 2 ✓); no observed failure — threads are created only after the UI in every audited guest.
- SEH: wine = emulated on host unwind (SWEEP-030-class work in our lineage matches); no corpus failure — fastfail/GS chains already validated in SWEEP-028/029/030.
- COM: autoruns builds its UI with zero COM calls (M154 relay evidence); wine initializes OleMainThread anyway; MiniWin's typed COM surface untested by the corpus → OPTIONAL module, not the blocker.

## Conclusion

The map shows ONE deciding gap (window/message depth) and a set of already-matching surfaces. The smallest path to "more applications" = making child windows real (app-owned wndprocs) — not adding subsystem breadth.
