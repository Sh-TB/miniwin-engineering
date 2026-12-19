# M156 — Preserved GitHub Issue Updates (gh CLI absent — verified again this mission)

`gh` is not installed and no GitHub token exists in the environment (checked `command -v gh` + env scan). Alternatives investigated: direct api.github.com calls require a token (absent); git push to origin works and is used for all code/evidence. The EXACT intended comments are preserved below.

---

**→ Issue (text rendering / mojibake)** — label: IMPLEMENTED / TESTED
KE-01+KE-02 landed (docs/M156_KE_DATABASE.md): both frame-title painters and the menu band now encode UTF-16→UTF-8 and draw through the FT glyph stack (per-codepoint fallback). Before: literal '?' for every non-ASCII caption/menu char. After: wine12's own notepad.exe renders its localized (Arabic-script) caption + menu band as real glyphs. Repro: `MINWIN_WINEPREFIX=... ./minwin_loader <wine12>/lib/wine/x86_64-windows/notepad.exe` — shots in download/render/m154/notepad_after_ke01.png.

**→ Issue (loader / wine12 builtins crash)** — label: PARTIAL / TESTED
KE-03: `kernel32!ResolveDelayLoadedAPI` implemented per wine `dlls/ntdll/loader.c:3832 LdrResolveDelayLoadedAPI` (kernelbase.spec:1393): IMAGE_DELAYLOAD_DESCRIPTOR walk, module-by-name via the known-DLL table, name-snap into the IAT with in-image thunk pointers. regedit previously died `Signal 11 RIP=0` on the delay helper; now resolves real imports (trace `ResolveDelayLoadedAPI(...) -> 0x…`) and proceeds to the NEXT unresolved layer (UCRT companions landed as typed stubs; remaining: `OpenThemeDataForDpi` + console family — next campaign). Repro in M156_KE_DATABASE.md BLOCKERS section.

**→ Issue (autoruns pre-UI-build divergence)** — label: BLOCKED (re-verified)
Re-census on the M156 build: 1 frame create, 0 threads, 0 LVM, 0 RegEnumKeyExW — unchanged; the divergence has zero API surface (KE-05). Next concrete action: SWEEP-111r2 guest-watch instrument to observe the branch input, then KE-1 registry seeds feed the app's own enumeration.

**→ Issue (version gate / tamper family)** — label: PARTIAL (unchanged from M154, evidence refreshed)
Probe chain fixed via export-thunk arena (M154); tamper verdict still fires with zero API surface; RAMMap64 = scrambled-import binary (verified). Needs the same guest-watch instrument.
