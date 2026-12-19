# M155 — Implementation Roadmap (and the 12 required answers)

Ranking rule: unlock multiple applications × low complexity × low dependency footprint × strong evidence. Every item = evidence-anchored (see M155_MINIWIN_FAILURE_ANALYSIS.md).

## The 20 highest-value improvements (ranked)

1. **Real child windows for dialog-template/slot children (app-owned wndprocs)** — evidence: WinRAR private-band answers; Notepad++ depth; autoruns post-UI. Complexity 2. Impacts ≥4 guests.
2. **WM_USER-band routing to child class procs** (subset of 1; ships first) — WinRAR 0x101C evidence.
3. **Guest-watch instrument (SWEEP-111r2) for guest-internal branches** — unblocks autoruns pre-UI-build + RAMMap tamper verdict. Complexity 2.
4. **KE-1 registry autorun seeds** (after 3) — autoruns/procmon entries once enumeration starts. Complexity 1.
5. **Codepage-aware glyph mapping (UTF-16 titles/menus)** — notepad mojibake evidence. Complexity 1.
6. **Toolbar image-list painting** (M152 known) — Notepad++/WinRAR toolbars. Complexity 2.
7. **ListView owner-data (LVM items + LVN_GETDISPINFO)** — autoruns/produkey rows once data flows. Complexity 2.
8. **KE-2 first-run property-sheet robustness** — WinRAR Options dialog surface. Complexity 2.
9. Registry persistence (.reg load/save) — operational, not blocking. Complexity 2.
10. Typed eventlog/service enum surfaces (SWEEP-029 convention) — fulleventlogview class. Complexity 1.
11. IP-helper enum surfaces — TCPView class. Complexity 1.
12. MFT/NT-query surfaces — Everything class (M149 partial). Complexity 2.
13. Richedit-lite class — WordPad/Notepad3. Complexity 3 (defer).
14. COM typed surfaces beyond current — foobar2000 class (defer). Complexity 3.
15. winsock typed surface — network GUIs. Complexity 2.
16. Audio backend optional plugin — foobar/MPC (defer). Complexity 3.
17. DirectDraw lite optional plugin — DOSBox win (M143 partial). Complexity 3.
18. DirectShow/optional media plugin (defer). Complexity 3.
19. In-image resource directory for pseudo modules (VS_VERSIONINFO served) — rammap-class tamper layers that parse resources. Complexity 2.
20. Anti-tamper environment heuristics audit (NtGlobalFlag/heap flags parity) — rammap residual. Complexity 2.

## The 12 required answers

1. **Why can Wine run applications that MiniWin cannot?** Because the guest's own code executes at the deciding points: real window procedures for children, complete message routing, and an environment its tamper layers accept. MiniWin answers engine defaults at those points (M154 first divergences).
2. **Which differences are architectural?** One: real-child-window re-entrancy (message routing depth). The rest of the architecture (dispatch tables, unified version plane, export thunks, in-process registry) now MATCHES wine's shape — M152/M154 closed those.
3. **Which are simply missing APIs?** The probe/enum class: NtSetSystemInformation/SetSystemFileCacheSize (landed M154), KE-1 registry seeds, IP-helper/MFT/eventlog enums (items 10-12). All bounded, all typed-honest.
4. **Which are incorrect API semantics?** Two found this cycle: GetProcAddress returning out-of-image pointers (fixed via thunk arena) and default-answers instead of app-proc answers for app-private bands (roadmap 1-2). No lying-success semantics remain in the audited surface.
5. **Which successful techniques can we reuse?** Export-thunk arenas (landed), spec/.def-derived surface lists (reference), two-layer kernel/API separation (architectural), per-app prefix/bottle config (operational), typed-honest stubs (already ours).
6. **Which components should we implement ourselves?** Window machinery depth (1-2), the guest-watch instrument (3), the enum data surfaces (4, 10-12) — all small, app-targeted.
7. **Which components should remain optional plugins?** Graphics stacks (DXVK-class), audio, media frameworks, richedit-lite, COM expansions — evidence-first, per M143-M149 precedent.
8. **Which applications can we realistically support with a small runtime?** The corpus class: Sysinternals UI tools (post-instrument), NirSoft listers, editors (Notepad++ after 1-2/6, Notepad already), archivers with panels (WinRAR after 2), registry/eventlog tools. NOT games/Office/media at this stage.
9. **What are the 20 highest-value improvements?** The ranked list above.
10. **What is the smallest implementation path to support substantially more applications?** Items 1+2 (real children + WM_USER routing) + 5 (codepage) = one focused campaign; measured target: WinRAR file list ≥1 row via the app's own enumeration, Notepad++ toolbar pixels, autoruns ≥1 entry post-instrument.
11. **Which assumptions in MiniWin's current architecture have been disproven?** (a) "engine-default child answers suffice" — disproven by the 0x101C evidence; (b) "missing APIs are the blocker" — disproven by M152/M154 (all probed surfaces now correct yet the two hard guests still stall); (c) "listview paint is the missing piece" — disproven (0 LVM calls ever reached); (d) "export pointers can live in host .text" — disproven (M154 thunks).
12. **What should the main coder implement first, and what measurable result proves it?** Item 2 (WM_USER-band routing to child class procs; the smallest slice of 1). Proof: WinRAR trace shows its own child proc answering 0x101C with non-default values AND ≥1 LVM_INSERTITEM from the app itself + screenshot with the file panel populated; regression = corpus x3 deterministic + notepad/notepadpp unchanged.
