# MiniWin corpus campaign tracker (SWEEP-125)

Goal: run the 111-artifact corpus, file one GitHub issue per program with
the rendered frame embedded, and drive every white-client/render gap to a
SW-tagged fix. Per-round rule (user, SWEEP-124): verify on 1-2 programs
minimum; campaign rounds file issues for each batch.

| # | app | verdict | frames | issue | render state |
|---|-----|---------|--------|-------|--------------|
| 1 | disk2vhd64 | ALIVE_PUMP | 2 | (sweep-124, pre-campaign) | FULL real text: statics/EDIT path/LV headers/buttons |
| 2 | bginfo64 | ALIVE_PUMP | 4 | (sweep-124, pre-campaign) | no regression; left pane open (nested container) |
| 3 | rammap64 | ALIVE_PUMP | 15 | (sweep-124, pre-campaign) | LV headers painted; rows open |
| 4 | procmon64 | EXIT rc=1 | 0 | SW-1626 candidate | driver-dependent early exit |
| 5 | adexplorer64 | batch 1 | — | this round | — |
| 6 | autoruns64 | batch 1 | — | this round | — |
| 7 | diskmon64 | batch 1 | — | this round | — |
| 8 | regjump | batch 1 | — | this round | — |
| 9 | bginfo64 | batch 1 | — | this round | fresh issue with image |

Infra: `scripts/corpus_batch.sh` (run→frame→PNG) +
`scripts/mk_issue.py` (REST issue with raw.githubusercontent image).
Build under test: SW-1625 phase 2 paint-chain fix (5cbc568+).


## SWEEP-126: wine-reference campaign (dual-image issues #32-#47)
Wine 9.0 (Kron4ek, wine64 no-root) + Xvfb :77 + ffmpeg x11grab captured
16 corpus apps; 12/16 render the Sysinternals EULA dialog with FULL text
(reference baseline). Issues #32-#47 embed BOTH wine and our-engine
renders with sha256 round-trip verification. Wine tracker:
scripts/wine_tracker.sh; issue factory: scripts/mk_issue2.py.
Engine-side renders for the same apps: evidence/our/.
Handoff: docs/handoff/HANDOFF.md.
| #32 adexplorer64 | #33 accessenum | #34 adinsight | #35 bginfo64 |
| #36 cacheset | #37 cpustres64 | #38 desktops64 | #39 disk2vhd64 |
| #40 hex2dec64 | #41 junction64 | #42 livekd64 | #43 logonsessions64 |
| #44 portmon | #45 rammap64 | #46 regjump | #47 shareenum |

| 48 winrar | install+RUN ✅ | 49 npp | RUN ✅ (portable) | 50 vlc | INSTFAIL |
| 51 7zip | INSTFAIL | 52 notepad3 | INSTFAIL | 53 idm | INSTFAIL |
Wine 12.0-rc2: SIGSYS on kernel 5.10 (blocker recorded); wine9 used.
