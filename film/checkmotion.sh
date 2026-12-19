#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
xcrun clang++ -std=c++17 -O3 film/checkmotion.cpp -o work/film/blocking
work/film/blocking > work/film/blocking.log
.tools/env/bin/python - <<'PY'
import json
names=json.load(open('work/film/names.json'))
for l in open('work/film/blocking.log'):
    if l.startswith('PROP'):l=l.rstrip()+'  '+names[int(l.split()[2])]+'\n'
    print(l,end='')
PY
