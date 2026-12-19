"""Model-space kinematics for blend_people. Evaluated during installation only.

The film models use metres with +X forward, +Y left and +Z up. The route,
gait and training constants follow motions.hpp, walkcycle.metal, training.hpp
and training.metal. Mesh tags are the rigid sections defined in src/students.py.
"""

from dataclasses import dataclass
from math import acos, atan2, cos, floor, hypot, pi, remainder, sin, sqrt, tau

import numpy as np
from mathutils import Matrix, Quaternion, Vector


FPS = 60
DURATION = 180
LAST_FRAME = 1 + FPS * DURATION
CYCLE_FRAMES = 120
# Keep the original cut sample, then switch branches before the next rendered
# frame. A constant segment prevents interpolation across the camera-hidden cut.
CUT_OFFSET = 1 / 64
HALF_STRAIGHT = 42.195
PELVIS = Vector((0, 0, .920))
HEAD = Vector((.026, 0, 1.475))
HANDLE = Vector((.206, .213, 1.234))
THIGH = .430
SHIN = .410
UPPER_ARM = .286
ARM_DOWN = Vector((0, 0, -UPPER_ARM))
HANDLE_OFFSET = Vector((0, 0, -.278))
IDENTITY = Matrix.Identity(3)


def smooth(a, b, value):
    u = min(1., max(0., (value - a) / (b - a)))
    return u * u * (3 - 2 * u)


def mix(a, b, weight):
    return a + (b - a) * weight


def sag(angle):
    return Matrix.Rotation(-angle, 3, 'Y')


def roll(angle):
    return Matrix.Rotation(angle, 3, 'X')


def yaw(angle):
    return Matrix.Rotation(angle, 3, 'Z')


def down_frame(down):
    z = -down.normalized()
    x = Vector((0, 1, 0)).cross(z).normalized()
    return Matrix((x, z.cross(x), z)).transposed()


@dataclass(frozen=True)
class Bone:
    name: str
    head: Vector
    tail: Vector
    parent: int = 0


def _skeleton():
    bones = {
        1: Bone('骨盆', PELVIS, PELVIS + Vector((0, .115, 0))),
        2: Bone('躯干', PELVIS, HEAD, 1),
        3: Bone('头部', HEAD, HEAD + Vector((0, 0, .22)), 2),
        14: Bone('伞柄', HANDLE, HANDLE + Vector((0, .12, 0))),
    }
    for side, suffix, leg, arm in ((1, 'L', 4, 10), (-1, 'R', 7, 12)):
        hip = PELVIS + Vector((0, side * .087, 0))
        knee = hip - Vector((0, 0, THIGH))
        ankle = knee - Vector((0, 0, SHIN))
        shoulder = Vector((0, side * .175, 1.390))
        elbow = shoulder + ARM_DOWN
        bones[leg] = Bone('大腿.' + suffix, hip, knee, 1)
        bones[leg + 1] = Bone('小腿.' + suffix, knee, ankle, leg)
        bones[leg + 2] = Bone('鞋.' + suffix, ankle, ankle + Vector((.16, 0, 0)), leg + 1)
        bones[arm] = Bone('上臂.' + suffix, shoulder, elbow, 2)
        bones[arm + 1] = Bone('前臂.' + suffix, elbow, elbow + HANDLE_OFFSET, arm)
    return dict(sorted(bones.items()))


BONES = _skeleton()


@dataclass(frozen=True)
class Route:
    family: int
    variant: int
    origin: tuple
    forward: tuple
    scale: float
    length: float
    speed: float
    start: float
    phase: float

    @classmethod
    def from_row(cls, variant, row):
        return cls(int(row[3]), variant, tuple(map(float, row[:3])),
                   tuple(map(float, row[13:15])), float(row[12]),
                   *map(float, row[16:20]))

    @property
    def running(self):
        return self.family == 11

    @property
    def cut(self):
        # The Metal camera omits actors beyond 430 m, which hides its 169 s
        # reset. Blender shows the full cast at wide angles. Reset these
        # routes at 156 s, when both branches are outside the film frustum.
        return 156. if self.running or self.origin[1] > 80. else 82.

    @property
    def period(self):
        return 4 * HALF_STRAIGHT + tau * self.length if self.running else 2 * self.length

    @property
    def landmarks(self):
        if self.running:
            h = HALF_STRAIGHT
            bend = pi * self.length
            return 0., 2*h, 2*h+bend, 4*h+bend
        l = self.length
        joints = (0., .5, l-.5, l, l+.5, 2*l-.5)
        if abs(self.origin[1]-122.)<4. and abs(self.forward[0])>.98:
            a = [(x-self.origin[0])/self.forward[0] for x in (511.76,514.96,519.04,522.24)]
            joints += tuple(p for s in a if 0<s<l for p in (s,2*l-s))
        return tuple(sorted(joints))

    def _position(self, travel):
        """Return X, Y and unfolded yaw for an array of arc lengths."""
        l = self.length
        p = np.asarray(travel, dtype=np.float64) % self.period
        heading = atan2(self.forward[1], self.forward[0])
        if self.running:
            h = HALF_STRAIGHT
            bend = pi * l
            a = p < 2*h
            b = (p >= 2*h) & (p < 2*h+bend)
            c = (p >= 2*h+bend) & (p < 4*h+bend)
            q = (p-2*h)/l
            r = (p-4*h-bend)/l
            x = np.select((a, b, c), (h-p, -h-l*np.sin(q), -h+p-2*h-bend), h+l*np.sin(r))
            y = np.select((a, b, c), (l, l*np.cos(q), -l), -l*np.cos(r))
            facing = heading + np.select((a, b, c), (pi, pi+q, tau), tau+r)
            facing += tau * np.floor(travel / self.period)
        else:
            x = np.minimum(p, 2*l-p)
            turn = np.clip(.5+p-l, 0, 1)
            turn = np.where(x < .5, .5+np.where(p > l, x, -x), turn)
            y = .352*np.cos(pi*turn) if abs(self.origin[1]-122) > 4 else np.zeros_like(p)
            facing = heading + pi*turn
        co, si = self.forward
        return np.stack((self.origin[0] + co*x-si*y, self.origin[1] + si*x+co*y, facing), axis=-1)

    def roots(self, times):
        time = np.asarray(times, dtype=np.float64)
        return self._position(self.start + self.speed*np.where(time > self.cut, time-DURATION, time))

    def phase_frame(self, seconds):
        distance = (2.56 if self.running else 1.44)*self.scale
        time = seconds - DURATION if seconds > self.cut else seconds
        # NLA cyclic times remain positive even on the post-cut branch.
        minimum = self.phase+(self.start+self.speed*(self.cut-DURATION))/distance
        offset = max(0, 1-floor(minimum))
        return CYCLE_FRAMES*(offset + self.phase + (self.start+self.speed*time)/distance)

    def root_samples(self):
        """Include line/arc joints and turn boundaries between regular samples."""
        def section(lo, hi, shift):
            regular = np.arange(lo, hi, .05)
            a, b = self.start + self.speed*(np.asarray((lo, hi))-shift)
            laps = range(floor(a/self.period), floor(b/self.period)+1)
            events = np.asarray([k*self.period+x for k in laps for x in self.landmarks])
            events = (events-self.start)/self.speed + shift
            # Merge near-coincident keys at high frame numbers (float32 RNA).
            frames = np.r_[regular, events[(events > lo) & (events < hi)], lo, hi]*FPS+1
            return np.unique(frames.astype(np.float32)).astype(np.float64)

        left = section(0., self.cut, 0.)
        right = section(self.cut+CUT_OFFSET/FPS, DURATION, DURATION)
        return left, right

    def swept_xy(self):
        distances = np.r_[np.arange(0, self.period, .23), self.period]
        return self._position(distances)[:, :2]


def _foot(phase, side, run):
    stance = .335 if run else .620
    distance = 2.56 if run else 1.44
    heel = .10 if run else .245
    push = -.91 if run else -.69
    x = (.290 if run else .350) - distance*phase
    y, z = .094*side, 0.
    if phase < stance:
        q = phase/stance
        pitch = heel*(1-smooth(0, .19 if run else .23, q)) + push*smooth(.49 if run else .62, 1, q)
        pivot = -.073 if pitch >= 0 else .166
    else:
        s = (phase-stance)/(1-stance)
        lift = sin(pi*s)**2
        advance = smooth(0, 1, s)
        if run:
            half = min(s, 1-s)
            w = min(half/.095, 1.)
            travel = (.095*w*w*w*(1-.5*w)+max(half-.095, 0.))/(1-.095)
            advance = travel if s < .5 else 1-travel
        x += distance*advance
        y += (.022 if run else .015)*side*lift
        z = .34*smooth(0, .33, s)*(1-smooth(.36, 1, s)) if run else .14*lift*(1.34-.63*s)
        pitch = mix(push, heel, smooth(.07, .76 if run else .84, s)) + (.11 if run else .075)*lift
        pivot = mix(.166, -.073, advance if not run else smooth(0, 1, s))
    basis = sag(pitch)
    return Vector((x+pivot, y, z)) + basis @ Vector((-pivot, 0, .080)), basis


def _legs(result, pelvis, hips, feet):
    front = hips.col[0]
    for tag, (ankle, foot_basis) in zip((4, 7), feet):
        hip = pelvis + hips @ (BONES[tag].head-PELVIS)
        delta = ankle-hip
        reach = delta.length
        axis = delta/reach
        d = min(reach, THIGH+SHIN-.00002)
        along = (d*d + THIGH*THIGH - SHIN*SHIN)/(2*d)
        rise = sqrt(max(0., THIGH*THIGH-along*along))
        knee = hip + along*axis + rise*(front-front.dot(axis)*axis).normalized()
        result[tag] = (hip, down_frame(knee-hip))
        result[tag+1] = (knee, down_frame(ankle-knee))
        result[tag+2] = (ankle, foot_basis)


def _arm(phase, side, run, pelvis, torso):
    swing = cos(tau*(phase + (0 if side > 0 else .5) + (.066 if run else .015)))
    spread = side*((.121 if run else .090)+.020*(1-swing))
    angle = (-.038 if run else -.042) - (.59 if run else .305)*swing
    shoulder = pelvis + torso @ (BONES[10 if side > 0 else 12].head-PELVIS)
    upper = torso @ sag(angle) @ roll(spread)
    elbow = shoulder + upper @ ARM_DOWN
    bend = 1.36-.16*swing if run else .225-.085*swing
    lower = upper @ sag(bend) @ roll(-side*(.23 if run else .085)) @ yaw(side*(.21 if run else .065))
    return (shoulder, upper), (elbow, lower)


def gait(phase, run, holding=False):
    """Return posed pivots and model-space bases by mesh tag."""
    phase %= 1.
    angle = phase*tau
    stride, sway = sin(angle), cos(angle)
    pulse = sin(2*angle)
    z = .827+.045*cos(2*(angle-.396*tau)) if run else .857+.025*cos(2*(angle-.258*tau))
    pelvis = Vector((.010*pulse, (.013 if run else .021)*stride, z))
    hips = yaw(-(.086 if run else .105)*sway) @ roll((.040 if run else .052)*stride)
    lean = -.177 if run else -.043
    torso = (yaw((.118 if run else .110)*sway) @ roll(-(.032 if run else .037)*stride)
             @ sag(lean+(.028 if run else .018)*pulse))
    head = yaw((.025 if run else .041)*sway) @ roll(-.012*stride) @ sag((-.035 if run else -.014)+.014*pulse)
    result = {1: (pelvis, hips), 2: (pelvis, torso), 3: (pelvis+torso @ (HEAD-PELVIS), head)}
    result[10], result[11] = _arm(phase, 1, run, pelvis, torso)
    result[12], result[13] = _arm(phase, -1, run, pelvis, torso)
    _legs(result, pelvis, hips, (_foot(phase, 1, run), _foot((phase+.5)%1, -1, run)))
    if not run:
        shoulder = pelvis + torso @ (BONES[10].head-PELVIS)
        upper = sag(-.16) @ roll(.138)
        elbow = shoulder + upper @ ARM_DOWN
        lower = sag(2.05)
        if holding:
            result[10], result[11] = (shoulder, upper), (elbow, lower)
        result[14] = (elbow + lower @ HANDLE_OFFSET, IDENTITY)
    return result


def wetness(t):
    def ramp(a, b):
        x = min(1., max(0., (t-a)/(b-a)))
        return x*x*x*(10-15*x+6*x*x)
    return ramp(38.5, 46.) - ramp(60., 69.)


def umbrella_state(t, phase):
    """Arm blend, canopy radial/axial scale and Boolean visibility."""
    unfold = smooth(.025+.30*phase, .29+.30*phase, wetness(t)) if phase > .134 else 0.
    arm = smooth(0, .43, unfold)
    return arm, max(.001, smooth(.46, .96, unfold)), max(.001, smooth(.04, .57, unfold)), unfold > .001


# South-pitch passing drills. The points track the ball, in the playing field's
# rotated coordinate system. The footwork is resolved in world coordinates
# before converting the ankles into each player's local rig.
@dataclass(frozen=True)
class Spot:
    longitudinal: float
    transverse: float
    send: float
    flight: float
    boot: int

    @property
    def ball(self):
        return Vector((self.transverse, -self.longitudinal))


@dataclass(frozen=True)
class Drill:
    epoch: float
    period: float
    spots: tuple


DRILLS = (
    Drill(70.84, 18., tuple(Spot(*row) for row in (
        (22.4, 19.6, 0., 1.57, -1), (33.6, 28.1, 4.34, 1.43, 1),
        (42.6, 17.9, 8.84, 1.62, -1), (27.8, 12.2, 13.45, 1.32, -1)))),
    Drill(77.06, 15., tuple(Spot(*row) for row in (
        (9.6, -24.3, 0., 1.54, 1), (-3.4, -17.5, 4.62, 1.31, -1),
        (-6.9, -28., 9.74, 1.94, -1)))),
)
GUARD, WAITING, STRIKE, CUSHION, BOOT_Y = .67, 1.16, .60, .57, .108
BALL_RADIUS = .110


def _rotate(p, angle):
    c, s = cos(angle), sin(angle)
    return Vector((c*p[0]-s*p[1], s*p[0]+c*p[1]))


@dataclass(frozen=True)
class Body:
    point: Vector
    yaw: float


@dataclass(frozen=True)
class Boot:
    point: Vector
    yaw: float
    lift: float = 0.
    pitch: float = 0.


def _at_ball(ball, angle, leg, scale, reach):
    return Body(ball-_rotate((reach*scale, BOOT_Y*leg*scale), angle), angle)


def _under(body, side, active, scale):
    return Boot(body.point+_rotate(((-.045 if side == active else .065)*scale, BOOT_Y*side*scale),
                                   body.yaw), body.yaw)


def _step(a, b, u, lift):
    e = smooth(0, 1, u)
    arc = 4*e*(1-e)
    return Boot(a.point.lerp(b.point, e), a.yaw+remainder(b.yaw-a.yaw, tau)*e,
                mix(a.lift, b.lift, e)+lift*arc,
                mix(a.pitch, b.pitch, e)+.17*arc*(1-2*u))


def _turn(ball, source, target, first, last, leg, scale, u):
    delta = remainder(target-source, tau)

    def stance(f):
        e = smooth(0, 1, f)
        width = mix(first, last, e)+.10*(4*e*(1-e))
        return _at_ball(ball, source+delta*e, leg, scale, width)

    def boot(side):
        leads = side == (1 if delta >= 0 else -1)
        start = 0. if leads else .25
        a = _under(stance(0.), side, leg, scale)
        b = _under(stance(.43 if leads else .69), side, leg, scale)
        c = _under(stance(1.), side, leg, scale)
        if u < start+.25:
            return _step(a, b, (u-start)*4, .099)
        return _step(b, c, (u-start-.5)*4, .093)

    return stance(u), boot(1), boot(-1)


def _contact(body, side, scale, reach):
    distance = (reach-.171)*scale-.106
    where = body.point+_rotate((distance, BOOT_Y*side*scale), body.yaw)
    return Boot(where, body.yaw, .066/scale)


def _swing_order(body, swing, plant, leg):
    return (body, swing, plant) if leg > 0 else (body, plant, swing)


def _player(drill, index, clock, scale):
    s = drill.spots[index]
    prev = drill.spots[index-1]
    nxt = drill.spots[(index+1)%len(drill.spots)]
    ball = s.ball
    incoming = atan2(*reversed(prev.ball-ball))
    outgoing = atan2(*reversed(nxt.ball-ball))
    leg = s.boot
    after = (clock-s.send)%drill.period
    until = (s.send-clock)%drill.period
    received = (s.send-prev.send)%drill.period-prev.flight-until
    recovery = .43
    open_time = 1.44+.07*(index%3)
    approach = .59
    setup_time = 1.34+.09*(index%3)
    if recovery <= after < recovery+open_time:
        return _turn(ball, outgoing, incoming, STRIKE, WAITING, leg, scale, (after-recovery)/open_time)
    if approach < until < approach+setup_time:
        return _turn(ball, incoming, outgoing, GUARD, GUARD, leg, scale, 1-(until-approach)/setup_time)

    ready = _at_ball(ball, incoming, leg, scale, GUARD)
    if after < recovery or until <= approach:
        t = after if after < recovery else -until
        opened = _at_ball(ball, outgoing, leg, scale, GUARD)
        hit = _at_ball(ball, outgoing, leg, scale, STRIKE)
        b = Body(opened.point.lerp(hit.point, smooth(-.47, -.075, t)), outgoing)
        plant = _step(_under(opened, -leg, leg, scale), _under(hit, -leg, leg, scale),
                      (t+approach)/.26, .085)
        under_hit = _under(hit, leg, leg, scale)
        back = Boot(under_hit.point+_rotate((-.215*scale, 0), outgoing), outgoing, .194, -.34)
        toe = _contact(hit, leg, scale, STRIKE)
        if t < -.175:
            swing = _step(_under(opened, leg, leg, scale), back, (t+.331)/.156, .012)
        elif t < 0:
            u = (t+.175)/.175
            swing = Boot(back.point.lerp(toe.point, u*u), outgoing, mix(back.lift, toe.lift, smooth(0, 1, u)),
                         mix(back.pitch, 0, u))
        else:
            through = Boot(toe.point+_rotate((.242*scale, 0), outgoing), outgoing, .181, .22)
            swing = (_step(toe, through, t/.14, .01) if t < .14 else
                     _step(through, under_hit, (t-.14)/(recovery-.14), .016))
        return _swing_order(b, swing, plant, leg)

    if received < -.41:
        rest = _at_ball(ball, incoming, leg, scale, WAITING)
        b = Body(rest.point.lerp(ready.point, smooth(-1.16, -.43, received)), incoming)

        def check(side):
            start, end = (-1.26, -.85) if side == leg else (-.85, -.41)
            return _step(_under(rest, side, leg, scale), _under(ready, side, leg, scale),
                         (received-start)/(end-start), .093)

        return b, check(1), check(-1)

    collect = smooth(-.38, -.055, received)*(1-smooth(.07, .40, received))
    near = _at_ball(ball, incoming, leg, scale, CUSHION)
    b = Body(ready.point.lerp(near.point, collect), incoming)
    trap = _step(_under(ready, leg, leg, scale), _contact(near, leg, scale, CUSHION), collect, .072)
    return _swing_order(b, trap, _under(ready, -leg, leg, scale), leg)


def _pass(drill, clock):
    index = next(i for i in reversed(range(len(drill.spots))) if clock >= drill.spots[i].send)
    a, b = drill.spots[index], drill.spots[(index+1)%len(drill.spots)]
    u = min(1., (clock-a.send)/a.flight)
    fraction = u*(1+.38*(1-u))
    aim = b.ball-a.ball
    return a.ball+aim*fraction, aim, fraction


def ball_at(drill, clock):
    point, aim, fraction = _pass(drill, clock%drill.period)
    axis = Vector((-aim.y, aim.x, 0)).normalized()
    turns = round(aim.length/(tau*BALL_RADIUS))
    return point, Quaternion(axis, tau*turns*fraction)


def training_at(group, index, clock, scale):
    drill = DRILLS[group]
    clock %= drill.period
    body, left, right = _player(drill, index, clock, scale)
    ball, _, _ = _pass(drill, clock)
    local = _rotate(ball-body.point, -body.yaw)
    gaze = atan2(local.y, max(1.2, .85*local.length))
    ankles, feet = [], []
    for boot in (left, right):
        p = _rotate(boot.point-body.point, -body.yaw)/scale
        ankles.append(Vector((p.x, p.y, .080+boot.lift)))
        feet.append((ankles[-1], yaw(remainder(boot.yaw-body.yaw, tau)) @ sag(boot.pitch)))
    l, r = ankles
    split = min(1., max(-1., (l.x-r.x)*2.8))
    action = min(1., max(0., (max(l.z, r.z)-.080)*5.4))
    # Use a periodic breathing layer at the drill period, close to film's
    # 29 breaths per 180 seconds. Phase matches at the authored kickoff epoch.
    pulses = round(drill.period*29/DURATION)
    breath = sin(tau*(clock*pulses/drill.period + drill.epoch*29/DURATION)+1.85*(1+4*group+index))
    pelvis = Vector((min(.061, max(-.031, .105*(l.x+r.x))),
                     .012*breath+.022*(r.z-l.z), .866+.008*breath-.028*action))
    hips = yaw(.095*split) @ roll(.040*split)
    for tag, ankle in zip((4, 7), ankles):
        offset = hips @ (BONES[tag].head-PELVIS)
        dx, dy = (ankle-pelvis-offset)[:2]
        pelvis.z = min(pelvis.z, ankle.z-offset.z+sqrt(max(.01, .837**2-dx*dx-dy*dy)))
    track = (.09*breath+.35*gaze)*(1-action)
    torso = yaw(-.19*split+track) @ roll(-.045*split) @ sag(-.035-.175*action)
    head = yaw(.11*breath+.12*split+.79*gaze) @ sag(-.022-.135*action)
    result = {1: (pelvis, hips), 2: (pelvis, torso), 3: (pelvis+torso @ (HEAD-PELVIS), head)}
    _legs(result, pelvis, hips, feet)
    cycle = acos(min(.98, max(-.98, split)))/tau-.066
    jog = gait(cycle, True)
    carry = .38*action
    for tag, side in ((10, 1), (12, -1)):
        shoulder = pelvis+torso @ (BONES[tag].head-PELVIS)
        upper = torso @ sag(-.08-side*.32*split) @ roll(side*(.12+.23*action))
        elbow = shoulder+upper @ ARM_DOWN
        lower = upper @ sag(.41+.38*action)
        # Interpolate rigid orientations so the editable arm bones stay
        # orthonormal even where the shader linearly mixes deformed vertices.
        result[tag] = (shoulder, upper.to_quaternion().slerp(jog[tag][1].to_quaternion(), carry).to_matrix())
        result[tag+1] = (elbow.lerp(jog[tag+1][0]+shoulder-jog[tag][0], carry),
                         lower.to_quaternion().slerp(jog[tag+1][1].to_quaternion(), carry).to_matrix())
    return body, result
