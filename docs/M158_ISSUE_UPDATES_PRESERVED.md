# M158 — Preserved GitHub Issue Updates (NOT published)

Publication attempt: REST API re-verified this campaign — the sandbox token still returns 401 Bad credentials against `repos/Sh-TB/miniwin-engineering/issues`; `gh` CLI remains absent; git push works. Per campaign rules the updates are preserved verbatim below and no publication is claimed.

---

## For the resource-language / rendering tracking issue (M156 KE-01/02 lineage)

```
M158 root cause found and fixed (commit <this push>):

MiniWin's FindResource language level had NO language criterion: w3_res_find
matched depth 2 with match=1 and returned the FIRST language entry of the
resource directory. Wine's .po build embeds each translation as its own
LANGUAGE variant (wine12 regedit.exe: ~44 variants; langid 0x1 = the genuine
Arabic translation — payload-verified via scripts/m158_resdump.py; 0x409 =
the English master). That is why menus rendered Arabic while Wine 9/12 showed
English: wine walks a ranked LANGID preference list
(dlls/ntdll/resource.c find_entry + dlls/ntdll/locale.c get_resource_lcids)
ending in an en-US terminal entry, before falling back to the first entry.

Fix (KE-12): ranked preference walk [explicit lang] -> LANG_NEUTRAL ->
GetUserDefaultLangID -> PRIMARYLANGID -> 0x409, else first entry;
FindResourceEx now honors its language parameter (was discarded).
22 apps re-run: all English-selection correct, zero crashes, G1 12/12 x2.
wine12 regedit under MiniWin now matches Wine 9/12 menu-for-menu
("Favourites" spelling included). No app-specific hardcoding; genuine
Arabic-resource apps keep working via the same walk.
```

Status: issue stays open (value-list refresh B-1 and the KE-05 family remain).
