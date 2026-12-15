# DECODER_INVESTIGATION.md — SWEEP-134 (commit 22716cd baseline)

## Verdict: the eight FRONTIER labels were NOT one decoder root cause.
Reproduction (MW_GUI_EVENTS=1 ./minwin_loader <exe>, full logs
evidence/postfix/SW1682/ + /tmp/cx_*.log) split them into:

| group | apps | signature | root cause | status |
|---|---|---|---|---|
| G1 dialog-children NULL | adexplorer64, winobj64, disk2vhd64, tcpview64, notepad2mod | SEGV writing through a NULL object right after GetDlgItem(id)->NULL; e.g. adexplorer64 RVA 0x1da85 `89 70 08` mov [rax+8],esi RAX=0 after trace `GetDlgItem(id=1002) -> NULL`; winobj64 RVA 0x2f175 `4c 8b 00` mov r8,[rax] RAX=0 | mw_dialog_create_children SKIPPED template children whose class was not a known sysclass ("class unrecognized (skipped)") — Wine DIALOG_CreateControls32 creates every item; guest-registered classes dispatch to the guest proc | **FIXED SW-1682: unknown classes now route through the real mw_CreateWindowExW path (registered-class lookup, {parent,id=hmenu} registration). 5/8 recovered, adexplorer64 renders 2 frames (FRAME_STABLE, sha 68cb2eab11c973b7) |
| G2 heap read | cpustres64 (+rammap64) | pre-fix cpustres SIGTRAP RIP 0x140009e3a; post-SW1682 both die RIP 0x20ce093 `8b 03` mov eax,[rbx] INSIDE the emulated heap region | emulated-CRT heap path returns/corrupts a block pointer | OPEN |
| G3 heap-DLL NULL+5 | WinRAR712 | RIP 0x7f537221461b (emulated DLL region) | SWEEP-130 NULL+5 frontier in emulated ntdll heap path | OPEN |

Wine behavioral contract used (not copied): dlls/user32/dialog.c
DIALOG_CreateControls32 — every DLGITEMTEMPLATE item goes through
CreateWindow; only a missing class fails, per-item, with the dialog
continuing. MiniWin implemented that contract in its own architecture
(mw_CreateWindowExW already carried registered-class + mint paths).

## Regression
- 3 unrelated apps with the rebuilt loader: desktops64 rc=1 (no crash),
  autologon64 PASS_LAUNCH_RENDER frames 001/002 fresh, bginfo64 frames
  001/002 fresh — no regression, dialogs unaffected (SW-1360 paths intact).
- Byte-level repro test for G1: run adexplorer64 with
  MW_GUI_EVENTS=1 ./minwin_loader — pre-fix SIGSEGV rc=139 at
  RVA 0x1da85, post-fix rc=0 + frames; kept as
  scripts/regtest_sw1682.sh.
- Evidence: evidence/tracker/campaign_report_S134_corrected.csv
  (original SWEEP-133 report preserved as campaign_report_S133_original.csv).

## Corrections to SWEEP-133 narrative (Phase 1 reconciliation)
1. WinRAR wine paint (sha a64a044f) happened in the standalone
   discriminator test AFTER the campaign row was written
   (WinRAR712=BLOCKED_ARTIFACT because the artifact was restored from the
   prefix install later). Both facts stand; timing documented.
2. The three SWEEP-133 engine renders: desktops64
   (miniwin-results/desktops64.exe/screenshots/), autologon64
   (messagebox_1.bmp, sha f618da4ec44b21bd), bginfo64 (frame_001.bmp,
   sha b1e65d9c9e75cd7d) — paths+shas now in the corrected report.
3. 6/7 artifact recoveries: hxd regscanner winobj64 rammap64 disk2vhd64
   bginfo64 from manifests; WinRAR712 from the prefix install
   (sha 7415b18099d4...).
4. counted_cycle=NO for all rows is honest: no app yet has wine-ref +
   baseline + post-fix frame in ONE cycle. adexplorer64 now has Image B
   (pre-fix SIGSEGV log) and Image C (post-fix frames); its Image A
   (wine paint) remains unavailable in current wine state -> still NO.
5. winrar712_wine_ref_A.png committed (sha a64a044ff1edc6cf); A2 is
   byte-identical (FRAME_STABLE static window — valid, not contamination).
6. Repeated e9236c745a hashes in wine CSV = virgin-screen baselines
   (pure black), not app frames.
