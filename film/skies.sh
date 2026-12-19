#!/bin/bash
# CC0 pure sky HDRIs from Poly Haven. No project data is sent.
set -eu
cd "$(dirname "$0")/.."
mkdir -p work/skies
function environment_map() {
  local id="$1" digest="$2" dest="work/skies/$1.hdr"
  if [ -f "$dest" ] && [ "$(md5 -q "$dest")" = "$digest" ]; then return; fi
  curl --connect-timeout 20 --max-time 240 --retry 2 -fsSL "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/4k/${id}_4k.hdr" -o "$dest.tmp"
  [ "$(md5 -q "$dest.tmp")" = "$digest" ] || { printf 'bad hash for %s\n' "$id"; exit 1; }
  mv "$dest.tmp" "$dest"
}
environment_map kloofendal_48d_partly_cloudy_puresky 816340c969d2e60d659051d13ac3c4dc
environment_map overcast_soil_puresky 8c05e24908d99a6c4c5c1a63d753df3f
environment_map wasteland_clouds_puresky cabbc907e709f4d7ec85934876acc37f
environment_map qwantani_dusk_1_puresky efb42f6bb2e82b59dcba13eab44500f1
