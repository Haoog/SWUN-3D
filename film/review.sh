#!/bin/bash
set -eu -o pipefail
cd "$(dirname "$0")/.."
name=$1
width=${2:-720}
spp=${3:-2}
height=$((width*9/16))
shift 3
dest="work/film/$name"
mkdir -p "$dest"
.tools/env/bin/python film/flight.py --outfile "$dest/probe.bin" --samples "$spp" "$@"
PREVIEW=${PREVIEW:-1} work/film/render work/film "$width" "$height" "$spp" "$dest/probe.bin" 2>"$dest/probe.log" | .tools/ffmpeg -loglevel error -y -f rawvideo -pixel_format rgba -video_size "${width}x${height}" -framerate 1 -i pipe:0 -vf "format=yuvj444p" -q:v 2 -start_number 0 "$dest/%04d.jpg"
.tools/ffmpeg -loglevel error -y -framerate 1 -i "$dest/%04d.jpg" -vf "scale=336:190,tile=4x5:padding=2" -q:v 3 -start_number 0 "$dest/contact%02d.jpg"
tail -4 "$dest/probe.log"
