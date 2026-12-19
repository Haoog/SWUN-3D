import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { gunzipSync } from 'node:zlib';
import { DoubleSide, Matrix4, PerspectiveCamera, Scene, Vector3 } from 'three';
import { prepareAtlas } from '../data.mjs';
import { createLife } from '../src/life.js';
import { createNavigation } from '../src/navigation.js';
import { makeWalkRoutes, walkPoint } from '../src/walkers.js';
import { makeRayProbe } from './rays.mjs';

const json = await readFile(new URL('../../work/life/life.json', import.meta.url)).catch((error) => {
  if (error.code !== 'ENOENT') throw error;
  return null;
});
const assets = json && JSON.parse(json);
const requiresAssets = { skip: !assets && 'Regenerate work/life/life.json with atlas/life-data.py' };
const requiresWalkers = { skip: !assets?.walkers?.length && 'Regenerate work/life/life.json with atlas/life-data.py' };
let campus;
async function exportedCampus() {
  campus ??= readFile(new URL('../../work/scene.gz', import.meta.url)).then((gzip) => JSON.parse(gunzipSync(gzip)));
  return campus;
}

function cameraAt(eye, target, fov = 45) {
  const camera = new PerspectiveCamera(fov, 1.65, .12, 19000);
  camera.position.set(...eye);
  camera.up.set(0, 0, 1);
  camera.lookAt(...target);
  return camera;
}

function aerial(x, y, height = 125) {
  return cameraAt([x, y - .001, height], [x, y, 0], 78);
}

function fixture(options = {}) {
  const scene = new Scene();
  const life = createLife(scene, { life: assets, ...options });
  const group = scene.children[0];
  const runners = group.children.filter((mesh) => mesh.name.includes('跑步同学 '));
  const birds = group.children.filter((mesh) => mesh.name.includes('飞鸟'));
  const walkers = group.children.filter((mesh) => mesh.name.includes('步行同学 '));
  const shadow = group.children.find((mesh) => mesh.name === '跑步同学贴地影');
  const walkerShadows = group.children.find((mesh) => mesh.name === '步行同学贴地影');
  function step(seconds, camera, allowed = true, wetRain) {
    const active = life.step(seconds, camera, allowed, wetRain);
    scene.updateMatrixWorld(true);
    return active;
  }
  return { group, runners, birds, walkers, shadow, walkerShadows, step };
}

function approximately(actual, expected, tolerance = 1e-6) {
  assert.ok(Math.abs(actual - expected) <= tolerance, `${actual}, expected ${expected} ± ${tolerance}`);
}

test('optional, unsupported and damaged motion data leave the existing scene usable', () => {
  const camera = aerial(0, 0);
  for (const atlas of [undefined, {}, { life: { version: 2 } }, {
    life: { version: 1, students: [null, { p: '!' }], swift: { p: 'eA==' } },
  }]) {
    const scene = new Scene();
    assert.equal(createLife(scene, atlas).step(0, camera, true), false);
    assert.equal(scene.children.length, 0);
  }
});

test('four reusable running models and one swift model fit the offline budget', requiresAssets, async () => {
  const code = await readFile(new URL('../src/life.js', import.meta.url));
  assert.ok(code.byteLength + json.byteLength < 1_000_000);
  const { runners, birds, shadow } = fixture();
  assert.equal(runners.length, 14);
  assert.equal(birds.length, 5);
  assert.equal(new Set(runners.map(({ geometry }) => geometry)).size, 4);
  assert.equal(new Set(birds.map(({ geometry }) => geometry)).size, 1);
  for (const mesh of [...runners, ...birds]) {
    assert.ok(mesh.isSkinnedMesh);
    assert.equal(mesh.castShadow, false);
    assert.equal(mesh.receiveShadow, true);
    assert.ok(mesh.material.isMeshStandardMaterial && mesh.material.fog);
    assert.ok(mesh.geometry.getIndex().count < 7_000);
  }
  assert.equal(shadow.castShadow, false);
  assert.equal(shadow.material.depthTest, true);
  assert.equal(shadow.material.depthWrite, false);
  assert.equal(shadow.geometry.getAttribute('color').itemSize, 4);
});

test('track and lake cameras show the relevant cast, with a separate layer from cached water reflections', requiresAssets, async () => {
  const { views } = await exportedCampus();
  const { runners, birds, shadow, step } = fixture();
  const reflectionCamera = new PerspectiveCamera();
  const matrix = new Matrix4();
  for (const name of ['南区运动场', '北区运动场', '梦云湖']) {
    const { eye, target, fov } = views.find((view) => view.name === name);
    const camera = cameraAt(eye, target, fov);
    assert.equal(step(0, camera), true, name);
    const visibleRunners = runners.filter(({ visible }) => visible);
    assert.equal(shadow.count, visibleRunners.length);
    if (name === '梦云湖') {
      assert.equal(shadow.count, 0);
      assert.ok(birds.filter(({ visible }) => visible).length >= 3);
    } else {
      assert.ok(shadow.count >= 3);
      assert.ok(visibleRunners.every((mesh) => mesh.name.startsWith(name.slice(0, 2))));
      for (const [index, mesh] of visibleRunners.entries()) {
        shadow.getMatrixAt(index, matrix);
        const position = new Vector3().setFromMatrixPosition(matrix);
        assert.ok(position.distanceTo(mesh.position) < .021);
        assert.ok(position.z > mesh.position.z);
      }
    }
    for (const mesh of [...runners, ...birds, shadow]) {
      assert.ok(camera.layers.test(mesh.layers));
      assert.ok(!reflectionCamera.layers.test(mesh.layers));
    }
  }
});

test('distant, rear-facing, missing and reduced-motion views stop asking for frames', requiresAssets, () => {
  const { group, runners, birds, shadow, step } = fixture();
  const camera = aerial(0, 0);
  const runner = runners[0];
  assert.equal(step(1.5, camera), true);
  const livePosition = runner.position.clone();
  const liveAnkle = runner.skeleton.bones[5].position.clone();
  assert.equal(step(14, camera, false), false);
  assert.ok(runner.visible);
  assert.ok(runner.position.equals(livePosition));
  assert.ok(runner.skeleton.bones[5].position.equals(liveAnkle));
  assert.equal(step(Number.NaN, camera), false);

  const far = cameraAt([0, -1100, 550], [0, 0, 0]);
  const behind = cameraAt([0, -96, 3], [0, -100, 3]);
  for (const hidden of [far, behind]) {
    assert.equal(step(21, hidden), false);
    assert.equal(shadow.count, 0);
    assert.ok([...runners, ...birds].every((mesh) => !mesh.visible));
  }
  assert.equal(step(22, null), false);
  assert.equal(group.visible, false);
  assert.equal(step(22, camera), true);
  assert.equal(group.visible, true);

  globalThis.document = { hidden: true };
  try {
    assert.equal(step(23, camera), false);
    assert.equal(group.visible, false);
  } finally {
    delete globalThis.document;
  }

  const compact = fixture({ trianglesInScene: 4_500_001 });
  const outsideCompact = cameraAt([0, 0, 312], [0, .001, 0]);
  assert.equal(compact.step(0, outsideCompact), false);
  assert.equal(step(0, outsideCompact), true);
});

test('the compact portrait lake view keeps the flock in range through its orbit', requiresAssets, () => {
  const { birds, step } = fixture({ trianglesInScene: 4_500_001 });
  const camera = cameraAt([351.8, -229, 77.5], [337, -48, .54], 53);
  camera.aspect = .72;
  camera.updateProjectionMatrix();
  for (let seconds = 0; seconds < 28; seconds += .5) {
    assert.equal(step(seconds, camera), true);
    assert.ok(birds.filter(({ visible }) => visible).length >= 3);
  }
});

test('the north and south runners stay on the exported rubber and clear the static pedestrians', requiresAssets, async () => {
  const { meshes } = await exportedCampus();
  const track = makeRayProbe(meshes.filter(({ name }) => name.includes('八道塑胶跑道')));
  const people = meshes.filter(({ name }) => /^行人_/.test(name)).flatMap(({ t }) => t);
  const { runners, step } = fixture();
  for (const [name, center] of [['南区', [0, 0]], ['北区', [190, 442]]]) {
    const camera = aerial(...center);
    for (let j = 0; j <= 160; j++) {
      assert.equal(step(j, camera), true);
      for (const mesh of runners.filter((runner) => runner.name.startsWith(name))) {
        assert.ok(mesh.visible);
        const { x, y, z } = mesh.position;
        const hit = track(new Vector3(x, y, .2), new Vector3(x, y, 0));
        assert.ok(hit?.name.startsWith(name), `${mesh.name} left its track at ${j}s`);
        approximately(z - hit.point.z, .003, .0001);
        assert.ok(people.every(([px, py]) => Math.hypot(x - px, y - py) > 1));
      }
    }
  }
});

test('opposite shoes land half a cycle apart, stay planted through a bend and lift in flight', requiresAssets, () => {
  const { runners: [runner], step } = fixture();
  const camera = aerial(0, 0);
  const cycle = 2.56 * 1.01 / 3.71;
  const touch = (n) => (n - .05) * cycle - 23 / 3.71;
  const { position, skinIndex } = runner.geometry.attributes;
  const soles = [[], []];
  for (let i = 0; i < position.count; i++) {
    const bone = skinIndex.getX(i);
    if (bone === 5 || bone === 8) soles[bone === 5 ? 0 : 1].push(i);
  }

  function worldVertex(index) {
    return runner.localToWorld(runner.getVertexPosition(index, new Vector3()));
  }

  function soleHeight(foot) {
    return Math.min(...soles[foot].map((index) => worldVertex(index).z));
  }

  function contactIndex(foot, x) {
    return soles[foot].find((index) => Math.abs(position.getX(index) - x) < .00001 && !position.getZ(index));
  }

  for (const n of [12, 35, 63, 94]) {
    const start = touch(n);
    for (const foot of [0, 1]) {
      const base = start + foot * .5 * cycle;
      step(base, camera);
      const bones = runner.skeleton.bones;
      const backswing = foot === 0 ? 9 : 11;
      const forwardSwing = foot === 0 ? 11 : 9;
      assert.ok(bones[backswing + 1].position.x < bones[backswing].position.x);
      assert.ok(bones[forwardSwing + 1].position.x > bones[forwardSwing].position.x);
      const heel = contactIndex(foot, -.073), toe = contactIndex(foot, .166);
      for (const [index, a, b] of [[heel, .005, .055], [toe, .185, .331]]) {
        step(base + a * cycle, camera);
        const held = worldVertex(index);
        step(base + b * cycle, camera);
        assert.ok(worldVertex(index).distanceTo(held) < .00001, `skating foot ${foot} at step ${n}`);
        approximately(held.z, .090);
        assert.ok(soleHeight(1 - foot) > .10);
      }
      step(base + .422 * cycle, camera);
      assert.ok(soleHeight(foot) > .098 && soleHeight(1 - foot) > .098);
    }
    for (let i = 0; i <= 72; i++) {
      step(start + cycle * i / 72, camera);
      assert.ok(soleHeight(0) >= .08999 && soleHeight(1) >= .08999);
      const bones = runner.skeleton.bones;
      for (const j of [3, 6]) {
        approximately(bones[j].position.distanceTo(bones[j + 1].position), .430);
        approximately(bones[j + 1].position.distanceTo(bones[j + 2].position), .410);
      }
    }
  }
});

test('arclength and gait cross each straight-to-curve junction and the lap seam continuously', requiresAssets, () => {
  const { runners: [runner], step } = fixture();
  const camera = aerial(0, 0);
  const straight = 2 * 42.195, bend = Math.PI * 37.11;
  for (const metres of [straight, straight + bend, 2 * straight + bend, 2 * (straight + bend)]) {
    const time = (metres - 23) / 3.71;
    step(time - .0001, camera);
    const priorPosition = runner.position.clone(), priorHeading = runner.quaternion.clone();
    const priorBones = runner.skeleton.bones.map((bone) => bone.getWorldPosition(new Vector3()));
    step(time + .0001, camera);
    approximately(priorPosition.distanceTo(runner.position), 3.71 * .0002, .000001);
    assert.ok(priorHeading.angleTo(runner.quaternion) < .0001);
    runner.skeleton.bones.forEach((bone, index) => {
      assert.ok(priorBones[index].distanceTo(bone.getWorldPosition(new Vector3())) < .003);
    });
  }
});

test('the flock loops over real lake water with space between birds and above static geometry', requiresAssets, async () => {
  const { meshes } = await exportedCampus();
  const water = makeRayProbe(meshes.filter(({ name }) => /^梦云湖.*水面/.test(name)));
  const solid = makeRayProbe(meshes.filter(({ name }) => /^梦云湖 · (?!.*水面)|^苗圃_/.test(name))
    .map((mesh) => ({ ...mesh, t: mesh.t.filter(([x, y]) => Math.hypot(x - 331, y + 46) < 70) })));
  const { birds, step } = fixture();
  const camera = aerial(327, -46, 63);
  const from = new Vector3(), to = new Vector3();
  step(0, camera);
  const initial = birds.map((mesh) => ({ position: mesh.position.clone(), heading: mesh.quaternion.clone() }));
  const wing = birds[0].skeleton.bones[1];
  let minWing = Infinity, maxWing = -Infinity;
  for (let j = 0; j < 224; j++) {
    assert.equal(step(j / 8, camera), true);
    minWing = Math.min(minWing, wing.rotation.x);
    maxWing = Math.max(maxWing, wing.rotation.x);
    for (const [i, bird] of birds.entries()) {
      assert.ok(bird.visible);
      const { x, y, z } = bird.position;
      const surface = water(from.set(x, y, 1), to.set(x, y, -1));
      assert.ok(surface && z - surface.point.z > 1.55);
      const obstacle = solid(from.set(x, y, 22), to.set(x, y, 0));
      assert.ok(!obstacle || z - obstacle.point.z > .7, obstacle?.name);
      assert.ok(birds.slice(i + 1).every((other) => bird.position.distanceTo(other.position) > 1.5));
    }
  }
  assert.ok(maxWing - minWing > 1, 'wings animate between the glides');
  step(28, camera);
  birds.forEach((mesh, i) => {
    assert.ok(mesh.position.distanceTo(initial[i].position) < 1e-9);
    assert.ok(mesh.quaternion.angleTo(initial[i].heading) < 1e-6);
  });
});

test('the existing payload and three-argument step still work without walking data', requiresAssets, () => {
  const old = fixture({ life: { version: 1, students: assets.students, swift: assets.swift } });
  assert.equal(old.walkers.length, 0);
  assert.equal(old.runners.length, 14);
  assert.equal(old.birds.length, 5);
  assert.equal(old.step(0, aerial(0, 0)), true);
});

test('four clothing geometries, three canopies and one shadow batch serve 23 walkers', requiresWalkers, async () => {
  const { walkers, walkerShadows, step } = fixture();
  const modules = await Promise.all(['life.js', 'walkers.js'].map((file) => readFile(new URL(`../src/${file}`, import.meta.url))));
  assert.ok(json.byteLength + modules.reduce((total, code) => total + code.byteLength, 0) < 1_000_000);
  assert.equal(walkers.length, 23);
  assert.equal(new Set(walkers.map(({ geometry }) => geometry)).size, 4);
  assert.equal(assets.walkers.filter((model) => model.dry < Buffer.from(model.i, 'base64').length / 2).length, 3);
  assert.ok(new Set(walkers.map((mesh) => mesh.scale.x)).size >= 8);
  const camera = aerial(598, -126, 138);
  assert.equal(step(0, camera), true);
  assert.equal(walkerShadows.count, walkers.filter(({ visible }) => visible).length);
  assert.ok(walkerShadows.count > 0 && walkerShadows.count <= 10);
  const transform = new Matrix4();
  walkers.filter(({ visible }) => visible).forEach((mesh, index) => {
    assert.equal(mesh.castShadow, false);
    assert.equal(mesh.receiveShadow, true);
    walkerShadows.getMatrixAt(index, transform);
    const shadowPosition = new Vector3().setFromMatrixPosition(transform);
    assert.ok(shadowPosition.distanceTo(mesh.position) < .013);
    assert.ok(shadowPosition.z > mesh.position.z);
  });
});

test('the exported pavement, solid obstacles, parked cars and spawns clear all six route envelopes', requiresWalkers, async () => {
  const scene = await exportedCampus();
  const [report, plan] = await Promise.all(['../../work/report.json', '../../src/plan.py']
    .map((path) => readFile(new URL(path, import.meta.url), 'utf8')));
  const atlas = prepareAtlas(scene, JSON.parse(report), plan, {});
  const nav = createNavigation(atlas);
  const staticPeople = scene.meshes.filter((mesh) => /^行人_/.test(mesh.name)).flatMap(({ t }) => t);
  const trees = scene.meshes.filter((mesh) => /^(?:苗圃|乔木|树木|植栽)_/.test(mesh.name));
  const support = /地形 · 南北草坪|^铺地|^校园 · 校园道路|民大路 · 石板铺装|平层步行轴|灰石场地|梦云湖.*(?:步道|桥面|草地|水面)/;
  const obstacleNames = /^(?:南大门|腾飞广场|校园 · 入口街景|入口枝形路灯|校园路灯|小汽车|共享单车|民大路 · |民大路广场|民大路细化|梦云湖 · |群言堂|同辉堂|南区行政楼|图书馆南馆与钟塔)/;
  const solid = scene.meshes.filter((mesh) => obstacleNames.test(mesh.name));
  const ground = makeRayProbe(scene.meshes.filter(({ name }) => support.test(name)));
  const from = new Vector3(), to = new Vector3(), p = {}, a = {}, b = {};
  for (const route of makeWalkRoutes(assets.lakeWalk)) {
    const obstacles = makeRayProbe(solid.concat(trees.map((mesh) => ({
      ...mesh, t: mesh.t.filter(([x, y]) => Math.hypot(x - route.center.x, y - route.center.y) < route.radius + 9),
    }))));
    for (let metres = 0; metres < route.length; metres += .48) {
      walkPoint(route, metres, p);
      const { x, y, z, heading } = p;
      const hint = `${route.name} at ${x.toFixed(2)}, ${y.toFixed(2)}`;
      assert.ok(atlas.places.every(({ start }) => Math.hypot(start.x - x, start.y - y) > 2.4), hint);
      assert.ok(staticPeople.every(([px, py]) => Math.hypot(px - x, py - y) > 1.35), hint);
      const surface = ground(from.set(x, y, .55), to.set(x, y, -.12));
      assert.ok(surface && !/水面|校园道路/.test(surface.name), hint);
      assert.ok(Math.abs(z - surface.point.z) < (route.area === 'lake' ? .051 : .007), hint);
      // Check the body on its centreline and either side, then the wider umbrella envelope.
      for (const offset of [0, -.34, .34, -.61, .61, -.85, .85]) {
        const px = x - offset * Math.sin(heading), py = y + offset * Math.cos(heading);
        const body = Math.abs(offset) <= .34;
        if (body) assert.ok(nav.surfaceAt(px, py) !== null, hint);
        const obstacle = obstacles(from.set(px, py, z + 2.30), to.set(px, py, z + (body ? .13 : 1.68)));
        assert.equal(obstacle, null, `${hint} touches ${obstacle?.name}`);
      }
    }
    walkPoint(route, -0.0002, a);
    walkPoint(route, 0.0002, b);
    approximately(Math.hypot(a.x - b.x, a.y - b.y, a.z - b.z), .0004, .000025);
    assert.ok(Math.abs(Math.sin(a.heading - b.heading)) < .002, route.name);
  }
});

test('walkers never overtake or meet inside each other’s umbrella space', requiresWalkers, () => {
  const a = {}, b = {};
  for (const route of makeWalkRoutes(assets.lakeWalk)) {
    for (let progress = 0; progress < route.length; progress += .25) {
      for (const [i, [offset]] of route.cast.entries()) {
        walkPoint(route, progress + offset * route.length, a);
        for (let j = i + 1; j < route.cast.length; j++) {
          walkPoint(route, progress + route.cast[j][0] * route.length, b);
          assert.ok(Math.hypot(a.x - b.x, a.y - b.y) > 1.95, route.name);
        }
      }
    }
  }
});

test('walking keeps heel and toe contacts locked and has a double-support interval', requiresWalkers, () => {
  const { walkers, step } = fixture();
  const [route] = makeWalkRoutes(assets.lakeWalk);
  const [offset, style, scale, phase] = route.cast[0];
  const walker = walkers[0];
  const camera = aerial(481, 122, 108);
  const cycle = 1.44 * (1 + .025 * (style - 1.5)) * scale / route.speed;
  const first = (n) => (n - phase) * cycle - offset * route.length / route.speed;
  const { position, skinIndex } = walker.geometry.attributes;
  const sole = [[], []];
  for (let i = 0; i < position.count; i++) {
    const bone = skinIndex.getX(i);
    if (bone === 5 || bone === 8) sole[bone === 5 ? 0 : 1].push(i);
  }
  const worldVertex = (index) => walker.localToWorld(walker.getVertexPosition(index, new Vector3()));
  const bottom = (foot) => Math.min(...sole[foot].map((index) => worldVertex(index).z));
  for (const count of [20, 99, 190]) {
    const t = first(count);
    for (const foot of [0, 1]) {
      const t0 = t + foot * .5 * cycle;
      for (const [x, a, b] of [[-.073, .01, .11], [.166, .46, .61]]) {
        const index = sole[foot].find((i) => Math.abs(position.getX(i) - x) < .00001 && !position.getZ(i));
        assert.ok(step(t0 + a * cycle, camera));
        const contact = worldVertex(index);
        assert.ok(step(t0 + b * cycle, camera));
        assert.ok(worldVertex(index).distanceTo(contact) < .00001, 'stance ankle slid along the paving');
        approximately(contact.z, .055, .0001);
      }
      step(t0 + .065 * cycle, camera);
      approximately(bottom(0), .055, .0001);
      approximately(bottom(1), .055, .0001);
      step(t0 + .30 * cycle, camera);
      assert.ok(bottom(1 - foot) > .135);
      for (const hip of [3, 6]) {
        const bones = walker.skeleton.bones;
        approximately(bones[hip].position.distanceTo(bones[hip + 1].position), .430, .0001);
        approximately(bones[hip + 1].position.distanceTo(bones[hip + 2].position), .410, .0001);
      }
    }
  }
});

test('rain changes an existing draw into a hand-held umbrella and near viewers get a soft fade', requiresWalkers, () => {
  const { walkers: [walker], walkerShadows, step } = fixture();
  const camera = aerial(481, 122, 105);
  assert.equal(step(0, camera, false), false);
  assert.ok(walker.visible);
  const dryCount = walker.geometry.drawRange.count;
  const dryPosition = walker.position.clone();
  const dryHand = walker.skeleton.bones[10].quaternion.clone();
  const upload = walkerShadows.instanceMatrix.version;
  assert.equal(step(6, camera, false), false);
  assert.equal(walkerShadows.instanceMatrix.version, upload, 'repeated still views avoid walking and shadow work');
  assert.equal(step(6, camera, false, true), false);
  assert.ok(walker.position.equals(dryPosition));
  assert.ok(walker.geometry.drawRange.count > dryCount);
  assert.equal(walker.material.side, DoubleSide, 'the thin rain canopy is also visible from walking eye height');
  const hand = walker.skeleton.bones[10], canopy = walker.skeleton.bones[13];
  assert.ok(hand.quaternion.angleTo(dryHand) > .5);
  assert.ok(canopy.position.distanceTo(new Vector3(.009, -.004, -.278).applyQuaternion(hand.quaternion).add(hand.position)) < 1e-8);
  const { position, skinIndex } = walker.geometry.attributes;
  const point = new Vector3();
  let crown = -Infinity, roof = Infinity;
  for (let i = 0; i < position.count; i++) {
    const bone = skinIndex.getX(i);
    if (bone === 2) crown = Math.max(crown, walker.getVertexPosition(i, point).z);
    if (bone === 13 && position.getZ(i) > 1.8) roof = Math.min(roof, walker.getVertexPosition(i, point).z);
  }
  assert.ok(roof - crown > .04);
  assert.equal(step(8, camera, false, false), false);
  assert.equal(walker.geometry.drawRange.count, dryCount);
  const { x, y, z } = dryPosition;
  const approaching = cameraAt([x - 2.8, y, z + 1.66], [x, y, z + 1.22]);
  step(8, approaching, false);
  assert.ok(walker.visible && walker.material.alphaHash && walker.material.opacity > 0 && walker.material.opacity < 1);
  approaching.position.x = x - 1.2;
  approaching.lookAt(x, y, z + 1.22);
  step(8, approaching, false);
  assert.equal(walker.visible, false);
});

test('animated rain opens and folds the canopy in the same geometry draw', requiresWalkers, () => {
  const { walkers: [walker], step } = fixture();
  const camera = aerial(481, 122, 105);
  step(0, camera, true, false);
  const geometry = walker.geometry, canopy = walker.skeleton.bones[13], dry = geometry.drawRange.count;
  step(.12, camera, true, true);
  assert.equal(walker.geometry, geometry);
  assert.ok(geometry.drawRange.count > dry && canopy.scale.x < .10);
  for (let i = 2; i <= 9; i++) step(i * .12, camera, true, true);
  approximately(canopy.scale.x, 1);
  for (let i = 10; i <= 15; i++) step(i * .12, camera, true, false);
  assert.equal(geometry.drawRange.count, dry);
});
