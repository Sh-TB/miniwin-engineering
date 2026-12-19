# M155 — Evidence Index

Every conclusion in the M155 documents maps to one of these artifacts. GitHub issue updates: preserved verbatim in `docs/M154_ISSUE_UPDATES_PRESERVED.md` (gh CLI absent — never claimed as posted).

## First-hand execution evidence (highest grade)

| artifact | mission | supports |
|---|---|---|
| wine 12.0-rc2 wow64: wineboot rc=0, notepad window, 10-guest matrix shots inspected | M153 | ecosystem §1/§2 wine row; roadmap #11 |
| autoruns relay trace 267MB (WINEDEBUG=+relay,+loaddll) — child/UI/threads ordering | M154 | failure analysis §1; API map (message routing) |
| autoruns/procmon/produkey/searchmyfiles fresh engine runs + censuses (0 LVM/0 threads/0 children) | M153/M154 | failure analysis; roadmap #3 |
| RAMMap: 3 fresh runs (pre-fix, post-exports, post-thunks) + messagebox_1.bmp inspected | M154 | roadmap #19/#20; API map exports |
| winrar fresh run + 0x101C/0x1000/0x1025 child-band census | M154 | failure analysis §2 |
| notepad (wine12 x64 builtin) under MiniWin: real window + mojibake | M154 | roadmap #5; app CSV row |
| wine12 6-guest fresh shots (M153) reused as reference panes | M153/M154 | app CSV |
| seccomp probe (27 syscalls) + core-dump si_syscall=243 parse | M153 | root-cause; win row in project CSV |

## Source-page inspections (this mission)

- Boxedwine repo page: architecture (Wine-32bit inside CPU/kernel emu), 26R1/26R2 changes (Wine 11, WASM JIT 2x, D3D 9.0c web), GPL-2.0 — internals NOT read (docs/Technical-Overview.md not fetched) → fields UNKNOWN where not visible.
- Win86emu/X86PeRunner repo page: usermode x86 emulator on Windows RT forwarding Win32 to the host; source locked in Sources.7z → NOT inspected (explicitly marked).
- Kron4ek releases page (M153): asset identity for wine12 builds.

## Web-anchored claims

- WineHQ 12.0-rc3 released 2026-12-18 (winehq.org snippet, search).
- Proton/Wine 12.0-rc2 fixes list incl. Photoshop CC / Word 2016 (phoronix.com/news/Wine-12.0-rc2).
- Winlator = Wine + Box86/Box64 on Android, v11 2026 (winlator.org + repo).
- Hangover = wine subproject running x86 wine stack on ARM via user-space emulation (search results + repo page).

## Repository state

- M154 implementation commit: `18b4e12` (loader.c: 2 typed exports + thunk arena; 5 docs; matrix CSV; preserved issue updates).
- M153 commit: `aca5bc8`. Working tree at M155 writing: 8 new docs (M155_*) + 2 CSVs, pushed with this mission.
- Local runs/artifacts preserved under workspace (wine-dl/w12w, w12wpfx, m148pfx, miniwin-results/).
