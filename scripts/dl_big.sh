#!/bin/bash
# SWEEP-127: download Wine 12.0-rc2 + big-app installers (WinRAR, IDM,
# Notepad++, VLC, 7-Zip, Notepad3). Logs sizes; resilient fallbacks.
set -u
D=/home/z/my-project/workspace/dl
mkdir -p "$D"; cd "$D"
log() { echo "$(date +%H:%M:%S) $1"; }

log "wine12 start"
curl -sL -o wine12.tar.xz "https://github.com/Kron4ek/Wine-Builds/releases/download/12.0-rc2/wine-12.0-rc2-amd64.tar.xz" && log "wine12 $(stat -c%s wine12.tar.xz 2>/dev/null)"

# Notepad++ + Notepad3 via GitHub API (latest release asset URLs)
for REPO_PAIR in "NotepadPlusPlus/npp:npp.*.Installer.x64.exe:npp_setup.exe" "Rizonesoft/Notepad3:*x64*Setup.exe:notepad3_setup.exe"; do
  R="${REPO_PAIR%%:*}"; REST="${REPO_PAIR#*:}"; PAT="${REST%%:*}"; OUT="${REST#*:}"
  URL=$(curl -sL "https://api.github.com/repos/$R/releases/latest" | python3 -I -c "
import json,sys,fnmatch
d=json.load(sys.stdin)
for a in d.get('assets',[]):
    if fnmatch.fnmatch(a['name'],'$PAT'): print(a['browser_download_url']); break" 2>/dev/null | head -1)
  if [ -n "$URL" ]; then curl -sL -o "$OUT" "$URL" && log "$OUT $(stat -c%s $OUT) <- $URL"; else log "FAIL resolve $R"; fi
done

# 7-Zip (direct, try newest first)
for V in 7z2501-x64.exe 7z2409-x64.exe 7z2408-x64.exe; do
  curl -sL -o 7zip_setup.exe "https://www.7-zip.org/a/$V" && [ $(stat -c%s 7zip_setup.exe 2>/dev/null || echo 0) -gt 500000 ] && log "7zip $(stat -c%s 7zip_setup.exe) <- $V" && break
done

# VLC (last/win64 dir scrape)
VF=$(curl -sL "https://download.videolan.org/pub/videolan/vlc/last/win64/" | grep -oE 'vlc-[0-9.]+-win64\.exe' | head -1)
[ -n "$VF" ] && curl -sL -o vlc_setup.exe "https://download.videolan.org/pub/videolan/vlc/last/win64/$VF" && log "vlc $(stat -c%s vlc_setup.exe) <- $VF"

# WinRAR (rarlab official pattern)
for V in 712 711 710; do
  curl -sL -o winrar_setup.exe "https://www.rarlab.com/rar/winrar-x64-$V.exe" && [ $(stat -c%s winrar_setup.exe 2>/dev/null || echo 0) -gt 2000000 ] && log "winrar $(stat -c%s winrar_setup.exe) <- $V" && break
done

# IDM (tonec CDN pattern)
for V in idman642build35.exe idman642build3.exe idman641build22.exe; do
  curl -sL -o idm_setup.exe "https://download.internetdownloadmanager.com/$V" && [ $(stat -c%s idm_setup.exe 2>/dev/null || echo 0) -gt 2000000 ] && log "idm $(stat -c%s idm_setup.exe) <- $V" && break
done
log "ALL DONE"; ls -la "$D" | tail -9
