# M154 — WinRAR Enumeration Blocker (Phase 4) — kept separate from Autoruns

Evidence: `miniwin-results/WinRAR.exe/api_trace.json` (fresh run on the M154 build, rc=124, zero crashes, 2 threads).

## Window hierarchy and message 0x101C

- WinRAR creates **one** traced window via CreateWindowExW (the frame, class passed as a string pointer). No child-creation API appears in the trace, yet the engine's child-dispatch log shows `hwnd=0x30006 slot=5` receiving messages — the child was created through the dialog-template path (not logged as CreateWindowExW) or is a synthetic slot.
- Messages observed on child 0x30006 (slot 5): `0x1000` (WM_USER+0) → **-1**, `0x1023` → 0xFF000000, `0x1025` → 0xFF000000, `0x1036` (WM_SETREDRAW) → 0, `0xB` (WM_ENABLE) → 0, `0x101C` (WM_USER+28) → 0 ×7 (via both [CHILD] dispatch and SendMessageW).
- **0x101C is NOT a Common Dialog message.** CDM_FIRST = WM_USER+100 (0x464-range); 0x101C sits in the WM_USER+0..31 app-private band of a custom-class child (WinRAR's own UI layer — the same band as 0x1000/0x1023/0x1025 which WinRAR uses for its panel state machine). Under wine these messages are answered by the child's own window proc (the app subclass); under MiniWin the slot answers engine defaults (0 / -1), and the app's UI state machine never reaches its enumerate branch.

## Timer activity and state transitions

After the frame: accel → CWD switch → pump ARMED → WM_TIMER id=100 ticks (SW-1220) with "fix-F wait done spins=395" — the app parks in its pump. WinRAR DOES create 2 threads (CreateThread/_beginthreadex ×2) — the engine's threading works — but no thread ever calls a filesystem API: FindFirstFileW/FindNextFileW/GetLogicalDriveStringsW/GetCurrentDirectoryW = **0 calls**. The app never even asks where it is; the enumeration start is gated by the same app-internal UI-state machine that consumes the private-band child answers.

## Verdict

The WinRAR blocker = the app's UI state machine consuming app-private child messages that the engine answers with defaults instead of routing to a real child-class procedure. This is the M150 instrument class ("fill-trigger divergence, app-internal, post-title") now sharpened with the message-band evidence (0x101C ∈ app-private WM_USER band; NOT Common Dialog). No M154 implementation was made here: the smallest honest fix = routing WM_USER-band messages of template-created children to the app's registered child-class proc — an engine-scheduler change explicitly out of this mission's charter (Autoruns was the primary target).

Cross-reference: `docs/M154_AUTORUNS_DIFFERENTIAL.md` shows autoruns stalls one stage EARLIER (before any child exists); the two blockers are related but distinct branches.
