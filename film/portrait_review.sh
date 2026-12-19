#!/bin/bash
set -eu -o pipefail
cd "$(dirname "$0")/.."
name=$1;times=$2
spp=${3:-2}; width=${4:-324}
height=$((width*16/9))
dest="work/portrait/$name"
mkdir -p "$dest"
.tools/env/bin/python film/portrait.py --outfile "$dest/cam.bin" --times "$times" --spp "$spp"
PREVIEW=${PREVIEW:-1} work/film/render work/film "$width" "$height" "$spp" "$dest/cam.bin" 2>"$dest/probe.log" | .tools/ffmpeg -y -loglevel error -f rawvideo -pixel_format rgba -video_size "${width}x${height}" -framerate 1 -i pipe:0 -vf "format=yuvj444p" -q:v 2 -start_number 0 "$dest/%04d.jpg"
.tools/ffmpeg -y -loglevel error -framerate 1 -i "$dest/%04d.jpg" -vf "scale=180:320,tile=6x3:padding=2" -q:v 3 -start_number 0 "$dest/contact%02d.jpg"
tail -3 "$dest/probe.log"
