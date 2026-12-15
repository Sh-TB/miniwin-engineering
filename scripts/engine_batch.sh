#!/bin/bash
# SWEEP-132: small-programs OUR-ENGINE batch — verdict + frame per app.
# Output CSV: app,verdict,frame
set -u
cd /home/z/my-project/workspace/miniwin-engineering
APPS="${1:-accessenum adexplorer64 autologon64 cacheset cpustres64 desktops64 rammap64 tcpview64 winobj64 advancedrun appcrashview bulkfilechanger devmanview driverview dnsquerysniffer downtester produkey regscanner everything notepad2mod hxd usblogview whatinstartup sysexp}"
echo "app,verdict,frame" > /tmp/engine_batch.csv
for a in $APPS; do
  V=$(timeout 170 bash scripts/plugin_run.sh "$a" 2>&1 | grep -a "VERDICT" | head -1)
  F=$(find "miniwin-results/$a.exe" -name "frame_*.bmp" -o -name "messagebox_*.bmp" 2>/dev/null | sort | tail -1)
  echo "$a,${V:-NO_OUTPUT},${F##*/}" >> /tmp/engine_batch.csv
done
echo "ENGINE BATCH DONE"; cat /tmp/engine_batch.csv
