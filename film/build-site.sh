#!/bin/bash
# Prepare the scene, the movie input streams and the independent web version.
# Run from a fresh checkout or keep any manual edits away from work/.
set -euo pipefail
cd "$(dirname "$0")/.."
BL="${BLENDER:-.tools/Blender.app/Contents/MacOS/Blender}"
PY=.tools/env/bin/python
mkdir -p work/{atlas,film,verify,portrait}
unset SITE_OUT
bash film/skies.sh
"$BL" -t 3 --factory-startup -b --python-exit-code 1 -P src/build.py
"$PY" src/check_site.py
"$BL" -t 3 -b work/site.blend --python-exit-code 1 -P src/export.py
"$PY" tools/scene/patch_windcourt.py --check
"$BL" -t 3 --factory-startup -b --python-exit-code 1 -P src/rooms.py
"$BL" -t 3 --factory-startup -b --python-exit-code 1 -P film/motion_meshes.py
"$PY" film/pack.py
bash film/compile.sh
"$PY" film/atlas_route.py
"$PY" film/clearance.py
bash film/checkmotion.sh
bash film/portrait_check.sh
"$PY" atlas/life-data.py
"$PY" atlas/traffic-data.py
bash atlas/sky-dome.sh
node atlas/build.mjs --output work/atlas/index.html
npm --prefix atlas test
