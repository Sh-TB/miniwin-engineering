# M159 — Impact, Regression Results & Issue Follow-Through

Status labels per claim: IMPLEMENTED / TESTED / OBSERVED / PARTIAL / BLOCKED / PENDING.

## Phase 3 — 34-application corpus (`evidence/m159/corpus.tsv`)

Runner: `scripts/m159_corpus.sh` (per-app: rc, crash count, frames, selected languages, LoadString samples). Wine12 builtins + Sysinternals/sysinternals-class utilities + app3 + variant experiments.

### Language selection (TESTED)

| Class | Apps | Result |
|---|---|---|
| wine12 builtins (po multi-variant) | regedit, notepad, winemine, clock, cmd, msinfo32, regsvr32 | `0x0009` primary (English) / `0x0409` — correct |
| owner-authored English | autoruns64, procexp64, procmon64, rammap64, coreinfo64, putty, puttygen, pageant, produkey, bginfo64, zoomit64, searchmyfiles, diskmon64, WinMergeU, WinRAR, Rar, idman | `0x0409` exact — correct |
| own multilingual set | notepad++ 8.6 | own resources untouched — correct |
| forced-variant demos (`m159_relabel.py`) | regedit_noenglish, notepad_noenglish | first-entry fallback → genuine Arabic po variant rendered (screenshots inspected) — correct fallback |
| matrix probe | m159_langtest | all classes exercised, wine-identical |

**34/34 applications select the language Wine 9/12 select.** No `?????` substitutions introduced; no mojibake observed in the rendered inspections; Arabic renders unshaped/LTR (pre-existing FT shaping gap — OBSERVED, out of language-selection scope, PENDING as its own work item).

### Crashes and launch failures (recorded separately from language — TESTED/OBSERVED)

| App | Symptom | Cause | Language-related? |
|---|---|---|---|
| winver.exe | SIGSEGV si_addr=0x0 | guest probes `GetProcAddress(ntdll,"wine_get_version")`, derefs NULL result — pre-existing gap | NO |
| explorer.exe (w12 builtin) | SIGSEGV early | same class (builtin bootstrap probes) | NO |
| cports.exe | SIGSEGV si_addr=0x60004 during process enumeration | known M157 KE-11 child-handle-as-pointer crash, stochastic with host /proc state; all resource loads succeeded first | NO |
| dxdiag, regsvr32, puttygen | rc=1 early exit | unsupported-API early exit (pre-existing) | NO |
| pageant, zoomit64, winmergeu, WinMergeU | rc=124, 0 frames | parks without paint under the events budget (M157 behavior, unchanged) | NO |

**Zero language-selection regressions across the corpus.**

## Phase 6 — before/after impact (TESTED)

| Metric | M158 baseline (c015d83) | M159 (KE-13+KE-14) |
|---|---|---|
| Language-preference scenarios wine-identical | 9 of 12 (explicit-class divergences: S02, S03, S11-error) | **12 of 12** |
| EnumResource* usable | stubs (silent FALSE) | IMPLEMENTED, wine-identical |
| 34-app corpus language correctness | 22 apps tested in M158, all correct | 34 apps, all correct |
| Rendering regressions | — | 0 |
| New crashes from M159 changes | — | 0 (winver/explorer/cports are pre-existing classes, recorded) |
| G1 acceptance | green | green ×3 this campaign (`195644`, KE-14 pin, plus KE-13 pin) |
| Binary size | 5684936 B (post-M158) | 5697096 B (+12,160 B: locator + enum family + cb3/cb5) |
| Performance overhead | — | O(entries) linear walk per enum call; selection path unchanged (same depth-2 scan, max 2 prefs for explicit / 4 for neutral) |

## Phase 7 — build/test/push (TESTED)

- Clean `make` builds after every change (KE-13 `6d935b0`, KE-14 `9d8a37f`).
- G1 12/12 green after KE-13 and after KE-14.
- regedit visual regression after each change: English, populated tree, headers.
- All three runtimes re-verified per matrix scenario.

## Phase 8 — GitHub issue follow-through (BLOCKED, preserved)

- REST API: no credentials material available in this recycled sandbox (no `~/.git-credentials`, `gh` CLI absent); the M157/M158 campaigns recorded 401 Bad credentials. **BLOCKED — no issue updates published this campaign.**
- Preserved update text (to publish when credentials exist) lives in the commit trail and mirrors M158's `M158_ISSUE_UPDATES_PRESERVED.md` format: KE-13/KE-14 findings, the two-class semantics proof, the 12-scenario matrix, and the winver `wine_get_version` gap as a NEW tracked item (cause + next step: either export a wine_get_version stub or make wine-builtin bootstrap probes fail gracefully).
- Per campaign rules, local Markdown is NOT substituted for required issue updates; nothing was marked implemented/tested on GitHub.

## Reproduction

```bash
cd /home/z/my-project/workspace/miniwin-engineering
make -j2 && bash scripts/g1_accept.sh
python3 scripts/m159_relabel.py <pe> <out> 0x409:0x0429 0x9:0x0429   # causality experiment
bash scripts/m159_corpus.sh <name> <exe>                              # per-app record
WINEPREFIX=... wine <tests/m159_langtest.exe>                          # matrix vs wine9/wine12
```
