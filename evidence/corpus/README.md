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
