import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { gunzipSync } from 'node:zlib';
import {
  Color, DynamicDrawUsage, Group, Matrix4, OrthographicCamera, PerspectiveCamera, Scene, Vector3,
} from 'three';
import { createTraffic } from '../src/traffic.js';
import { AtlasCamera } from '../src/camera.js';
import { landmarks } from '../src/places.js';

const json = await readFile(new URL('../../work/traffic-web/traffic.json', import.meta.url)).catch((error) => {
  if (error.code !== 'ENOENT') throw error;
  return null;
});
const data = json && JSON.parse(json);
const requiresData = { skip: !data && 'Generate work/traffic-web/traffic.json with atlas/traffic-data.py' };
const matrix = new Matrix4();
const at = (x, y, z) => new Vector3(x, y, z);

function cameraAt(eye, target, fov = 60, aspect = 1.65) {
  const camera = new PerspectiveCamera(fov, aspect, .12, 18500);
  camera.position.set(...eye);
  camera.up.set(0, 0, 1);
  camera.lookAt(...target);
  return camera;
}

function fixture(traffic = data, extra = {}) {
  const scene = new Scene();
  const { step } = createTraffic(scene, { ...extra, traffic });
  const group = scene.children[0];
  const [paint, trim, wheels, lights, shade] = group.children;
  return { scene, step, group, paint, trim, wheels, lights, shade };
}

function isolated(id) {
  const route = data.routes.find((entry) => entry.id === id);
  const traffic = { ...data, routes: [{ ...route, cars: [[0, '#9da7ac']] }] };
  return { ...fixture(traffic), route };
}

function position(mesh, index = 0) {
  mesh.getMatrixAt(index, matrix);
  return new Vector3().setFromMatrixPosition(matrix);
}

function sample(path, seconds) {
  const duration = path.at(-1)[0];
  const t = (seconds % duration + duration) % duration;
  const next = path.findIndex((k) => k[0] > t);
  const a = path[next - 1], b = path[next];
  return a.map((v, i) => v + (b[i] - v) * (t - a[0]) / (b[0] - a[0]));
}

function findEast(path, x) {
  for (let i = 1; i < path.length; i++) {
    const a = path[i - 1], b = path[i];
    if (a[1] <= x && x <= b[1] && a[1] < b[1]) {
      return a[0] + (b[0] - a[0]) * (x - a[1]) / (b[1] - a[1]);
    }
  }
  throw new Error(`No eastbound waypoint at x=${x}`);
}

function versions(group) {
  return group.children.map((mesh) => mesh.instanceMatrix.version);
}

test('missing or unsupported inline data leaves the supplied scene alone', () => {
  for (const atlas of [undefined, {}, { traffic: null }, { traffic: { version: 2, routes: [] } },
    { traffic: { version: 1, routes: [{}] } }, { traffic: { version: 1, routes: null } }]) {
    const scene = new Scene();
    const existing = new Group();
    scene.add(existing);
    const { step } = createTraffic(scene, atlas);
    assert.equal(step(3, cameraAt([610, -230, 5], [600, -225, 0]), true), false);
    assert.deepEqual(scene.children, [existing]);
  }
});

test('bad path closure, attributes and future data never leave partial meshes', requiresData, () => {
  const invalidPath = structuredClone(data);
  invalidPath.routes[0].path.at(-1)[1] += 3;
  const invalidMesh = structuredClone(data);
  invalidMesh.model.wheel.i = '//////8A';
  const badPaint = structuredClone(data);
  badPaint.routes[0].cars[0][1] = '';
  const duplicate = { ...data, routes: [data.routes[0], data.routes[0]] };
  for (const traffic of [invalidPath, invalidMesh, badPaint, duplicate]) {
    const scene = new Scene();
    assert.equal(createTraffic(scene, { traffic }).step(0, null, true), false);
    assert.equal(scene.children.length, 0);
  }
});

test('eight cars reuse four indexed geometries and a local shadow batch', requiresData, () => {
  assert.ok(json.length < 100_000);
  const { group, paint, trim, wheels, lights, shade } = fixture();
  assert.deepEqual(data.routes.map((route) => [route.id, route.cars.length]), [['dajian', 4], ['minda', 4]]);
  assert.equal(group.children.length, 5);
  assert.equal(paint.instanceMatrix.count, 8);
  assert.equal(wheels.instanceMatrix.count, 32);
  assert.equal(shade.material.depthWrite, false);
  assert.equal(shade.material.depthTest, true);
  assert.equal(shade.geometry.getAttribute('color').itemSize, 4);
  assert.ok(trim.material.isMeshStandardMaterial && trim.material.fog);
  assert.ok(lights.material.isMeshBasicMaterial && lights.material.fog);
  assert.equal(wheels.receiveShadow, true);
  const trianglesPerCar = (paint.geometry.index.count + trim.geometry.index.count
    + 4 * wheels.geometry.index.count + lights.geometry.index.count + shade.geometry.index.count) / 3;
  assert.ok(trianglesPerCar < 2600, `${trianglesPerCar} triangles per car`);
  for (const mesh of group.children) {
    assert.equal(mesh.count, 0);
    assert.equal(mesh.castShadow, false);
    assert.equal(mesh.instanceMatrix.usage, DynamicDrawUsage);
    assert.equal(mesh.material.map, null);
  }
});

test('the actual gate and underpass presets see traffic on a layer outside reflection rendering', requiresData, async () => {
  const source = await readFile(new URL('../../work/scene.gz', import.meta.url)).catch((error) => {
    if (error.code !== 'ENOENT') throw error;
    return null;
  });
  if (!source) return;
  const { views } = JSON.parse(gunzipSync(source));
  const reflection = new PerspectiveCamera();
  const viewMap = new Map(views.map((view) => [view.name, view]));
  for (const [name, id, roadY, height] of [['南大门', 'gate', -220., 0.], ['民大路广场', 'minda', 122., -6.]]) {
    const { eye, target, fov } = views.find((view) => view.name === name);
    const camera = cameraAt(eye, target, fov);
    const { step, group, paint, trim, wheels, lights } = fixture();
    assert.equal(step(0, camera, true), true, name);
    assert.ok(paint.count >= 1);
    assert.equal(trim.count, paint.count);
    assert.equal(lights.count, paint.count);
    assert.equal(wheels.count, 4 * paint.count);
    for (let i = 0; i < paint.count; i++) {
      const car = position(paint, i);
      assert.ok(Math.abs(car.y - roadY) < 11 && Math.abs(car.z - height) < 1, name);
    }
    for (const mesh of group.children) {
      assert.equal(camera.layers.test(mesh.layers), true);
      assert.equal(reflection.layers.test(mesh.layers), false);
    }
    const place = landmarks.find((entry) => entry.id === id);
    for (const aspect of [1.65, .55]) {
      const pose = AtlasCamera.prototype.placePose.call({ aspect, views: viewMap }, place);
      const { target, yaw, pitch, distance, fov: field } = pose;
      const eye = target.clone().addScaledVector(
        new Vector3(Math.sin(yaw) * Math.cos(pitch), Math.cos(yaw) * Math.cos(pitch), Math.sin(pitch)),
        distance,
      );
      const orbit = cameraAt(eye.toArray(), target.toArray(), field, aspect);
      orbit.near = Math.max(.28, distance * .028);
      orbit.updateProjectionMatrix();
      const cast = fixture(data, { trianglesInScene: aspect < 1 ? 4_600_000 : 0 });
      assert.equal(cast.step(0, orbit, true), true, `${id} orbit at aspect ${aspect}`);
    }
  }
});

test('pause, frozen camera ticks and night changes never upload fresh motion', requiresData, () => {
  const camera = cameraAt([612, -257, 10], [605, -192, 8.7], 42);
  const { group, step, paint, lights, shade } = fixture();
  assert.equal(step(0, camera, true), true);
  const original = position(paint);
  const first = versions(group);
  const color = new Color();
  paint.getColorAt(0, color);
  assert.notEqual(color.getHex(), 0xffffff);
  assert.equal(step(0, camera, false, true), false);
  assert.equal(step(90, camera, false, true), false);
  assert.deepEqual(versions(group), first);
  assert.ok(position(paint).equals(original));
  assert.ok(lights.material.color.r > 1);
  assert.ok(shade.material.opacity < .31);
  assert.equal(step(90, camera, true, false), true);
  assert.deepEqual(versions(group), first);
  assert.ok(lights.material.color.r < 1);
  assert.equal(step(90.08, camera, true), true);
  assert.ok(position(paint).distanceTo(original) > .2);
  assert.ok(paint.instanceMatrix.version > first[0]);
  assert.equal(step(NaN, camera, true), false);
});

test('headlights are forward-facing warm lenses and tail lights have red-dominant tint', requiresData, () => {
  const { lights } = fixture();
  const geo = lights.geometry;
  const xyz = geo.getAttribute('position');
  const rgb = geo.getAttribute('color');
  let front = 0, back = 0;
  for (let i = 0; i < xyz.count; i++) {
    assert.ok(Math.abs(xyz.getX(i)) > 2.0);
    if (xyz.getX(i) > 0) {
      front++;
      assert.ok(rgb.getX(i) >= rgb.getY(i) && rgb.getY(i) > rgb.getZ(i));
      assert.ok(rgb.getY(i) > .55);
    } else {
      back++;
      assert.ok(rgb.getX(i) > 5 * rgb.getY(i) && rgb.getY(i) > rgb.getZ(i));
    }
  }
  assert.ok(front > 0 && back > 0);
});

test('rear-facing, far, high, nadir and hidden views stop requesting frames', requiresData, () => {
  const { group, step, paint } = fixture();
  assert.equal(step(0, cameraAt([613, -255, 7], [605, -222, .8]), true), true);
  const cameras = [
    cameraAt([615, -295, 8], [618, -375, 8], 50),
    cameraAt([615, -690, 20], [615, -220, 4], 55),
    cameraAt([610, -220, 160], [610, -220.01, 0], 52),
    cameraAt([611, -415, 201], [611, -221, 0], 40),
    null,
  ];
  const map = new OrthographicCamera(-500, 500, 500, -500, .1, 5000);
  map.position.set(610, -220, 300);
  map.lookAt(610, -220, 0);
  cameras.push(map);
  for (const camera of cameras) {
    assert.equal(step(0, camera, true), false);
    assert.equal(paint.count, 0);
    assert.equal(group.visible, false);
  }
  const original = Object.getOwnPropertyDescriptor(globalThis, 'document');
  const near = cameraAt([615, -255, 7], [610, -225, .8]);
  Object.defineProperty(globalThis, 'document', { value: { hidden: true }, configurable: true });
  try {
    assert.equal(step(1, near, true), false);
    assert.equal(paint.count, 0);
  } finally {
    if (original) Object.defineProperty(globalThis, 'document', original);
    else delete globalThis.document;
  }
  assert.equal(step(1, near, true), true);
});

test('small screens have shorter car and contact-shadow cutoffs', requiresData, () => {
  const normal = isolated('dajian');
  const short = fixture({ ...data, routes: [{ ...normal.route, cars: [[0, '#9da7ac']] }] },
    { trianglesInScene: 4_600_000 });
  const [, x, y, z] = normal.route.path[0];
  const far = cameraAt([x, y - 242, 8], [x, y, z]);
  assert.equal(normal.step(0, far, true), true);
  assert.equal(normal.shade.count, 0);
  assert.equal(short.step(0, far, true), false);
  const between = cameraAt([x, y - 86, 5], [x, y, z + .7]);
  assert.equal(normal.step(0, between, true), true);
  assert.equal(short.step(0, between, true), true);
  assert.equal(normal.shade.count, 1);
  assert.equal(short.shade.count, 0);
});

test('near-eye suppression and recovery are local to the camera and do not move the vehicle', requiresData, () => {
  const { step, paint, route } = isolated('dajian');
  const [, x, y, z] = route.path[0];
  const near = cameraAt([x, y - 1.15, z + 1.65], [x, y, z + .6]);
  assert.equal(step(0, near, true), false);
  assert.equal(paint.count, 0);
  const justOutside = cameraAt([x, y - 1.52, z + 1.65], [x, y, z + .6]);
  assert.equal(step(0, justOutside, true), false); // hysteresis around the threshold
  const clearing = cameraAt([x, y - 2.1, z + 1.65], [x, y, z + .6]);
  assert.equal(step(0, clearing, true), true);
  assert.ok(position(paint).distanceTo(at(x, y, z)) < .0001);
});

test('city mode culls only the continuation that depends on district asphalt', requiresData, () => {
  const { step, paint, route } = isolated('minda');
  const [, x, y, z] = route.path[0];
  const camera = cameraAt([x + 5, y - 9, z + 3], [x, y, z + .7]);
  assert.equal(step(0, camera, true, false, true), true);
  assert.equal(step(0, camera, true, false, false), false);
  assert.equal(paint.count, 0);
  const time = findEast(route.path, -150);
  const [, east, lane, bottom] = sample(route.path, time);
  const ramp = cameraAt([east + 7, lane - 10, bottom + 4], [east, lane, bottom + .6]);
  assert.equal(step(time, ramp, true, false, false), true);
  assert.equal(paint.count, 1);
});

test('the central slab culls traffic from above and allows the same car to be seen through the tunnel', requiresData, () => {
  const { step, paint, route } = isolated('minda');
  const time = findEast(route.path, 331);
  const [, x, y, z] = sample(route.path, time);
  const covered = cameraAt([x - 16, 122, 11], [x, y, z + .7]);
  assert.equal(step(time, covered, true), false);
  assert.equal(paint.count, 0);
  const tunnel = cameraAt([x - 26, y - .7, z + 1.9], [x, y, z + .6]);
  assert.equal(step(time, tunnel, true), true);
  assert.equal(paint.count, 1);
});

test('ramps pitch the chassis and both axles against their contact surface', requiresData, () => {
  const { step, paint, wheels, route } = isolated('minda');
  for (const x of [-50, 611]) {
    const time = findEast(route.path, x);
    const [, px, y, z, ground, pitch] = sample(route.path, time);
    const camera = cameraAt([px + 14, y - 7, z + 5], [px, y, z + .5]);
    assert.equal(step(time, camera, true), true);
    paint.getMatrixAt(0, matrix);
    const forward = new Vector3().setFromMatrixColumn(matrix, 0);
    assert.ok(Math.abs(forward.z - Math.sin(pitch)) < .0001);
    assert.ok(Math.abs(forward.z) > .024);
    const rear = position(wheels);
    const front = position(wheels, 2);
    assert.ok(Math.abs((front.z - rear.z) - 2.68 * forward.z) < .0001);
    assert.ok(Math.abs((front.z + rear.z) / 2 - .322 - ground) < .017);
    assert.equal(Math.sign(front.z - rear.z), x < 0 ? -1 : 1);
  }
});

test('front wheel tread angles follow a turn while both rear treads stay aligned', requiresData, () => {
  const { step, paint, wheels, route } = isolated('dajian');
  const turn = route.path.find(([, x, , , , , yaw]) => x > 930 && yaw > 1.);
  assert.ok(turn);
  const [time, x, y, z] = turn;
  const camera = cameraAt([x, y - 17, z + 8], [x, y, z + .6]);
  assert.equal(step(time, camera, true), true);
  paint.getMatrixAt(0, matrix);
  const inverse = matrix.clone().invert();
  const axes = [0, 1, 2, 3].map((i) => {
    wheels.getMatrixAt(i, matrix);
    return new Vector3().setFromMatrixColumn(matrix.premultiply(inverse), 1);
  });
  assert.ok(Math.abs(axes[0].x) < 1e-5 && Math.abs(axes[1].x) < 1e-5);
  assert.ok(Math.abs(axes[2].x) > .10 && Math.abs(axes[3].x) > .10);
  assert.ok(Math.abs(axes[3].x) > Math.abs(axes[2].x), 'inner front wheel turns farther');
});

test('phased cars stay clear of each other throughout each circuit', requiresData, () => {
  for (const { id, path, cars } of data.routes) {
    const period = path.at(-1)[0];
    let separation = Infinity;
    for (let t = 0; t < period; t += .08) {
      const centres = cars.map(([phase]) => sample(path, t + phase * period));
      for (let i = 0; i < centres.length; i++) {
        for (let j = 0; j < i; j++) {
          separation = Math.min(separation, Math.hypot(
            centres[i][1] - centres[j][1], centres[i][2] - centres[j][2],
          ));
        }
      }
    }
    // Twice the 2.50 m footprint radius plus manoeuvring clearance.
    assert.ok(separation > 6., `${id} minimum centre clearance ${separation} m`);
  }
});

test('circuits retain chassis and wheel pose across their wrap and long-running sessions', requiresData, () => {
  for (const id of ['dajian', 'minda']) {
    const { step, paint, wheels, route } = isolated(id);
    const [, x, y, z] = route.path[0];
    const camera = cameraAt([x - 6, y - 22, z + 7], [x, y, z + .4]);
    const duration = route.path.at(-1)[0];
    assert.equal(step(duration - .006, camera, true), true);
    const last = position(paint);
    wheels.getMatrixAt(0, matrix);
    const leftRim = new Vector3(.18, 0, 0).applyMatrix4(matrix);
    assert.equal(step(duration + .006, camera, true), true);
    const first = position(paint);
    wheels.getMatrixAt(0, matrix);
    const rightRim = new Vector3(.18, 0, 0).applyMatrix4(matrix);
    assert.ok(first.distanceTo(last) < .11, id);
    assert.ok(rightRim.distanceTo(leftRim) < .11, id);
    assert.equal(step(duration * 1000 + .006, camera, true), true);
    assert.ok(position(paint).distanceTo(first) < .0001, id);
  }
});
