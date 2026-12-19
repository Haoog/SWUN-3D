"""Fetch only the instrument recordings used by the score, from pinned CC0 sources."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import time
from urllib.parse import quote
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
BANK = HERE.parent / "work" / "score" / "samples"
REPOS = {
    "vcsl": ("sgossner/VCSL", "c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e"),
    "vsco": ("sgossner/VSCO-2-CE", "440300901dfe9275fd84e0b7763af1f8443ae62e"),
}
# File names in these libraries generally number middle C as C3. The sampler
# verifies each pitched recording against the named root by measuring it.
PITCHED = {
    "piano": ("vcsl", "Grand Piano, Kawai/Sustains/", r"_([A-G]#?-?\d)_v([123])_rr1_Player", 32, 90),
    "zither": ("vcsl", "Dan Tranh/Normal/", r"^([A-Ga-g]#?\d)_(mf|f)_1", 47, 83),
    "violin": ("vsco", "Violin Section/susVib/", r"_([A-G]#?\d)_v([12])$", 55, 87),
    "viola": ("vsco", "Viola Section/susvib/", r"_([A-G]#?\d)_v([12])_1$", 48, 84),
    "cello": ("vsco", "Cello Section/susvib/", r"_([A-G]#?\d)_v([13])_1$", 36, 76),
    "spiccato": ("vsco", "Cello Section/spic/", r"_([A-G]#?\d)_v([12])_RR[12]$", 36, 69),
    "bass": ("vsco", "Solo Contrabass/SusNV/", r"_([A-G]#?\d)_v([13])_rr1$", 27, 53),
}
DRUMS = {
    "kick": ("Bass Drum 1/", r"hit_v[235]_rr[12]"),
    "hat": ("Hi-Hat Cymbal/", r"HitC_v[12]_rr[12]"),
    "snare": ("Snare Drum, Modern 1/", r"HitSN_v[35]_rr[12]"),
    "tom": ("Tom 1/Mallet/", r"HitM_v[23]_rr[12]"),
    "swell": ("Suspended Cymbal 1/", r"cresc_(1\.5|2|4)s"),
    "cymbal": ("Suspended Cymbal 1/", r"hit_(mp1|pp1)\.wav"),
}


def midi(note):
    match = re.fullmatch(r"([A-Ga-g])([#b]?)(-?\d+)", note)
    name, accidental, octave = match.groups()
    return 12 * (int(octave) + 1) + dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)[name.upper()] + {"": 0, "#": 1, "b": -1}[accidental]


def read_url(url):
    for attempt in range(4):
        try:
            with urlopen(Request(url, headers={"User-Agent": "local-score-sampler"}), timeout=40) as response:
                return response.read()
        except OSError:
            if attempt == 3:
                raise
            time.sleep(0.75 * 2**attempt)


def catalog():
    assets = []
    for key, (repository, revision) in REPOS.items():
        url = f"https://api.github.com/repos/{repository}/git/trees/{revision}?recursive=1"
        tree = json.loads(read_url(url))
        assert not tree["truncated"], repository
        for item in tree["tree"]:
            path = item["path"]
            if path == "LICENSE":
                assets.append(dict(source=key, path=path, blob=item["sha"], instrument="license"))
            if not path.endswith(".wav"):
                continue
            stem = Path(path).stem
            for inst, (repo, folder, pattern, lo, hi) in PITCHED.items():
                if repo != key or folder not in path:
                    continue
                match = re.search(pattern, stem)
                if match:
                    label, layer = match.groups()
                    root = midi(label) + 12
                    if lo <= root <= hi:
                        assets.append(dict(source=key, path=path, blob=item["sha"], instrument=inst,
                                           label=label, layer={"mf": 1, "f": 2}.get(layer, int(layer) if layer.isdigit() else 0)))
            if key == "vcsl":
                for inst, (folder, pattern) in DRUMS.items():
                    if folder in path and re.search(pattern, Path(path).name):
                        assets.append(dict(source=key, path=path, blob=item["sha"], instrument=inst))
    return assets


def fetch(asset):
    key, path, inst = asset["source"], asset["path"], asset["instrument"]
    dest = BANK / inst / (f"{key}.txt" if inst == "license" else Path(path).name)
    repository, revision = REPOS[key]
    if dest.is_file():
        data = dest.read_bytes()
    else:
        data = read_url(f"https://raw.githubusercontent.com/{repository}/{revision}/{quote(path)}")
    header = f"blob {len(data)}\0".encode()
    if hashlib.sha1(header + data).hexdigest() != asset["blob"]:
        raise RuntimeError(f"Git blob checksum mismatch for {path}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.is_file():
        temporary = dest.with_suffix(".part")
        temporary.write_bytes(data)
        temporary.replace(dest)
    return {**asset, "file": dest.relative_to(BANK).as_posix()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh-catalog", action="store_true", help="Rebuild the manifest from the pinned upstream trees.")
    args = parser.parse_args()
    manifest = HERE / "sample_manifest.json"
    assets = catalog() if args.refresh_catalog or not manifest.is_file() else json.loads(manifest.read_text())
    with ThreadPoolExecutor(max_workers=10) as workers:
        inventory = list(workers.map(fetch, assets))
    if args.refresh_catalog or not manifest.exists():
        manifest.write_text(json.dumps(inventory, ensure_ascii=False, indent=2) + "\n")
    print(f"Verified {len(inventory)} source files in {BANK}")


if __name__ == "__main__":
    main()
