#!/bin/bash
set -eu -o pipefail
cd "$(dirname "$0")/.."
mkdir -p work/portrait
.tools/env/bin/python film/portrait.py |tee work/portrait/proximity.log
# Use the same actor blocking tests, with the portrait trace and view frustum.
sed -e 's@work/film/clearance.bin@work/portrait/poses.bin@g' -e 's@(16.f/9)@(9.f/16)@g' film/checkmotion.cpp > work/portrait/blocking.cpp
xcrun clang++ -std=c++17 -O3 -I film work/portrait/blocking.cpp -o work/portrait/blocking
work/portrait/blocking |tee work/portrait/actors.log
