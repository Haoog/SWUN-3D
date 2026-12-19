#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p work/atlas
xcrun clang++ -std=c++17 -O3 atlas/sky-dome.cpp -o work/atlas/dome
work/atlas/dome | .tools/ffmpeg -y -nostdin -hide_banner -loglevel error -f rawvideo -pix_fmt rgb24 -video_size 2048x2048 -i pipe:0 -filter_threads 2 -vf format=yuvj444p -q:v 2 -frames:v 1 work/atlas/sky.jpg
