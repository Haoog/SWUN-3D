#!/bin/bash
# Transcode the 4K master directly so the guide and movie stay frame-accurate.
set -euo pipefail
cd "$(dirname "$0")/.."
output_dir=$(.tools/env/bin/python -B film/edition.py output)
qa_dir=$(.tools/env/bin/python -B film/edition.py qa)
input=${1:-$output_dir/循光归来-4K.mp4}
target=${2:-$qa_dir/mobile-web.mp4}
mkdir -p "$(dirname "$target")" "$qa_dir"
.tools/ffmpeg -nostdin -loglevel error -stats_period 10 -progress "$qa_dir/downsample.log" -y -threads 3 -i "$input" \
 -map 0:v:0 -map 0:a:0 -map_metadata 0 -map_chapters 0 -filter_threads 2 \
 -vf "scale=1920:1080:flags=lanczos+accurate_rnd:in_color_matrix=bt709:out_color_matrix=bt709:in_range=tv:out_range=tv,format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv" \
 -c:v libx264 -threads 5 -preset medium -crf 18.5 -profile:v high -g 120 -fps_mode passthrough \
 -x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709:aq-mode=3:aq-strength=0.86:keyint=120 \
 -bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0 \
 -tag:v avc1 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -movflags +faststart -c:a copy -video_track_timescale 60000 "$target"
.tools/env/bin/python film/inspect_movie.py "$target" --hz 60 --seconds 180 --width 1920 --height 1080 --report "$qa_dir/web-film.json"
