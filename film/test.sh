#!/bin/bash
set -eu -o pipefail
cd "$(dirname "$0")/.."
n=${1:-1}
size=${2:-896}
name=${3:-test}
height=$((size * 9 / 16))
mkdir -p "work/film/$name"
.tools/env/bin/python film/testscene.py "$n"
work/film/render work/film "$size" "$height" "$n" work/film/test.bin 2>"work/film/$name/test.log" | .tools/ffmpeg -y -hide_banner -loglevel error -f rawvideo -pix_fmt rgba -video_size "${size}x${height}" -framerate 1 -i pipe:0 -compression_level 2 "work/film/$name/%02d.png"
cat "work/film/$name/test.log"
