# WINE_DIFFERENTIAL_FINDINGS.md — M135
1. DIFFERENTIAL_CONFIRMED: WinRAR712 — wine ref A (evidence/tracker/winrar712_wine_ref_A.png sha a64a044ff1edc6cf) + engine pre-fix B (SWEEP-134 crash log) + post-fix C (evidence/postfix/SW1693/winrar712_postfix_frame.bmp sha bca9648ab310d9f8, 3 frames, nonwhite 0.208, FRAME_STABLE). First divergence was FindResourceW miss-path; now renders.
2. SOURCE_CONFIRMED: G2 root cause = mw_FindResourceW/ExW miss-path dereferenced IS_INTRESOURCE names (RBX=0x7a02) — cpustres64 rc=0 now, rammap64 rc=0 with 13 frames (frame sha bc69439b8a49322b).
3. ENGINE_RUNTIME_OBSERVED: 5 apps render fresh frames with the SW-1693 binary (rammap64 13, WinRAR712 3, bginfo64 3, adexplorer64 2, autologon64 1); regression desktops64/tcpview64 clean rc patterns; zero crashes across the tested set.
4. Retired hypothesis: "G3 WinRAR NULL+5 emulated-ntdll-heap" — no separate heap bug needed.
5. Remaining open: silent-no-paint class (wine AND engine both run without paint for several Sysinternals apps — prefix EULA/update-check state is the leading explanation, per-app verification pending). HYPOTHESIS.
