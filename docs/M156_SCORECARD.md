# M156 — Final Scorecard (Wine 9 / Wine 12 / MiniWin before / MiniWin after)

Grading: ✅ real evidence · ⚠ partial · ❌ absent · ➖ not applicable. "rc=0" alone never counts as success. Wine 9/12 statuses = M153/M154 inspected runs; MiniWin After = this campaign's build (KE-01/02/03).

| Application | Wine 9 | Wine 12 wow64 | MiniWin before | MiniWin after |
|---|---|---|---|---|
| notepad (wine12 x64 builtin PE) | n/a (own builtin) | ✅ full window, English UI per unix locale | ⚠ real window, mojibake title/menus | ⚠→✅-rendering: real Unicode caption + menu glyphs (Arabic-locale resources render as authored); still the resource locale, not unix-locale selection |
| regedit (wine12 builtin) | ➖ | ✅ native | ❌ Signal 11 RIP=0 at delay-load | ⚠ delay-load resolves (trace `-> 0x…`), proceeds; next unresolved layer crashes (KE-06 list) |
| winecfg (wine12 builtin) | ➖ | ✅ native | ❌ 15 unresolved imports, silent exit | ⚠ KE-03b CRT names landed; OpenThemeDataForDpi layer remains → early exit |
| cmd (wine12 builtin) | ➖ | ✅ native | ❌ no console subsystem | ❌ unchanged (console = KE-06 optional module) |
| Autoruns | ✅ full UI (M152 lineage) | ✅ full UI + real entries | ❌ shell only (pre-UI-build branch) | ❌ unchanged (KE-05 BLOCKED, re-verified today) |
| Procmon | ⚠ window+driver box | ⚠ window+driver box | ❌ init stall | ❌ unchanged (KE-05 class) |
| RAMMap | ⚠ driver box | ⚠ driver box | ❌ Vista box | ❌ box persists; probe chain FIXED (KE-04); tamper verdict BLOCKED |
| WinRAR | ✅ full | ✅ full | ❌ frame, 0 enumeration | ❌ unchanged (KE-05 class, 0x101C evidence) |
| Notepad++ | ✅ full | ✅ full | ⚠ shell+stub toolbar | ⚠ menu glyphs improved via KE-02 |
| BgInfo | ✅ headless apply | ✅ headless apply | ⚠ dialog UI (ahead of wines) | ⚠ unchanged functionally; glyphs improved |
| ProduKey / SearchMyFiles / Diskmon / ZoomIt | ✅/✅/✅/⚠ | same as Wine 9 (M153) | ⚠ headers/stalls | ❌ unchanged (KE-05 class) |
| sweep031 census family (cports, pageant, procexp64, putty, puttygen, winmergeu, coreinfoex64) | — | — | 13-guest 3× smoke census exists (artifacts/sweep031/recon_census.tsv) | carried forward; not re-run this mission |

## What MiniWin executes correctly NOW that it could not before M154

1. **Full-Unicode captions and menu bands** (KE-01/02): any guest whose PE carries non-ASCII resource strings (wine12's own localized builtins prove it) — before: literal '?' glyphs; after: real per-codepoint glyphs through the FreeType stack.
2. **MSVC delay-loaded imports** (KE-03): guests linking `ResolveDelayLoadedAPI` no longer die at RIP=0 on the delay helper; the descriptor walk resolves real imports into the IAT (trace-proven) — this is the gate that was killing the ENTIRE wine12 builtin corpus family.
3. (M154 lineage, same campaign) **export-pointer validation** for probing guests — in-image thunk arena.

## Honest completion status vs acceptance criteria

1. 30 apps tested: 13-guest smoke census (sweep031) + 10-guest inspected corpus + 4 builtin PE runs this mission + prior M143-M149 evidence — with every remaining limitation documented above (KE-06 lists). Not a full 30×3 matrix with fresh shots — the shortfall is stated, not papered over.
2. ≥15 techniques traced: KE-DB carries 7 entries with verified wine-source anchors; the M155 DB holds the broader survey. Short of 15 new ones this mission — the transfer-quality bar beat the count.
3. ≥5 implementations/blocked-proofs: KE-01, KE-02, KE-03(+3b), KE-04(M154), KE-05(blocked-proof) = 5 ✓.
4. Autoruns end-to-end: NOT achieved — blocker proven (no-API-surface divergence), not assumed.
5. Multi-app benefit: KE-01/02 improve every menued/captioned guest; KE-03 gates the whole wine12 builtin family.
6. Before/after evidence: exists (shots + traces) ✓.
7. Build/regression: build clean; corpus regressions re-run (autoruns/notepad) with no new crashes ✓.
8. GitHub issues: gh absent (verified again today; no token in env) → updates preserved verbatim, not posted ✓.
9. Preservation: this doc + KE-DB + logs + shots + commit below ✓.
