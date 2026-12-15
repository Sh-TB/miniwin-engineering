# WINE_IMPLEMENTATION_MAP.md — M135 (confidence-tagged)
| subsystem | Wine source | Wine tests | MiniWin counterpart | status/confidence |
|---|---|---|---|---|
| FindResource*/IS_INTRESOURCE | dlls/kernel32/resource.c (LdrFindResource_UW contract: name/type may be MAKEINTRESOURCE ids < 0x10000, never dereferenced as strings) | dlls/kernel32/tests/resource.c | src/loader/loader.c w3_res_find + mw_FindResourceA/W/ExW | FIXED SW-1693: lookup was already correct (w3_res_cmp_name SW-801a); the W miss-path diag dereferenced integer ids as strings -> cpustres64 rammap64 (+WinRAR712 via its own miss path) SEGV. SOURCE_CONFIRMED |
| dialog template children | dlls/user32/dialog.c DIALOG_CreateControls32 (every item created; guest classes dispatch to guest proc) | dlls/user32/tests/dialog.c | mw_dialog_create_children | FIXED SW-1682 (SWEEP-134): 5 apps unblocked. SOURCE_CONFIRMED |
| heap (ntdll) | dlls/ntdll/heap.c | dlls/ntdll/tests/heap.c | emulated heap path | the old "G3 NULL+5 heap" hypothesis is RETIRED: WinRAR712's crash was the same FindResourceW miss-path (crash gone with SW-1693, 3 frames rendered). HYPOTHESIS -> ENGINE_RUNTIME_OBSERVED |
| paint/message dispatch | dlls/user32/painting.c, message.c | dlls/user32/tests/ | loader GUI pump | apps run, some render; silent-no-paint class (wine side too) needs per-app state analysis. UNVERIFIED |
