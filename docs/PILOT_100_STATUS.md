# PILOT_100_STATUS.md — M135
- Corpus: 121 plugin manifests; 20 apps have been exercised at least once
  (SWEEP-133/134/M135); the remaining ~80 are NOT_TESTED — honest status,
  no fabricated rows (matrix lists only actually-tested applications).
- Rendered with fresh post-SW-1693 evidence: 5 apps (rammap64, WinRAR712,
  bginfo64, adexplorer64, autologon64). Executed clean without paint: 9.
  Infrastructure-blocked: 1 (bginfo64 wine side, dead URL).
- Pilot workflow now resumable: scripts/wine_iso.sh (isolated wine side),
  scripts/plugin_run.sh (engine side), scripts/regtest_sw1682.sh +
  byte-repro SW-1693 (cpustres64) as the mandatory regression subset;
  baseline caching keyed on exe sha happens via artifact sha verification.
- Shared blockers priority: (1) silent-no-paint class — needs window-state
  analysis per app (affects BOTH sides); (2) PE32 (cacheset)
  ShellExecuteEx internal error under wine9 (wine-side only); (3) wine12
  usability gate still open.
