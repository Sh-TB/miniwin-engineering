# M155 — Reusable Techniques (license-checked, porting-complexity-scored)

Only techniques with a plausible direct benefit to MiniWin are listed; each carries: origin, license, porting complexity (1=hours, 2=days, 3=weeks), and whether direct reuse is appropriate. **Nothing here copies subsystems wholesale — each is a standalone capability.**

| technique | origin (exact location) | license | complexity | reuse verdict | what MiniWin gains |
|---|---|---|---|---|---|
| Export thunks inside fake images | FEX-Emu thunks (fex-emu/FEX source, GitHub); independent M154 implementation now in loader.c | FEX: BSD-2; ours: own code | done (M154) | LANDED | in-image probe pointers (RAMMap chain) |
| Spec-derived API tables from .def/.spec files | wine's dlls/*.spec; mingw-w64 .def lists | LGPL2.1/GPL — data lists usable as REFERENCE, not verbatim copy | 1 | REFERENCE-ONLY | canonical surface lists to extend dispatch tables |
| Per-prefix registry files (load/save .reg) | wine (dlls/advapi32/registry.c concept) | LGPL2.1 | 2 | REIMPLEMENT (pattern only) | persistence across runs; low priority (in-process registry works) |
| Real child windows w/ app wndprocs for dialog templates | wine user32 (dialogs→windows), win86emu forwarding concept | pattern; own impl | 2 | REIMPLEMENT | the deciding fix (WinRAR/Notepad++/autoruns post-UI) |
| Message-loop budget + parked-pump model | MiniWin own (SW-1220/SW-1287) | own | — | LANDED | deterministic runs (16/16 corpus) |
| Version-plane unity (PEB=KUSD=RtlGetVersion=VerifyVersionInfo) | MiniWin own (M152); validated against wine 12 | own | done | LANDED | single source of truth |
| Signature-scan fallback for packed/tampered images | MiniWin own (M152); family: packer-tolerant loaders | own | done | LANDED | ZoomIt/rammap family support |
| Typed-honest stubs (typed failure + documented errno/NTSTATUS) | MiniWin own convention (SWEEP-029/M154) | own | done | LANDED | no-fake-success discipline |
| futex-based sync primitives on host | wine ntdll sync (upstream), FEX | pattern | 2 | REIMPLEMENT if needed | guest threads already work — deferred |
| SEH on host unwind (RtlUnwind contracts) | wine (dlls/ntdll/unix), ReactOS rtl | pattern + our SWEEP-028/029/030 lineage | done (lineage) | LANDED | GS/EH chains |
| D3D→Vulkan optional graphics plugin | DXVK (doitsujin/dxvk, Zlib) | Zlib | 3 | OPTIONAL PLUGIN | games/out-of-scope now; architecture supports plugin |
| PE parsing crates | icsharpcode?/genuine "object"/"pefile" Rust+python crates | MIT/Apache | 1 | DIRECT-REUSE for tooling only (not runtime) | offline analysis scripts |
| Kernel-emulation/API-layer split | Boxedwine (danoon2/Boxedwine, GPL-2.0) | GPL-2.0 | — | ARCHITECTURAL LESSON ONLY (GPL: no code copy) | keep engine/winapi boundary clean |
| Boot-execute/idle-scan model (deferred enumeration threads post-UI) | observed in autoruns relay | n/a | — | OBSERVATION | schedule guest init work the way real apps do |

## Explicitly NOT reusable / rejected

- ReactOS kernel path (whole-OS cost), Windows containers (licensing/fidelity pole), ExaGear (closed/dead), verbatim wine code (LGPL contamination of a small-core runtime), Boxedwine code (GPL) — pattern lessons only.
