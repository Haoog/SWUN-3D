"""Pack the roaming atlas's cars and surveyed route coordinates from local files.

Run from any directory with .tools/env/bin/python -B atlas/traffic-data.py.
The only output is work/traffic-web/traffic.json. The atlas embeds it as
atlas.traffic. The browser needs no files or Python after the page is bundled.
"""

import base64
import gzip
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "work/traffic-web/traffic.json"
AXLE = 1.34
WHEEL_Y = .799
WHEEL_RADIUS = .322
TAU = 2. * np.pi


def encode(array, dtype):
    return base64.b64encode(np.asarray(array, dtype=dtype).tobytes()).decode("ascii")


def decode_mesh(record):
    points = np.frombuffer(base64.b64decode(record["p"]), "<f4").reshape(-1, 3, 3)
    colors = np.frombuffer(base64.b64decode(record["c"]), "u1").reshape(-1, 3)
    return points, colors


def linear(rgb):
    value = rgb / 255.
    colors = np.where(value < .04045, value / 12.92, ((value + .055) / 1.055)**2.4)
    return np.rint(colors * 65535.).astype(np.uint16)


def pack_mesh(points, colors=None, lit=True):
    """Weld equal position, normal and tint tuples, then quantize to 0.1 mm."""
    columns = [np.rint(points.reshape(-1, 3) * 10000.).astype(np.int16)]
    if lit:
        normal = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
        length = np.linalg.norm(normal, axis=1)
        normal /= np.maximum(length[:, None], 1.e-12)
        columns.append(np.repeat(np.rint(127. * normal).astype(np.int16), 3, axis=0))
    if colors is not None:
        columns.append(np.repeat(linear(colors), 3, axis=0))
    vert, indices = np.unique(np.concatenate(columns, axis=1), axis=0, return_inverse=True)
    assert len(vert) < 65536 and len(vert) > 0
    record = {"p": encode(vert[:, :3], "<i2"), "i": encode(indices, "<u2")}
    if lit:
        record["n"] = encode(vert[:, 3:6], "i1")
    if colors is not None:
        record["c"] = encode(vert[:, -3:], "<u2")
    return record


def car_model(campus):
    points, colors = decode_mesh(next(mesh for mesh in campus["meshes"] if mesh["name"] == "小汽车_0"))
    # Preserve the outdoor model's nose (+X), body panels, lamps and mirror trim.
    # Separate one complete wheel at its hub for the four shared wheel instances.
    x, y, z = np.moveaxis(points, -1, 0)
    wheel = ((np.abs(y) > .681)
             & (np.hypot(np.abs(x) - AXLE, z - WHEEL_RADIUS) < .323)).all(axis=1)
    example_wheel = wheel & (x[:, 0] > 0.) & (y[:, 0] > 0.)
    paint = (colors == (232, 233, 226)).all(axis=1)
    lamps_front = (colors == (244, 242, 220)).all(axis=1)
    lamps_back = (colors == (207, 116, 104)).all(axis=1)
    lamps = lamps_front | lamps_back
    lamp_colors = np.where(lamps_front[lamps, None], [255, 215, 160], [236, 48, 24])
    other = ~(wheel | paint | lamps)
    return {
        "paint": pack_mesh(points[paint]),
        "trim": pack_mesh(points[other], colors[other]),
        "wheel": pack_mesh(points[example_wheel] - (AXLE, WHEEL_Y, WHEEL_RADIUS),
                           colors[example_wheel]),
        "lamps": pack_mesh(points[lamps], lamp_colors, lit=False),
    }


def smooth(u):
    t = np.clip(u, 0., 1.)
    return t * t * (3. - 2. * t)


def arterial_centre(x):
    # Start at the gate's median opening and turn back on the eastern
    # continuation. The separate western asphalt strips do not join cleanly.
    xs = [559., 648., 905., 958.]
    ys = [-220., -220., -239., -251.]
    slopes = np.diff(ys) / np.diff(xs)
    result = np.interp(x, xs, ys)
    for i in range(1, len(xs) - 1):
        width = 9.
        local = x - xs[i]
        u = np.clip((local + width) / (2. * width), 0., 1.)
        blend = ys[i] + slopes[i - 1] * local + (slopes[i] - slopes[i - 1]) * width * (2. - u) * u**3
        result = np.where(np.abs(local) < width, blend, result)
    return result


def tunnel_centre(x):
    return np.full_like(x, 122.)


def arterial_height(x):
    pavement = .04212 + .000024 * np.searchsorted([648., 908.], x)
    transition = smooth((911.8 - x) / 4.6)
    return .0223 + transition * (pavement - .0223)


def tunnel_height(x):
    # The district road pairs abut two 2 m seams in the exported model.
    # The chassis bridges them (2.68 m wheelbase), with the grade interpolated
    # between the actual edges. The 468 m central slab is entirely below grade.
    return np.interp(x, [-275., -181., -179., 95., 563., 848., 850., 985.],
                     [.0244, .0244, .04, -7.1, -7.1, .04, .0244, .0244])


def turn(centre, x, entering, departing, direction):
    # A half turn, with eased steering entering and leaving the constant-radius
    # portion. All four endpoints share the tangent of the adjacent road.
    t = np.linspace(0., 1., 321)
    ramp = .14
    theta = np.pi / (1. - ramp) * np.select(
        [t < ramp, t > 1. - ramp],
        [t*t / (2. * ramp), 1. - ramp - (1. - t)**2 / (2. * ramp)],
        default=t - ramp / 2.)
    dx = np.r_[0., np.cumsum(np.cos(theta[1:]) + np.cos(theta[:-1]))]
    dy = np.r_[0., np.cumsum(np.sin(theta[1:]) + np.sin(theta[:-1]))]
    dx[-1] = 0.
    mid, left, right = centre(np.array([x, x - .04, x + .04]))
    heading = np.arctan2(right - left, .08)
    cs, sn = np.cos(heading), np.sin(heading)
    dx *= direction * cs * abs(departing - entering) / dy[-1]
    dy = cs * (entering + (departing - entering) * dy / dy[-1])
    return np.column_stack((x + cs * dx - sn * dy, mid + sn * dx + cs * dy))


def line(centre, start, stop, offset):
    x = np.linspace(start[0], stop[0], int(abs(stop[0] - start[0]) / .17) + 1)
    y = centre(x) + offset
    y[0], y[-1] = start[1], stop[1]
    return np.column_stack((x, y))


def simplify(track):
    """Keep only waypoints needed for a bounded linear interpolation error."""
    tolerances = np.array([.026, .021, .0025, .003, .0008, .0029, .026])
    keep = [0, len(track) - 1]
    spans = [(0, len(track) - 1)]
    while spans:
        a, b = spans.pop()
        if b - a < 2:
            continue
        goal = track[a + 1:b]
        interval = (goal[:, 0] - track[a, 0]) / (track[b, 0] - track[a, 0])
        guess = track[a, 1:] + interval[:, None] * (track[b, 1:] - track[a, 1:])
        errors = np.max(np.abs(goal[:, 1:] - guess) / tolerances, axis=1)
        worst = int(np.argmax(errors))
        if errors[worst] > 1.:
            i = a + worst + 1
            keep.append(i)
            spans.extend(((a, i), (i, b)))
    precision = np.array([10000, 1000, 1000, 10000, 10000, 100000, 100000, 1000])
    return (np.rint(track[sorted(keep)] * precision) / precision).tolist()


def drive(centre, floor, west, east, lower_lane, upper_lane, cruise):
    east_turn = turn(centre, east, lower_lane, upper_lane, 1)
    west_turn = turn(centre, west, upper_lane, lower_lane, -1)
    eastbound = line(centre, west_turn[-1], east_turn[0], lower_lane)
    westbound = line(centre, east_turn[-1], west_turn[0], upper_lane)
    path = np.concatenate((eastbound, east_turn[1:], westbound[1:], west_turn[1:]))
    path[-1] = path[0]
    # Resample all joins uniformly in plan arclength to estimate a shared
    # tangent. The periodic neighbours give the same heading at lap closure.
    plan_distance = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    station = np.linspace(0., plan_distance[-1], int(plan_distance[-1] / .17) + 1)
    x, y = (np.interp(station, plan_distance, coord) for coord in path.T)
    heading = np.unwrap(np.arctan2(
        np.roll(y[:-1], -1) - np.roll(y[:-1], 1),
        np.roll(x[:-1], -1) - np.roll(x[:-1], 1),
    ))
    heading = np.r_[heading, heading[0] + TAU * np.rint((heading[-1] - heading[0]) / TAU)]
    floor_z = floor(x)
    distance = np.r_[0., np.cumsum(np.linalg.norm(np.diff(np.column_stack((x, y, floor_z)), axis=0), axis=1))]

    wheel_x = np.cos(heading) * AXLE
    front, rear = floor(x + wheel_x), floor(x - wheel_x)
    pitch = np.arctan2(front - rear, AXLE * 2.)
    bottom = (front + rear) / 2. + WHEEL_RADIUS * (1. - np.cos(pitch)) + .012

    curvature = np.abs(np.gradient(heading, distance))
    speed2 = np.minimum(cruise**2, 2.05 / np.maximum(.00001, curvature))
    # Apply the same acceleration and braking envelope across the loop seam.
    periodic = np.tile(speed2[:-1], 3)
    periods = np.concatenate([distance[:-1] + loop * distance[-1] for loop in range(3)])
    max_delta = periods * 2.8
    from_prev = np.minimum.accumulate(periodic - max_delta) + max_delta
    from_next = np.minimum.accumulate((periodic + max_delta)[::-1])[::-1] - max_delta
    n = len(distance) - 1
    speed = np.sqrt(np.minimum(from_prev, from_next)[n:2 * n])
    speed = np.r_[speed, speed[0]]
    time = np.r_[0., np.cumsum(np.diff(distance) * (1. / speed[1:] + 1. / speed[:-1]) / 2.)]
    return simplify(np.column_stack((time, x, y, bottom, floor_z, pitch, heading, distance)))


def route_data():
    return [
        {
            "id": "dajian",
            "x": [580., 900.],
            "path": drive(arterial_centre, arterial_height, 594., 927., -8.15, 8.15, 10.6),
            "cars": [[.037, "#6b94ae"], [.282, "#b3a18c"], [.533, "#934e46"],
                     [.779, "#687886"]],
        },
        {
            "id": "minda",
            "x": [-176., 845.],
            "path": drive(tunnel_centre, tunnel_height, -187., 856., -9.8, 5.5, 10.4),
            "cars": [[.137, "#b9a994"], [.351, "#dce0d8"], [.613, "#4c7293"], [.845, "#75848c"]],
        },
    ]


def main():
    with gzip.open(ROOT / "work/scene.gz", "rt", encoding="utf-8") as source:
        campus = json.load(source)
    payload = {"version": 1, "model": car_model(campus), "routes": route_data()}
    content = json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", dir=DESTINATION.parent, encoding="utf-8", delete=False) as output:
        temporary = Path(output.name)
        try:
            output.write(content)
            output.close()
            temporary.replace(DESTINATION)
        finally:
            temporary.unlink(missing_ok=True)
    print(f"{DESTINATION.relative_to(ROOT)}: {len(content):,} bytes")
    for route in payload["routes"]:
        time, *_, distance = route["path"][-1]
        print(f"{route['id']}: {len(route['cars'])} cars, {len(route['path'])} knots, "
              f"{distance:.1f} m in {time:.1f} s")


if __name__ == "__main__":
    main()
