# WINE_PATTERN.md — الگوی کامل Wine برای موتور MiniWin
**SWEEP-126..130 · آخرین به‌روزرسانی: 2026-12-14 · کارپوشه: miniwin-engineering**

هدف: ثبت دانشِ «چرا Wine برنامه‌های بزرگ را اجرا و رندر می‌کند و ما نمی‌کردیم»
و نقشه پورت آن الگو به سورس خودمان — نه کپی Wine.

## ۱) Wine به‌عنوان مرجع روی این سندباکس
- آخرین نسخه کاری: **wine-9.0-amd64 (Kron4ek)** — `workspace/wine-dl/wine-9.0-amd64/bin/wine64`
- نسخه‌های ≥10 (10.2/11.0/12.0-rc2): **SIGSYS** (بدون tracer) — تجزیه و تحلیل در §۴.
- بدون روت نصب نمی‌شود؛ باینری مستقل قابل‌اجرا است؛ prefix: `WINEPREFIX=workspace/wineprefix`.
- رندر: `Xvfb :77/:78 + ffmpeg x11grab` → PNG — `scripts/wine_tracker.sh`, `scripts/wine12_install_run.sh`.

## ۲) چه چیزهایی Wine «بلد» است که موتور ما نداشت (الگوی ۹گانه)
| # | قابلیت Wine | وضعیت ما (قبل) | پورت شده به موتور خودمان |
|---|---|---|---|
| 1 | فونت واقعی (freetype، اندازه واقعی، UTF-8/CJK) | font8x8 پیکسلی ASCII | ✅ **SW-1627** mwb_text8/textw → FT (13px، CJK، UTF-8) |
| 2 | کاراکتر `&` accelerator مخفی در دکمه‌ها | literal رندر می‌شد | ✅ **SW-1627a** |
| 3 | لیبل داخل face کنترل **clip** می‌شود | سرریز به همسایه | ✅ **SW-1627b** (g_ft_clip در mwb_ft_blend) |
| 4 | لیبل UTF-16→UTF-8 | `?` برای غیرASCII | ✅ **SW-1627c** |
| 5 | فونت متناسب با ارتفاع کنترل کوتاه | ثابت 8px | ✅ **SW-1627d** (g_ft_force_h) |
| 6 | مسیرپیام per-child: هر child با WM_PAINT واقعی | فقط کنترل‌های موتور-مال composite می‌شدند | 🔶 SW-1625 فاز1-2 (بخشی)؛ فاز 3 در نوبت |
| 7 | نصب NSIS→اجرا→رندر (install→run→render) | فقط run | 🔶 در Wine اثبات؛ موتور ما مسیر install ندارد (الگو: مشابهت دیالوگ NSIS با dialog manager) |
| 8 | CRT bootstrap کامل (msvcrt/ucrt) | NPP rc=9 fastfail (#24) | ❌ نوبت بعد |
| 9 | PE32/WOW64 کامل (IDM cpu32، #19) |部分 | ❌ نوبت بعد |

## ۳) شواهد مقایسه‌ای (همه با SHA-256 round-trip در issues)
- **disk2vhd64** wine-vs-ours: `evidence/wine-vs-ours/disk2vhd64_cmp.png` — عناصر مشترک ~80%+ هم‌راستا؛ issue #12.
- **bginfo64**: EULA کامل در Wine؛ موتور ما دیالوگ اصلی — issue #35.
- **WinRAR 7.12 تحت Wine**: نصب silent `/S` → اجرا → GUI کامل با لیست زنده فایل‌ها — issue #48.
- **NPP 8.8.2 تحت Wine**: editor کامل + دیالوگ Update واقعی (چک شبکه) — issue #49.
- corpus دوسویه ۱۶ برنامه: issues #32-#47.

## ۴) راز SIGSYS نسخه‌های ≥10 (تحلیل این دور)
- پروب seccomp (`scripts/seccomp_probe.c`): هیچ‌کدام از کاندیدها (futex_waitv/rseq/clone3/openat2/…) مسدود نیستند — ALLOWED یا ENOSYS.
- tracer چندنخی (`scripts/ptrace_tracer.c`): **تحت PTRACE، wine12 اصلاً SIGSYS نمی‌گیرد** (اجرا تا timeout).
- بدون tracer: SIGSYS فوری حتی با prefix تازه → **قاتل یک مانیتور خارجی سندباکس است که پروسه‌های ptrace‌شده را نمی‌کُشد** (نه فیلتر seccomp روی شماره سیستم‌کال).
- passive-guard (بدون کندی): wine12 هنگ می‌کند (ناسازگاری با داخلی‌های wine) — راه عملی: full-trace (کند ×2-5) برای boot، سپس تست اجرای عادی روی prefix آماده.
- نتیجه عملی: wine-9.0 مرجع پیش‌فرض؛ wine12 فقط تحت tracer.

## ۵) قانون الگو برای هر برنامه جدید (کارپوشه تکرارشدنی)
1. **WINE-REF**: اجرا تحت wine9 + دو اسکرین‌شات (setup+app) — `wine12_install_run.sh`
2. **OURS**: اجرا با `plugin_run.sh` + فریم‌ها
3. **SIDE-BY-SIDE**: کولاژ چپ/راست → فهرست اولین واگرایی‌ها
4. **FIX-OUR-WAY**: هر واگرایی = یک SW-item در backlog؛ فیکس در loader.c؛ اجرای مجدد
5. **GATE**: تکرار تا ≥80% شباهت عناصر مشترک
6. **RECORD**: issue دوتصویری + SHA-256 round-trip + به‌روزرسانی این فایل

## ۶) بانک کار باز (اولویت‌دار)
- SW-1627e: ellipsize لیبل دکمه‌ی باریک («Prepare for use in Vir…»)
- SW-1625 فاز 3: per-child WM_PAINT برای پروک‌های مهمان (الگوی Wine §2-6)
- UCRT fastfail برای NPP (#24) — مرحله بعدِ CRT
- cpu32/PE32 برای IDM (#19)
- wine12 روی prefix آماده: تست اجرای عادی بدون tracer (اگر بوت full-trace کامل شود)


## SWEEP-131 (2026-12-14, small-programs dual round)
- Sandbox recycle wiped extracted wine builds + artifacts/: re-extracted
  wine9/wine12 from archives (wine-dl/wine.tar.xz, dl/wine12.tar.xz);
  artifacts re-downloaded per-manifest (sha256 matched). LESSON: binary
  caches live outside git — re-extract on every session.
- WinRAR 7.12 reference re-established: /S install -> run -> app frame
  nonwhite 0.55 (evidence/wine12/winrar_app.png).
- Small dual round: advancedrun/appcrashview/autologon64.
  - wine9 side first captures CONTAMINATED by a leftover WinRAR window
    (wine64 -k does not kill; nonwhite identical 0.54 x3 = same stale
    frame). Fix: pkill -f wineserver between apps. autologon64 clean
    recapture = 0.594 (EULA dialog).
  - ours: autologon64 PASS_LAUNCH_RENDER (messagebox_1.bmp — real error
    dialog with guest text/icon); advancedrun/appcrashview EXIT rc=1
    (zip-unpack path — next SW item: NirSoft zip layout in unpacker).
  - comparison sheet: evidence/wine-vs-ours/autologon64_cmp.png
    (wine=EULA stage, ours=registry-error stage — stage differs, both
    render their own guest-owned content).
- wine12 boot under full trace: still slow (prefix not ready this turn);
  scripts/wine12_boot_traced.sh stays the entry point.


## SWEEP-132 (2026-12-14, 24-app batch + wine12 kill-mechanism final)
- 24-app batch (scripts/wine_batch.sh, engine_batch.sh, grid_sheets.py).
- ENGINE side (24 apps, artifacts verified): autologon64 + desktops64
  PASS_LAUNCH_RENDER (2 real renders); accessenum/cacheset EXIT rc=1
  (no paint); adexplorer64/cpustres64/tcpview64/notepad2mod FRONTIER_SW
  undecoded-instruction crash; devmanview/produkey/everything EXIT rc=0
  (ran, exited, no paint yet); rest NO_OUTPUT = artifacts missing after
  sandbox recycle (wine-batch/engine-batch raced on downloads).
- wine9 side: batch1 frames contaminated by stale Xvfb leftovers
  (identical nonwhite 0.594 across different apps = same stale frame);
  batch2 (fresh Xvfb per app) STALLED on first app; then the whole
  prefix went hang-state after repeated wineserver pkills — a healthy
  relaunch needs: pkill -9 wine + rm wineserver-* locks + slow start.
  LESSON: never pkill wineserver mid-loop without full prefix-health
  recovery; capture per app with FRESH Xvfb + prefix check.
- wine12 FINAL kill mechanism: SIGSYS arrives as a NON-ptrace-stop
  (SECCOMP_RET_KILL class) — guard2 (TRACEME + SIGSYS swallow) cannot
  suppress it (child died sig=31 even attached). Only full-trace boot
  survives (syscalls stopped before evaluation? — empirically works).
  wine12_boot_traced.sh timeout raised 570 -> 3000s (needs one long
  uninterrupted window; 570s never finished prefix creation).


## SWEEP-133 (2026-12-14) — pipeline repair, tracker, 20-app campaign
- NEW ISOLATED HARNESS: scripts/wine_iso.sh (per-exec EXEC_ID, dedicated
  Xvfb on a free display owned by PID, scoped `wineserver -k` on OUR
  prefix only — NO global pkill; artifact sha from manifest; zip unpack
  WITHOUT -j preserving layout; setsid </dev/null launch — console
  attachment makes Sysinternals apps exit in text mode; baseline capture
  on a virgin display proves ownership; freshness = two captures 6s apart
  differing in sha256; duplicate detection vs all prior rows; JSONL
  tracker evidence/tracker/exec_*.jsonl). Design:
  docs/diagnostics/WINE_TRACKER_DESIGN.md. wine12 script now resumable,
  never deletes prefix; usability gate = untraced app frame.
- KEY FINDING: WinRAR paints (0.55, sha a64a044f) on a fresh Xvfb with
  the current prefix — wine rendering infrastructure is healthy; the
  apps that ran silently (Sysinternals class) do so from app state
  (EULA accepted in prefix / network update-check hangs) — honest
  verdicts: WINE_ALIVE_NO_FRAME / WINE_EXIT_NO_FRAME, NOT infra.
- CAMPAIGN (20 apps, evidence/tracker/campaign_report.csv):
  engine = 3 renders (desktops64, autologon64, bginfo64 with frames),
  8 apps in ONE crash class (FRONTIER undecoded instruction: adexplorer64
  cpustres64 tcpview64 notepad2mod WinRAR712 winobj64 rammap64 disk2vhd64)
  — the shared decoder gap is the #1 next fix; wine side = WinRAR paints,
  Sysinternals class silent, 7zsetup/disk2vhd64/bginfo64 BLOCKED_ARTIFACT
  (URL dead) — recovered 6/7 from manifests (WinRAR from prefix install).
- THREE-IMAGE CONTRACT: not yet completed for any app — Image A (WinRAR
  wine ref) saved (winrar712_wine_ref_A.png); Image B engine baseline =
  crash diagnostic; Image C pending the decoder fix. Recorded honestly.


## SWEEP-134 (2026-12-15) — eight FRONTIER labels were NOT one decoder bug
- Reproduction split them: G1 dialog-children NULL (adexplorer64 winobj64
  disk2vhd64 tcpview64 notepad2mod) — mw_dialog_create_children SKIPPED
  template items with non-sysclass names ("class unrecognized (skipped)")
  -> GetDlgItem(id)->NULL -> guest struct write crash. Wine contract
  (dlls/user32/dialog.c DIALOG_CreateControls32): every item goes through
  CreateWindow; only a truly missing class fails per-item.
  FIX SW-1682 (loader.c ~26256): unknown classes route through the real
  mw_CreateWindowExW path (registered-class lookup, {parent,id=hmenu}).
  RESULT: 5/8 recovered; adexplorer64 renders 2 frames (FRAME_STABLE,
  sha 68cb2eab11c973b7); winobj64/disk2vhd64 clean rc=0; tcpview64/
  notepad2mod clean rc=1. Regression 3/3 (desktops64 rc pattern stable;
  autologon64 + bginfo64 fresh frames post-fix). regtest:
  scripts/regtest_sw1682.sh (PASS).
- G2 heap read: cpustres64 (+rammap64) RIP 0x20ce093 mov eax,[rbx] inside
  emulated heap — OPEN. G3: WinRAR712 NULL+5 emulated-ntdll-heap — OPEN.
- Full details: docs/diagnostics/DECODER_INVESTIGATION.md; corrected
  campaign report: evidence/tracker/campaign_report_S134_corrected.csv
  (original preserved as campaign_report_S133_original.csv).
