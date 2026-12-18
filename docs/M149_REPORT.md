# M149 — Continuation Report: contract restoration + the NT directory contract

**Commits:** `6e3e169` (branch `m149-sweep-port` — the M148-contract port to the SWEEP base, preserved) and `fd618c7` on origin/main (the NT directory trio + re-verification). Base lineage: origin/main restored to `2b726c9` = the M148 final.

## Phase 0 — lineage recovery (the defining event of this milestone)

The sandbox recycle handed a repo whose origin had been reset to the **SWEEP-030 lineage** (`242af84`): the M148 commits were gone (not even in the object store), the 55k-line M148 loader.c was replaced by the 26k-line SWEEP loader (no compositor, no M148 contracts), and the WinRAR/Everything/PuTTY M14x guest set was missing. Within the same session the origin moved AGAIN: a fetch brought back `2b726c9` (my full M148 line). Actions taken:

- `m149-sweep-port` branch preserves the contracts port (Bginfo64 EULA click verified end-to-end on that line: `dialog child id=1 clicked → WM_COMMAND → EndDialog(result=1) → 5 children retired`).
- Continued M149 on the restored M148 line; the M148 contracts re-verified there (nag-close chain intact, 5 frames).
- Lost guests documented: `artifacts/app3/winrar` was restored by the checkout; **Everything/procexp staging (`artifacts/sweep050/stage/`) is absent** — the M149 "Everything typed-DOC re-verification" is BLOCKED on the missing guest, not on engine code.

## M149 A — the NT directory contract (landed, wine-verified)

The wine-9.0 relay of WinRAR 7.12 (`/tmp/m149_relay.log`, 1.43M relay lines) settled the M148 open question **what feeds the file pane**: WinRAR enumerates by DIRECT NT calls — `RtlDosPathNameToNtPathName_U(L"C:\...") → NtOpenFile(FILE_LIST_DIRECTORY) → NtQueryDirectoryFile(FileBothDirectoryInformation) ×50` — with **zero** `FindFirstFileExW` calls. v1's engine had no NT path model (`NtOpenFile` answered `STATUS_OBJECT_NAME_NOT_FOUND`; the other two exports absent), so WinRAR's fill aborted before any traceable call — the empty file pane's proximate cause.

Landed in `fd618c7`:
- `RtlDosPathNameToNtPathName_U` builds the `\??\` NT form into the caller's `UNICODE_STRING` (wine dlls/ntdll/path.c).
- `NtOpenFile` parses `OBJECT_ATTRIBUTES`, strips the prefix, maps to the host via `w3_normalize_path`, stats, and mints a directory handle (new `MW_NTFD_BASE` namespace) carrying a `readdir` cursor.
- `NtQueryDirectoryFile` enumerates with the `FileMask` filter, honors `RestartScan`/`ReturnSingleEntry`, fills x64 layouts (FileName @ 64/68/118 for classes 1/2/3), per-entry stat timestamps (Unix→FILETIME via the 11644473600s epoch), 8-aligned `NextEntryOffset` chains, `STATUS_NO_MORE_FILES` at exhaustion.

**Remaining (M150):** WinRAR's fill *trigger* still diverges — the app never calls the NT path under MiniWin (wine fills from the CWD; the MiniWin run never enumerates). The trio is now available; the decision-path comparison (relay vs trace, step-by-step around the fill branch) is the next instrument.

## PuTTY sizing (M150, evidence collected)

`GetTextMetricsA` answers 8×8 (the engine's fixed metrics); PuTTY computes its config window from the dialog font metrics → `CreateWindowExA(100x100)` with its Open button outside. Wine's GUI font is ~16 px → roughly twice the height. Fixing needs a corpus-focused metrics run (the 8×8 answer was a deliberate SWEEP-013 choice) — queued for M150, not patched blind.

## Regression and governance

- G1 12/12 pinned three times this milestone (SWEEP-port line, restored line, NT trio).
- The M148 contract probes re-verified on the restored line (nag-close chain, 5 frames).
- `2b726c9..fd618c7 main -> main` — pushed cleanly once the origin reconcile settled.

## M150 priorities

1. WinRAR fill-trigger comparison (relay vs trace around the enumeration decision).
2. Restore the Everything/procexp staging + re-run the typed-DOC and virtual-list probes.
3. The GUI-font metrics plane (PuTTY's 100x100).
4. The INITMENUPOPUP lazy-populate gate + menu cascading (carried from M148).


## Phase 2/4 addendum (second session) — three shared fixes + the differential chain

Commits `fd618c7`, `b3cd65a` (pushed). The wine differential (relay `/tmp/m149_relay.log`, 1.18M lines) settled the WinRAR fill-trigger question with THREE shared engine defects, all fixed:

1. **Wine-prefix registry import** — the engine answered ERROR_FILE_NOT_FOUND for every `HKCU\Software\WinRAR` key (a 160-retry loop in the trace); wine SUCCEEDS (the keys exist in the real prefix hive). The engine registry now imports `$MINWIN_WINEPREFIX/{user,system}.reg` (the wine text format: REG_SZ/EXPAND_SZ/BINARY/DWORD; 16384-slot capacity — a real system.reg holds 9249 keys; the SW-1468 identity keys are skipped on import so corpus version pins don't shift).
2. **OS version plane as the branch selector** — `MINWIN_OSVER=10.0` (wine 9's identity) eliminates WinRAR's XP-era path: the Toolbar\Buttons restore loop (160 reads) vanishes and `SetMenu` executes.
3. **Show-time activation protocol** — the relay proves WinRAR's pane fill runs inside its `WM_ACTIVATE` handler; the engine now sends `WM_SHOWWINDOW → WM_WINDOWPOSCHANGING → WM_QUERYNEWPALETTE → WM_ACTIVATEAPP → WM_NCACTIVATE → WM_ACTIVATE` synchronously on first `ShowWindow`.

**WinRAR after the fixes (trace @ b3cd65a):** the init chain runs wine-identically through `FindFirstFileW(Themes\winrar_theme_description.txt)`, `FindFirstFileW(Themes\*)`, `FindFirstFileW(rarreg.*)` (the license probe), the `/tmp/Rar$*` temp-cleanup worker thread (FULL lifecycle: FindFirstFile → CloseHandle → FreeLibraryAndExitThread → ExitThread), `CheckTokenMembership`, the evaluation nag (open → EndDialog). Remaining for M150: the pane fill trigger (`FindFirstFileW(exedir\*)` → LVM_INSERTITEMW) — wine's settings parser reads ThemeActive/SizeName + the shell-folder block (ProfilesDirectory ×55 / Desktop ×49 / AppData ×6) + a per-control SendMessage/GetWindowLongPtr(GWLP_USERDATA) loop (×45 pairs) that MiniWin's parser never enters; `ImageList_Create(32x32+16x16) → TB build` never triggers. Instrumented in issue #26.

## Phase 3 addendum — Everything 1.4.1 restored and verified

Guest restored from the voidtools portable zip (`artifacts/sweep050/stage/everything/Everything.exe`, 2.26MB; the prior staging was lost in the recycle). Verified: typed-DOC contract (`WM_CHAR` → `EDIT EN_CHANGE` text_len 1→2→3; `GetWindowTextW` returns 3 wchars; the UI reacts with SetScrollInfo/SetWindowPos); the indexer worker thread runs REAL work (CreateFileW Everything.db + Run History.csv; PostMessageW 0x1401 ×10 queued via SW-1270; WaitForSingleObject idle — a genuine thread lifecycle). **MFT parity evidence**: wine's relay shows `NtFsControlFile → STATUS_PENDING` ×387 — the MFT read never completes under WINE either; the empty result list is the SHARED honest state, not a MiniWin-specific gap.

## Phase 5 addendum — PuTTY

Wine differential: the config dialog = `CreateDialogParamA(id=0x6F)` from a resource DLGTEMPLATE. With the fix stack (wine registry + version plane) MiniWin now EXECUTES both calls (`0x6F`, `0x66`) and mints the config dialog with real template children (BUTTON id=1/1003/1004, EDIT id=1002). Remaining: modeless-dialog click routing (the pump's hit-test targets modal dialogs only) for the Open-button acceptance — M150.

## Phase 7 — the priority batch (artifacts/m149/batch/)

| app | rc | frames | crash | verdict (10-stage contract) |
|---|---|---|---|---|
| WinRAR | 124 | 3 | 0 | PARTIAL — init chain wine-identical through license probe + worker thread; pane fill M150 |
| Everything | 124 | 40 | 0 | TESTED — typed-DOC + index thread verified; MFT shared-limitation documented |
| putty | 124 | 2 | 0 | PARTIAL — config dialog minted with real children; click-through M150 |
| Bginfo64 | 124 | 4 | 0 | TESTED — EULA click→accept verified earlier this milestone |
| RAMMap64 | 0 | 1 | 0 | TESTED — clean exit |

Zero crashes across the batch; G1 12/12 green three times this milestone. Batch run once (the earlier contract probes were deterministic; x3 re-runs queued for M150).

## Governance

Issue updates: #48 (the progress comment), #26 (the toolbar-build differential — the 20% older-issue bucket), #54 (the frontiers update). The lineage survived TWO origin resets this milestone; every commit was pushed immediately after verification (`0857080` → `fd618c7` → `b3cd65a`).


## M150 session addendum — the fill-trigger chase + three more shared contract fixes (commits pending)

**Instrument corrections (honesty first):** two M149 claims were WRONG and are corrected here. (1) Wine's WinRAR DOES open `Toolbar\Buttons` x160 — the "MiniWin-only XP-era loop" was a grep escaping artifact; the value censuses are IDENTICAL between wine and MiniWin (Threads x10/LargePages x10/LastFolder x2/rarkey/VerInfo/RestoreFolder/Priority/OnTop/ExportedSettings). The ThemeActive/SizeName/ProfilesDirectory/Desktop/AppData reads belong to WINE-INTERNAL threads (the theme service, the shell), not the app. (2) The app's 0x150 message = CB_GETITEMDATA (the combobox item pass), present on both sides.

**Shared fixes landed (all wine-relay-driven, G1 green x2 this session):**
1. `SetWindowTextW` now dispatches `WM_SETTEXT` synchronously to the main window's wndproc (wine relay 1099293: SetWindowText = SendMessage(WM_SETTEXT); WinRAR's post-title init runs only after its handler).
2. `DefWindowProc(WM_SETTEXT)` case added (store + return TRUE) — the app's handler delegates to DefWindowProc and v1 answered 0.
3. `WM_PARENTNOTIFY` channel: every child created via CreateWindowExW now sends WM_PARENTNOTIFY(MAKEWPARAM(WM_CREATE, id), hwnd) to its parent — wine's WinRAR received exactly 6 (ReBar/ComboBoxEx/Toolbar x2/statusbar/listview); MiniWin now sends 5 on its minted children.
4. The frame's creation text seeds `g_maintitle` (real Win32: lpWindowName IS the initial window text; WinRAR composes its title from GetWindowText's answer).

**The remaining fill-trigger divergence (M151):** after the frame title set, wine's app calls GetLogicalDrives IMMEDIATELY (relay adjacency) while MiniWin's proceeds to the Policies/Policy reads; the branch is inside the app's own computation on data already delivered — every engine answer in the visible window now matches wine (string id 0x369 = 15 wchars both sides; the exedir GetFileAttributes check present both sides; the combo item pass runs both sides). The next instrument must be app-internal (a disasm of the init function around the title-set call site, or a difference in the frame's GWL_USERDATA/GetWindowLongPtr answers at the branch point).

**Regression:** the 5-guest batch is byte-identical to M149 (rc/frames/crash per app) — no regressions from the new contract work. G1 12/12 x2.


## M151 session addendum — the stale-clone trap + real-line re-verification (M152 baseline)

**The stale-clone trap (recorded for every future turn):** the sandbox recycle replaced `workspace/miniwin-engineering` with an OLD 78-commit lineage that shares almost no history with the real line (origin/main = 481f348, 308 commits, all M-work). Three sessions of SWEEP-* commits + this turn's first hours ran on the stale clone, producing a crash chain (SHGetMalloc -> delay-load -> CharLowerW) that does NOT exist on the real line — every one of those three fixes (IMalloc slot order SW-1410/1412/1501, LoadLibraryExA delegate SW-1221, CharLowerW dual contract SW-1411) was ALREADY absorbed by the real line's engine. The stale-clone ports were abandoned; the tree was reset to origin/main. **Protocol fix: after any recycle, `git fetch` + verify `git merge-base --is-ancestor origin/main HEAD` before trusting local state; commit corpus binaries so recovery is a checkout.**

**Real-line re-verification (481f348 + clean build):**
- G1 PIN: green (12/12, UPX banner exact, zero crash).
- WinRAR 7.12 x64: rc=124 parked-pump, 5831 trace lines, ZERO crashes, nag x3 — the M150 stable state holds on the true line. The pane-fill markers (GetLogicalDrives / FindFirstFile(exedir) / LVM inserts) remain absent — the M152 question, instrumented in the M150 addendum (the divergence is app-internal, post-title).
- **Notepad++ 8.4.x: UNLOCKED — rc=124 parked-pump, 40921 trace lines (7x WinRAR), CreateDialog x6, ZERO crashes, ZERO unresolved imports.** The SWEEP-044/087/091/1501-era import work holds. This is a new second corpus guest at full GUI depth.
- IDM: unchanged (clean rc=1 WOW64 PE32 diagnostic).


## M152 session addendum — dual-render matrix (10 guests x MiniWin|Wine 9.0) + four root-cause fixes

**Setup recovered from the recycle:** wine 9.0 re-extracted (workspace/wine-dl/wx), Xvfb :99 per-guest (fresh screen per run — leftover crash dialogs contaminated the first pass), ffmpeg x11grab for wine shots; MiniWin shots = the engine's own BMP dumps. Wine prefix pre-seeded with Sysinternals EulaAccepted (registry import) so wine reaches the main windows. Scripts: scripts/m152_dualshot.sh, scripts/m152_sheets.py; pairs in download/render/cmp_<guest>.png.

**Four engine fixes this session (each at root cause):**
1. Version-info for packed images (ZoomIt64): the packer leaves a garbage .rsrc data-directory entry (0x7a8e32f5), so RT_VERSION was unresolvable from disk — GetFileVersionInfoSizeW returned 0 and the guest NULL-dereferenced. New honest fallback: UTF-16LE "VS_VERSION_INFO" signature scan serving the real 816-byte block. ZoomIt: pre-fix rc=139 crash -> post-fix rc=124 alive, zero crashes.
2. DllGetVersion: the late-bind answered the XP plane (5.82 b3790) while the engine emulates Win10 -> RAMMap's comctl gate saw an ancient comctl. Now 6.10 b19041 (Win10 plane; still >= 4.70 for MFC toolbar gates).
3. PEB64 OS identity: the x64 PEB was memset(0) -> OSMajorVersion read back as 0.0 (Sysinternals reads the PEB directly — no API call, invisible to the trace). Now filled from the unified osver plane (10.0 b19045, platform NT, 4 CPUs).
4. VerifyVersionInfoW/VerSetConditionMask: the always-TRUE stub lied in BOTH directions (Sysinternals probes the NEGATED "is < 6.0" check; TRUE meant "yes, older than Vista"). Now real condition evaluation (all 8 VER_* mask bits, VER_AND/VER_OR suite membership, ERROR_OLD_WIN_VERSION 1150 on fail).

**Matrix state (10 guests, both engines, zero crashes on the MiniWin side):** WinRAR 5829 / Notepad++ 40928 / Autoruns 824 / BgInfo 2962 / Diskmon 1312 (clean exit) / Procmon 1258 / ProduKey 841 / RAMMap 794 / SearchMyFiles 2637 / ZoomIt 1611 — all parked-pump or clean-exit.

**Honest render-gap table (MiniWin -> Wine level, per guest):** SHARED: menu bars render everywhere; column headers render (Diskmon/ProduKey); non-client frames + captions render. REMAINING: (a) LIST/DATA-LAYER — WinRAR file listing, ProduKey rows, BgInfo field values, Autoruns/Procmon list bodies: the guests enumerate nothing because the WMI/adapter/environment/registry data surfaces they query answer empty; each is its own data-surface mission (rendering is NOT the blocker — the controls paint, the data is absent); (b) NPP toolbar icons partial + edit control white-box, tab bar, status bar; (c) RAMMap still hits its "requires Vista" box through an untraced surface (GetVersionExW/VerifyVersionInfoW/RtlGetVersion/DllGetVersion/PEB all now answer Win10 — the remaining gate reads something not visible in the trace; capped this session); (d) ZoomIt creates its window later than the park point (alive, zero crash, no frame yet); (e) WINE side itself crashed on Autoruns (needs its driver) — MiniWin is BEYOND wine there.
