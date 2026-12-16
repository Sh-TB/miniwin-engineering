# M143 — Wine Tracker Validation, Visual Evidence Audit & Batch-3 Continuation

**Milestone:** M143 · **Repo:** `Sh-TB/miniwin-engineering` · **Base commit:** `7b7ecc6` (M142)
**Tracking issue:** #48 · **Date:** 2026-12-16

## 1. Recovery and GitHub audit (Phase 0)

- Local HEAD = `7b7ecc6` = `origin/main` (verified `git rev-parse HEAD origin/main`),
  working tree clean apart from tool outputs; no force-push, no history rewrite.
- All 31 M142 `wine.png` renders present under `evidence/pilot100/*/wine.png`
  with their `wine.log` files. Issue #48 history (14 comments) read via GitHub API.
- **Reconciliation result** (`artifacts/m143_reconciliation.csv`):
  - 31 PNG files = **26 unique applications**. Five apps have two screenshot dirs
    (WinRAR, PuTTY, WinObj, Process Explorer, Double Commander);
    `005-doublecmd` and `006-doublecmd` are **byte-identical** (same SHA256).
  - The M142 manifest update joined evidence dirs to corpus rows **by slot number**
    while the evidence dirs still used the older M140 numbering → ~20 rows were
    misattributed (e.g. "031 Notepad++ sd=126.8" pointed at the *Procmon* screenshot,
    "029 Nmap sd=123.7" at *Everything*, "032 Notepad2 sd=101.0" at *DiskMon*).
  - 7 rendered apps are not in the 100-corpus at all (Q-Dir, Explorer++, ZoomIt,
    DiskMon, CurrPorts, ProduKey, SearchMyFiles).

## 2. Independent visual verification of all 31 renders (Phase 1)

Method: every one of the 31 PNGs was opened by a vision model with a strict
labeling prompt (app identification, window recognizability, dialogs/errors,
blank/black) — **no sd-threshold shortcuts**. Verdicts in
`artifacts/m143_visual_audit.jsonl` + `_round2.jsonl` (ambiguities re-inspected
individually with a sharper prompt).

**Result: 17 CONFIRMED / 5 PARTIAL / 4 FAILED** (of 26 unique apps):

| Label | Apps |
|---|---|
| CONFIRMED (17) | 7-Zip, PeaZip, WinRAR (002 shot), Double Commander, Explorer++, PuTTY (both), Notepad++, WinMerge, WinDirStat, Process Explorer (025-procexp), Disk2vhd, Everything, WinObj (030), DiskMon, CurrPorts, ProduKey, SearchMyFiles |
| PARTIAL (5) | Total Commander (installer language dialog only), WinObj (EULA only), RAMMap (driver-warning dialog), Autoruns (CLI usage dialog), Process Monitor (driver error over main window) |
| FAILED (4) | `004-winrar` (Wine **Gecko-missing** dialog, not WinRAR), `008-q-dir` (null-page-fault crash dialog), `013-tftpd64` + `015-advanced-ip-scanner` (**stale-window contamination**: logs show `ShellExecuteEx Internal error`, PNGs show the previous slot's app window) |

Contamination root cause: the M142 runner reused display `:300` across slots and its
cleanup `pkill -f "DISPLAY=:$N"` never matches (env vars aren't in the process cmdline).
Fixed in the new batch-3 runner (below).

## 3. PE32 vs PE32+ investigation, independently reproduced (Phase 2)

Cases (all binaries machine-checked by PE header): SearchMyFiles i386 vs x64,
CurrPorts i386 vs x64, WinDirStat x86 vs x64 (same app both architectures),
PSPad (i386), Everything (x64). Evidence: `artifacts/m143_arch_investigation/`
(results.tsv, per-case logs, t12/t24 screenshots, environment.txt, phase2b.log).

| Case | PE | Result |
|---|---|---|
| smf32 / cports32 / wds32 / pspad32 | PE32 (i386) | process dies instantly: `ShellExecuteEx failed: Internal error`; screen sd=2.2 (bare desktop) |
| smf64 / cports64 / wds64 / everything64 | PE32+ (x64) | process alive at t=40, full render (sd up to 125.6) |

Root cause, confirmed from three independent angles:

1. **Wine build**: wine-9.0 x86_64 build in **new-WOW64 mode** — it `dlopen`s
   `lib/wine/i386-unix/ntdll.so` (ELFCLASS32) to run PE32 code.
2. **Host**: no 32-bit dynamic loader exists — `/lib/ld-linux.so.2` absent;
   `ctypes.CDLL(".../i386-unix/ntdll.so")` → `wrong ELF class: ELFCLASS32`;
   no sudo to install one.
3. **Prefix**: `WINEARCH=win32` is refused — `wine: WINEARCH is set to 'win32'
   but this is not supported in wow64 mode`; every prefix initializes as win64.

**Conclusion (correcting the M142 claim):** it is *not* that "Wine 9.0 categorically
cannot run PE32 applications" — the limitation is **this host's missing 32-bit userland**,
which the new-WOW64 build needs. `+process` traces show Wine correctly reaches
`NtCreateUserProcess` for the PE32 image and fails in the 32-bit loader bring-up.
Separation of failure classes: host-library limitation (PE32, all apps) ≠
prefix-init problem (none: win64 prefix boots cleanly) ≠ app-specific failures
(CoreTemp kernel driver, Rufus crash, TreeSize crash, AngryIP needs JRE — all x64 and alive).

## 4. Batch-3: 20 distinct application slots (Phase 3)

Runner `scripts/m143_batch3_run.sh` fixes the M142 harness bugs: absolute-path launch,
per-slot Xvfb display (430+), `wineserver -k` + `pkill` by exe name between slots,
all four t=8/16/26/36 frames kept + best copied. **No contamination** — every slot's
`wine.log` matches its screenshot (verified visually).

Downloads: 16 new binaries from official sources (Sysinternals, GitHub releases,
NirSoft, sumatrapdf-attempt blocked by JS bot-wall, IrfanView interstitial loop
blocked, foobar2000 x64 404, Core Temp/TreeSize/Rufus/CPU-Z/KeePassXC/Notepad3/
DOSBox-Staging official URLs). Every PE machine-checked; SHA256 recorded in
`artifacts/m143_batch3_download_report*.json`.

Batch-3 results (20 slots, verdicts in `artifacts/m143_batch3_visual_audit.jsonl`):

- **CONFIRMED (10):** VMMap (process-select dialog), BgInfo (main editor, after
  `/accepteula`), Notepad3 (full editor UI), CPU-Z 2.13 x64, KeePassXC 2.7.12
  (welcome screen), DOSBox Staging 0.83.1, FullEventLogView, RegScanner,
  BulkFileChanger, MultiMonitorTool.
- **PARTIAL (0 after re-inspection)** — BgInfo's EULA frame was re-run with
  `/accepteula` and now shows the main editor.
- **FAILED (10):** six 32-bit controls (AccessEnum x86, XnView, Greenshot, ShareX,
  foobar2000 v2.1.2 installer, Resource Hacker 5.x) — all bare-desktop sd=2.2,
  consistent with the Phase-2 host limitation, labeled `BLOCKED_RUNTIME`;
  plus four x64 app-specific failures: Core Temp (kernel-driver error dialog),
  Rufus 4.16 (Wine crash dialog), TreeSize Free (bug-report dialog, main window
  never rendered), Angry IP Scanner (needs Java runtime — `BLOCKED_RUNTIME` class).

## 5. Manifest reconciliation (Phase 4)

`docs/PILOT_100_MANIFEST.csv` (105 rows = 100 corpus + 5 replacement/extra apps
with their **own IDs** 101–105, per rule 6):

- 22 `WINE_RENDER_CONFIRMED` (each pointing at its visually-verified evidence dir)
- 4 `WINE_RENDER_PARTIAL` (Total Commander, Process Monitor, Autoruns, RAMMap)
- 13 `WINE_RENDER_FAILED` (with reasons: PE32-control, crash dialog, driver error)
- 1 `BLOCKED`, 65 `PENDING` (unrendered corpus apps — no evidence invented)
- 10 M142-misattributed rows **reset honestly** (FreeCommander, WizTree, KiTTY,
  Wireshark, Nmap, MobaXterm, Notepad2, Geany, PSPad, HxD): these apps' "renders"
  were other apps' screenshots; they return to PENDING.
- KeePass (081) stays PENDING — the KeePassXC render is recorded under its own ID 105.

Reference corpus: `artifacts/m143_wine_reference_corpus.json` — 51 render records
with screenshot path, SHA256, dimensions, pixel sd, verdict, wine build, binary path,
prefix arch and capture geometry — ready for MiniWin differential rendering.

## 6. Counts (honest)

| Metric | Count |
|---|---|
| Distinct applications with **visually-confirmed** Wine renders | **22** (17 from M142 audit + 10 new batch-3, minus overlaps) |
| Partial renders (app dialog, not main window) | 4 |
| Failed renders (error/crash/contamination) | 13 slots this milestone |
| Render PNGs on disk | 51 (31 audited + 20 batch-3) |
| Duplicate binaries byte-identical | 1 pair (005/006-doublecmd) pruned from counts |
| Blocked downloads (bot-walls / 404 / interstitials) | SumatraPDF, IrfanView, foobar2000-x64, SciTE, FastStone, CrystalDiskInfo (SF 403), Process Hacker (SF 403), CoreTemp-alternate, ShellExView/ControlMyMonitor 404, WirelessNetView/FolderChangesView 404 |
| PE32 apps blocked by host (no 32-bit loader) | all i386 binaries in corpus (kept, retry when host gains 32-bit libs) |

## 7. Next milestone (M144 proposal)

1. Batch-4: 20 further distinct corpus slots (043–100 range) with x64 builds —
   fastStone/IrfanView mirrors, Paint.NET, Greenshot x64 if released, Notepad2-mod
   x64, HWiNFO x64, CrystalDiskInfo via mirror, Inno Setup x64, NSIS x64, 7zFM done…
2. Retry PARTIALs to main-window state with `/accepteula`-style flags
   (Total Commander needs install-completion, RAMMap filter driver, Autoruns GUI exe
   instead of CLI-syntax dialog, Procmon driver).
3. Retry x64 FAILEDs with diagnostics (CoreTemp/Rufus/TreeSize WINEDEBUG=+relay).
4. Begin MiniWin-vs-Wine differential rendering on the 22 confirmed references.
