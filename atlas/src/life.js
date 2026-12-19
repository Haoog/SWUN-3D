import {
  Bone, BufferAttribute, BufferGeometry, DoubleSide, DynamicDrawUsage, Frustum, Group,
  InstancedMesh, Matrix4, MeshBasicMaterial, MeshStandardMaterial, Object3D, Quaternion,
  Skeleton, SkinnedMesh, Sphere, Vector3,
} from 'three';
import { createWalkers, walkPoint } from './walkers.js';

const TAU = 2 * Math.PI;
const X = new Vector3(1, 0, 0);
const Y = new Vector3(0, 1, 0);
const Z = new Vector3(0, 0, 1);
const HALF_STRAIGHT = 42.195;
const TRACK_HEIGHT = .090;
const SHADOW_HEIGHT = .109;
const STRIDE = 2.56;
const STANCE = .335;
const HIP_Y = .087;
const THIGH = .430;
const SHIN = .410;
const UPPER_ARM = .286;
const HEEL = -.073;
const TOE = .166;
const PELVIS = new Vector3(0, 0, .920);
const NECK = new Vector3(.026, 0, 1.475).sub(PELVIS);
const UMBRELLA_HANDLE = new Vector3(.206, .213, 1.234);
const DEFAULT_REST = [0, 0, -.036, .09, -.065, 0];
const STUDENT_PIVOTS = [PELVIS, PELVIS, new Vector3(.026, 0, 1.475)];
for (const side of [1, -1]) {
  STUDENT_PIVOTS.push(new Vector3(0, side * HIP_Y, .920),
    new Vector3(0, side * HIP_Y, .490), new Vector3(0, side * HIP_Y, .080));
}
for (const side of [1, -1]) {
  STUDENT_PIVOTS.push(new Vector3(0, side * .175, 1.390),
    new Vector3(0, side * .175, 1.390 - UPPER_ARM));
}

const SWIFT_PIVOTS = [new Vector3(), new Vector3(-.020, .039, .013),
  new Vector3(-.022, .137, .019), new Vector3(-.020, -.039, .013),
  new Vector3(-.022, -.137, .019), new Vector3(-.102, 0, .004)];
const FLIGHT_OMEGA = TAU / 28;
// Reflector caches layer 0 from its own camera. Keep moving actors out of
// that cache and enable this layer when the outdoor camera takes a step.
const LIFE_LAYER = 27;

// Each runner occupies its own lane. Distinct speeds never cause an overtake
// in the same lane, even if the viewer leaves the page running for hours.
// [lane, initial metres down the lane, metres/second, scale, gait phase]
const TRACKS = [
  { name: '南区田径场', x: 0, y: 0, angle: -1.5708, runners: [
    [1, 23, 3.71, 1.01, .05], [2, 30, 3.94, .95, .39], [3, 89, 3.24, 1.04, .63],
    [4, 147, 3.57, .98, .18], [5, 224, 3.18, .96, .52], [6, 284, 3.83, 1.02, .08],
    [7, 348, 3.38, 1.05, .71],
  ] },
  { name: '北区田径场', x: 190, y: 442, angle: 1, runners: [
    [1, 18, 3.46, .97, .21], [2, 79, 3.77, 1.03, .49], [3, 85, 3.62, .99, .09],
    [4, 142, 3.12, .97, .64], [5, 214, 3.49, 1.04, .27], [6, 280, 4.07, .96, .72],
    [7, 355, 3.26, 1.01, .42],
  ] },
];

// [delay in seconds, cross-track spacing, height bias, scale, wingbeat phase]
const FLOCK = [
  [0, -.27, 0, 1.07, .13], [.30, 1.91, .32, 1, .51], [.59, -1.81, .51, .93, .76],
  [.86, 3.27, -.18, .96, .28], [1.19, -3.21, .13, 1.04, .89],
];

const wrap = (n, d) => n - Math.floor(n / d) * d;
const mix = (a, b, t) => a + (b - a) * t;
function smooth(a, b, t) {
  const u = Math.max(0, Math.min(1, (t - a) / (b - a)));
  return u * u * (3 - 2 * u);
}

function decode(value) {
  if (typeof value !== 'string') return new Uint8Array();
  if (typeof Uint8Array.fromBase64 === 'function') return Uint8Array.fromBase64(value);
  return Uint8Array.from(atob(value), (char) => char.charCodeAt(0));
}

function geometryFrom(record, bird = false, walker = false) {
  if (!record) return null;
  let p, n, c, j, i, palette;
  try {
    [p, n, c, j, i, palette] = ['p', 'n', 'c', 'j', 'i', 'palette'].map((key) => decode(record[key]));
  } catch {
    return null;
  }
  const count = j.length;
  const maxJoints = bird ? 6 : walker ? 14 : 13;
  const colorsOK = palette.length ? palette.length % 3 === 0 && c.length === count
    && c.every((swatch) => swatch * 3 < palette.length) : c.length === count * 3;
  if (!count || p.length !== count * 6 || n.length !== count * 3 || !colorsOK
      || !i.length || i.length % 6 || j.some((joint) => joint >= maxJoints)) return null;

  const positionBytes = new DataView(p.buffer, p.byteOffset, p.byteLength);
  const packedIndex = new DataView(i.buffer, i.byteOffset, i.byteLength);
  const positions = Float32Array.from({ length: count * 3 }, (_, k) => positionBytes.getInt16(2 * k, true) * .0001);
  const indices = Uint16Array.from({ length: i.length / 2 }, (_, k) => packedIndex.getUint16(2 * k, true));
  if (indices.some((index) => index >= count)) return null;

  const colors = Uint16Array.from({ length: count * 3 }, (_, k) => {
    const byte = palette.length ? palette[c[Math.floor(k / 3)] * 3 + k % 3] : c[k];
    const srgb = byte / 255;
    const linear = srgb <= .04045 ? srgb / 12.92 : ((srgb + .055) / 1.055) ** 2.4;
    return Math.round(linear * 65_535);
  });
  const skinIndex = new Uint8Array(count * 4);
  const skinWeight = new Uint8Array(count * 4);
  for (let v = 0; v < count; v++) {
    const bone = j[v];
    const index = 4 * v;
    skinIndex[index] = bone;
    skinWeight[index] = 255;
    if (bird && (bone === 1 || bone === 3)) {
      const span = Math.abs(positions[3 * v + 1]);
      const wrist = Math.round(255 * smooth(.104, .175, span));
      const shoulder = Math.round(255 * smooth(.024, .058, span));
      skinIndex[index + 1] = bone + 1;
      skinWeight[index + 1] = wrist;
      skinWeight[index] = shoulder - wrist;
      skinWeight[index + 2] = 255 - shoulder;
    }
  }

  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(positions, 3));
  geometry.setAttribute('normal', new BufferAttribute(new Int8Array(n.buffer, n.byteOffset, n.length), 3, true));
  geometry.setAttribute('color', new BufferAttribute(colors, 3, true));
  geometry.setAttribute('skinIndex', new BufferAttribute(skinIndex, 4));
  geometry.setAttribute('skinWeight', new BufferAttribute(skinWeight, 4, true));
  geometry.setIndex(new BufferAttribute(indices, 1));
  return geometry;
}

function skinnedActor(geometry, material, pivots, name, scale) {
  const mesh = new SkinnedMesh(geometry, material);
  mesh.name = name;
  const bones = pivots.map((pivot) => {
    const bone = new Bone();
    bone.position.copy(pivot);
    mesh.add(bone);
    return bone;
  });
  mesh.bind(new Skeleton(bones));
  mesh.scale.setScalar(scale);
  mesh.castShadow = false;
  mesh.receiveShadow = true;
  mesh.layers.set(LIFE_LAYER);
  mesh.frustumCulled = false; // Animated bounds are tested by step, before any pose work.
  mesh.visible = false;
  return mesh;
}

// Arclength along the same two straights and semicircles as src/sports.py.
// Every join matches position and tangent, including the lap seam.
function trackPoint(route, travel, out) {
  const straight = 2 * HALF_STRAIGHT;
  const bend = Math.PI * route.radius;
  const u = wrap(travel, 2 * (straight + bend));
  let x, y, heading;
  if (u < straight) {
    x = HALF_STRAIGHT - u;
    y = route.radius;
    heading = Math.PI;
  } else if (u < straight + bend) {
    const a = (u - straight) / route.radius;
    x = -HALF_STRAIGHT - route.radius * Math.sin(a);
    y = route.radius * Math.cos(a);
    heading = Math.PI + a;
  } else if (u < 2 * straight + bend) {
    x = -HALF_STRAIGHT + u - straight - bend;
    y = -route.radius;
    heading = 0;
  } else {
    const a = (u - 2 * straight - bend) / route.radius;
    x = HALF_STRAIGHT + route.radius * Math.sin(a);
    y = -route.radius * Math.cos(a);
    heading = a;
  }
  out.x = route.x + x * route.cos - y * route.sin;
  out.y = route.y + x * route.sin + y * route.cos;
  out.heading = route.angle + heading;
}

function studentPose(pointOnRoute, running) {
  const q = new Quaternion();
  const roll = new Quaternion();
  const heldArm = new Quaternion();
  const scratch = new Vector3();
  const axis = new Vector3();
  const forward = new Vector3();
  const basis = new Matrix4();
  const frameX = new Vector3();
  const frameY = new Vector3();
  const frameZ = new Vector3();
  const contact = { x: 0, y: 0, heading: 0, z: 0, slope: 0 };
  const stance = running ? STANCE : .620;
  const heelPitch = running ? .10 : .245;
  const toePitch = running ? -.91 : -.69;
  const lateralSwing = running ? .022 : .015;
  const reachLimit = THIGH + SHIN - .00002;

  function downFrame(bone, end) {
    frameZ.subVectors(bone.position, end).normalize();
    frameX.crossVectors(Y, frameZ).normalize();
    frameY.crossVectors(frameZ, frameX);
    bone.quaternion.setFromRotationMatrix(basis.makeBasis(frameX, frameY, frameZ));
  }

  function foot(actor, phase, side, shoe, distance) {
    const { route, sample, scale } = actor;
    const u = wrap(phase + (side === 1 ? 0 : .5), 1);
    let pitch, pivot, advance = 0, lift = 0, flare = 0;
    if (u < stance) {
      const progress = u / stance;
      pitch = heelPitch * (1 - smooth(0, running ? .19 : .23, progress))
        + toePitch * smooth(running ? .49 : .62, 1, progress);
      pivot = pitch < 0 ? TOE : HEEL;
    } else {
      const s = (u - stance) / (1 - stance);
      flare = Math.sin(Math.PI * s) ** 2;
      if (running) {
        const h = Math.min(s, 1 - s), ramp = .095, w = Math.min(h / ramp, 1);
        const half = (ramp * w ** 3 * (1 - .5 * w) + Math.max(0, h - ramp)) / (1 - ramp);
        advance = s < .5 ? half : 1 - half;
        lift = .34 * smooth(0, .33, s) * (1 - smooth(.36, 1, s));
      } else {
        advance = smooth(0, 1, s);
        lift = .140 * flare * (1.34 - .63 * s);
      }
      pitch = mix(toePitch, heelPitch, smooth(.07, running ? .76 : .84, s)) + (running ? .11 : .075) * flare;
      pivot = mix(TOE, HEEL, smooth(0, 1, s));
      lift = .34 * smooth(0, .33, s) * (1 - smooth(.36, 1, s));
      // The migrating swing pivot may be above the lowest outsole edge.
      lift += (pivot - (pitch < 0 ? TOE : HEEL)) * Math.sin(pitch);
    }

    pointOnRoute(route, actor.travel + scale * ((running ? .290 : .350) + distance * (advance - u)), contact);
    const lateral = scale * side * (.094 + lateralSwing * flare);
    const dx = contact.x - sample.x - lateral * Math.sin(contact.heading);
    const dy = contact.y - sample.y + lateral * Math.cos(contact.heading);
    const yaw = contact.heading - sample.heading;
    // Rotate around a contact at the planted arclength. In stance, both the
    // arclength and the shoe's world yaw are constant, even across a bend.
    shoe.quaternion.setFromAxisAngle(Z, yaw).multiply(q.setFromAxisAngle(Y, -pitch - contact.slope));
    shoe.position.set(
      (dx * Math.cos(sample.heading) + dy * Math.sin(sample.heading)) / scale + pivot * Math.cos(yaw),
      (dy * Math.cos(sample.heading) - dx * Math.sin(sample.heading)) / scale + pivot * Math.sin(yaw),
      lift + (contact.z - (sample.z ?? 0)) / scale + pivot * Math.sin(contact.slope),
    ).add(scratch.set(-pivot, 0, .080).applyQuaternion(shoe.quaternion));
  }

  function maxPelvisHeight(pelvis, side, shoe) {
    scratch.set(0, side * HIP_Y, 0).applyQuaternion(pelvis.quaternion);
    const dx = pelvis.position.x + scratch.x - shoe.position.x;
    const dy = pelvis.position.y + scratch.y - shoe.position.y;
    return shoe.position.z - scratch.z + Math.sqrt(Math.max(0, reachLimit ** 2 - dx ** 2 - dy ** 2));
  }

  function standFoot(actor, shoe, x, side, yaw) {
    pointOnRoute(actor.route, actor.travel + x * actor.scale, contact);
    shoe.quaternion.setFromAxisAngle(Z, side * .14 + .15 * yaw)
      .multiply(q.setFromAxisAngle(Y, -contact.slope));
    shoe.position.set(x, side * .094, (contact.z - actor.sample.z) / actor.scale)
      .add(scratch.set(0, 0, .080).applyQuaternion(shoe.quaternion));
  }

  function leg(hip, knee, shoe, pelvis, side) {
    hip.position.copy(scratch.set(0, side * HIP_Y, 0).applyQuaternion(pelvis.quaternion)).add(pelvis.position);
    axis.subVectors(shoe.position, hip.position);
    const reach = axis.length();
    axis.divideScalar(reach);
    const d = Math.min(reach, reachLimit);
    const along = (d * d + THIGH * THIGH - SHIN * SHIN) / (2 * d);
    const rise = Math.sqrt(Math.max(0, THIGH * THIGH - along * along));
    forward.copy(X).applyQuaternion(pelvis.quaternion);
    forward.addScaledVector(axis, -forward.dot(axis)).normalize();
    knee.position.copy(hip.position).addScaledVector(axis, along).addScaledVector(forward, rise);
    downFrame(hip, knee.position);
    downFrame(knee, shoe.position);
  }

  function arm(torso, upper, lower, side, t, rest, grip) {
    const swing = side * Math.cos(t + TAU * (running ? .066 : .015));
    const shoulderSwing = rest ? Math.max(-.30, Math.min(.27, -1.09 * (rest[side === 1 ? 3 : 4] - rest[0]))) - .036
      : running ? -.038 - .59 * swing : -.042 - .305 * swing;
    const armSpread = side * (rest ? .103 : (running ? .121 : .090) + .020 * (1 - swing));
    const elbowBend = rest ? .24 : running ? 1.36 - .16 * swing : .225 - .085 * swing;
    upper.position.copy(scratch.set(0, side * .175, .470).applyQuaternion(torso.quaternion)).add(torso.position);
    upper.quaternion.copy(torso.quaternion).multiply(q.setFromAxisAngle(Y, -shoulderSwing))
      .multiply(roll.setFromAxisAngle(X, armSpread));
    if (grip) {
      heldArm.setFromAxisAngle(Y, .16).multiply(q.setFromAxisAngle(X, .138));
      upper.quaternion.slerp(heldArm, grip);
    }
    lower.position.copy(scratch.set(0, 0, -UPPER_ARM).applyQuaternion(upper.quaternion)).add(upper.position);
    lower.quaternion.copy(upper.quaternion).multiply(q.setFromAxisAngle(Y, -elbowBend))
      .multiply(roll.setFromAxisAngle(X, -side * (running ? .23 : .085)))
      .multiply(q.setFromAxisAngle(Z, side * (running ? .21 : .065)));
    if (grip) lower.quaternion.slerp(heldArm.setFromAxisAngle(Y, -2.05), grip);
  }

  return (actor, idle = false, rain = 0) => {
    const distance = running ? STRIDE : actor.stride;
    const phase = wrap(actor.travel / (distance * actor.scale) + actor.phase, 1);
    const t = phase * TAU;
    const stride = Math.sin(t), sway = Math.cos(t), twice = Math.sin(2 * t);
    const [pelvis, torso, head, leftHip, leftKnee, leftShoe, rightHip, rightKnee, rightShoe,
      leftShoulder, leftElbow, rightShoulder, rightElbow, umbrella] = actor.mesh.skeleton.bones;
    const rest = idle ? actor.rest : null;
    if (rest) {
      const [x, y, dz, left, right, yaw] = rest;
      pelvis.position.set(x, y, .920 + dz);
      pelvis.quaternion.setFromAxisAngle(Z, -.58 * yaw).multiply(q.setFromAxisAngle(X, 1.3 * y));
      standFoot(actor, leftShoe, left, 1, yaw);
      standFoot(actor, rightShoe, right, -1, yaw);
    } else {
      const z = running ? .827 + .045 * Math.cos(2 * (t - .396 * TAU))
        : .857 + .025 * Math.cos(2 * (t - .258 * TAU));
      pelvis.position.set(.010 * twice, (running ? .013 : .021) * stride, z);
      pelvis.quaternion.setFromAxisAngle(Z, -(running ? .086 : .105) * sway)
        .multiply(q.setFromAxisAngle(X, (running ? .040 : .052) * stride));
      foot(actor, phase, 1, leftShoe, distance);
      foot(actor, phase, -1, rightShoe, distance);
    }
    if (!running) {
      pelvis.position.z = Math.min(pelvis.position.z,
        maxPelvisHeight(pelvis, 1, leftShoe), maxPelvisHeight(pelvis, -1, rightShoe));
    }
    torso.position.copy(pelvis.position);
    const torsoYaw = rest ? rest[5] : (running ? .118 : .110) * sway;
    const torsoRoll = rest ? -1.6 * rest[1] : -(running ? .032 : .037) * stride;
    const lean = rest ? .037 : running ? .177 - .028 * twice : .043 - .018 * twice;
    torso.quaternion.setFromAxisAngle(Z, torsoYaw).multiply(q.setFromAxisAngle(X, torsoRoll))
      .multiply(q.setFromAxisAngle(Y, lean));
    head.position.copy(NECK).applyQuaternion(torso.quaternion).add(torso.position);
    const headYaw = rest ? 1.65 * rest[5] - .04 : (running ? .025 : .041) * sway;
    head.quaternion.setFromAxisAngle(Z, headYaw).multiply(q.setFromAxisAngle(X, idle ? 0 : -.012 * stride))
      .multiply(q.setFromAxisAngle(Y, rest ? .013 : (running ? .035 : .014) - .014 * twice));
    leg(leftHip, leftKnee, leftShoe, pelvis, 1);
    leg(rightHip, rightKnee, rightShoe, pelvis, -1);
    arm(torso, leftShoulder, leftElbow, 1, t, rest, smooth(0, .43, rain));
    arm(torso, rightShoulder, rightElbow, -1, t, rest, 0);
    if (umbrella && rain > 0) {
      umbrella.position.copy(scratch.set(.009, -.004, -.278).applyQuaternion(leftElbow.quaternion)).add(leftElbow.position);
      umbrella.rotation.set(idle ? 0 : .030 * stride, -.026, 0);
      const span = Math.max(.012, smooth(.43, .96, rain));
      umbrella.scale.set(span, span, Math.max(.018, smooth(.07, .60, rain)));
    }
    return phase;
  };
}

function swiftPoint(bird, seconds) {
  const a = FLIGHT_OMEGA * (seconds - bird.delay) - .9;
  const sin = Math.sin(a), cos = Math.cos(a);
  const ripple = 2 * a + .35;
  const dive = Math.max(0, -Math.cos(a - .10));
  const rx = 23.8 + bird.across, ry = 21.45 + .70 * bird.across;
  const dx = -rx * sin + 4 * Math.cos(ripple);
  const dy = ry * cos - 4 * sin + 3.6 * Math.cos(2 * a);
  const dz = 1.35 * Math.cos(a + .35) + 1.9 * Math.cos(2 * a - .65)
    - 26.5 * dive ** 9 * Math.sin(a - .10);
  const planarSpeed = Math.hypot(dx, dy);
  const ddx = -rx * cos - 8 * Math.sin(ripple);
  const ddy = -ry * sin - 4 * cos - 7.2 * Math.sin(2 * a);
  const banking = Math.atan2(FLIGHT_OMEGA ** 2 * (dx * ddy - dy * ddx), 9.81 * planarSpeed);
  const { position, rotation } = bird.mesh;
  position.set(334 + rx * cos + 2 * Math.sin(ripple), -47 + ry * sin + 4 * cos + 1.8 * Math.sin(2 * a),
    5.8 + 1.35 * Math.sin(a + .35) + .95 * Math.sin(2 * a - .65) - 2.65 * dive ** 10 + bird.height);
  rotation.set(-banking, -Math.atan2(dz, planarSpeed), Math.atan2(dy, dx), 'ZYX');
  return a;
}

function swiftPose(bird, a, seconds) {
  const flap = smooth(-.35, .43, Math.cos(4 * a + bird.phase) + .3 * Math.sin(7 * a + 2 * bird.phase));
  const beat = TAU * (seconds * (4.1 + .28 * bird.scale) + bird.phase);
  const shoulder = .065 + flap * (.69 * Math.sin(beat) + .15 * Math.sin(2 * beat - .4));
  const wrist = flap * (.38 * Math.sin(beat - .94) - .18);
  for (const [side, upper, outer, offset] of bird.wings) {
    upper.quaternion.setFromAxisAngle(X, side * shoulder);
    outer.position.copy(offset).applyQuaternion(upper.quaternion).add(upper.position);
    outer.rotation.set(side * (shoulder + wrist), 0, side * (.065 - flap * .12 * Math.cos(beat)), 'XYZ');
  }
  bird.mesh.skeleton.bones[5].rotation.y = .11 * Math.cos(2 * a + .4) + .036 * flap * Math.cos(beat);
}

function groundShadows(count, name = '跑步同学贴地影') {
  const segments = 16;
  const positions = [], colors = [], indices = [];
  const rings = [[0, .89], [.29, .65], [.65, .20], [1, 0]];
  for (const [radius, alpha] of rings) {
    for (let j = 0; j < segments; j++) {
      const a = j * TAU / segments;
      positions.push(radius * Math.cos(a), radius * Math.sin(a), 0);
      colors.push(1, 1, 1, alpha);
    }
  }
  for (let ring = 0; ring < rings.length - 1; ring++) {
    for (let j = 0; j < segments; j++) {
      const a = ring * segments + j, b = ring * segments + (j + 1) % segments;
      indices.push(a, a + segments, b + segments, a, b + segments, b);
    }
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(new Float32Array(positions), 3));
  geometry.setAttribute('color', new BufferAttribute(new Float32Array(colors), 4));
  geometry.setIndex(indices);
  const material = new MeshBasicMaterial({
    vertexColors: true, color: 0x302426, opacity: .33, transparent: true, depthWrite: false,
  });
  const mesh = new InstancedMesh(geometry, material, count);
  mesh.name = name;
  mesh.layers.set(LIFE_LAYER);
  mesh.instanceMatrix.setUsage(DynamicDrawUsage);
  mesh.frustumCulled = false;
  mesh.count = 0;
  return mesh;
}

/** Pass the outdoor Three.js camera and elapsed seconds before world.render. */
export function createLife(scene, atlas) {
  const data = atlas?.life;
  if (data?.version !== 1) return { step: () => false };
  const studentAssets = Array.isArray(data.students) ? data.students.map((record) => geometryFrom(record)).filter(Boolean) : [];
  const swiftAsset = geometryFrom(data.swift, true);
  const walkingAssets = (Array.isArray(data.walkers) ? data.walkers.slice(0, 4) : []).flatMap((record) => {
    const geometry = geometryFrom(record, false, true);
    if (!geometry || !Number.isInteger(record.dry) || record.dry < 3 || record.dry % 3 || record.dry > geometry.index.count) return [];
    const validRest = Array.isArray(record.rest) && record.rest.length === 6
      && record.rest.every((value) => Number.isFinite(value) && Math.abs(value) < .45);
    return [{ geometry, dry: record.dry, rest: validRest ? record.rest : DEFAULT_REST }];
  });
  if (!studentAssets.length && !swiftAsset && !walkingAssets.length) return { step: () => false };
  const compact = atlas.trianglesInScene > 4_500_000
    || (globalThis.matchMedia?.('(pointer: coarse), (max-width: 639px)')?.matches ?? false);

  const group = new Group();
  group.name = '室外动态场景';
  const runnerMaterial = new MeshStandardMaterial({ vertexColors: true, roughness: .86 });
  const swiftMaterial = new MeshStandardMaterial({ vertexColors: true, roughness: .92, side: DoubleSide });
  const runners = studentAssets.length ? TRACKS.flatMap(({ name, x, y, angle, runners }, index) => runners.map((cue, i) => {
    const [lane, start, speed, scale, phase] = cue;
    const route = { x, y, angle, radius: 36.50 + (lane - .5) * 1.22, cos: Math.cos(angle), sin: Math.sin(angle) };
    const mesh = skinnedActor(studentAssets[(index + i) % studentAssets.length], runnerMaterial,
      STUDENT_PIVOTS, `${name} · 跑步同学 ${i + 1}`, scale);
    return { route, mesh, start, speed, scale, phase, sample: { x: 0, y: 0, heading: 0 }, travel: 0 };
  })) : [];
  const birds = swiftAsset ? FLOCK.map(([delay, across, height, scale, phase], i) => {
    const mesh = skinnedActor(swiftAsset, swiftMaterial, SWIFT_PIVOTS, `梦云湖 · 飞鸟 ${i + 1}`, scale);
    const [, left, leftWrist, right, rightWrist] = mesh.skeleton.bones;
    const wings = [[1, left, leftWrist, SWIFT_PIVOTS[2].clone().sub(SWIFT_PIVOTS[1])],
      [-1, right, rightWrist, SWIFT_PIVOTS[4].clone().sub(SWIFT_PIVOTS[3])]];
    return { mesh, delay, across, height, scale, phase, wings };
  }) : [];
  const walkingPivots = [...STUDENT_PIVOTS, UMBRELLA_HANDLE];
  const walking = createWalkers(walkingAssets, data.lakeWalk, compact,
    (geometry, material, name, scale) => skinnedActor(geometry, material, walkingPivots, name, scale),
    studentPose(walkPoint, false));

  const shadow = runners.length ? groundShadows(runners.length) : null;
  const walkerShadows = walking ? groundShadows(walking.actors.length, '步行同学贴地影') : null;
  for (const { mesh } of [...runners, ...birds]) group.add(mesh);
  if (shadow) group.add(shadow);
  if (walking) {
    for (const { mesh } of walking.actors) group.add(mesh);
    group.add(walkerShadows);
  }
  scene.add(group);

  const runnerRange = compact ? 294 : 335;
  // The portrait lake orbit backs away to about 197 m from the landmark.
  const birdRange = compact ? 228 : 245;
  const nearEye = new Vector3();
  const frustum = new Frustum();
  const viewProjection = new Matrix4();
  const bounds = new Sphere();
  const shade = new Object3D();
  const walkerShade = new Object3D();
  const poseRunner = studentPose(trackPoint, true);
  let time = 0;
  let lastStaticRain = null, staticCamera;
  const staticView = new Matrix4(), staticProjection = new Matrix4();

  function visible(x, y, z, radius, range) {
    bounds.center.set(x, y, z);
    bounds.radius = radius;
    return bounds.center.distanceToSquared(nearEye) < range * range && frustum.intersectsSphere(bounds);
  }

  function placeWalkingShadow(index, { x, y, z, heading, slope }, scale, fade) {
    const size = scale * Math.sqrt(fade);
    walkerShade.position.set(x, y, z + .012);
    walkerShade.rotation.set(0, -slope, heading, 'ZYX');
    walkerShade.scale.set(.46 * size, .27 * size, 1);
    walkerShade.updateMatrix();
    walkerShadows.setMatrixAt(index, walkerShade.matrix);
  }

  function step(seconds, camera, motionAllowed, wetRain = false) {
    if (!camera?.isCamera || globalThis.document?.hidden) {
      group.visible = false;
      return false;
    }
    group.visible = true;
    const animate = Boolean(motionAllowed) && Number.isFinite(seconds);
    if (animate) time = seconds;
    camera.layers.enable(LIFE_LAYER);
    camera.updateWorldMatrix(true, false);
    if (animate) staticCamera = null;
    else {
      if (staticCamera === camera && lastStaticRain === wetRain && staticView.equals(camera.matrixWorld)
          && staticProjection.equals(camera.projectionMatrix)) return false;
      staticCamera = camera;
      lastStaticRain = wetRain;
      staticView.copy(camera.matrixWorld);
      staticProjection.copy(camera.projectionMatrix);
    }
    nearEye.setFromMatrixPosition(camera.matrixWorld);
    frustum.setFromProjectionMatrix(viewProjection.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse),
      camera.coordinateSystem, camera.reversedDepth);
    let shadowCount = 0, birdVisible = false;

    for (const actor of runners) {
      const { route, sample, mesh, scale } = actor;
      mesh.visible = false;
      if (!visible(route.x, route.y, 1, 90, runnerRange + 90)) continue;
      actor.travel = actor.start + time * actor.speed;
      trackPoint(route, actor.travel, sample);
      if (!visible(sample.x, sample.y, 1, 1.2 * scale, runnerRange)) continue;
      mesh.visible = true;
      mesh.position.set(sample.x, sample.y, TRACK_HEIGHT);
      mesh.rotation.z = sample.heading;
      const phase = poseRunner(actor);
      const stance = wrap(phase, .5);
      const flying = smooth(STANCE, .415, stance) * (1 - smooth(.43, .5, stance));
      shade.position.set(sample.x, sample.y, SHADOW_HEIGHT);
      shade.rotation.z = sample.heading;
      shade.scale.set(scale * (.57 + .09 * flying), scale * (.27 + .05 * flying), 1);
      shade.updateMatrix();
      shadow.setMatrixAt(shadowCount++, shade.matrix);
    }
    if (shadow) {
      shadow.count = shadowCount;
      if (shadowCount) shadow.instanceMatrix.needsUpdate = true;
    }

    const lakeInRange = birds.length && visible(327, -47, 5, 54, birdRange + 54);
    for (const bird of birds) {
      const { mesh, scale } = bird;
      mesh.visible = false;
      if (!lakeInRange) continue;
      const a = swiftPoint(bird, time);
      const { x, y, z } = mesh.position;
      if (!visible(x, y, z, .40 * scale, birdRange)) continue;
      mesh.visible = true;
      swiftPose(bird, a, time);
      birdVisible = true;
    }
    let pedestrians = 0;
    if (walking) {
      pedestrians = walking.step(time, animate, wetRain, nearEye, visible, placeWalkingShadow);
      walkerShadows.count = pedestrians;
      if (pedestrians) walkerShadows.instanceMatrix.needsUpdate = true;
    }
    return animate && (shadowCount > 0 || birdVisible || pedestrians > 0);
  }

  return { step };
}
