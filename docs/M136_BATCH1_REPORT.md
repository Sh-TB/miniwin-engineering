# M136 Batch 1 Report (IDs 001-010) — commit a2ac056 baseline

## Counts
- Applications attempted: 10 (5 executed, 5 download-blocked — none skipped silently)
- Wine references confirmed: 5 (fresh wineboot/x11grab captures)
- Wine screenshots confirmed: 5 (1024x768, nonwhite 0.55-1.0)
- MiniWin screenshots confirmed: 1 (002-winrar, 3 frames)
- Differential matches: 0
- Differential mismatches: 1 (002-winrar — see below)
- Applications recovered after fixes: 0 (this batch; fixes deferred to tracker findings)
- Blocked applications: 5 (peazip/freecommander/windirstat/wiztree/freefilesync — dead download URLs, reasons in evidence metadata)

## Evidence
evidence/pilot100/001-7zip … 010-freefilesync — each executed slot carries
wine.png / miniwin.png / diff.png (where both exist) / wine.log / miniwin.log /
metrics.json / metadata.json with SHA256, dimensions, capture timestamps,
exe version and environment identity. Manifest: docs/PILOT_100_MANIFEST.csv
(100 rows; untested rows honestly NOT_TESTED, no invented AppDB data).

## Tracker finding (shared failure class, batch 1)
002-winrar differential (same binary both sides): Wine renders the full
WinRAR file manager incl. populated file list; MiniWin builds the window,
menu bar and toolbar (same buttons) but the LIST VIEW IS EMPTY — first
divergence = directory-listing population (FindFirstFileW/FindNextFileW
enumeration feeding the ListView) + toolbar label overlap glitch.
MiniWin-only-no-paint class: 001-7zip, 003-totalcmd, 004-everything,
005-doublecmd ran with zero frames (installer/GUI shells painted nothing).
Next-session fix target: file-enumeration + listview fill (shared class),
then re-run batch 1 both sides.

## Wine-side notes
Fresh prefixes need `wineboot -u` before first launch (ShellExecuteEx
"Internal error" otherwise — same class as the SWEEP-133 cacheset64 note).
X11 captures: ffmpeg x11grab at 10/20/30s, best kept by nonwhite ratio.
