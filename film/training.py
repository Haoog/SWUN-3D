"""Mesh instances for the south-pitch passing drills."""
from itertools import combinations
from pathlib import Path

import numpy as np

# group, slot, runner mesh, kit colourway, uniform scale
PLAYERS = (
    (0, 0, 13, 0, 1.025),
    (0, 1, 15, 1, 1.005),
    (0, 2, 12, 0, .985),
    (0, 3, 14, 1, .955),
    (1, 0, 15, 1, 1.005),
    (1, 1, 13, 0, .975),
    (1, 2, 12, 0, 1.015),
)
SKIN = {12: (217, 166, 133), 13: (191, 139, 105),
        14: (161, 110, 80), 15: (224, 177, 150)}
TOP = {12: (32, 72, 90), 13: (181, 76, 64),
       14: (217, 184, 86), 15: (108, 115, 125)}
KITS = (
    ((204, 68, 52), (240, 166, 111), (158, 46, 42)),
    ((69, 150, 221), (177, 218, 234), (41, 110, 182)),
)


def _jersey(pos, original, tags, mesh, kit):
    colors = original.copy()
    main, trim, dark = KITS[kit]
    skin = (original == SKIN[mesh]).all(axis=1)
    sleeves = np.isin(tags, (10, 12))
    cloth = ((tags == 2) | sleeves) & ~skin
    base = (original == TOP[mesh]).all(axis=1)
    lighter = original.sum(axis=1) > sum(TOP[mesh])
    colors[cloth & base] = main
    colors[cloth & ~base & lighter] = trim
    colors[cloth & ~base & ~lighter] = dark

    # Give the singlets a fitted short sleeve along an existing seam.
    if mesh in (12, 14):
        sleeve_top = sleeves & (pos[:, :, 2].min(axis=1) > 1.235)
        colors[sleeve_top] = main
    cuff = np.isin(tags, (5, 8)) & ~skin & (original != (237, 230, 216)).any(axis=1)
    colors[cuff] = trim
    return colors


def _ball():
    """Truncated icosahedron panels, rounded onto a 22 cm sphere."""
    phi = (1 + np.sqrt(5)) / 2
    ico = np.array([
        p for a in (-1, 1) for b in (-phi, phi)
        for p in ((0, a, b), (b, 0, a), (a, b, 0))
    ])
    adjacent = np.isclose(np.linalg.norm(ico[:, None]-ico[None, :], axis=2), 2)
    t = (2*ico[:, None]+ico[None, :])/3

    def order(points):
        center = points.mean(axis=0)
        normal = center/np.linalg.norm(center)
        right = points[0]-center
        up = np.cross(normal, right)
        azimuth = np.arctan2((points-center) @ up/np.linalg.norm(up),
                             (points-center) @ right/np.linalg.norm(right))
        return points[np.argsort(azimuth)]

    panels = [(order(t[i, adjacent[i]]), (31, 38, 46)) for i in range(12)]
    for i, j, k in combinations(range(12), 3):
        if adjacent[i, j] and adjacent[j, k] and adjacent[k, i]:
            rgb = (241, 238, 222) if (i+j+k) % 3 else (226, 227, 219)
            panels.append((order(t[[i, j, j, k, k, i], [j, i, k, j, i, k]]), rgb))

    tris, colors = [], []
    for ring, rgb in panels:
        center = ring.mean(axis=0)
        for a, b in zip(ring, np.roll(ring, -1, axis=0)):
            ab, ac, bc = (a+b)/2, (a+center)/2, (b+center)/2
            tris.extend(((a, ab, ac), (ab, b, bc), (ac, bc, center), (ab, bc, ac)))
            colors.extend([rgb]*4)
    verts = np.asarray(tris)
    normals = verts/np.linalg.norm(verts, axis=2, keepdims=True)
    return .110*normals, np.asarray(colors, dtype='u1'), normals


def build(append, out):
    """Append only families 15/16; the packer owns all output files."""
    from pack import as_buffer, figure

    cache = Path(out)/'people.npz'
    if not cache.is_file():
        cache = Path(__file__).resolve().parents[1]/'work'/'film'/'people.npz'
    groups = {}
    with np.load(cache) as data:
        for group, slot, mesh, kit, scale in PLAYERS:
            key = (mesh, kit)
            if key not in groups:
                pos, rgb, tags = (data[f'{k}{mesh}'] for k in 'pcj')
                colors = _jersey(pos, rgb, tags, mesh, kit)
                vertices = as_buffer(pos, colors, np.full(len(pos), figure), tags)
                groups[key] = (vertices, [], [])
            _, transforms, attrs = groups[key]
            transforms.append((0., 0., .105, 0., scale, scale, scale))
            attrs.append((group, slot, 0., 0.))
    for (mesh, kit), (vertices, transforms, attrs) in groups.items():
        append(f'南场传球_球员_{mesh}_{kit}', vertices, transforms, 15, attrs)

    pos, colors, normals = _ball()
    ball = as_buffer(pos, colors, np.full(len(pos), figure), normals=normals)
    append('南场传球_足球', ball, [(0., 0., .215, 0., 1., 1., 1.)]*2, 16,
           [(group, 0., 0., 0.) for group in (0, 1)])
