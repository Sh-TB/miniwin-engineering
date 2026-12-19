# M155 — MiniWin Failure Analysis (per application, first divergence + reusable fix pattern)

Grades: first-hand trace evidence from M143–M154; each failure lists the FIRST divergence, the successful projects' equivalent, and the smallest bridge. This is deliberately not "another list of missing APIs" — the missing-API class was closed in M152/M154 (version plane, export probes, in-image pointers); what remains is control-flow class.

## 1. Autoruns — first divergence: pre-UI-build app-internal branch (BLOCKED at API level)
- Factual chain (M154_AUTORUNS_DIFFERENTIAL.md): all served APIs correct → frame + WM_CREATE(0) → **app skips its UI-build block** → accel → park; wine: children + SetMenu in that exact window; scan threads start only after the UI exists (relay line numbers).
- Equivalent in successful projects: real wndprocs (Wine/Win86emu/Boxedwine) — but note: even wine never exercises anything MiniWin failed to answer BEFORE the branch; the branch is guest-internal.
- Bridge: guest-watch instrument (SWEEP-111r2) to see the guest's decision input; then KE-1 (registry Run seeds) feeds the app's own enumeration. PARTIAL/_blocked-by-instrument_.

## 2. WinRAR — first divergence: app-private child message band answered by engine defaults
- 0x1000→-1, 0x1023/0x1025→0xFF000000, 0x101C(WM_USER+28)→0 ×7 on slot-5 child; FindFirstFile/GetLogicalDrives = 0 calls (the app never asks the filesystem anything).
- Equivalent: wine answers via the child's real window proc (M150: "Toolbar\Buttons loop exists under wine too").
- Bridge: route WM_USER-band messages of template/slot children to the app's registered class proc (or make dialog children REAL windows with app procs). This single change covers WinRAR + the Notepad++ toolbar/editor depth.

## 3. RAMMap — first divergence: tamper-protected in-guest verdict (BLOCKED at API level)
- Full chain closed in M154_RAMMAP_GATE.md: every traceable surface passes (PEB/KUSD/version APIs absent-by-design/probes non-NULL/in-image thunks/6.10 comctl) and the box still fires with `GetStartupInfoW` as the last visible call. The binary's static import names are corrupted (verified) → verdict logic un-analyzable without the guest-watch instrument.
- Equivalent: wine/Boxedwine pass because their environments are indistinguishable-enough from real Windows at the tamper layer's probes.

## 4. Notepad++ — depth gap: toolbar image-list + editor pane (no divergence point; breadth gap)
- Shell + stub toolbar vs wine's full UI. Bridge = real child windows + image-list painting (M152 known) — same fix as #2.

## 5. Notepad (wine12's own x64 PE!) — WORKS with one cosmetic defect
- MiniWin ran wine12's notepad.exe with a real window; title/menus mojibake = non-ASCII codepage mapping in the engine's font layer. Smallest fix: UTF-16 → codepage-aware glyph mapping (wine uses pango/fontconfig mapping; MiniWin's FT stack can map via Unicode tables — a contained fix).

## 6. BgInfo — MiniWin AHEAD (dialog UI) vs wines' headless apply; fields list empty = KE-1-class data surface, not a failure.

## Cross-cutting pattern (the answer to "why do they succeed")
Every successful architecture executes the guest's own code at the deciding points; every MiniWin failure = a point where guest code needed real re-entrancy (its own proc, its own state machine input) and got an engine default. The reusable implementation pattern = **real child windows with app-owned procedures + complete message routing**, which is also the smallest change that unlocks multiple applications (WinRAR + Notepad++ + the autoruns post-UI path once the instrument lands).
