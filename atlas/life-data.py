"""Pack the existing campus casts for the offline atlas. Run from any directory."""

import ast
import base64
import gzip
import json
from pathlib import Path
import sys

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
POSITION_SCALE = 10_000
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "film"), str(ROOT / "src")]
import lake
import swifts


def encode(values, dtype):
    return base64.b64encode(np.asarray(values, dtype=dtype).tobytes()).decode("ascii")


def unit(vectors):
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-12)


def pack(points, colors, joints, walker=False):
    """Weld coincident corners with the same color, normal and rig attachment."""
    quantized = np.rint(points * POSITION_SCALE)
    if not np.isfinite(quantized).all() or np.abs(quantized).max() > 32_767:
        raise ValueError("Life asset exceeds its signed 16-bit position range")
    points = quantized.astype(np.int32)
    raw_normal = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    keep = np.any(raw_normal, axis=1)
    points = points[keep].reshape(-1, 3)
    colors = np.repeat(colors[keep], 3, axis=0)
    joints = np.repeat(joints[keep], 3).reshape(-1, 1)
    face_normals = np.repeat(unit(raw_normal[keep]), 3, axis=0)

    # Similar to the figure normals in film/pack.py. Keep sharp seams and
    # average the facets on rounded cheeks, clothing and feathers.
    same_position, neighbors = np.unique(
        np.hstack((points, joints)), axis=0, return_inverse=True
    )
    neighbors = neighbors.ravel()
    normals = np.zeros((len(same_position), 3))
    np.add.at(normals, neighbors, face_normals)
    average = unit(normals)[neighbors]
    smooth = np.sum(average * face_normals, axis=1, keepdims=True) > 0.64
    corner_normals = unit(np.where(smooth, .18 * face_normals + .82 * average, face_normals))
    encoded_normals = np.rint(corner_normals * 127)

    corners, indices = np.unique(
        np.hstack((points, encoded_normals, colors, joints)).astype(np.int32),
        axis=0,
        return_inverse=True,
    )
    if len(corners) > 65_536:
        raise ValueError("Life asset exceeds its unsigned 16-bit index range")
    result = {
        "p": encode(corners[:, :3], "<i2"),
        "n": encode(corners[:, 3:6], "i1"),
        "c": encode(corners[:, 6:9], "u1"),
        "j": encode(corners[:, 9], "u1"),
        "i": encode(indices, "<u2"),
    }
    if walker:
        # Small shared wardrobe palette. The optional umbrella triangles
        # follow the body in the original J01–J14 cache.
        palette, swatches = np.unique(corners[:, 6:9], axis=0, return_inverse=True)
        if len(palette) <= 256:
            result["palette"] = encode(palette, "u1")
            result["c"] = encode(swatches, "u1")
        tags = joints.ravel()  # One tag per retained corner after repeat.
        dry = int(np.count_nonzero(tags < 13))
        if np.any(tags[:dry] >= 13) or np.any(tags[dry:] != 13):
            raise ValueError("The canopy must follow the body triangles")
        result["dry"] = dry
    return result


def walker_assets(people):
    source = ast.parse((ROOT / "src/students.py").read_text(encoding="utf-8"))
    rest_poses = next(ast.literal_eval(node.value) for node in source.body
                      if isinstance(node, ast.Assign) and any(
                          isinstance(name, ast.Name) and name.id == "_STILL" for name in node.targets))
    for variant, rest, carries_umbrella in ((8, 0, True), (9, 1, True), (10, 2, False), (11, 3, True)):
        j = people[f"j{variant}"]
        use = j <= (14 if carries_umbrella else 13)
        mesh = pack(people[f"p{variant}"][use], people[f"c{variant}"][use], j[use] - 1, walker=True)
        mesh["rest"] = rest_poses[rest]
        yield mesh


def lake_walk():
    # Export the real centreline including the wider western grass bank.
    path = np.asarray(lake.walk_centerline()) + [331, -46]
    # Sample the three ramp junctions at footstep scale; the flat reaches
    # use the mesh stations so the web path remains compact.
    points = []
    for p,q in zip(path,np.roll(path,-1,axis=0)):
        x,y=p
        pieces=1
        if (x>378 and abs(y+45.5)<5.6) or (y>3 and abs(x-328)<4.9) or (y<-99 and abs(x-323)<5.3):
            pieces=5
        points.extend(p+(q-p)*t/pieces for t in range(pieces))
    assert len(points)<=320, len(points)

    # Bake heights from the shipped walking surfaces, including the meeting
    # of the monument apron, red path and its sloping outer verge.
    with gzip.open(ROOT / "work/scene.gz", "rt", encoding="utf-8") as source:
        meshes = json.load(source)["meshes"]
    triangles = []
    for mesh in meshes:
        if not mesh["name"].startswith("梦云湖 · ") or not any(part in mesh["name"] for part in (
            "步道内缘石", "红灰环湖步道", "步道外缘石", "湖畔草地", "广场与连接步道", "灰色桥面与岸坡",
        )):
            continue
        xyz = np.frombuffer(base64.b64decode(mesh["p"]), dtype="<f4").reshape(-1, 3, 3)
        for x, y, z, angle, sx, sy, sz in mesh["t"]:
            c, s = np.cos(angle), np.sin(angle)
            basis = np.array([[sx * c, sx * s, 0], [-sy * s, sy * c, 0], [0, 0, sz]])
            triangles.append(xyz @ basis + [x, y, z])
    a, b, c = np.concatenate(triangles).transpose(1, 0, 2)
    u, v = b - a, c - a
    area = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    keep = area > 1e-8
    a, u, v, area = a[keep], u[keep], v[keep], area[keep]
    result = []
    for x, y in points:
        dx, dy = x - a[:, 0], y - a[:, 1]
        s = (dx * v[:, 1] - dy * v[:, 0]) / area
        t = (u[:, 0] * dy - u[:, 1] * dx) / area
        hits = (s >= -1e-7) & (t >= -1e-7) & (s + t <= 1 + 1e-7)
        heights = (a[:, 2] + s * u[:, 2] + t * v[:, 2])[hits]
        if not len(heights):
            raise ValueError(f"Missing lake walking surface at {x:.2f}, {y:.2f}")
        result.append([round(x, 4), round(y, 4), round(float(heights.max()), 4)])
    return result


def swift_mesh():
    def capture(_name, vertices, _transforms, _kind, _cues):
        nonlocal result
        points = vertices["pos"]
        lateral = points[:, :, 1]
        joints = np.zeros(len(points), dtype=np.uint8)
        # The shoulder is part of the film wing profile beginning at ±.022 m.
        joints[(lateral.min(axis=1) > .020) & (lateral.max(axis=1) > .048)] = 1
        joints[(lateral.max(axis=1) < -.020) & (lateral.min(axis=1) < -.048)] = 3
        joints[points[:, :, 0].min(axis=1) < -.18] = 5
        if np.bincount(joints, minlength=6).tolist() != [192, 40, 0, 40, 0, 4]:
            raise ValueError("The swift profile changed. Check its joint attachments.")
        result = pack(points, vertices["rgb"][:, 0], joints)

    result = None
    swifts.build(capture)
    return result


def main():
    with np.load(ROOT / "work/film/people.npz") as people:
        students = [
            pack(people[f"p{v}"], people[f"c{v}"], people[f"j{v}"] - 1)
            for v in range(12, 16)
        ]
        walkers = list(walker_assets(people))
    data = {"version": 1, "students": students, "swift": swift_mesh(), "walkers": walkers}
    if (ROOT / "work/scene.gz").is_file():
        data["lakeWalk"] = lake_walk()
    output = ROOT / "work/life/life.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="ascii")
    temporary.replace(output)
    print(f"{output.relative_to(ROOT)}: {output.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
