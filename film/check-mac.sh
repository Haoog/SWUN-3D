#!/bin/bash
# Apple media playback path. The null sink never opens the speakers.
set -euo pipefail
cd "$(dirname "$0")/.."
output_dir=$(.tools/env/bin/python -B film/edition.py output)
qa_dir=$(.tools/env/bin/python -B film/edition.py qa)
mkdir -p "$qa_dir"
if [ "$#" -eq 0 ]; then set -- 循光归来-4K 循光归来-竖屏 campus 沿路看民大; fi
for f in "$@"; do
  log="$qa_dir/VideoToolbox-$f.log"
  file="$output_dir/$f.mp4"
  frames=10800
  if [[ "$f" == *竖屏 || "$f" == 沿路看民大 ]]; then frames=5400;fi
  .tools/ffmpeg -nostdin -v error -xerror -progress "$log" -stats_period 5 -hwaccel videotoolbox -hwaccel_output_format videotoolbox_vld \
   -i "$file" -map 0:v:0 -map 0:a:0 -f null -
  tail -14 "$log" | grep -Fx "frame=$frames" >/dev/null
  tail -14 "$log" | grep -Fx 'drop_frames=0' >/dev/null
  tail -14 "$log" | grep -Fx 'dup_frames=0' >/dev/null
  tail -1 "$log" | grep -Fx 'progress=end' >/dev/null
  echo "$file · $frames frames"
done
