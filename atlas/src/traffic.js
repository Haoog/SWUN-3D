import {
  Box3, BufferAttribute, BufferGeometry, Color, DynamicDrawUsage, Frustum, Group,
  InstancedMesh, Matrix4, MeshBasicMaterial, MeshStandardMaterial, Quaternion, Sphere, Vector3,
} from 'three';

// Layer 0 feeds the cached planar reflection. The outdoor camera enables this
// separate layer on demand, and the cars never ask for a new sun shadow map.
const TRAFFIC_LAYER = 28;
const TAU = 2 * Math.PI;
const AXLE = 1.34;
const HUB_HEIGHT = .322;
const WHEEL_Y = .799;
const AXLES = [-AXLE, AXLE];
const SIDES = [-1, 1];
const Y = new Vector3(0, 1, 0);
const Z = new Vector3(0, 0, 1);
const ONE = new Vector3(1, 1, 1);
const ROUTE_IDS = new Set(['dajian', 'minda']);

const inactive = () => ({ step: () => false });
const mix = (a, b, u) => a + (b - a) * u;
const mod = (value, period) => {
  const r = value % period;
  return r < 0 ? r + period : r;
};

function bytes(value) {
  if (typeof value !== 'string' || value.length > 120_000) throw new Error('Invalid traffic buffer');
  if (typeof Uint8Array.fromBase64 === 'function') return Uint8Array.fromBase64(value);
  return Uint8Array.from(atob(value), (char) => char.charCodeAt(0));
}

function modelGeometry(record, lit, tinted) {
  if (!record) throw new Error('Missing traffic geometry');
  const p = bytes(record.p);
  const i = bytes(record.i);
  const n = lit ? bytes(record.n) : null;
  const c = tinted ? bytes(record.c) : null;
  const count = p.length / 6;
  if (!p.length || p.length % 6 || !i.length || i.length % 6
      || (n && n.length !== count * 3) || (c && c.length !== p.length)) {
    throw new Error('Uneven traffic mesh attributes');
  }

  const shorts = (buffer) => new DataView(buffer.buffer, buffer.byteOffset, buffer.byteLength);
  const vertices = shorts(p);
  const index = shorts(i);
  const coords = Float32Array.from({ length: count * 3 }, (_, j) => vertices.getInt16(2 * j, true) * .0001);
  const faces = Uint16Array.from({ length: i.length / 2 }, (_, j) => index.getUint16(2 * j, true));
  if (faces.some((j) => j >= count)) throw new Error('Traffic index out of range');

  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(coords, 3));
  geometry.setIndex(new BufferAttribute(faces, 1));
  if (n) geometry.setAttribute('normal', new BufferAttribute(new Int8Array(n.buffer, n.byteOffset, n.length), 3, true));
  if (c) {
    const color = shorts(c);
    const rgb = Uint16Array.from({ length: count * 3 }, (_, j) => color.getUint16(2 * j, true));
    geometry.setAttribute('color', new BufferAttribute(rgb, 3, true));
  }
  return geometry;
}

function prepareRoute(record) {
  const { id, x, path, cars } = record ?? {};
  if (!ROUTE_IDS.has(id) || !Array.isArray(x) || x.length !== 2
      || !x.every(Number.isFinite) || !(x[0] < x[1]) || !Array.isArray(path)
      || path.length < 4 || path.length > 2500 || !Array.isArray(cars) || !cars.length || cars.length > 6) {
    throw new Error('Invalid traffic route');
  }
  const bounds = new Box3();
  const point = new Vector3();
  let time = -1, distance = -1;
  for (const knot of path) {
    if (!Array.isArray(knot) || knot.length !== 8 || !knot.every(Number.isFinite)
        || knot[0] <= time || knot[7] <= distance || Math.abs(knot[5]) > .5) {
      throw new Error('Invalid traffic waypoint');
    }
    const [at, px, py, z, , , , travelled] = knot;
    time = at;
    distance = travelled;
    bounds.expandByPoint(point.set(px, py, z + .75));
  }
  const start = path[0], end = path.at(-1);
  if (start[0] !== 0 || start[7] !== 0 || time < 10 || time > 1200 || distance < 20
      || Math.hypot(start[1] - end[1], start[2] - end[2], start[3] - end[3]) > .02
      || Math.abs(start[5] - end[5]) > .002
      || Math.abs(Math.sin((start[6] - end[6]) / 2)) > .002) {
    throw new Error('Open traffic circuit');
  }
  bounds.expandByScalar(2.5);
  const drivers = cars.map((row) => {
    if (!Array.isArray(row) || row.length !== 2 || !Number.isFinite(row[0])
        || row[0] < 0 || row[0] >= 1 || typeof row[1] !== 'string' || !/^#[\da-f]{6}$/i.test(row[1])) {
      throw new Error('Invalid traffic vehicle');
    }
    return { offset: row[0] * time, color: new Color(row[1]), close: false };
  });
  // Estimate curvature on both sides of each waypoint. The sample on the
  // other side of a lap uses the unwrapped heading and travelled distance.
  const headingChange = end[6] - start[6];
  const last = path.length - 1;
  const curvature = new Float32Array(path.length);
  for (let j = 0; j < last; j++) {
    const previous = path[j ? j - 1 : last - 1];
    const following = path[j + 1];
    const acrossSeam = j === 0;
    const angle = following[6] - previous[6] + (acrossSeam ? headingChange : 0);
    const length = following[7] - previous[7] + (acrossSeam ? distance : 0);
    curvature[j] = angle / length;
  }
  curvature[last] = curvature[0];
  const turns = Math.round(distance / (TAU * HUB_HEIGHT));
  return { id, x, path, bounds, curvature, drivers, period: time, spinPerMetre: TAU * turns / distance };
}

function onRoute(route, seconds, out) {
  const t = mod(seconds, route.period);
  const { path } = route;
  let lo = 0, hi = path.length - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >>> 1;
    if (path[mid][0] <= t) lo = mid;
    else hi = mid;
  }
  const a = path[lo], b = path[hi], u = (t - a[0]) / (b[0] - a[0]);
  out.x = mix(a[1], b[1], u);
  out.y = mix(a[2], b[2], u);
  out.z = mix(a[3], b[3], u);
  out.road = mix(a[4], b[4], u);
  out.pitch = mix(a[5], b[5], u);
  out.yaw = mix(a[6], b[6], u);
  out.curvature = mix(route.curvature[lo], route.curvature[hi], u);
  out.spin = mix(a[7], b[7], u) * route.spinPerMetre;
}

function contactShade() {
  const positions = [0, 0, 0];
  const colors = [1, 1, 1, 1];
  const faces = [];
  const sides = 12;
  for (const [radius, alpha] of [[.60, .83], [1, 0]]) {
    for (let i = 0; i < sides; i++) {
      const angle = i * TAU / sides;
      positions.push(Math.cos(angle) * radius, Math.sin(angle) * radius, 0);
      colors.push(1, 1, 1, alpha);
    }
  }
  for (let i = 0; i < sides; i++) {
    const a = i + 1, b = (i + 1) % sides + 1;
    faces.push(0, a, b, a, a + sides, b + sides, a, b + sides, b);
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new BufferAttribute(new Float32Array(positions), 3));
  geometry.setAttribute('color', new BufferAttribute(new Float32Array(colors), 4));
  geometry.setIndex(faces);
  return geometry;
}

// Test the roof plane only well inside the solid slab. Keep the portals
// open to low camera angles, including cars close to either mouth.
function behindDeck(eye, x, y, z) {
  if (eye.z < -.9 || x < 100 || x > 558 || z > -3.) return false;
  const t = (-1.16 - eye.z) / (z + 1.48 - eye.z);
  if (t <= 0 || t >= 1) return false;
  const roofX = mix(eye.x, x, t), roofY = mix(eye.y, y, t);
  return roofX > 99 && roofX < 559 && roofY > 109.5 && roofY < 134.5;
}

function batch(parent, name, geometry, material, capacity, receives = false) {
  const mesh = new InstancedMesh(geometry, material, capacity);
  mesh.name = name;
  mesh.layers.set(TRAFFIC_LAYER);
  mesh.castShadow = false;
  mesh.receiveShadow = receives;
  // step() packs only instances inside the viewing volume. Three need not
  // rebuild a spanning bounding sphere over the two separate road corridors.
  mesh.frustumCulled = false;
  mesh.instanceMatrix.setUsage(DynamicDrawUsage);
  mesh.count = 0;
  parent.add(mesh);
  return mesh;
}

function onFoot(eye, sample, driver) {
  if (eye.z < sample.z - .3 || eye.z > sample.z + 2.45) return (driver.close = false);
  const dx = eye.x - sample.x, dy = eye.y - sample.y;
  const c = Math.cos(sample.yaw), s = Math.sin(sample.yaw);
  const extra = driver.close ? .36 : 0;
  const inside = Math.abs(dx * c + dy * s) < 2.85 + extra && Math.abs(dy * c - dx * s) < 1.35 + extra;
  return (driver.close = inside);
}

/**
 * Install offline traffic from atlas.traffic. Call step before the outdoor
 * render and join its return value into the existing animation scheduler.
 * A disabled animation keeps its last phase and only refreshes when the host
 * next renders. Empty, remote and overhead views request no extra frame.
 */
export function createTraffic(scene, atlas) {
  const data = atlas?.traffic;
  if (data?.version !== 1 || !Array.isArray(data.routes) || !data.routes.length || data.routes.length > 2) return inactive();
  let routes, paintGeo, trimGeo, wheelGeo, lampGeo;
  try {
    routes = data.routes.map(prepareRoute);
    if (new Set(routes.map(({ id }) => id)).size !== routes.length) return inactive();
    const model = data.model;
    paintGeo = modelGeometry(model?.paint, true, false);
    trimGeo = modelGeometry(model?.trim, true, true);
    wheelGeo = modelGeometry(model?.wheel, true, true);
    lampGeo = modelGeometry(model?.lamps, false, true);
  } catch {
    for (const geometry of [paintGeo, trimGeo, wheelGeo, lampGeo]) geometry?.dispose();
    return inactive();
  }

  const group = new Group();
  group.name = '道路动态车辆';
  group.layers.set(TRAFFIC_LAYER);
  group.visible = false;
  const capacity = routes.reduce((n, route) => n + route.drivers.length, 0);
  const paint = batch(group, '车身 · 车漆', paintGeo,
    new MeshStandardMaterial({ color: '#ffffff', roughness: .36, metalness: .16 }), capacity, true);
  paint.setColorAt(capacity - 1, new Color(0xffffff));
  paint.instanceColor.setUsage(DynamicDrawUsage);
  const trim = batch(group, '车身 · 车窗与饰件', trimGeo,
    new MeshStandardMaterial({ vertexColors: true, roughness: .59 }), capacity, true);
  const wheels = batch(group, '四轮', wheelGeo,
    new MeshStandardMaterial({ vertexColors: true, roughness: .72 }), 4 * capacity, true);
  const lamps = batch(group, '暖白前灯与红尾灯', lampGeo,
    new MeshBasicMaterial({ vertexColors: true }), capacity);
  const shade = batch(group, '车辆贴地影', contactShade(),
    new MeshBasicMaterial({ vertexColors: true, color: '#241f22', transparent: true,
      depthWrite: false, opacity: .31 }), capacity);
  const movingBatches = [paint, trim, wheels, lamps];
  scene.add(group);

  const compact = (atlas.trianglesInScene > 4_500_000)
    || (globalThis.matchMedia?.('(pointer: coarse), (max-width: 639px)')?.matches ?? false);
  const vehicleRange2 = (compact ? 205 : 284) ** 2;
  const shadeRange2 = (compact ? 64 : 115) ** 2;
  const eye = new Vector3();
  const position = new Vector3();
  const shadowScale = new Vector3(2.5, 1.14, 1.);
  const sphere = new Sphere(new Vector3(), 2.50);
  const frustum = new Frustum();
  const projection = new Matrix4();
  const bodyMatrix = new Matrix4();
  const localMatrix = new Matrix4();
  const result = new Matrix4();
  const bodyOrientation = new Quaternion();
  const pitch = new Quaternion();
  const wheelRotation = new Quaternion();
  const spin = new Quaternion();
  const sample = {};
  const previousCars = new Array(capacity);
  const previousShadows = new Array(capacity);
  const previousTimes = new Float64Array(capacity).fill(NaN);
  const previousShadowTimes = new Float64Array(capacity).fill(NaN);
  let time = 0, offset = 0, paused = false, afterDark;

  function hide() {
    group.visible = false;
    paint.count = trim.count = wheels.count = lamps.count = shade.count = 0;
    return false;
  }

  function writeCar(slot) {
    const { x, y, z, yaw } = sample;
    bodyOrientation.setFromAxisAngle(Z, yaw).multiply(pitch.setFromAxisAngle(Y, -sample.pitch));
    bodyMatrix.compose(position.set(x, y, z), bodyOrientation, ONE);
    paint.setMatrixAt(slot, bodyMatrix);
    trim.setMatrixAt(slot, bodyMatrix);
    lamps.setMatrixAt(slot, bodyMatrix);

    let i = slot * 4;
    for (const axle of AXLES) {
      for (const side of SIDES) {
        // A proper 180-degree rotation makes the same rim face outward on
        // the other side. Its spin is reversed in the mirrored local frame.
        const bend = sample.curvature;
        const steer = axle > 0 ? Math.atan2(2 * AXLE * bend, 1 - side * WHEEL_Y * bend) : 0;
        wheelRotation.setFromAxisAngle(Z, steer + (side === 1 ? 0 : Math.PI))
          .multiply(spin.setFromAxisAngle(Y, side * sample.spin));
        localMatrix.compose(position.set(axle, side * WHEEL_Y, HUB_HEIGHT), wheelRotation, ONE);
        wheels.setMatrixAt(i++, result.multiplyMatrices(bodyMatrix, localMatrix));
      }
    }
  }

  function writeShade(slot) {
    bodyOrientation.setFromAxisAngle(Z, sample.yaw).multiply(pitch.setFromAxisAngle(Y, -sample.pitch));
    result.compose(position.set(sample.x, sample.y, sample.road + .028), bodyOrientation, shadowScale);
    shade.setMatrixAt(slot, result);
  }

  function step(seconds, camera, motionAllowed, night = false, cityVisible = true) {
    if (!camera?.isCamera || globalThis.document?.hidden) return hide();
    const animate = Boolean(motionAllowed) && Number.isFinite(seconds);
    if (!motionAllowed) paused = true;
    if (animate) {
      if (paused) offset = seconds - time;
      time = seconds - offset;
      paused = false;
    }
    camera.updateWorldMatrix(true, false);
    eye.setFromMatrixPosition(camera.matrixWorld);
    // Detailed low oblique views can see traffic. High nadir and plan views
    // gain no useful detail from animated cars this small.
    if (eye.z > (compact ? 155 : 185) || (eye.z > 47 && camera.matrixWorld.elements[10] > .952)) return hide();
    camera.layers.enable(TRAFFIC_LAYER);
    frustum.setFromProjectionMatrix(projection.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse),
      camera.coordinateSystem, camera.reversedDepth);
    let visible = 0, shadows = 0;
    let moved = false, shaded = false, repainted = false;
    for (const route of routes) {
      if (route.bounds.distanceToPoint(eye) ** 2 > vehicleRange2 || !frustum.intersectsBox(route.bounds)) continue;
      for (const driver of route.drivers) {
        onRoute(route, time + driver.offset, sample);
        const { x, y, z } = sample;
        if (!cityVisible && (x < route.x[0] || x > route.x[1])) continue;
        sphere.center.set(x, y, z + .75);
        const distance2 = eye.distanceToSquared(sphere.center);
        if (distance2 > vehicleRange2 || !frustum.intersectsSphere(sphere)
            || (route.id === 'minda' && behindDeck(eye, x, y, z)) || onFoot(eye, sample, driver)) continue;
        const freshSlot = previousCars[visible] !== driver;
        if (freshSlot) {
          paint.setColorAt(visible, driver.color);
          repainted = true;
        }
        if (freshSlot || previousTimes[visible] !== time) {
          writeCar(visible);
          previousCars[visible] = driver;
          previousTimes[visible] = time;
          moved = true;
        }
        visible++;
        if (distance2 < shadeRange2) {
          if (previousShadows[shadows] !== driver || previousShadowTimes[shadows] !== time) {
            writeShade(shadows);
            previousShadows[shadows] = driver;
            previousShadowTimes[shadows] = time;
            shaded = true;
          }
          shadows++;
        }
      }
    }
    if (!visible) return hide();
    group.visible = true;
    paint.count = trim.count = lamps.count = visible;
    wheels.count = visible * 4;
    shade.count = shadows;
    if (moved) {
      for (const mesh of movingBatches) mesh.instanceMatrix.needsUpdate = true;
    }
    if (shaded) shade.instanceMatrix.needsUpdate = true;
    if (repainted) paint.instanceColor.needsUpdate = true;
    if (afterDark !== Boolean(night)) {
      afterDark = Boolean(night);
      lamps.material.color.setScalar(afterDark ? 1.72 : .52);
      shade.material.opacity = afterDark ? .21 : .31;
    }
    return animate;
  }

  return { step };
}
