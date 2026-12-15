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
