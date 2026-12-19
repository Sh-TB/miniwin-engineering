# M157 — Application Comparison Matrix (Wine 9 / Wine 12 / MiniWin)

Outcome states recorded by `scripts/m157_diff.sh` from real runs (rc + screenshot ink/colors + trace census). A visible-but-incomplete window is WINDOW_CREATED, not success; UI_RENDERED = rendered UI surface with substantial ink/color diversity; CRASHED = guest or engine fault captured in the log. Screenshots per cell live in `evidence/m157/`.

| Application | Category | Wine 9 | Wine 12 | MiniWin |
|---|---|---|---|---|
| 7zip-installer | archiver | UI_RENDERED | WINDOW_CREATED | PROCESS_STARTED |
| autoruns64 | sysinternals | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| bginfo64 | sysinternals | UI_RENDERED | WINDOW_CREATED | UI_RENDERED |
| coreinfo64 | sysinternals | UI_RENDERED | UI_RENDERED | PROCESS_STARTED |
| cports | nirsoft | UI_RENDERED | UI_RENDERED | CRASHED |
| devmanview | nirsoft | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| diskmon64 | sysinternals | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| dnsquerysniffer | nirsoft | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| downtester | nirsoft | PROCESS_STARTED | WINDOW_CREATED | PROCESS_STARTED |
| driverview | nirsoft | UI_RENDERED | PROCESS_STARTED | CRASHED |
| everything | filemanager | PROCESS_STARTED | PROCESS_STARTED | UI_RENDERED |
| hashmyfiles | nirsoft | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| idman642 | network | WINDOW_CREATED | WINDOW_CREATED | UI_RENDERED |
| installedcodec | nirsoft | WINDOW_CREATED | WINDOW_CREATED | CRASHED |
| notepad2mod | editor | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| notepadpp86 | editor | UI_RENDERED | UI_RENDERED | WINDOW_CREATED |
| npp8981 | editor | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| pageant | network | WINDOW_CREATED | WINDOW_CREATED | PROCESS_STARTED |
| procexp64 | sysinternals | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| procmon64 | sysinternals | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| produkey | nirsoft | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| psloglist64 | sysinternals | UI_RENDERED | UI_RENDERED | PROCESS_STARTED |
| putty | network | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| puttygen | network | UI_RENDERED | UI_RENDERED | PROCESS_STARTED |
| rammap64 | sysinternals | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| regfileexport | nirsoft | WINDOW_CREATED | WINDOW_CREATED | PROCESS_STARTED |
| renamer | nirsoft | WINDOW_CREATED | WINDOW_CREATED | PROCESS_STARTED |
| resourcesextract | nirsoft | WINDOW_CREATED | WINDOW_CREATED | PROCESS_STARTED |
| runasdate | nirsoft | UI_RENDERED | UI_RENDERED | PROCESS_STARTED |
| searchmyfiles | nirsoft | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| serviwin | other | WINDOW_CREATED | WINDOW_CREATED | CRASHED |
| shexview | nirsoft | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| specialfoldersview | nirsoft | WINDOW_CREATED | WINDOW_CREATED | PROCESS_STARTED |
| tcpview64 | sysinternals | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| usbdeview | nirsoft | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| volumouse | nirsoft | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| whatinstartup | nirsoft | UI_RENDERED | WINDOW_CREATED | PROCESS_STARTED |
| winlister | nirsoft | UI_RENDERED | WINDOW_CREATED | UI_RENDERED |
| winmergeu | other | UI_RENDERED | UI_RENDERED | PROCESS_STARTED |
| winrar | archiver | UI_RENDERED | UI_RENDERED | UI_RENDERED |
| wirelessnetview | nirsoft | UI_RENDERED | - | PROCESS_STARTED |

Total apps in the three-runtime matrix: **41**

## Scorecard

| Metric | Wine 9 | Wine 12 | MiniWin |
|---|---|---|---|
| UI_RENDERED | 31/41 (76%) | 25/41 (61%) | 22/41 (54%) |
| CRASHED | 0 | 0 | 4 |
| WINDOW_CREATED (visible but incomplete) | 8 | 13 | 1 |
| PROCESS_STARTED only | 2 | 2 | 14 |

Apps where Wine 12 renders UI but MiniWin crashes/does less: **7** (target of the KE work; per-app root causes in M157_KNOWLEDGE_DATABASE.md / M157_BLOCKER_REGISTER.md)

Binary-phase note: rows for apps run after `evidence/master/g1/20261219_164813` used the KE-07/08-fixed binary (their MiniWin state is already the 'after' state); earlier rows are the pre-fix baseline. The key apps were re-verified explicitly after all fixes — see M157_BEFORE_AFTER_EVIDENCE.md.
