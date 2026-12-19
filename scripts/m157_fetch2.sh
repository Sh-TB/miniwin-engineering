#!/bin/bash
# M157 — fetch additional plugin artifacts (hash-pinned, same discipline as
# wine_batch.sh / fetch_guest.sh). Skips anything already on disk.
set -u
cd /home/z/my-project/workspace/miniwin-engineering || exit 1
APPS="${1:-qdir runasdate winlister whatinstartup specialfoldersview driverview installedcodec volumouse wirelessnetview servicewin dnsquerysniffer downtester regfileexport}"
for a in $APPS; do
  M="plugins/$a/plugin.tsv"
  [ -f "$M" ] || { echo "SKIP $a (no manifest)"; continue; }
  ART=$(awk -F'\t' '$1=="artifact"{print $2}' "$M")
  URL=$(awk -F'\t' '$1=="source_url"{print $2}' "$M")
  SHA=$(awk -F'\t' '$1=="source_sha256"{print $2}' "$M")
  UNP=$(awk -F'\t' '$1=="unpack"{print $2}' "$M")
  EX=$(awk -F'\t' '$1=="exe"{print $2}' "$M")
  [ -n "$URL" ] || { echo "SKIP $a (no url)"; continue; }
  if [ ! -f "$ART" ]; then
    mkdir -p "$(dirname "$ART")"
    curl -sL -m 120 -o "$ART" "$URL" 2>/dev/null
  fi
  [ -f "$ART" ] || { echo "FAIL $a (download)"; continue; }
  if [ -n "$SHA" ]; then
    H=$(sha256sum "$ART" | cut -d' ' -f1)
    [ "$H" != "$SHA" ] && { echo "SHA_FAIL $a have=$H"; continue; }
  fi
  if [ "$UNP" = "zip" ]; then
    D="artifacts/portable/unpacked/$a"; mkdir -p "$D"
    unzip -o -j -q "$ART" -d "$D" >/dev/null 2>&1
    [ -f "$D/$(basename "$EX")" ] && echo "OK $a -> $D/$(basename "$EX")" || echo "UNPACK_FAIL $a"
  else
    echo "OK $a -> $ART"
  fi
done
echo FETCH2_DONE
