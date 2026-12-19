"""Read the current Metal cast and resolve continuous native animation tracks.

All coordinates are metres. The Blender installer uses this file only at authoring
time. No evaluator, file reference or executable code is installed in the blend.
"""

from collections import defaultdict
from dataclasses import dataclass
import json
from math import tau
from pathlib import Path

import numpy as np


DURATION = 180.0
AXLE = 1.34
WHEEL_RADIUS = .322
GATE_LANES = (-8.20, 8.30)
LAKE_WILLOW_LIFT = (2.65, 1.28, 1.70, 0.0)
PACK = Path(__file__).resolve().parents[1] / "work" / "film"
VERTEX = np.dtype([("pos", "<f4", 3), ("tint", "u1", 4), ("normal", "i1", 4)])


@dataclass(frozen=True)
class CarCue:
    variant: int
    route: int
    lane: float
    phase: float
    direction: int


@dataclass(frozen=True)
class BirdCue:
    index: int
    size: float
    delay: float
    across: float
    lift: float
    sunset: bool

    @property
    def beat(self):
        return (114.43 if self.sunset else 29.42) + self.delay


@dataclass(frozen=True)
class Road:
    west: float
    east: float
    cruise_period: float
    west_turn: float
    east_turn: float
    west_transition: float
    east_transition: float

    @property
    def length(self):
        return self.east - self.west


ROADS = (
    Road(-233, 923, 90, -240, 926, 370, 226),
    Road(-179, 848, 90, -182, 853, 193, 193),
    Road(111, 808, 180, 106, 811, 100, 81),
    Road(260, 653, 180, 257, 652, 56, 47),
)


def read_cast():
    """Read the exact seed/order/geometry used by the current Metal build."""
    names = json.loads((PACK / "names.json").read_text(encoding="utf-8"))
    draws = np.fromfile(PACK / "d.bin", "<u4").reshape(-1, 4)
    records = np.fromfile(PACK / "i.bin", "<f4").reshape(-1, 20)
    vertices = None
    cars, birds = [], []
    if len(names) != len(draws):
        raise ValueError("Metal draw names and draw ranges disagree")
    for name, (first_vertex, vertex_count, first_actor, actor_count) in zip(names, draws):
        if name.startswith("车流小汽车_"):
            variant = int(name.split("_")[-1])
            rows = records[first_actor:first_actor + actor_count]
            if len(rows) != actor_count or np.any(rows[:, 3] != 12):
                raise ValueError(f"Wrong Metal instance family in {name}")
            cars.extend(CarCue(variant, int(r), float(l), float(p), int(d))
                        for r, l, p, d in rows[:, 16:20])
        elif name == "掠水飞鸟":
            rows = records[first_actor:first_actor + actor_count]
            if len(rows) != actor_count or np.any(rows[:, 3] != 14):
                raise ValueError("Wrong Metal instance family in swift cast")
            birds = [BirdCue(int(row[15]), float(row[12]), *map(float, row[16:19]),
                             bool(row[19])) for row in rows]
            with (PACK / "v.bin").open("rb") as handle:
                handle.seek(int(first_vertex) * VERTEX.itemsize)
                vertices = np.fromfile(handle, VERTEX, count=vertex_count)
            if len(vertices) != vertex_count or len(vertices) % 3:
                raise ValueError("Incomplete Metal swift geometry")
    if len(cars) != 80 or len(birds) != 13 or vertices is None:
        raise ValueError(f"Expected the campus Metal cast, got {len(cars)} cars and {len(birds)} birds")
    if not np.isfinite(vertices["pos"]).all():
        raise ValueError("Invalid Metal swift vertex positions")
    return cars, birds, vertices


def smooth(value):
    u = np.clip(value, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def _road_centre(route, x):
    if route != 0:
        return np.full_like(x, (0., 122., -117., 22.)[route], dtype=float)

    # The district mesh continues Dajian Road at either end of the film route.
    # The east approach joins the district asphalt west of the Metal endpoint.
    xp = np.array([-263., -223., -198., -77., 96., 377., 559., 648., 905., 958.])
    yp = np.array([-258., -244., -252., -228., -212., -209., -220., -220., -239., -251.])
    y = np.interp(x, xp, yp)
    slopes = np.diff(yp) / np.diff(xp)
    for i in range(1, len(xp) - 1):
        half_width = 12. if i <= 2 else 8.
        dx = x - xp[i]
        u = np.clip((dx + half_width) / (2. * half_width), 0., 1.)
        inside = np.abs(dx) < half_width
        # Integral of smoothstep. The tangent agrees with the straight road
        # at both ends, so a steering or yaw curve never has a hard corner.
        bend = u**3 - .5 * u**4
        y = np.where(inside, yp[i] + slopes[i - 1] * dx
                     + (slopes[i] - slopes[i - 1]) * 2. * half_width * bend, y)
    return y


def _surface(route, x):
    if route == 0:
        pavement = .042 + .000024 * np.clip(
            np.searchsorted([-198., -77., 96., 377., 559., 648., 908.], x), 0, 7)
        join = smooth((x + 226.) / 6.) * smooth((913. - x) / 8.)
        return .0223 + (pavement - .0223) * join
    if route == 1:
        # Keep the actual ramp elevations. The two 2m gaps in the source
        # model have adjacent pavement at the two edges of the wheelbase.
        return np.interp(x, [-285, -181, -179, 95, 563, 848, 850, 955],
                         [.0244, .0244, .04, -7.1, -7.1, .04, .0244, .0244])
    return np.full_like(x, .0426, dtype=float)


def _sample_line(a, b):
    return np.linspace(a, b, int(np.ceil(abs(b - a) / .12)) + 1)


def _turn(start_lane, end_lane, toward):
    """Half-turn with linearly eased curvature at the two lane joins."""
    t = np.linspace(0., 1., 241)
    ease = .12
    theta = np.pi / (1. - ease) * np.select(
        [t < ease, t > 1. - ease],
        [t**2 / (2. * ease), 1. - ease - (1. - t)**2 / (2. * ease)],
        default=t - ease / 2.)
    cos, sin = np.cos(theta), np.sin(theta)
    dx = np.r_[0., np.cumsum(cos[1:] + cos[:-1])]
    dy = np.r_[0., np.cumsum(sin[1:] + sin[:-1])]
    dx[-1] = 0.
    scale = (end_lane - start_lane) / dy[-1]
    xx = toward * abs(scale) * dx
    yy = start_lane + scale * dy
    return xx, yy


class DrivingLoop:
    """An axle-centred path, tabulated in world-space arclength."""

    def __init__(self, route, left, right, gate=False):
        self.route = route
        self.gate = gate
        if gate:
            west, east = -196.7, -129.7
        else:
            road = ROADS[route]
            west, east = road.west_turn, road.east_turn
        self.west = west
        self.east = east
        spread = 0. if gate or route < 2 else (2.86 if route == 2 else 3.44)
        shoulder = 15.

        def lane_profile(x, offset):
            if not spread:
                return np.full_like(x, offset)
            flare = np.maximum(smooth((west + shoulder - x) / shoulder),
                               smooth((x - east + shoulder) / shoulder))
            return offset + (np.copysign(spread, offset) - offset) * flare

        def bend_at(x, start_lane, end_lane, toward):
            centre = 0.
            heading = 0.
            if not gate:
                centre = _road_centre(route, np.array([x]))[0]
                sides = _road_centre(route, np.array([x - .05, x + .05]))
                heading = np.arctan2(sides[1] - sides[0], .1)
            cs, sn = np.cos(heading), np.sin(heading)
            xx, yy = _turn(cs * start_lane, cs * end_lane, toward)
            return x + cs * xx - sn * yy, centre + sn * xx + cs * yy

        left_end = np.copysign(spread, left) if spread else left
        right_end = np.copysign(spread, right) if spread else right
        ex, ey = bend_at(east, left_end, right_end, 1)
        wx, wy = bend_at(west, right_end, left_end, -1)
        forward = _sample_line(wx[-1], ex[0])
        backward = _sample_line(ex[-1], wx[0])
        fw, bw = lane_profile(forward, left), lane_profile(backward, right)
        if not gate:
            fw += _road_centre(route, forward)
            bw += _road_centre(route, backward)
        x = np.concatenate((forward, ex[1:], backward[1:], wx[1:]))
        y = np.concatenate((fw, ey[1:], bw[1:], wy[1:]))
        if gate:
            surface = np.full_like(x, .0426)
            xy = np.column_stack((605.0 - y, x))
        else:
            surface = _surface(route, x)
            xy = np.column_stack((x, y))
        xy[-1] = xy[0]
        surface[-1] = surface[0]

        delta = np.diff(np.column_stack((xy, surface)), axis=0)
        self.distance = np.r_[0., np.cumsum(np.linalg.norm(delta, axis=1))]
        self.total = self.distance[-1]
        self.xy = xy
        self.surface = surface
        self.forward = forward
        self.backward = backward
        self.forward_station = self.distance[:len(forward)]
        reverse_begin = len(forward) + len(ex) - 2
        self.backward_station = self.distance[reverse_begin:reverse_begin + len(backward)]

        # Periodic central tangent with unequal sample spacing. Smooth turn
        # curvature is also used for steering and corner speed.
        prev = np.vstack((xy[-2], xy[:-2]))
        following = xy[1:]
        ds_before = np.r_[self.distance[-1] - self.distance[-2], np.diff(self.distance)[:-1]]
        ds_after = np.diff(self.distance)
        tangent = (((xy[:-1] - prev) / ds_before[:, None]) * ds_after[:, None]
                   + ((following - xy[:-1]) / ds_after[:, None]) * ds_before[:, None])
        headings = np.arctan2(tangent[:, 1], tangent[:, 0])
        self.heading = np.unwrap(np.r_[headings, headings[0]])
        self.winding = round((self.heading[-1] - self.heading[0]) / tau) * tau
        self.curvature = np.gradient(self.heading, self.distance, edge_order=2)
        self.curvature[[0, -1]] = (self.curvature[0] + self.curvature[-1]) / 2.

    def in_lane(self, x, direction):
        if direction == 1:
            source, target = self.forward, self.forward_station
        else:
            source, target = self.backward[::-1], self.backward_station[::-1]
        return np.interp(x, source, target)

    def pose(self, distance):
        laps = np.floor(distance / self.total)
        u = distance - laps * self.total
        x = np.interp(u, self.distance, self.xy[:, 0])
        y = np.interp(u, self.distance, self.xy[:, 1])
        yaw = np.interp(u, self.distance, self.heading) + laps * self.winding
        if self.gate:
            back = front = np.full_like(x, .0426)
        else:
            front = _surface(self.route, x + AXLE * np.cos(yaw))
            back = _surface(self.route, x - AXLE * np.cos(yaw))
        pitch = np.arctan2(front - back, 2. * AXLE)
        height = (front + back) / 2. + WHEEL_RADIUS * (1. - np.cos(pitch)) + .012
        bend = np.interp(u, self.distance, self.curvature)
        steer = np.arctan(2. * AXLE * bend)
        return np.column_stack((x, y, height, -pitch, yaw, steer))


class _TurnTiming:
    """Transfer between the two packed schedules while keeping wheel speed finite."""

    def __init__(self, loop, s0, s1, duration, cruise):
        track = np.linspace(s0, s1, max(300, int((s1 - s0) * 4)))
        u = track % loop.total
        # The central arc stays slow. On the approaches the timetable
        # correction is spread widely, then merges back at cruise velocity.
        curvature = np.abs(np.interp(u, loop.distance, loop.curvature))
        maximum = (22., 21., 8., 6.)[loop.route]
        speed2 = np.minimum(maximum**2, 2.65 / np.maximum(.00001, curvature))
        speed2[[0, -1]] = cruise**2
        accel = 5.2 * (track - s0)
        braking = np.minimum.accumulate((speed2 + accel)[::-1])[::-1] - accel
        acceleration = np.minimum.accumulate(speed2 - accel) + accel
        arc_limit = np.sqrt(np.minimum(braking, acceleration))
        fade = smooth(np.minimum(track - s0, s1 - track) / 13.)
        lo, hi = .18, 3.0
        for _ in range(28):
            rate = (lo + hi) * .5
            speed = np.minimum(arc_limit, cruise * (1. + (rate - 1.) * fade))
            intervals = np.diff(track) * .5 * (1. / speed[1:] + 1. / speed[:-1])
            integral = np.r_[0., np.cumsum(intervals)]
            if integral[-1] > duration:
                lo = rate
            else:
                hi = rate
        if abs(integral[-1] - duration) > .02:
            raise ValueError(f"Route {loop.route} needs {integral[-1]:.3f}s "
                             f"for a {duration:.3f}s lane transfer")
        integral *= duration / integral[-1]
        self.time = integral
        self.distance = track

    def evaluate(self, t):
        return np.interp(t, self.time, self.distance)


class LaneTimetable:
    """Follow both original lanes between turns. The second actor is one leg ahead."""

    def __init__(self, loop, forward, backward):
        self.loop = loop
        road = ROADS[loop.route]
        self.leg_period = road.cruise_period
        speed = road.length / self.leg_period
        self.speed = speed
        self.start = -(forward.phase % road.length) / speed
        reverse_start = -((-backward.phase) % road.length) / speed
        transfer = (reverse_start - self.start + self.leg_period / 2.) % self.leg_period
        transfer -= self.leg_period / 2.
        west_buffer = road.west_transition / speed
        east_buffer = road.east_transition / speed
        self.t1 = west_buffer
        self.t2 = self.leg_period - east_buffer
        self.t3 = self.leg_period + transfer + east_buffer
        self.t4 = 2. * self.leg_period + transfer - west_buffer
        self.t5 = 2. * self.leg_period + west_buffer
        self.first_x = road.west + road.west_transition
        self.last_x = road.east - road.east_transition

        self.east = _TurnTiming(loop, loop.in_lane(self.last_x, 1),
                                loop.in_lane(self.last_x, -1), self.t3 - self.t2, speed)
        self.west = _TurnTiming(loop, loop.in_lane(self.first_x, -1),
                                loop.total + loop.in_lane(self.first_x, 1), self.t5 - self.t4, speed)

    def __call__(self, seconds, lead):
        period = 2. * self.leg_period
        local = seconds + lead * self.leg_period - self.start
        cycle = np.floor((local - self.t1) / period)
        t = local - cycle * period
        plus = self.loop.in_lane(self.first_x + (t - self.t1) * self.speed, 1)
        minus = self.loop.in_lane(self.last_x - (t - self.t3) * self.speed, -1)
        station = np.select((t < self.t2, t < self.t3, t < self.t4),
                            (plus, self.east.evaluate(t - self.t2), minus),
                            default=self.west.evaluate(t - self.t4))
        return station + cycle * self.loop.total


class GateTimetable:
    """Keep the opening pass, then use both paved ends to return continuously."""

    def __init__(self, loop):
        self.loop = loop

    def __call__(self, seconds, lead):
        cycle = np.floor((seconds + 6.) / DURATION)
        t = seconds + 6. - DURATION * cycle
        loop = self.loop
        marks = [0., loop.forward_station[-1], loop.backward_station[0],
                 loop.backward_station[-1], loop.total]
        if lead:
            marks = marks[2:] + [loop.total + m for m in marks[1:3]]
        station = np.full_like(t, marks[0])
        for a, b, t0, t1 in zip(marks, marks[1:], (0., 31., 49., 79.), (17., 44., 66., 92.)):
            station += (b - a) * smooth((t - t0) / (t1 - t0))
        return station + cycle * loop.total


@dataclass(frozen=True)
class CarTrack:
    cue: CarCue
    variant: int
    timetable: object
    lead: int

    @property
    def period(self):
        if self.cue.route in (2, 3):
            return 2. * DURATION
        return DURATION

    def evaluate(self, seconds):
        loop = self.timetable.loop
        distance = self.timetable(seconds, self.lead)
        pose = loop.pose(distance)
        # A tiny radius adjustment snaps the visible rims to an integral
        # revolution at the native loop seam (under 0.15% on through routes).
        turns = round(loop.total / (tau * WHEEL_RADIUS))
        spin = distance * (tau * turns / loop.total)
        return np.column_stack((pose, spin))


def _match_lanes(forward, backward, length):
    fwd = sorted(forward, key=lambda c: c.phase % length)
    back = sorted(backward, key=lambda c: (-c.phase) % length)
    if len(fwd) != len(back) or not fwd:
        raise ValueError("The Metal cast has unbalanced lanes")

    def shifts(offset):
        rolled = back[offset:] + back[:offset]
        shifts = np.array([(a.phase + b.phase + length / 2.) % length - length / 2.
                           for a, b in zip(fwd, rolled)])
        return np.max(np.abs(shifts)), np.dot(shifts, shifts), offset

    offset = min(shifts(i) for i in range(len(back)))[2]
    return zip(fwd, back[offset:] + back[:offset])


def car_tracks(cues):
    grouped = defaultdict(list)
    for c in cues:
        grouped[c.route].append(c)
    tracks = []
    for route, road in enumerate(ROADS):
        lanes = sorted({c.lane for c in grouped[route]})
        half = len(lanes) // 2
        for left, right in zip(lanes[:half], reversed(lanes[half:])):
            loop = DrivingLoop(route, left, right)
            forward = [c for c in grouped[route] if c.lane == left and c.direction == 1]
            backward = [c for c in grouped[route] if c.lane == right and c.direction == -1]
            for f, b in _match_lanes(forward, backward, road.length):
                timetable = LaneTimetable(loop, f, b)
                # On the two slow streets the matching cars exchange lanes
                # in 180 s. Identical paint maintains the film's visual seam.
                hero_variant = b.variant if route == 3 else f.variant
                tracks += [CarTrack(f, hero_variant if route == 3 else f.variant, timetable, 0),
                           CarTrack(b, hero_variant if route in (2, 3) else b.variant, timetable, 1)]
    gate = GateTimetable(DrivingLoop(4, *GATE_LANES, gate=True))
    for cue in sorted(grouped[4], key=lambda c: -c.direction):
        tracks.append(CarTrack(cue, cue.variant, gate, int(cue.direction == -1)))
    if len(tracks) != len(cues):
        raise ValueError("The number of Blender tracks differs from the Metal cast")
    return tracks


def bird_pose(cue, seconds):
    """Translation, XYZ attitude, and the two wing angles from the Metal shader."""
    s = seconds - cue.beat
    if cue.sunset:
        x = 283. - 4.9 * s + cue.across + 3.8 * np.sin(.31 * s)
        y = -131. + 10.75 * s + .4 * cue.across
        z = 21.5 + cue.lift + 1.53 * s + .33 * s**2
        dx, dy, dz = -4.9 + 1.178 * np.cos(.31 * s), 10.75, 1.53 + .66 * s
    else:
        dive = np.minimum(s + 1., 0.)
        x = 310. + 11.9 * s - .31 * cue.across
        y = -56. + 6.68 * s - .42 * s**2 + cue.across
        z = 1.085 + cue.lift + .66 * s**2 + 1.5 * dive**2
        dx, dy, dz = 11.9, 6.68 - .84 * s, 1.32 * s + 3. * dive
        # Give the lead birds extra height on the approach from the western bank.
        # A short C2 lift clears the crown and is zero before the lake skim.
        lift = LAKE_WILLOW_LIFT[cue.index]
        u = (s + 2.55) / 1.48
        envelope = np.maximum(0., 1. - u * u)
        z += lift * envelope**3
        dz -= (6. * lift / 1.48) * u * envelope**2
        # Climb back above the wooden handrail and pedestrians at the island.
        u = (s - 1.83) / 1.86
        envelope = np.maximum(0., 1. - u*u)
        z += 2.78 * envelope**3
        dz -= (6. * 2.78 / 1.86) * u * envelope**2
    phase = seconds * tau * (3.93 + .41 * cue.size) + cue.index * 3.18
    glide = np.clip((.63 + np.sin(2.095 * s + cue.index * 3.18)) * 1.46, .06, 1.)
    z += .013 * glide * np.cos(phase)
    roll = -.114 + .236 * np.sin(1.41 * s + cue.across)
    pitch = -np.arctan2(dz, np.hypot(dx, dy))
    yaw = np.arctan2(dy, dx)
    wing = .073 + glide * (.65 * np.sin(phase) + .088 * np.sin(2. * phase))
    tip = wing - .08 + .40 * glide * np.sin(phase - 1.37)
    return np.column_stack((x, y, z, roll, pitch, yaw, wing, tip))
