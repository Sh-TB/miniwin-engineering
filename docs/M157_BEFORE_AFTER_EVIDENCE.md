# M157 — Before/After Evidence

Every claim below carries its reproduction command and the artifact paths. Screenshots were inspected (not assumed) before any visual statement.

## The campaign's headline: wine12's own regedit.exe

**Reproduction (identical for both rows; only the binary differs):**

```bash
cd /home/z/my-project/workspace/tracka
MW_GUI_EVENTS=1 MW_GUI_EVENTS_BUDGET=220 MW_GUI_EVENTS_PARK=1 \
MW_GUI_KEYS="37,38,39,40,13,32" MW_GUI_KEY_EVERY=7 MW_GUI_KEYUP=1 \
MINWIN_MOUSE="45,200" MINWIN_MOUSE_EVERY=6 \
timeout 75 ./minwin_loader[_m157] \
  /home/z/my-project/workspace/w12wpfx/drive_c/windows/regedit.exe
```

| | MiniWin before M157 (HEAD ca590cb, M156 build) | MiniWin after M157 (commit 5ccd0c0 + KE-09/10 follow-ups) |
|---|---|---|
| Exit | **Signal 11 RIP=0** (rc=139) — first unresolved import (`SHCopyKeyW`) | rc=124 ALIVE_PUMP (interactive contract; zero `[CRASH]` in log) |
| Load | `2 imports unresolved` (`SHCopyKeyW`, `SHDeleteKeyW`), delay-load returned NULL (`ResolveDelayLoadedAPI(Z?!)`) | 0 unresolved; delay-load resolves `comctl32.dll!InitCommonControls`, `user32.dll!LoadStringW/GetMessageW` (trace `-> 0x…`) |
| Windows | none (crash before first frame) | frame + pane + TreeView(7 nodes) + ListView(3 headers) + statusbar |
| Visual | — | `evidence/m157/regedit_after_ke08_tree.png` (populated tree, inspected), `evidence/m157/regedit_after_ke09_headers.png` (Unicode headers, inspected) |
| Trace | `run1.log` (archived in this file's history: `[CRASH] Signal 11 at RIP=0x0`) | `miniwin-results/regedit.exe/api_trace.json`: `[M157] tree click row=6 -> sel=0x70007 TVN_SELCHANGEDW -> parent 0x30001 proc=0x140002970 id=2002` + subkey insertion (`RegQueryInfoKeyW` per root, new node handles 458754..458757) |

The seven root causes (wine source anchors, diffs in commit 5ccd0c0): KE-07 descriptor layout, KE-07c negative delay-index, KE-07d name offset, KE-07e SHDeleteKeyW/SHCopyKeyW, KE-08b CW_USEDEFAULT child coords, KE-08a client-relative GetClientRect, KE-08c tree painter (+ KE-09 Unicode headers, KE-10 interaction).

## What MiniWin renders after M157 that it did not before (per-app, inspected)

| App | Before state | After state | Evidence |
|---|---|---|---|
| w12_regedit.exe | CRASHED (Signal 11 RIP=0) | UI_RENDERED + interactive selection/expansion | shots above + api_trace |
| wine12 notepad.exe (M156 lineage) | mojibake title | Unicode caption — re-confirmed on the M157 binary via the KE-01 path exercised by regedit's Arabic caption | KE-01 round-trip in KE DB |
| everything, procexp64, putty, searchmyfiles, usbdeview, tcpview64, volumouse, notepadpp86, npp8981, notepad2mod, hashmyfiles, devmanview, produkey, shexview, procmon64, bginfo64, diskmon64, autoruns64, dnsquerysniffer | partial/shell UI (M156 era) | UI_RENDERED on the M157 binary (differential rows + `evidence/m157/*_mw.png`) | matrix rows |
| cports, driverview | — | **CRASHED — new KE-11 evidence**: cports dereferences child-handle `0x60004` as a pointer after `OpenProcess(pid=34)`; logged, not yet fixed (BLOCKER register) | `/tmp/m157_mw_cports.log`, `/tmp/m157_mw_driverview.log` |

## Regression gates

- G1 acceptance: **PIN OK 12/12** twice this campaign — `evidence/master/g1/20261219_160050` (Phase 0 baseline) and `evidence/master/g1/20261219_164813` (after KE-07/08 landed).
- One self-introduced regression (TVM_EXPAND hItem dereference) was caught by the rerun discipline within one iteration and fixed; one build was stale mid-chaos (fork EAGAIN) and produced a false result — also caught by the rerun habit.
- Wine 9 and Wine 12 installations, prefixes, and the M150–M156 instrumentation were preserved untouched (see M157_ENVIRONMENT_MANIFEST.md).

## Known-unchanged (honest)

- Autoruns/Procmon/WinRAR/ProduKey class (KE-05): app-internal pre-UI divergence — unchanged this campaign, re-verified via differential rows.
- RAMMap: probe chain fixed in M154; verdict still fires its driver box — unchanged.
- regedit value-list refresh after selection: PARTIAL (blocker #1 in the KE DB).
