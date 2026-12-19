# M158 — Language Forensics & Root Cause

## Objective

Why did MiniWin render Persian/Arabic menu text for applications whose intended original language is English, and what is the Windows-compatible fix?

## Verdict (one paragraph)

The Arabic text is **genuine embedded content, not corruption**: wine's build system compiles its `.po` translations into the PE's resource directory as extra LANGUAGE variants alongside the English master. wine12's regedit.exe carries ~44 language variants per menu/string (pseudo-LANGIDs `0x1..0x5b`, `0x404/0x409/0x414/0x416/0x804/0x816/0x241a/0x281a/0x8026/0x80f8/0x82c1`, `LANG_NEUTRAL`); the variant stored **first** (langid `0x1`) is wine's Arabic translation (payload-verified: `يحتوي على أوامر تعمل على كل السجل` = "Contains commands that work on the whole registry"). MiniWin's `w3_res_find` matched the language level **unconditionally (`match = 1`)** and therefore returned the first variant — Arabic — for every resource. Wine/NT instead walks a **ranked language preference list** and only falls back to the first entry after every preferred LANGID misses. The fix implements that preference walk. Result: wine12 regedit under MiniWin now renders the English master (`0x409` family), byte-for-byte the same behavior class as Wine 9/12 on the same host.

## Evidence chain

1. **Payload census** (`scripts/m158_resdump.py`, pefile-backed): `MENU name=130` and `name=137` each carry 43–44 language entries; language `0x409` = English master, langid `0x1` = Arabic translation (STRING block id 0..3 decoded Arabic, id 4 still English — wine merges partial translations into the same block).
2. **Old code** (`src/loader/loader.c` `w3_res_find`, pre-M158): depth 2 `match = 1` → first entry.
3. **Wine reference** (`dlls/ntdll/resource.c find_entry` + `dlls/ntdll/locale.c get_resource_lcids`): ranked list = explicit language → (for neutral requests) LANG_NEUTRAL → thread UI languages → process UI languages → user UI languages → system UI languages → `MAKELANGID(LANG_ENGLISH, SUBLANG_DEFAULT)`; then `find_first_entry` as the terminal fallback **only for LANG_NEUTRAL requests**.
4. **Runtime proof after fix**: trace `[RES] lang level: chose lang=0x0009 (pref rank 2)` — the PRIMARYLANGID rule matched wine's po langid 9, which carries the English variant for wine12 regedit's own build; all other apps chose `0x0409` exactly (rank 1).

## The fix (KE-12)

`w3_res_find` gained a `uint16_t lang` parameter and a depth-2 preference walk:

```
prefs = [explicit lang if any] + [LANG_NEUTRAL] + [GetUserDefaultLangID]
      + [PRIMARYLANGID(user)] + [0x0409]
first matching entry by pref rank wins; else first entry; else miss
```

- `FindResourceA/W` and the LoadString/LoadMenu/LoadAccelerators/LoadBitmap/dialog paths pass `lang = 0` (neutral request → full ranked list).
- `mw_FindResourceExW` now passes its caller's language (it previously **discarded** it: `(void)lang`), honoring `FindResourceEx` semantics (exact language ranks first).
- `GetUserDefaultLangID` returns the engine default `0x0409` — the documented default-locale value, matching wine's en-US terminal fallback for a default install; **no application-specific or script-specific hardcoding anywhere in the fix**.

## Preservation guarantees

- Applications that genuinely contain Persian/Arabic resources keep working: a resource with ONLY langid `0x401/0x0429` variants still matches via `LANG_NEUTRAL`/first-entry fallback, and an Arabic-locale host (whose `GetUserDefaultLangID` were Arabic) would rank Arabic first by design.
- No `?????` substitution was added or removed by this fix; the M157 FT glyph path is untouched.
- M157 rendering (TreeView/ListView/layout/interaction) unchanged — G1 12/12 green twice (post-fix pins `20261219_175001`, `20261219_180800`), regedit 3-pane + populated tree + headers re-verified visually after the fix.

## Before / after (visually inspected)

| Runtime | Menu language | Evidence |
|---|---|---|
| MiniWin before | Arabic (wine's `0x1` variant) + partial `?` glyphs | `evidence/m158/regedit_minwin_before_arabic.png` |
| MiniWin after | English — `File Edit View Favourites Help`, `My Computer`, `Name/Type/Data` | `evidence/m158/regedit_minwin_after.png` |
| Wine 9 | English — `Favorites` (US spelling in wine 9's translation) | `evidence/m158/regedit_w9.png` |
| Wine 12 | English — `Favourites` (wine 12's translation) | `evidence/m158/regedit_w12.png` |

Wine 9 vs 12 differ only in the translation spelling — both select the `0x409` family exactly as MiniWin now does.
