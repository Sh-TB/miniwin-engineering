#!/bin/bash
# SWEEP-125: corpus campaign batch runner.
# Runs each app through plugin_run.sh, logs verdicts, converts the last
# frame to evidence/corpus/<app>.png. Sequential; ~6.2 min per app.
set -u
cd "$(dirname "$0")/.."
LOG=/tmp/corpus_last_run.log
: > "$LOG"
for APP in "$@"; do
  echo "=== RUN $APP $(date +%H:%M:%S)" | tee -a "$LOG"
  timeout 380 bash scripts/plugin_run.sh "$APP" 2>&1 \
    | grep -a "VERDICT" | head -1 | cut -c1-120 | tee -a "$LOG"
  LAST=$(ls -1 "miniwin-results/$APP.exe/screenshots/"frame_0*.bmp 2>/dev/null \
         | tail -1)
  if [ -n "$LAST" ]; then
    python3 -I -c "
from PIL import Image
im = Image.open('$LAST').convert('RGB')
im.thumbnail((800, 800))
im.save('evidence/corpus/$APP.png')
print('PNG evidence/corpus/$APP.png <- $LAST')"
  else
    echo "NOFRAMES $APP" | tee -a "$LOG"
  fi
done
echo "=== BATCH DONE"
