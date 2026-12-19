#!/bin/bash
set -eu -o pipefail
cd "$(dirname "$0")/.."
dst=work/walk
spp=${1:-6}
w=${2:-1024}
h=$((w*9/16))
mkdir -p "$dst"
.tools/env/bin/python film/walk.py --proof "$spp"
work/film/render work/film "$w" "$h" "$spp" "$dst/probe.bin" 2>"$dst/probe.log" | .tools/ffmpeg -nostdin -loglevel error -y -f rawvideo -pixel_format rgba -video_size "${w}x${h}" -framerate 1 -i pipe:0 -vf "format=yuvj444p" -q:v 2 -start_number 0 "$dst/%02d.jpg"
.tools/ffmpeg -nostdin -loglevel error -y -framerate 1 -i "$dst/%02d.jpg" -vf "scale=382:216,tile=3x6:padding=2" -q:v 2 -start_number 0 "$dst/contact%d.jpg"
.tools/env/bin/python film/walk.py > "$dst/check.log" || { cat "$dst/check.log"; exit 1; }
tail -3 "$dst/check.log"
