"""Auxiliary structures in the gaps of the north sports precinct.

Only the surveyed rectangular tensile-membrane pavilion remains: satellite
shows no 39.3 x 26.5 m flat-roof hall between the blue hall and the L hall.
Geometry is emitted in local coordinates centred on (0, 0) and stays inside
the width/depth of its SPEC. Pure python: only math.
"""

from math import pi, sin


PREFIX = "北区乒乓球场 · "

SPECS = [
    {"name": PREFIX + "膜结构亭", "center": (-16.0, 356.5), "angle": -0.68,
     "width": 21.0, "depth": 13.0, "floors": 1},
]

CANOPY = "#F0F2EE"
CANOPY_EDGE = "#D5DADC"
POST = "#D5DADC"
PAD = "#B9B7AC"

CANOPY_GROUPS = ("膜结构篷面", "立柱与基座")


def spec(name):
    for item in SPECS:
        if item["name"] == name:
            return item
    raise KeyError(name)


def _rect(g, x0, x1, y0, y1, base, top, color):
    g.box(((x0 + x1) / 2, (y0 + y1) / 2, (base + top) / 2),
          (x1 - x0, y1 - y0, top - base), color)


def _canopy(g, item):
    hx, hy = item["width"] / 2, item["depth"] / 2
    nx, ny = 18, 4
    eave, valley, peak = 4.0, 4.3, 5.6

    def surface_z(x, y):
        u = (x / hx + 1.0) * 0.5
        crown = valley + (peak - valley) * abs(sin(3.0 * pi * u))
        arch = 1.0 - (y / hy) ** 2
        return eave + (crown - eave) * arch

    g.group("立柱与基座")
    _rect(g, -hx + 0.6, hx - 0.6, -hy + 0.6, hy - 0.6, -0.02, 0.09, PAD)
    post_x, post_y = hx - 0.55, hy - 0.45
    posts = ((-post_x, -post_y), (-post_x, post_y), (post_x, -post_y),
             (post_x, post_y), (0.0, -post_y), (0.0, post_y))
    for px, py in posts:
        top = surface_z(px, py) - 0.07
        g.cyl((px, py, 0.09 + (top - 0.09) / 2), 0.09, top - 0.09, POST, n=12)
        g.cyl((px, py, 0.12), 0.18, 0.08, "#C7CBC8", n=12)

    g.group("膜结构篷面")
    stride = ny + 1
    grid = []
    for i in range(nx + 1):
        x = -hx + item["width"] * i / nx
        for j in range(ny + 1):
            y = -hy + item["depth"] * j / ny
            grid.append((x, y, surface_z(x, y)))
    count = len(grid)
    shell = grid + [(x, y, z - 0.075) for x, y, z in grid]
    faces = []
    for i in range(nx):
        for j in range(ny):
            a, b = i * stride + j, (i + 1) * stride + j
            faces.append((a, b, b + 1, a + 1))
            faces.append((a + count + 1, b + count + 1, b + count, a + count))
    for i in range(nx):
        a, b = i * stride, (i + 1) * stride
        faces.append((a, a + count, b + count, b))
        a, b = i * stride + ny, (i + 1) * stride + ny
        faces.append((a, b, b + count, a + count))
    for j in range(ny):
        a, b = j, j + 1
        faces.append((a, b, b + count, a + count))
        a, b = nx * stride + j, nx * stride + j + 1
        faces.append((a, a + count, b + count, b))
    g.mesh(shell, faces, CANOPY)
    for j in (0, ny):
        for i in range(nx):
            a = grid[i * stride + j]
            b = grid[(i + 1) * stride + j]
            g.beam(a, b, 0.035, CANOPY_EDGE, n=6)
    for i in range(nx + 1):
        x = -hx + item["width"] * i / nx
        for side in (-1, 1):
            y_edge = side * hy
            g.beam((x, y_edge, eave - 0.08), (x, y_edge * 0.72, surface_z(x, y_edge * 0.72) - 0.08),
                   0.022, CANOPY_EDGE, n=5)


def build(g, name):
    item = spec(name)
    _canopy(g, item)
