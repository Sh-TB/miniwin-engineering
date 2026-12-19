# M157 — Environment Manifest (Phase 0, independently verified 2026-12-19)

Every line below was verified by command execution this session, not taken from prior summaries.

## Repository

| Item | Verified value |
|---|---|
| Repo root | `/home/z/my-project/workspace/miniwin-engineering` |
| Branch | `main` |
| HEAD | `ca590cb` (M156 wine12 knowledge transfer) |
| origin/main | `ca590cb5fe2e4fdfd34474558bebda1023b073d5` (git ls-remote, verified == HEAD, 0/0 divergence) |
| Working tree | clean (`git status --porcelain` = 0 entries) |
| M156 commit present in lineage | yes (`git cat-file -t ca590cb` = commit; is HEAD) |

## Build environment

| Item | Verified value |
|---|---|
| Compiler | gcc (clang/cargo absent; Makefile uses gcc) |
| Clean rebuild | `make clean && make -j2` → 48s, warnings only, no errors |
| Binary | `minwin_loader`, 5,661,920 bytes, sha256 `1fe5bb3194d84104b963ddd8eb3fe5fa09a0d68b451e551e9edc7d95433c5499` |
| G1 acceptance | PIN OK @ `evidence/master/g1/20261219_160050`: UPX banner exact, exit 0, no crash, regression 12/12 |
| Deps | freetype2, sqlite3.h, png.h all present |
| Resources | 2 CPUs, 3 GB RAM, 9.9 GB disk (4.4 GB free at phase-0 start) |
| Python | 3.12.16, PIL available |
| Xvfb | `/usr/bin/Xvfb` + `xvfb-run` available (Wine GUI runs) |
| Concurrent agents | none detected (ps audit; only the agent CLI itself) |

## Runtimes under test

| Runtime | Path | Identity proof |
|---|---|---|
| Wine 9.0 | `/home/z/my-project/workspace/wine-dl/wine-9.0-amd64` | `bin/wine64 --version` → `wine-9.0` (Kron4ek amd64 build; **preserved to persistent storage this session** — it previously existed only under ephemeral `/tmp`, 617 MB copied) |
| Wine 9 prefix (main) | `/home/z/my-project/workspace/wineprefix` (win64) + `m148pfx` (win64, untouched M148 fallback) | `.update-timestamp` 1705477123 |
| Wine 12.0-rc2 WOW64 | `/home/z/my-project/workspace/wine-dl/wine-12.0-rc2-amd64-wow64` | `bin/wine --version` → `wine-12.0-rc2`; runs (notepad renders) |
| Wine 12 archive SHA | `dl12/wine-12.0-rc2-amd64-wow64.tar.xz` | sha256 prefix `f4b0b25f0814bbef…` — **matches the M153 record exactly** (rc2 identity confirmed; no silent relabeling) |
| Wine 12 unified archive | `dl12/wine-12.0-rc2-amd64.tar.xz` | sha256 prefix `e807265f423b5840…` (the seccomp-blocked i386 build; kept for reference, not used) |
| Wine 12 prefix | `/home/z/my-project/workspace/w12wpfx` (win64, contains builtin PEs incl. `notepad.exe`, `regedit.exe`) | `.update-timestamp` 1797077370 |
| Wine 12 source | `/home/z/my-project/workspace/wine-src/wine-12.0-rc2` | full tree, 13 top dirs |
| Wine 10.x (reference only) | `/tmp/my-project/tools/wine-10.0|10.1|10.2` (ephemeral) | not part of the required A/B/C comparison |
| MiniWin | repo build `minwin_loader` | G1-pinned binary above |

## Application corpus

| Item | Verified value |
|---|---|
| Plugin manifests | 125+ app dirs in `plugins/*/plugin.tsv` (Sysinternals suite, NirSoft suite, WinRAR 7.12, Notepad++ 8.x ×3, Everything, Q-Dir, HxD, IDMan, regedit-class builtins, games) |
| Artifacts on disk | 301 `.exe` files, 571 MB under `artifacts/` |
| Prior run results | `miniwin-results/` (20 guests incl. Autoruns64, RAMMap64, Procmon64, procexp64, putty, regedit, notepad, Bginfo64, ZoomIt64, SearchMyFiles, cports, pageant, ProduKey) |
| Runner | `scripts/plugin_run.sh <plugin>` (manifest → artifact verify → run battery → frames → verdict), `scripts/corpus_batch.sh` (batch), G1 gate `scripts/g1_accept.sh` |
| Wine-side comparators | wine 9/12 run machinery + Xvfb; M152/M153 3-way matrix scripts in `scripts/` |

## GitHub access (Phase 9 policy input)

| Item | Verified value |
|---|---|
| `gh` CLI | absent |
| REST API auth | 401 Bad credentials (token from remote URL tested against `repos/…/issues`) |
| git over HTTPS | WORKS (`git ls-remote origin` and `git fetch origin` succeed; origin/main == local main) |
| Policy | push commits normally; issue updates preserved verbatim under `docs/M157_ISSUE_UPDATES.md` with the 401 recorded — no claimed publication |

## Preservation state

- Wine 9 binaries + prefixes: preserved (persistent workspace).
- Wine 12 binaries (SHA-verified archives + extracted) + prefix w12wpfx: preserved.
- M150/M153/M154 instrumentation: present in repo (plugin manifests, trace machinery, `M154_*` docs).
- Untracked/foreign work: repo tree clean; agent workspace (`/home/z/my-project/{download,scripts,skills,upload,worklog.md}`) untouched.
- Ephemeral `/tmp/my-project` holdings copied where needed: wine 9.0 → `workspace/wine-dl/`.

## Known-baseline gaps carried into M157 (from M156 KE-DB, to be independently re-verified)

1. regedit (wine12 builtin): delay-load resolves once, then `Signal 11 RIP=0` at the NEXT unresolved import (STUB lines name the symbols per-run).
2. winecfg: `OpenThemeDataForDpi` + 14 further unresolved imports → silent early exit.
3. cmd/taskmgr: no console subsystem (optional module decision required).
4. KE-05 class (Autoruns/Procmon/ProduKey/SearchMyFiles/WinRAR): app-internal pre-UI divergence with zero API surface; M155's smallest path = WM_USER-band routing to app-owned child class procs.
