# M146 — GUI Fidelity Recovery Report

**Commits:** `1d1757d` (Everything chrome chain), `09a908a` (statusbar self-position), `8c96258` (text conformance harness), `545cf21` (ProduKey seed-first + diagnosis), `80a0b00` (Scintilla + BitBlt hardening) — remote main; **G1 12/12 pinned 5 times** (161057, 163611, 164555, 170153, 171110).

## Phase 0 — verified
HEAD=origin/main=6675d7e; M145 commits remote; issues #48 (17 comments) / #54 (1) current; all 5 published evidence files SHA-indexed (`evidence/m146/reaudit/index.json`); fresh 4-app pairs REPRODUCED with the current binary (not reused screenshots).

## P1 — text conformance (harness: scripts/m146_text_metrics.py)
- **MEASURE-DRAW CONFORMANT**: 12 required cases over the engine's own GUI face (DejaVuSans.ttf, the exact `advance.x>>6` model of mw_ft_width_utf8/mw_ft_text_utf8): worst |delta| = 1.06px (menu labels, titles, mixed case, digits/punct, narrow `iiiiiiil`, wide `WWWWWWWM`, accents, 12/13/18px). Answer to question 3: **measurements match rasterization**.
- Font-environment parity recorded: MiniWin = DejaVuSans.ttf, menu 13px / caption 18px (SW-1627 policy); Wine = MS Shell Dlg 2 8pt ≈ 11px at its DPI — a size POLICY delta, recorded, not a defect. Answers 1-2: fonts are correct (baseline + advance + measurement all conformant); menu labels verified readable at original resolution and 4x in the Phase-0 audit.

## P3-A — Everything 1.4.1.1028 (the mission's "genuinely usable" candidate)
Three trace-driven contracts (commit 1d1757d + 09a908a):
1. **HDM_INSERTITEMW capture** — the app inserts its column titles through the SUBCLASSED header; differential evidence showed forward insertion order = wine's rendered order → append-in-call-order contract implemented.
2. **Composite recursion + nested-child translation** — nested children (SysHeader32 under SysListView32, EDIT inside the STATUSBAR band) were painted in earlier dispatches and erased by the parent's later fill; now recursed in-pass with correct coordinate translation.
3. **Child WM_SIZE on resize** (wine user32 SWP_NOSIZE contract) — Everything's statusbar subclass sized its own search EDIT 1x1→1014x19@5,6 BY ITSELF once the message was delivered.
4. **STATUSBAR self-position on WM_SIZE** (wine comctl32/status.c) — the bottom bar moved itself to the parent's bottom edge.
RESULT (zoom-verified, evidence/m146/everything/*): search box (white sunken EDIT) + column headers `Name | Path | Size | Date Modified` + menu + statusbar band — **chrome now structurally matches the wine reference**. List rows: Everything lists NTFS volumes via the USN journal; the sandbox has no NTFS data source — an engine-fabricated filesystem would be exactly the "fake data" the mission forbids → documented environmental limitation, not a rendering defect.

## P3-B — ProduKey: PARTIAL (545cf21)
- IMPLEMENTED+TESTED: registry seed-first (the guest's first open no longer misses the seeded CurrentVersion), seed tracing; both produkey binaries verified machine=0x8664.
- BLOCKED (guest-internal): with a fully seeded hive the guest executes **zero** RegOpenKeyExW calls ([P3B] probe evidence), zero RegQueryValueExW/RegEnumValueA/RegQueryInfoKeyA, LVM_SORTITEMS 0 items — its product scan is gated inside guest code before the registry phase (likely the NirSoft config-load branch: zero HKCU\Software\ProduKey traffic). M147: guest-internal state tracing.
- No synthetic rows were fabricated (mission rule honored): the fixture stays engine-side, documented, and the honest verdict is empty-list VISUAL_PARTIAL.

## P3-C — npp Scintilla: PARTIAL (80a0b00)
- LANDED: engine-chrome skip for the Scintilla child (the SW-1521 fallback painted STATUSBAR chrome over the guest's own paint — FD-2 chrome defect resolved); BitBlt negative-width hardened.
- DIAGNOSIS CHAIN: npp uses the Scintilla DIRECT protocol (SCI_GETDIRECTFUNCTION/GETDIRECTPOINTER — editor traffic bypasses SendMessage); the guest's Scintilla wndproc DID run on WM_PAINT (IsWindowVisible TRUE), called BeginPaint, emitted 4 negative-width BitBlts (raw-arg probe: the GUEST passes them — zero-clip scroll artifacts) and no text/fills. Remaining gate = guest-internal paint state (PAINTSTRUCT.rcPaint / Scintilla-5 direct-function draw) — M147 target.

## P3-D — TCPView 3.11
Wine 9.0 itself crashes this app (GetOwnerModuleFromTcpEntry) — no valid GUI reference exists in this environment; recorded explicitly. MiniWin's window+menu render exceeds Wine's crash-dialog result. ATL frontier unchanged from M145.

## Resource measurements (question 8-9)
- Loader binary: 5.54MB; shared deps: libc/libm/libsqlite3/libpng16/libfreetype (system libs only, no Wine).
- RSS during GUI run: ~1MB single-process sample. Wine equivalent: ~110MB RSS all-processes + 622MB install (M145 measurement, same conditions).
- The "loader size vs wine install" comparison caveat honored: runtime footprint = loader + system libs + app binary; no per-app plugin binaries were added in M146 (all 4 fixes are core contracts < 200 lines each, app-driven and trace-justified).

## Verdicts (no inflation)
- Everything: **VISUAL_PARTIAL → chrome-level VISUAL_ACCEPTABLE**; content rows environmentally blocked; functional input demonstrated (search EDIT sized+rendered).
- ProduKey: **VISUAL_PARTIAL** (headers + seeded identity; rows guest-gated).
- npp: **VISUAL_PARTIAL** (chrome clean; editor surface guest-gated).
- TCPView: **VISUAL_PARTIAL** (window+menu; Wine reference is a crash dialog).

## Final questions — evidence answers
1. Fonts correct, not just aligned: YES — advance model, baseline, and measurement all conformant (worst Δ 1.06px).
2. Menu labels readable at original resolution: YES (4x zoom audits, both engines compared).
3. Measurements match drawing: YES (harness verdict MEASURE-DRAW CONFORMANT).
4. Primitive controls: listview content area (no rows), statusbar text cells, toolbar icons (WinRAR-class art model exists but npp's rebar is guest-gated).
5. Genuinely usable now: Everything's chrome (search box + headers + statusbar) — closest to usable; content needs an NTFS data source.
6. Blank/incomplete: ProduKey rows (guest scan gate), npp editor surface (guest paint gate), TCPView children (ATL gate + wine-crash reference).
7. Plugins added: NONE as separate binaries — 5 core contracts, each <200 lines, each justified by a named app + trace; no global subsystem expansion.
8. Small and modular: YES — 5.54MB loader, 5 shared system libs, zero Wine dependency.
9. Footprint: loader 5.54MB + ~1MB RSS sample vs Wine ~110MB RSS + 622MB disk.

## M147 targets (exact)
1. npp: PAINTSTRUCT.rcPaint contract for BeginPaint on child DCs (Scintilla draws nothing with a wrong rcPaint) + guest paint-state trace.
2. ProduKey: guest scan-gate — trace the WM_TIMER proc's first branches (config-load state).
3. Everything: an honest filesystem data source (host FS walk exposed through the app's query path — NOT fabricated NTFS metadata).
4. Font-size policy alignment (13px vs wine ~11px) — measure + decide.
