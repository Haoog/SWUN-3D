#!/bin/bash
# Lossless stems for re-editing. The .blend also packs its full mix.
set -euo pipefail
cd "$(dirname "$0")/.."
output_dir=$(.tools/env/bin/python -B film/edition.py output)
qa_dir=$(.tools/env/bin/python -B film/edition.py qa)
mkdir -p "$output_dir/音轨" "$qa_dir"
exportStem(){
  src="work/$1/$2.wav"; dst="$output_dir/音轨/$3.flac"
  tmp="$qa_dir/$3.flac"
  .tools/ffmpeg -nostdin -y -loglevel error -i "$src" -c:a flac -compression_level 8 -metadata title="$3" -metadata album="${5:-循光归来}" "$tmp"
  .tools/env/bin/python - "$src" "$tmp" "$4" <<'PY'
import numpy as np, soundfile as sf,sys
r,s,n=sys.argv[1:]
with sf.SoundFile(r) as a,sf.SoundFile(s) as b:
    assert a.frames==b.frames==int(n)*48000 and a.channels==b.channels==2
    assert a.subtype==b.subtype=='PCM_24' and a.samplerate==b.samplerate==48000
    for x in a.blocks(65536,dtype='int32'):
        assert np.array_equal(x,b.read(len(x),dtype='int32'))
print(s,'checked',n,'s')
PY
  mv "$tmp" "$dst"
}
if [[ "${1:-all}" != short ]];then
 exportStem score mix 01-循光归来 180
 exportStem score music 02-纯音乐 180
 exportStem score environment 03-校园环境声 180
fi
exportStem short-score mix 04-竖屏混音 90
exportStem short-score music 05-竖屏纯音乐 90
exportStem short-score environment 06-竖屏校园环境声 90
if [[ "${1:-all}" == all && -f work/v3/score/mix.wav ]]; then
 exportStem v3/score mix 07-沿路看民大 90 沿路看民大
 exportStem v3/score music 08-沿路看民大-纯音乐 90 沿路看民大
 exportStem v3/score environment 09-沿路看民大-环境声 90 沿路看民大
fi
