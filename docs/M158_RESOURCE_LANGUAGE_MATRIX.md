# M158 — Resource Language Matrix

Executable: wine-12.0-rc2 builtin `regedit.exe` (sha256 prefix `115dc0cebd6968c7`, preserved at `evidence/m158/`… via `wine-dl/w12builtins/`). Census tool: `scripts/m158_resdump.py` (pefile).

## Embedded language variants (regedit.exe)

| Resource type | Name | Language variants |
|---|---|---|
| MENU | 130 (MAIN) | 43 variants: `0x1..0x5b` (wine po pseudo-langids), `0x404, 0x409, 0x414, 0x416, 0x804, 0x816, 0x241a, 0x281a, 0x8026, 0x80f8, 0x82c1` |
| MENU | 137 (popup) | 43 variants (same family) |
| STRING | blocks | same language family; `0x409` = full English master |
| DIALOG/VERSION/ACCEL | — | same variant family |

## Required evidence table

| Application | Resource LANGID(s) | Original (0x409) text | MiniWin before | MiniWin after | Wine 9 | Wine 12 |
|---|---|---|---|---|---|---|
| regedit | ~44; `0x1`=Arabic po variant, `0x409`=English master | id0 "Contains commands for working with the whole registry"; menus `Registry/Edit/View/Favorites/Help` | Arabic variant `0x1` (first-entry bug) | `0x0009`/`0x0000` via preference walk → English (inspected) | English "Favorites" (inspected) | English "Favourites" (inspected) |
| notepad (w12) | 0x409 + po variants | English master | Arabic variant (same bug class) | `0x0009`,`0x0409` → English | English (M153/M157 lineage) | English |
| winemine (w12) | 0x409 + po variants | English master | Arabic variant | `0x0009`,`0x0409` → English, 90 frames | English | English |
| Autoruns / procexp / RAMMap / putty / produkey / bginfo / zoomit / searchmyfiles / diskmon / winmerge / pageant / WinRAR / cports / puttygen | `0x409` only (owner-authored English) | English | English (0x409 exact) | 0x0409 exact, rank 1, all clean | English | English |
| notepad++ 8.6 | own multilingual set (named resources) | owner-authored | own language preserved | unchanged (0 loads at neutral level pre-pump) | English | English |

## String-level proof of "genuine embedded translation, not corruption"

| id | lang `0x1` (Arabic po variant) | lang `0x409` (English master) |
|---|---|---|
| 0 | يحتوي على أوامر تعمل على كل السجل | Contains commands for working with the whole registry |
| 1 | يحتوي على أوامر لتحرير القيم أو المفاتيح | Contains commands for editing values or keys |
| 2 | يحتوي على أوامر لتخصيص نافذة السجل | Contains commands for customizing the registry window |
| 3 | يحتوي على أوامر للولوج الترددي على المفاتيح المستعملة | Contains commands for accessing frequently used keys |
| 4 | Contains commands for displaying Help and information about Registry Editor *(untranslated line, wine merges masters into po blocks)* | Contains commands for displaying Help and information about Registry Editor |

Conclusion: the executable legitimately embeds wine's Arabic translation; the intended original language is the `0x409` master; Wine 9/12 select it via the NT language-preference walk; MiniWin now does the same.
