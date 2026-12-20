# M161 RECOVERY MANIFEST — 2026-12-20

Written after another sandbox recycle. Purpose: the NEXT recovery must reconstruct
this environment without repeating the investigation.

## Repository identity
- Location: `/home/z/my-project/workspace/miniwin-engineering`
- Remote: `https://github.com/Sh-TB/miniwin-engineering.git` (origin)
- Local HEAD after recovery: `e00b6ed` "M160: cross-app compatibility mosaic + KE set evidence"
- Remote main HEAD: `e00b6edcb6c83e803b64728747386f7e3a746c40` (verified via ls-remote)
- Recovery procedure (works every recycle):
  ```
  git fetch origin && git stash -u && git merge --ff-only origin/main && git stash pop
  git checkout stash@{0} -- artifacts/sweep030 artifacts/sweep031   # pre-existing untracked dirs
  git reset -q artifacts/sweep030 artifacts/sweep031 ; git stash drop
  ```

## Recycle-volatile (wiped each sandbox, recover from /tmp mirror)
| Artifact | Recover path |
|---|---|
| Wine 9.0 tree | `/tmp/my-project/workspace/wine-dl/wine-9.0-amd64` → `wine-dl/` |
| Wine 12 rc2 tree | `/tmp/my-project/workspace/wine-dl/wine-12.0-rc2-amd64-wow64` → `wine-dl/` |
| w12builtins (notepad/regedit) | `/tmp/my-project/workspace/wine-dl/w12builtins` → `wine-dl/` |
| app3 corpus | `/tmp/my-project/workspace/apps` → `artifacts/app3/` |
| **engine binary** `minwin_loader` | REBUILD: `make -j2` (source survives, binary does not) |
| `tracka/` results dir | `/home/z/my-project/workspace/tracka` — persistent, survives |

## Runtime-verified identities (NOT trusted from directory names)
- `wine-dl/wine-9.0-amd64/bin/wine64 --version` → `wine-9.0`
- `wine-dl/wine-12.0-rc2-amd64-wow64/bin/wine --version` → `wine-12.0-rc2`
- MiniWin engine: repo `minwin_loader`, sources `src/loader/loader.c` (~50k lines, one file)

## Prefixes (persistent, survive recycle)
- Wine 9 prefix: `/home/z/my-project/workspace/wineprefix`
- Wine 12 prefix: `/home/z/my-project/workspace/w12pfx_m158`
- Wine legs MUST use: `WINEDLLOVERRIDES="mscoree,mshtml="` + the runtime-matched prefix.

## Critical infra knowledge (from M160, still true)
1. **Never `pkill -9 wineserver`**: leaves stale `/tmp/.wine-1000/server-*` sockets;
   every later wine process then silently dies (flat captures). Use `wine -k` (TERM)
   then `rm -rf /tmp/.wine-1000/server-*`.
2. **Leaked wine orphans saturate threads-max=925**: pkill misses `services.exe`,
   `rpcss`, `winedevice`, wine's `explorer.exe`. Deep sweep by /proc scan (script:
   `scripts/m160_wine_legs.sh` contains the graceful variant).
3. X11 tooling: NO xwininfo/xlsclients/xdpyinfo; capture = ffmpeg x11grab; Xvfb per leg.
4. GitHub API: **no credentials in sandbox** (no gh, no git-credentials, no token env).
   Issue publication BLOCKED → preserve prepared updates in repo.

## Application corpus (12-app M161 core + extras)
- wine builtins: `wine-dl/w12builtins/{regedit,notepad}.exe`,
  `wine-dl/wine-12.0-rc2-amd64-wow64/lib/wine/x86_64-windows/{winver,winemine,clock,explorer,dxdiag}.exe`
- sweep50: putty, Autoruns64, procexp64, RAMMap64, ProduKey, SearchMyFiles, Diskmon64,
  cports, pageant, puttygen, zoomit64, winmergeu, bginfo64, coreinfoex64 (artifacts/sweep50/dl/*)
- app3: WinRAR (artifacts/app3/winrar/WinRAR.exe), Notepad++ (artifacts/app3/notepadpp/notepad++.exe),
  npp64, idman643build16.exe
- Extra M161 candidates present: clock, explorer, puttygen, pageant, bginfo64, coreinfoex64, idman.

## MiniWin runner conventions
- Per-app runner: `bash scripts/m159_corpus.sh <name> <exe>` (GUI env baked in;
  results in `tracka/miniwin-results/<exe-basename>/`, screenshots `frame_NNN.bmp`).
  NOTE: runner does `rm -rf miniwin-results/<exe>`; empty exe name wipes ALL results — never pass a bad path.
- Wine legs: `bash scripts/m160_wine_legs.sh <w9|w12> <basedisp> [name] [exe]`
  (graceful wine -k + socket cleanup inside; per-leg Xvfb).
- Mosaic compose: `scripts/m160_mosaic.py`; menu dump: `scripts/m160_menudump.py`.
- G1 regression gate: `bash scripts/g1_accept.sh` (12/12 pin, must stay green).

## M160 evidence snapshots (committed at e00b6ed)
- `evidence/m160/mosaic_m160_12apps.png` (12×3 mosaic), `evidence/m160/mosaic/*.png|bmp`
- `docs/M160_CROSS_APP_COMPAT.md` (KE-15/16/17/19 + frontiers)
- Known M160 frontiers carried into M161:
  1. regedit menu-band progressive occlusion (glyphs land, later pass erases left items)
  2. TreeView/ListView imagelist icons missing
  3. Statusbar child exists, SB_SETTEXT text not drawn
  4. explorer.exe = COM/IExplorerBrowser frontier
  5. PuTTY partial render; procexp/rammap gray client bodies

## Build environment
- gcc/make OK; FreeType available (loader.c links ft2build); build `make -j2` ≈ 1-2 min.
- Image budget discipline: view only low-res crops of saved frames.
