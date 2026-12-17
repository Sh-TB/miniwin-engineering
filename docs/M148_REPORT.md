# M148 — REAL APPLICATION USABILITY RECOVERY Report

**Commits:** `2259a95` (typed-input pipeline + virtual-list contract), `7feda6e` (live dialog model) — pushed to origin/main. G1 12/12 pinned twice this milestone (`185404`, final pin). Repo verified at `cd83542` (M147 final) before any change.

## Phase 0 — recovery and verification

- HEAD = origin/main = `cd83542`; working tree carried only pre-existing untracked pilot100 evidence.
- Build clean; M147 gallery (8 pairs) and font_conformance.json present and hash-indexed.
- **M147's conclusions independently re-tested and corrected:** the M147 report called WinRAR "PARTIAL — toolbar icons render". That was true but insufficient: the main file list is EMPTY (stage 8 absent), and the evaluation nag dialog was UNCLOSEABLE (it painted forever). Twelve-app stage classification at M148 start: **nothing FUNCTIONAL; every list-based app failed stage 8 (application-specific content)**.

## Phase 1 — the 10-stage success contract (scripts/m148_stages.py)

Stages 1-10 per the mission; classifier reads each app's api_trace.json + frames. Start-of-milestone: 0 apps past stage 8. End-of-milestone: 7 apps at 9-10/10 (see the scorecard). Classification remains honest: **no app is claimed FUNCTIONAL** — primary purposes still have documented blockers.

## Phase 3 — root causes found and fixed (all trace-proven, all shared)

1. **Key slots silently eaten** — the pump's key branches advanced `g_keyi++` BEFORE the consume gate: non-consuming probe rounds discarded keys. Everything's 3-key query delivered ONE character. Fix: peek, not pop.
2. **Keyboard starvation** — posted floods + paint generation out-prioritized the modulo-paced key branch indefinitely (26 deliveries, zero WM_KEYDOWN); the gate-bypass needed `!g_timer_live`, blocked while the app's keep-alive timer lived. Fix: input-priority order per wine dlls/user32/message.c (posted → input → generated); modulo dropped for keys.
3. **Focus routing** — keys/WM_CHAR went to the pump's main hwnd; `SetFocus(0x30002)` was tracked but ignored. Fix: all key/char deliveries target `g_mw_focus_win`.
4. **EDIT text model absent** — WM_CHAR was swallowed: no text store, no EN_CHANGE. Fix: engine EDIT/COMBOBOX model appends printable chars, trims on VK_BACK, sends EN_CHANGE (`WM_COMMAND MAKEWPARAM(id, 0x300)`) to the parent — wired into the SendMessage router AND as the SW-1398 subclass fall-through (guest subclass returned 0 = not consumed = the original Edit proc handles it, wine EDIT_WMChar).
5. **Virtual (owner-data) lists unsupported** — zero `LVS_OWNERDATA` handling. Fix: `LVM_SETITEMCOUNT` (0x102F) stores the row count, `LVM_GETITEMCOUNT` returns it, and the list painter pulls each cell via **LVN_GETDISPINFOW** NMLVDISPINFO notifications to the parent (wine listview.c LISTVIEW_GetItemDispInfo).
6. **Live dialog model** — `mw_dialog_run` sent WM_INITDIALOG then an immediate canned WM_COMMAND(IDOK): real dialogs never interacted. Fix: the dialog arms live state and sends ONLY INITDIALOG; the pump hit-tests template children on button-UP and sends WM_COMMAND with the child's OWN id; **EndDialog retires the DLGTEMPLATE children** (dlgchild flag set in BOTH template walkers) and requests a composite. First attempt retired the main UI's 6 children too — fixed via the tag.
7. **Non-EX dialog template rect capture** — dialog children outside the EX walker had rect 0: unclickable and unpositionable (PuTTY's Open/Cancel). Fix: DLGITEMTEMPLATE words 4-7 captured at the SW-1266 DLU×2 scale.

## Verified functional interactions (trace + visual evidence)

- **WinRAR 7.12 — real dialog interaction (evidence/m148/gallery/winrar_nag_closed.png):**
  click(360,88) → `[M148] dialog child id=1 cls=BUTTON clicked` → `WM_COMMAND` → `EndDialog(result=1) -> dialog closed` → 6 template children retired → the final frame shows the nag GONE and the main window SURVIVING: complete toolbar with 9 real resource-icon buttons (Add/Extract To/Test/View/Delete/Find/Wizard/Info/Repair + labels), captured columns Name/Size/Type/Modified, rebar+combo.
- **Everything 1.4.1 — real typed input (evidence/m148/gallery/everything_typed.png):**
  keys D,O,C → focus routing → WM_CHAR ×3 → EDIT text store → 3× EN_CHANGE → **"DOC" visible in the search EDIT**; the menu band shows all 7 items with correct gray states.
- Regression: putty/RAMMap/procexp/autoruns/bginfo/cports/mpchc/diskmon render counts unchanged; G1 12/12 ×2; WinRAR/npp/ProduKey frames unchanged.

## Phase 5 scorecard (scripts/m148_stages.py, final build `7feda6e`)

| App | Stages | Frames | Classification | Remaining blocker (first divergence) |
|---|---|---|---|---|
| Autoruns | 10/10 | 3 | PARTIAL | list content (standard LVM inserts never sent by the guest) |
| BgInfo | 10/10 | 4 | PARTIAL | list content |
| Everything | 10/10 | 32 | PARTIAL | MFT indexer never starts (no volume/index thread) — search can't return rows |
| npp | 10/10 | 21 | PARTIAL | (M146 chain intact) |
| WinRAR | 9/10 (stage 9 trace-verified via the dialog-click path) | 5 | PARTIAL | file list empty — the guest never calls FindFirstFile on any directory (wine enumerates the CWD; ground truth: 25 folders + statusbar totals) |
| RAMMap | 9/10 | 15 | PARTIAL | main list |
| procexp | 9/10 | 3 | PARTIAL | virtual-list rows need the guest's OWNERDATA population |
| PuTTY | 7/10 | 3 | LOAD_ONLY | the app sized its config window 100x100 from font metrics — the Open button falls outside (M149: font-metric-driven layout) |
| ProduKey | 8/10 | 3 | LOAD_ONLY | registry rows guest-gated (M146, unchanged) |
| DiskMon | 8/10 | 3 | LOAD_ONLY | window-create path |
| cports | 4/10 | 1 | LOAD_ONLY | early gate |
| MPC-HC | 3/10 | 2 | LOAD_ONLY | early gate |

**Nothing is FUNCTIONAL** — the primary purposes (WinRAR archive listing, Everything search results, PuTTY session opening) each still have a documented first divergence. No WINDOW_ONLY/LOAD_ONLY is claimed as FUNCTIONAL.

## Phase 4 — wine comparisons used

- WinRAR under wine 9.0 (reused prefix): full UI — columns, 25 directory rows, statusbar "Total 25 folders and 5,762,084 bytes in 10 files"; the settings/nag dialogs behave modally. Stored: evidence/m147/wine_winrar/wine_t22.png. This is the behavioral target for the enumeration fix.
- wine source contracts cited in-code: user32/message.c (queue priority), user32/edit.c (EDIT_WMChar), comctl32/listview.c (GetItemDispInfo), user32/dialog.c (DIALOG_DoDialogBox). No wine subsystem copied.

## Phase 2 — menu behavior

The M147 band improvements hold; the keyboard/focus fixes make menu-key navigation delivery reliable. Remaining (M149): the INITMENUPOPUP lazy-populate gate (Everything's submenus), the WinRAR band rebuild after the dialog close (File/Options reinsert ordering), keyboard menu cascading. Classified PARTIAL — no visual patch was applied.

## Phase 7 — governance

- G1 12/12 (`185404` + final pin); regression suite green; evidence hashes in evidence/m148/gallery/index.json.
- Issue comments: #48 and #54 (evidence-backed, links in the final reply).

## M149 priorities (exact)

1. WinRAR file-list enumeration: why the guest never calls FindFirstFile (wine enumerates the CWD; compare with a wine relay trace under a workspace prefix — /tmp is refused for prefixes).
2. Everything's MFT/indexer startup (the volume thread).
3. PuTTY font-metric sizing (the config window 100x100 → Open button outside).
4. The INITMENUPOPUP lazy-populate gate + menu cascading.
5. procexp/Autoruns list population via the new virtual-list contract.
