#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p work/film
xcrun clang++ -fobjc-arc -std=c++17 -O3 -framework Foundation -framework Metal film/metal.mm -o work/film/render
