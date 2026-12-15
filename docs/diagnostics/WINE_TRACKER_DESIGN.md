# WINE_TRACKER_DESIGN.md — execution tracker design (SWEEP-133)
**Goal: answer "why did this app run, where did it progress, what did it
render, and where does MiniWin first diverge?" — with evidence, not looks.**

## Environment constraint & chosen method
The sandbox has NO X11 inspection tools (no xwininfo/xdotool/xwd/wmctrl)
and no ptrace-based syscall logging of wine guests at scale. The tracker
therefore uses three observable channels:

1. **Process identity** — `/proc/*/environ` contains `WINEPREFIX=<prefix>`:
   every wine-side process of an execution is attributable. `/proc/*/cmdline`
   carries the guest exe path (launcher); guest liveness = poll at T0 and
   at capture time. Limitation: per-window PID attribution is not possible
   without X tools; tracker records window-level events as UNVERIFIED_TITLE.
2. **Screen baseline diff** — a dedicated, freshly started Xvfb per exec is
   captured BEFORE launch (`baseline`). Any later frame differing from the
   baseline (sha256) proves **this execution drew something on this
   display** — stale-window contamination (SWEEP-131/132 root cause) is
   structurally impossible because nothing else ever touches the display.
3. **Freshness** — two captures 6s apart with different sha256 ⇒
   PAINT_ACTIVE (repainting app), else STATIC_SCREEN (painted once, idle).

## Stage model (JSONL, one file per exec: evidence/tracker/exec_<id>.jsonl)
| stage | source | fields |
|---|---|---|
| ARTIFACT_VERIFIED | sha256 vs manifest | exe_sha, exe path |
| DISPLAY_READY | harness | display, xvfb_pid |
| PROC_CREATED | /proc poll | launcher_pid, guest_seen |
| BASELINE_CAPTURED | ffmpeg+sha | baseline_nonwhite |
| CAPTURED t1/t2 | ffmpeg+sha | sha1, sha2, fresh |
| verdict classification | rules below | verdict |
| CLEANUP_DONE | scoped `wineserver -k` (our prefix) + kill own xvfb pid | — |

## Verdict rules (Wine side)
- WINE_PASS_LAUNCH_RENDER: paint diff vs baseline AND guest alive at capture
- WINE_PAINT_THEN_EXIT: paint diff, guest gone
- WINE_ALIVE_NO_FRAME: guest alive, screen = baseline (never painted)
- WINE_EXIT_NO_FRAME: guest seen at T0, gone by capture, no paint
- WINE_NO_PROC: guest never seen
- BLOCKED_ARTIFACT / NO_MANIFEST / ARTIFACT_SHA_FAIL: infrastructure rows
`nonwhite` is diagnostic only; sha equality/inequality carries the decision.

## MiniWin correlation
`scripts/engine_batch.sh` records the engine VERDICT + frame name per app;
the campaign report joins wine rows and engine rows on the app id. The
**first divergence** is the earliest stage where the two sides' stage
sequences differ (e.g., wine: PROC_CREATED→paint; ours: EXIT rc=1 before
any window) — recorded per app in the campaign report, not inferred from
final screenshots.

## Duplicate/contamination guards
- every capture's sha256 is compared with all prior rows in
  evidence/tracker/wine_campaign.csv (columns cap_sha1/cap_sha2);
  a match is appended as DUP_OF:<app> on the row.
- identical nonwhite across different apps is flagged manually in reports
  (SWEEP-131 lesson: identical statistic ⇒ suspect one stale frame).

## Known limitations (documented, not hidden)
- No window title/class/geometry capture (no X11 tools). "Paint diff vs
  baseline" is the ownership proof, not window metadata.
- Console-attached launches change Sysinternals behavior (apps fall back
  to text mode and exit): harness launches with setsid </dev/null (no tty).
- EULA/update-check state lives in the shared prefix: first-run dialogs
  appear once; later runs of the same app may skip GUI entirely (state
  recorded in the prefix, not per-exec). Campaign verdicts are therefore
  per-execution truth, not app identity claims.
