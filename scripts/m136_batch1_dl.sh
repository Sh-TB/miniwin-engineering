#!/bin/bash
# M136 batch-1 download: ten apps (001-010) into artifacts/pilot100/dl/
# Records sha256 per success; failures marked BLOCKED_<name>.reason
REPO=/home/z/my-project/workspace/miniwin-engineering
DL=$REPO/artifacts/pilot100/dl
mkdir -p "$DL"
cd "$DL" || exit 1
dl() { # name url
  local n="$1" u="$2" f
  f=$(basename "$u" | tr ' ' '_')
  curl -L -sS -m 90 -o "$f" "$u" 2>/tmp/dlerr_$n.log
  local rc=$?
  if [ $rc -eq 0 ] && [ -s "$f" ] && file "$f" | grep -qiE "exe|zip|PE32|MS Windows| Zip "; then
    echo "OK $n $(sha256sum "$f" | cut -c1-16) $f $(stat -c%s "$f")B"
  else
    rm -f "$f"; echo "BLOCKED $n curl_rc=$rc $(head -c 60 /tmp/dlerr_$n.log 2>/dev/null | tr -d '\n')"
  fi
}
dl 7zip        "https://www.7-zip.org/a/7z2409-x64.exe"
dl peazip      "https://github.com/peazip/PeaZip/releases/download/10.1.0/peazip_portable-10.1.0.WINDOWS.x64.zip"
dl freecommander "https://freecommander.com/downloads/FreeCommanderXE-64-public_portable.zip"
dl totalcmd    "https://totalcommander.ch/win/tcmd1110x64.exe"
dl doublecmd   "https://github.com/doublecmd/doublecmd/releases/download/v1.1.30/doublecmd-1.1.30.x86_64-win64.zip"
dl windirstat  "https://github.com/windirstat/windirstat/releases/download/release/v1.1.3/windirstat1_1_3_setup.exe"
dl wiztree     "https://diskanalyzer.com/download/wiztree_4_19_setup.exe"
dl freefilesync "https://www.freefilesync.org/download/FreeFileSync_14.1_Windows_Setup.exe"
# WinRAR + Everything already present — verify only:
for p in "$REPO/artifacts/portable/dl/WinRAR712.exe" "$REPO/artifacts/portable/dl/everything64.exe"; do
  [ -f "$p" ] && echo "HAVE $(sha256sum "$p" | cut -c1-16) $(basename "$p")"
done
echo BATCH1_DL_DONE
