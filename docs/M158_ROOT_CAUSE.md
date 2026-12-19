# M158 — Root Cause (differential analysis)

## 1. What resource language exists in the executable?

~44 variants per MENU/STRING resource in wine12's regedit.exe: wine's `.po` translations compiled as extra `LANGUAGE` entries. English master = `0x409`; Arabic translation = pseudo-langid `0x1` (payload-verified; `scripts/m158_resdump.py`).

## 2. What LANGID does MiniWin request?

Pre-fix: **none** — `w3_res_find` matched the language level with `match = 1`, i.e. no language criterion at all. Post-fix: neutral request → ranked list `LANG_NEUTRAL → GetUserDefaultLangID (0x0409) → PRIMARYLANGID(0x009) → 0x0409` (trace rank 0..3).

## 3. What LANGID does Wine request?

Wine's `FindResourceW`/`LoadMenuW` path reaches `LdrFindResource_U` with `info->Language = LANG_NEUTRAL` (0x0000) for the default paths; `find_entry` then builds the ranked list from the thread/process/user/system UI languages plus the en-US terminal entry (`locale.c get_resource_lcids`) and tries each `find_entry_by_id`.

## 4. Which resource is actually loaded?

| | before fix | after fix | Wine 9 | Wine 12 |
|---|---|---|---|---|
| regedit MENU/STRING variant | langid `0x1` (Arabic po variant — FIRST entry) | langid `0x0009` (PRIMARYLANGID rank; English variant) / `0x0000` for neutral-only resources | `0x409` family | `0x409` family |

## 5. Exact divergence function

`src/loader/loader.c` `w3_res_find()`, depth-2 (language level) entry loop — the unconditional `match = 1`. Wine's counterpart: `dlls/ntdll/resource.c find_entry()` lines 183–193 (preference list + terminal `find_first_entry`).

## 6. Is the text Arabic in the resource, or is a wrong resource selected?

**Both facts are true and the second is the bug**: the Arabic text genuinely exists in the resource (wine's translation, payload table in `M158_RESOURCE_LANGUAGE_MATRIX.md`), and MiniWin selected that wrong variant because it had no language criterion. Unicode conversion and glyph rendering were never the fault — the same FT stack renders both scripts correctly (M157 KE-01/02), and post-fix the English text renders through it unchanged.

## 7. Wine 12 source used as behavioral reference

`dlls/ntdll/resource.c` (`find_entry`, `find_entry_by_id`, `find_first_entry`) and `dlls/ntdll/locale.c` (`get_resource_lcids` — the ranked list construction including the `MAKELANGID(LANG_ENGLISH, SUBLANG_DEFAULT)` terminal entry). MiniWin implements the same *semantics* (ranked LANGID walk + terminal first-entry fallback) in its own walker; no wine code was copied.

## Fix definition (KE-12, in `w3_res_find`)

- depth-2 language level: ranked preference walk — `[explicit FindResourceEx lang] → 0x0000 → GetUserDefaultLangID → PRIMARYLANGID → 0x0409`, else first entry (neutral requests only semantics preserved).
- `mw_FindResourceExW` forwards the caller's `lang` (was discarded).
- All other resource callers (FindResource A/W, LoadString A/W, LoadMenu, LoadAccelerators A/W, dialogs, accelerators, bitmaps) pass `lang = 0` → full ranked list.
- Windows-compatibility guarantees: exact-language `FindResourceEx` honored; LANG_NEUTRAL exact match works; same-primary match works; genuine single-language Arabic apps resolve via first-entry fallback; no string/translation hardcoding anywhere.
