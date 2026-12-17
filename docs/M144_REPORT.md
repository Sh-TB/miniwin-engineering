# M144 — Wine-Guided MiniWin Rendering Reconstruction: Baseline, Fix Wave & Differential Pipeline

**Milestones:** M144 (of the M144–M150 mega mission) · **Repo:** `Sh-TB/miniwin-engineering`
**Base:** `3b06869` (M143) · **Fix commits:** `32847d6` (wave 1) + this commit (wave 2)

## 1. Phase Zero — Recovery and independent baseline

- **Sandbox reset recovery:** the working tree was stale at October's `242af84`
  (SWEEP-030 lineage); `git fetch` + ff-merge restored true `origin/main = 3b06869`
  (M143). Untracked October leftovers backed up to `/tmp/m144_backup/` (not lost).
- **Wine runtime rebuilt:** Kron4ek `wine-9.0-amd64.tar.xz` re-downloaded
  (sha256 `cf0c09d4...`, matches the build M142/M143 used), plus **wine-mono 9.4.0**
  installed into the win64 prefix (the M143 prefix survived but Mono didn't;
  without it BgInfo-class apps hit the Mono-installer dialog instead of rendering).
- **MiniWin harness verified:** `make` clean build (46 s), `fetch_guest.sh`
  hash-pinned corpus works (62 entries). Guest binaries are METADATA-ONLY in git —
  after the reset every binary had to be re-fetched (produkey upstream re-shipped:
  new exe sha `0f5967df...`, recorded; the old pin `e4604e0e...` is stale upstream).
- **G1 acceptance:** pinned twice during the mission, 12/12 both times.
- **Issues:** 30 open (#[wine-ref] 32–47 batch, #48 master tracker, #49–53
  wine-install chain). This milestone publishes to #48 + new implementation issue.

## 2. WS-C — Three root-cause rendering fixes (Wine-guided)

All three were found by **Wine-vs-MiniWin differential analysis** on real apps,
each implemented minimally and regression-gated (G1 12/12 after every wave).

### Fix 1 — Clipped composite paint (`mw_engine_paint_children`)
- **Reproducer:** Everything 1.4.1.1028 x64: Wine renders menu + search + list
  chrome; MiniWin rendered flat gray. Frame forensics: frame_001 painted 3
  controls (746k white px) then frames 2–6 collapsed to 208 white px.
- **Root cause:** the WM_PAINT pump's distinct-parent walk (SW-1625 prong 2)
  composites CHILD windows that own children (Everything's statusbar 0x30001 and
  listview 0x30003 each have a child) — every such paint re-filled the ENTIRE
  framebuffer with the 0xC0C0C0 dialog face, erasing the main window's content.
- **Wine reference:** `dlls/user32/painting.c` — a WM_PAINT update region is
  clipped to the window's own client rect.
- **Fix:** resolve the painted window's ABSOLUTE surface rect (parent-chain
  walk) and clip both the face fill and the control loop to it; the SW-1520
  menu band paints only for the full-surface (top-level) case.
- **Result (vision-verified):** menu bar + search box + persistent white list
  area; white region survives to the last frame.

### Fix 2 — SetMenu/GetMenu top-level bind
- **Root cause:** `mw_SetMenu` only honored the legacy `MW_GUI_HWND` identity,
  so SW-1382 minted top-levels (Everything's main 0x11000) silently dropped
  their menus (`SetMenu(menu=0x50001) -> TRUE` but no band ever drawn).
- **Wine reference:** `dlls/user32/menu.c` SetMenu binds any top-level.
- **Fix:** SetMenu binds `g_main_menu`+`g_main_hwnd` on any toplevel (children
  refused honestly); GetMenu mirrors. Menu band now renders (band=20 in trace).
- **Regressions:** produkey/WinRAR-style menu'd windows unchanged (G1 green).

### Fix 3 — atlthunk.dll subsystem (ATL thunk) + IPHLPAPI owner-module parity
- **Reproducer:** TCPView 3.11 x64: 0 frames. Trace: after RegisterClassExW the
  app LoadLibraryA'd `atlthunk.dll`, GetProcAddress'd all four `AtlThunk_*`,
  got NULL everywhere and unwound to `ExitProcess(0)` BEFORE creating a window.
- **Wine reference:** `dlls/atlthunk/atlthunk.c` four-export contract.
- **Fix:** mint-handle thunk table + RWX stub `mov rcx,<this>; mov rax,<proc>;
  jmp rax` (guest images are already RWX; `__builtin___clear_cache`).
  `GetOwnerModuleFromTcp/Udp[6]Entry` typed `ERROR_NOT_FOUND` — **wine 9.0
  doesn't implement them either** (wine-parity, no fabricated owner data).
- **Result:** TCPView 0 frames → window titled "TcpView" + menu band + ATL
  thunk live (AllocateData→InitData(proc,this)→DataToCode all traced). Remaining
  gap: ATL OnCreate doesn't create its listview children yet (next milestone).

### Fix 4 (wave 2) — Absolute results anchoring (guest SetCurrentDirectory)
- **Reproducer:** Notepad++ 8.9.8.1 portable: 0 frames in 40 s AND 90 s, although
  the pump delivered 39 events and 19 dumps were attempted.
- **Root cause (bisected with [DUMPDBG] instrumentation):** npp calls
  `SetCurrentDirectoryW` to its own folder at startup; MiniWin honors it with a
  host chdir; every later relative `fopen("miniwin-results/...")` in the frame
  dump resolved against the APP folder → `fopen -> NULL errno=2` → BMPs never
  written. (Same class as SW-1490's runner-CWD bug, now on the guest side.
  everything/produkey never chdir, which is why they worked.)
- **Fix:** results tree anchored with `getcwd()` at loader startup —
  `miniwin-results/<exe>` and all frame BMP writes are absolute.
- **Result (vision-verified):** npp renders 19 frames: menu bar present
  (`MINIWIN_RENDER_PARTIAL` — tab bar stubs, edit area still empty: Scintilla
  rendering is the next frontier).

## 3. WS-E — Differential pipeline (reusable, machine-readable)

`scripts/m144_differential.py <app> <exe>` produces for any app:
`wine.png` (fresh per-slot Xvfb render), `miniwin.png` (standard GUI battery),
`side_by_side.png`, `diff.png` (heat), pixel metrics (changed-ratio, both sds),
vision-model verdict (`MINIWIN_RENDER_*` labels — no sd-only claims), and appends
a full record to `evidence/m144/RENDER_ITERATIONS.jsonl` (mission-required fields).

## 4. WS-B — Differential matrix so far (honest)

| Application | Wine | MiniWin (before) | MiniWin (after) | Root cause fixed | Remaining |
|---|---|---|---|---|---|
| Everything 1.4.1.1028 x64 | PARTIAL (chrome, empty list — no NTFS on Linux either) | FAILED (flat gray) | **PARTIAL** (menu+search+list) | eraser bug + SetMenu | column headers/statusbar layout |
| ProduKey 1.30 (fresh) | CONFIRMED (table+keys) | not runnable (binary lost) | **CONFIRMED** (headers+table, vision) | — | empty rows (no registry keys seeded) |
| TCPView 3.11 x64 | FAILED in wine too (unimplemented GetOwnerModuleFromTcpEntry) | 0 frames | **PARTIAL** (window+menu) | atlthunk subsystem | ATL OnCreate children |
| Notepad++ 8.9.8.1 x64 portable | CONFIRMED (M143) | 0 frames (silent) | **PARTIAL** (menu bar) | absolute results anchoring | Scintilla edit area |

Pixel metrics example (produkey): changed-ratio 0.574 vs Wine, wine_sd 125.6 vs
miniwin_sd 35.6 — the gap is the empty list body, not the chrome.

## 5. WS-A — Corpus state

- M143 baseline restored and verified: 105 manifest rows
  (22 CONFIRMED / 4 PARTIAL / 13 FAILED / 1 BLOCKED / 65 PENDING).
- Batch-4 (20 NEW slots) selection drafted: 13 official NirSoft x64 URLs
  probed OK (browserdownloadsview, driverview, installedappview, gdiview,
  filetypesman, networkopenedfiles, usbdeview, uninstallview, wifiinfoview,
  outlookaddressbookview, processactivityview, specialfoldersview + one local)
  + MPC-HC x64 / KeePassXC / qBittorrent / Far x64 / Rainmeter from official GH
  releases. Direct-URL bot-walls persist (SumatraPDF, IrfanView, SourceForge 403s,
  audacity 404) — recorded honestly in `evidence/m144/batch4_report.json`.
- **Batch-4 execution did not fit this milestone's budget** (the mission spent
  it on implementation per the 30%/30% allocation). It is the first workstream
  to resume: `scripts/m144_batch4_dl.py` is ready and idempotent.

## 6. Acceptance-gate status (honest)

- Gate A (100 honest Wine verdicts): NOT met yet — corpus at 46 attempted / 22
  confirmed; batch-4..N scripted but not run.
- Gate B (MiniWin paired evidence): started — 4 apps paired, each with wine+mw
  PNGs, logs, diff images, vision verdicts in `evidence/m144/`.
- Gate C (implementation campaign): **3+1 real fixes landed**, each with a
  reproducer, wine-reference rationale, and G1-gated regressions.
- Gate D (visual validation): no sd-only claims; every state change verified by
  the vision model; pre/post frames preserved.
- Gate E (publication): commits pushed to main; #48 updated; new implementation
  issue filed with reproducers.

## 7. Next milestone (M145) — highest-impact targets

1. **Batch-4 Wine run** (20 slots, script ready) + visual audit → push corpus
   toward Gate A.
2. **ATL OnCreate children** (tcpview-class): trace why the ATL create path
   stops before CreateWindowExW for the listview/toolbar.
3. **Scintilla rendering** (npp/notepad3): the edit area stays engine-gray —
   Scintilla's WM_PAINT path through the guest class proc.
4. **Child-layout** (Everything headers/statusbar at y=0 collision): model the
   app's WM_SIZE relayout instead of storing raw SetWindowPos rects.
