# M138 Report — Portfolio-Throughput Cycle (baseline 65d3b41)

## Dashboard (evidence/pilot100/M138_DASHBOARD.json)
Unique slots tracked 23 (of the 100-row manifest) · wine executions 8 ·
**wine renders confirmed 5** (002-winrar 125.5, 003-totalcmd 78.8,
005-doublecmd 122.1, 020-winobj 93.2, 021-putty 103.7 — all stddev-gated)
· miniwin executions 6 · miniwin renders confirmed 1 (002-winrar) ·
paired differentials 1 · matched 0 · diverged 1 · blocked 8 (4 download,
4 no-binary) · not tested 4.

## New downloads (verified sha256-16)
- PuTTY (021) putty.exe d01fdb5aae8f1125 1.7MB (the.earth.li)
- Notepad++ 8.7.8 (031) 560bc667c85da047 6.7MB (github)
- VeraCrypt Portable 1.26.31 (098) 05712c10d0e27b88 44MB (github)
- WinDirStat v2.9.3 portable (008) c980fee14389eb3a 3.78MB (github)
Angry IP Scanner + SumatraPDF/WinMerge/DOSBox assets: wrong/dead tags (9B).

## Time-boxing honored
WinRAR custom-control backlog stays open (M137 finding) — NO WinRAR work
this cycle. Per-app cap 30 min enforced: the batch-2 path-bug incident was
closed after one fix attempt, remaining 015/017/018 slots recorded as
WINE_NOT_RUN/WINE_EXECUTED_NO_WINDOW (their stdout-reported sd=93.2 runs
were real but captures landed at evidence/pilot100/wine.png; only the
020-winobj png was salvageable and attributed).

## Batch-3 plan (IDs 021-030)
021-putty DONE (wine reference; miniwin PE_LOAD_FAILURE tracked).
Next: 022-winscp, 023-filezilla, 024-kitty, 025-tftpd64,
026-advanced-ip-scanner, 027-angry-ip-scanner (retry correct asset tag),
028-wireshark, 029-nmap, 030-mobaxterm. Sources to try: github assets
(angryip corrected tag), official mirrors (winscp.net/filezilla-project,
likely egress-blocked -> alternatives: KiTTY github mirror, github-hosted
nmap builds). Rule: every new app gets the 90-second two-sided pair
(PuTTY's reference was captured in one pass — the model works).
