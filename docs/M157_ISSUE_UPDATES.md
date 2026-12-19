# M157 — Preserved GitHub Issue Updates (NOT published)

**Publication status: NOT PUBLISHED.** Verified this session: `gh` CLI absent; the GitHub REST API rejects the sandbox token (401 Bad credentials — tested against `repos/Sh-TB/miniwin-engineering/issues`); git push over HTTPS works (verified `git ls-remote`). Per the campaign rules the updates are preserved verbatim below, the intended issue numbers recorded, and no publication is claimed.

---

## Intended for #48 (WinRAR / child-window re-entrancy tracking)

```
M157 evidence update (not published — API auth unavailable; preserved per campaign rules)

Progress on the child-notification mechanism (the M155/M156 deciding gap):
- Tree-row clicks are now hit-tested against the child plane (absolute surface-rect
  walk) and translated by the engine's comctl models: SysTreeView32 row click sets
  the selection model and delivers WM_NOTIFY(TVN_SELCHANGEDW = TVN_FIRST-51,
  NMTREEVIEWW with itemNew.hItem) to the PARENT window's own proc (subclass
  GWLP_WNDPROC else the seeded class proc).
- Verified on wine12's own regedit.exe: click -> selection -> notify delivered
  (trace: "[M157] tree click row=6 -> sel=0x70007 TVN_SELCHANGEDW -> parent
  0x30001 proc=0x140002970 id=2002") and the app responds by enumerating subkeys
  (RegQueryInfoKeyW per root + TVM_INSERTITEMW inserts, node handles 458754..458757).
- Remaining (blocker B-1): RefreshListView after selection still returns silently
  (RegEnumValueW count = 0). The WinRAR LVM_INSERTITEM>0 proof metric is therefore
  NOT yet met — this issue stays open.
Repro: scripts/m157_diff.sh (single app) or the tracka command in
docs/M157_BEFORE_AFTER_EVIDENCE.md.
```

## Intended for #54 (corpus/scorecard tracking)

```
M157 differential (in flight, 37+/49 apps done):
- Three-runtime harness scripts/m157_diff.sh over docs/m157_inventory.tsv
  (49 real apps: Sysinternals, NirSoft, editors, archivers, file managers,
  network tools, wine12 builtins; artifacts SHA-pinned or locally verified).
- Interim scorecard (37 apps): Wine 9 27 UI_RENDERED / Wine 12 23 / MiniWin 20;
  MiniWin crashed on cports + driverview (new KE-11 evidence — child-handle-as-
  pointer dereference after OpenProcess; blocker B-2/B-3 in
  docs/M157_BLOCKER_REGISTER.md).
- wine12's own regedit.exe moved CRASHED -> UI_RENDERED with populated tree
  (7 root causes fixed, all wine-source-anchored: docs/M157_KNOWLEDGE_DATABASE.md
  KE-07..KE-10). Before/after screenshots + traces:
  docs/M157_BEFORE_AFTER_EVIDENCE.md.
Full matrix at completion: docs/M157_APPLICATION_MATRIX.md.
```

---

**If API auth is restored**, publish the two comments above verbatim, link
commit 5ccd0c0 + the final M157 push SHA, and close nothing (no issue is fully
resolved by this campaign; B-1/B-2/B-4 remain open work).
