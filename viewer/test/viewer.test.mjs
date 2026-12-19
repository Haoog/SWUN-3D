import assert from 'node:assert/strict';
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import { Buffer } from 'node:buffer';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';
import { Script } from 'node:vm';
import { gzipSync } from 'node:zlib';
import { test } from 'node:test';
import { Box3, Matrix4, Vector3 } from 'three';
import { assembleHtml } from '../build.mjs';
import { CampusCamera } from '../src/camera.js';
import { createModel, loadScene, validateScene } from '../src/model.js';

const vertices = [1, 2, 0, 0, 2, 0, 1, 1, 0];
const positions = Buffer.alloc(vertices.length * 4);
vertices.forEach((value, i) => positions.writeFloatLE(value, i * 4));
const p = positions.toString('base64');
const c = Buffer.from([128, 64, 255]).toString('base64');
const overview = { name: '校园总览', eye: [12, -13, 18], target: [0, 0, 1], fov: 30 };
const closeup = { name: '南大门', eye: [3, -5, 2], target: [2, 1, 1], fov: 44 };
const sceneData = {
  meshes: [
    { name: '固定体块', p, c, t: [[3, 4, 5, Math.PI / 2, 2, 3, 4]] },
    { name: '重复体块', p, c, t: [[11, 12, 2, Math.PI / 2, 2, 2, 1],
      [18, 12, 0, 0, -1, 1, 1], [24, 12, 0, 0, 1, 1, 1]] },
  ],
  views: [overview, closeup],
};
const zipped = gzipSync(JSON.stringify(sceneData));

function near(actual, expected, tolerance = 1e-6) {
  assert.ok(Math.abs(actual - expected) < tolerance, `${actual} != ${expected}`);
}

test('reads the browser gzip payload and verifies transformed geometry and linear colors', async () => {
  const data = await loadScene(zipped.toString('base64'));
  assert.deepEqual(data, sceneData);
  assert.throws(() => validateScene({ ...data, meshes: [{ ...data.meshes[0], c: 'AAAAAA==' }] }));
  assert.throws(() => validateScene({ ...data, views: [] }));
  const { group, bounds } = createModel(data);
  assert.equal(group.children.length, 3);
  const mesh = group.children.find((child) => !child.isInstancedMesh);
  assert.deepEqual(Array.from(mesh.geometry.attributes.position.array), [-3, 6, 5, -3, 4, 5, 0, 6, 5]);
  near(mesh.geometry.attributes.normal.getZ(0), 1);
  near(mesh.geometry.attributes.color.getX(0), 0.215861, 0.00002);
  near(mesh.geometry.attributes.color.getY(0), 0.051269, 0.00002);
  near(mesh.geometry.attributes.color.getZ(0), 1);
  assert.ok(mesh.material.flatShading);
  const instances = group.children.filter((child) => child.isInstancedMesh);
  assert.equal(instances.reduce((n, child) => n + child.count, 0), 3);
  const full = instances.find((child) => child.count === 2);
  const matrix = new Matrix4();
  full.getMatrixAt(0, matrix);
  const world = new Vector3(1, 2, 0).applyMatrix4(matrix);
  near(world.x, 7);
  near(world.y, 14);
  near(world.z, 2);
  const mirrored = instances.find((child) => child.count === 1);
  assert.ok(mirrored.geometry.boundingBox.min.x < 0);
  mirrored.getMatrixAt(0, matrix);
  assert.ok(matrix.determinant() > 0);
  near(bounds.min.x, -3);
  near(bounds.max.x, 25);
});

test('fits orthographic bounds on desktop and phone, then preserves the supplied perspective pose', () => {
  const bounds = new Box3(new Vector3(-250, -300, -10), new Vector3(960, 650, 65));
  const mock = new EventTarget();
  mock.ownerDocument = new EventTarget();
  mock.style = {};
  const rig = new CampusCamera(mock, bounds, () => {});
  rig.select(overview, true, false);
  for (const [w, h] of [[1440, 900], [377, 810]]) {
    rig.resize(w, h);
    rig.camera.updateMatrixWorld();
    assert.equal(rig.camera.isOrthographicCamera, true);
    for (const x of [bounds.min.x, bounds.max.x]) {
      for (const y of [bounds.min.y, bounds.max.y]) {
        for (const z of [bounds.min.z, bounds.max.z]) {
          const point = new Vector3(x, y, z).project(rig.camera);
          assert.ok(Math.abs(point.x) <= 0.840001 && Math.abs(point.y) <= 0.770001);
        }
      }
    }
  }
  rig.select(closeup, false, true);
  rig.update(performance.now() + 700);
  assert.equal(rig.camera.isPerspectiveCamera, true);
  assert.equal(rig.camera.fov, closeup.fov);
  assert.ok(rig.camera.position.distanceTo(new Vector3(...closeup.eye)) < 1e-7);
  assert.ok(rig.controls.target.distanceTo(new Vector3(...closeup.target)) < 1e-7);
  const before = rig.controls.getDistance();
  rig.zoom(1.24);
  near(rig.controls.getDistance(), before / 1.24);
  rig.setDragMode(true);
  rig.controls.dispose();
});

test('builds one offline HTML and rejects a bad gzip without replacing the output', async () => {
  const fixture = await mkdtemp(fileURLToPath(new URL('../.fixture-', import.meta.url)));
  try {
    const scene = join(fixture, 'scene.gz');
    const htmlPath = join(fixture, 'viewer.html');
    await writeFile(scene, zipped);
    const size = await assembleHtml(scene, htmlPath);
    const html = await readFile(htmlPath, 'utf8');
    assert.equal(size, Buffer.byteLength(html, 'utf8'));
    assert.match(html, /西南民族大学/);
    const payload = html.match(/id="scene-data"[^>]*>([\w+/=]+)<\/script>/)[1];
    assert.deepEqual(Buffer.from(payload, 'base64'), zipped);
    assert.match(html, /id="third-party-notices"[^>]*>Three\.js\s+The MIT License/);
    assert.match(html, /Build tool: esbuild/);
    assert.doesNotMatch(html, /<(script|link)\b[^>]*\s(?:src|href)=/i);
    const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];
    new Script(script);
    await writeFile(scene, 'not a gzip');
    await assert.rejects(() => assembleHtml(scene, htmlPath), /场景文件无法打包/);
    assert.equal(await readFile(htmlPath, 'utf8'), html);
  } finally {
    await rm(fixture, { recursive: true, force: true });
  }
});
