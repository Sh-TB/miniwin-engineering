# M159 — Language-Preference Matrix & External Study

Status labels: IMPLEMENTED / TESTED / OBSERVED / PARTIAL / BLOCKED / PENDING.

## Phase 1 — M158 independent reproduction (OBSERVED, causality-proven)

| Leg | Result | Evidence |
|---|---|---|
| M158 commit c015d83 | exists locally + remotely (ls-remote verified); local repo had rolled back to 242af84 after sandbox recycle — recovered via ff-merge | this campaign log |
| regedit.exe (w12 builtin) hash | `115dc0cebd6968c7…` matches M158 record | sha256 |
| MiniWin + original regedit | English menus/tree/headers (fresh run, screenshot inspected) | `/tmp/render/regedit_orig.png`, frames=10 |
| MiniWin + **relabeled** regedit (`scripts/m159_relabel.py`: 56 language entries `0x409→0x0429`, `0x0009→0x0429`; text bytes untouched) | **Arabic** caption/menus/headers via first-entry fallback; non-resource strings (HKEY_*) stay English | `/tmp/render/regedit_noenglish.png` — **proves resource SELECTION causes the display language** |
| Wine 12 + same regedit | English (fresh screenshot) | `evidence/m158/regedit_w12.png` |
| Wine 9 + same regedit | English ("Favorites" vintage) | `evidence/m158/regedit_w9.png` |

## Phase 2 — full preference matrix (`tests/m159_langtest.{c,rc}`, 3 runtimes)

Controlled-coverage STRINGTABLE probe; every scenario self-describes and prints its actual result. Post-KE-13 **all 12 scenarios line-identical across MiniWin / Wine 9 / Wine 12** (logs: `evidence/m159/langtest_{minwin_post_ke13,wine9,wine12}.log`):

| # | Scenario | Result (all three runtimes) |
|---|---|---|
| S04 | neutral request, 4-lang block {en,neutral,de,ar} | LANG_NEUTRAL variant wins (rank 0) |
| S11 | neutral request, en-only block | en-US terminal entry wins |
| S10 | neutral request, {fa,de} block | first-entry fallback (dir order wins) |
| S11b | explicit 0x0414 over {de} | MISS, `ERROR_RESOURCE_LANG_NOT_FOUND` 1815 |
| S01 | explicit 0x0407 over {de} | exact de |
| S02 | explicit 0x0809 over {0x809,0x409} | exact en-GB (M158 MiniWin wrongly returned en-US — fixed KE-13) |
| S03 | explicit 0x0809 over {0x409,de} | MISS/1815 class (wine: no primary leak) — matches wine |
| S12 | mixed translation completeness | en full block loads 71/73/74; ar partial loads 81, misses 83 (empty, err 0) — identical |
| P5 | EnumResourceLanguages/Names | KE-14: 4 langs [0,0401,0407,0409] dir-order, 6 string blocks, missing type → FALSE+1813 — identical |
| ENV | GetUserDefaultLangID/UILanguage/ThreadLocale | printed per run (engine default 0x0409 family) |

**Two M158 defects found and fixed (KE-13, commit `6d935b0`)**:
1. Explicit `FindResourceEx` language requests leaked the neutral-class preference ranks (user default → en-US) and the first-entry fallback. Wine builds a DIFFERENT list for explicit requests: `[exact lang, LANG_NEUTRAL]` only, and fails 1815 on full miss. MiniWin now branches per request class in `w3_res_find` depth-2.
2. Language-level misses surfaced `ERROR_RESOURCE_NAME_NOT_FOUND` (1814); wine returns `ERROR_RESOURCE_LANG_NOT_FOUND` (1815). `g_res_lang_miss` flag added; all FindResource wrappers map it.

**PARTIAL (documented, deliberate)**: the neutral-class UI-language list approximates wine's `[neutral, thread UI, process UI, user UI, system UI, en-US]` with `[neutral, GetUserDefaultLangID, PRIMARYLANGID, en-US]` — the engine has no per-thread PreferredLanguages store; on this host all components collapse to en-US, so observable behavior matches. A full TEB PreferredLanguages implementation is PENDING (no application demonstrated a need; wine's own default equals en-US here).

## Phase 4 — external implementation study

| Technique | Source | Adopted? | Where / why |
|---|---|---|---|
| Ranked LANGID preference list per request class | wine `dlls/ntdll/locale.c get_resource_lcids` + `resource.c find_entry` | ADOPTED (KE-13) | `w3_res_find` depth-2; M158's single list broke explicit-request semantics |
| First-entry fallback ONLY for neutral requests | wine `find_entry` (`PRIMARYLANGID(info->Language)==LANG_NEUTRAL` guard) | ADOPTED (KE-13) | same |
| `STATUS_RESOURCE_LANG_NOT_FOUND` → 1815 error mapping | wine loader → RtlNtStatusToDosError | ADOPTED (KE-13) | `g_res_lang_miss` in wrappers |
| Enum via directory-level walk, callback per entry, IS_INTRESOURCE + in-place string pointers | wine `dlls/kernelbase` enum paths + MSDN EnumResource* contract | ADOPTED (KE-14) | `w3_res_locate_dir` + `res_entry_to_names` in loader.c |
| Guest-callback ABI discipline (ms_abi trampolines, cpu32_call path) | engine SW-1384 (own prior work) | ADOPTED | `mw_call_cb3/cb5` mirror `mw_call_cb4` |
| ReactOS `NtFindFirstResource`-style primary-language match pre-pass | ReactOS `subsystems/win32/ntdll` | REJECTED | wine's two-class list already covers it with simpler semantics; a primary pre-pass would have RE-introduced the S02/S03 divergence |
| Locale-index UI-language lists (`find_lcid_entry` locale_table) | wine `locale.c` | REJECTED (for now) | requires NLS locale tables the engine doesn't carry; observable behavior identical on default-locale hosts; PENDING if a real app needs it |
| Full `LdrResSearchResource` MUI/data-file-module handling | wine ntdll | REJECTED | MUI .mui side-loading is a Windows feature with no demonstrated corpus need; large surface |

## Phase 5 — resource loader audit

| API | State after M159 |
|---|---|
| FindResourceA/W / FindResourceExA/W | IMPLEMENTED + TESTED (two-class language semantics, 1813/1814/1815 error mapping) |
| LoadResource/LockResource/SizeofResource | pre-existing (M157 lineage), exercised by corpus |
| EnumResourceLanguagesW/A | IMPLEMENTED + TESTED (KE-14, wine-identical) |
| EnumResourceNamesW/A | IMPLEMENTED + TESTED (KE-14) |
| EnumResourceTypesW | IMPLEMENTED + TESTED (KE-14) |
| String resources | TESTED (LoadString edge ids, partial blocks, 34-app corpus) |
| Dialog resources | pre-existing (M148 live-dialog model), exercised by corpus |
| Menu resources | TESTED (regedit/notepad English render; MENUEX parse PENDING — corpus has no MENUEX-blocking app) |
| Version resources | pre-existing VerQueryValue lineage; winver crash is `wine_get_version` probe (pre-existing, non-language) |
| Manifest resources | not parsed (activation contexts out of scope; no corpus need demonstrated) — PENDING |
