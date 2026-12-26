import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdtemp, readFile, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import { gunzipSync } from 'node:zlib';
import { assembleHtml, defaults } from '../build.mjs';
import { prepareAtlas } from '../data.mjs';
import { serverFor } from '../preview.mjs';
import { loadGzipJson } from '../../viewer/src/model.js';

async function outputPath(t) {
  const dir = await mkdtemp(join(tmpdir(), 'atlas-static-'));
  t.after(() => rm(dir, {recursive:true, force:true}));
  return join(dir, 'index.html');
}

// esbuild may encode the fallback button labels as Unicode escapes.
function script(html) {
  return html.split('<script>').at(-1).split('</script>')[0]
    .replace(/\\u([0-9a-f]{4})/gi, (_, hex) => String.fromCharCode(parseInt(hex, 16)));
}

test('movies:false 移除电影入口、提示和播放器，保留地图降级与室内场景', async t => {
  const output = await outputPath(t);
  const result = await assembleHtml({output, movies:false});
  const html = await readFile(output, 'utf8');
  assert.ok(!/\.mp4|<video\b|data-action="film"|id="film-dialog"|电影|影片|片中|循光归来|沿路看民大/i.test(html));
  assert.ok(!/<(?:script|link|img)\b[^>]*(?:src|href)\s*=\s*["'](?!data:)/i.test(html));
  const js = script(html);
  assert.ok(!/观看校园电影|#film(?:-dialog|-guide)?["']|__ATLAS_MOVIES__/.test(js));
  assert.ok(js.includes('查看校园地图'));
  assert.ok(html.includes('id="map-dialog"') && html.includes('data-action="map"'));
  assert.ok(html.includes('id="observation-ui"') && html.includes('data-action="observation"'));
  assert.ok(html.includes('id="search-status" class="map-result-count"'));
  assert.ok(html.includes('id="scene-data"') && html.includes('data-action="room-enter"'));
  assert.match(script(html), /mode:"cors"/);
  assert.match(script(html), /cache:[^}]*"default":"no-store"/);
  assert.match(script(html), /credentials:"omit"/);
  const atlas = JSON.parse(html.match(/id="atlas-data"[^>]*>([^<]+)<\/script>/)[1]);
  assert.equal(atlas.flight, null);
  assert.equal(atlas.places.length, result.places);
  assert.equal(atlas.rooms.length, 2);
  for (const room of atlas.rooms) assert.ok(html.includes('id="room-' + room.id + '-data"'));
  assert.deepEqual(atlas.digest, result.digest);
  const scene = await readFile(defaults.scene);
  assert.equal(html.match(/id="scene-data"[^>]*>([^<]+)/)[1], scene.toString('base64'));
  const packed = html.match(/id="atlas-details"[^>]*>([^<]+)/)[1];
  const layers = await loadGzipJson(packed);
  assert.ok(packed.length < JSON.stringify(layers).length);
  for (const key of ['walkSurfaces','riverCrossings','gardenCrossings','gardenPaths','banks','life']) {
    assert.ok(key in layers && !(key in atlas));
  }
  const expected = prepareAtlas(JSON.parse(gunzipSync(scene)), JSON.parse(await readFile(defaults.report)),
    await readFile(new URL('../../src/plan.py', import.meta.url),'utf8'), result.digest);
  const restored = { ...atlas, ...layers };
  for (const [key,value] of Object.entries(expected)) {
    assert.deepEqual(restored[key], JSON.parse(JSON.stringify(value)), key);
  }
  assert.deepEqual(restored.life, JSON.parse(await readFile(new URL('../../work/life/life.json',import.meta.url))));
  await assert.rejects(loadGzipJson(packed.slice(0,-12)));
});

test('--no-movies 从命令行生成无影片的单文件', async t => {
  const output = await outputPath(t);
  const build = fileURLToPath(new URL('../build.mjs', import.meta.url));
  execFileSync(process.execPath, [build, '--no-movies', '--output', output]);
  const html = await readFile(output, 'utf8');
  assert.ok(html.includes('id="atlas-data"') && !/\.mp4|<video\b|电影/i.test(html));
});

test('默认构建保留电影按钮、帮助、播放器和降级入口', async t => {
  const output = await outputPath(t);
  await assembleHtml({output});
  const html = await readFile(output, 'utf8');
  assert.ok(html.includes('data-action="film"') && html.includes('<video id="film"'));
  assert.ok(html.includes('id="observation-ui"') && html.includes('data-action="observation-reset"'));
  assert.ok(html.includes('<dt>电影</dt>') && html.includes('./campus.mp4'));
  assert.ok(script(html).includes('观看校园电影'));
  assert.ok(!html.includes('id="atlas-details"'));
  const data = JSON.parse(html.match(/id="atlas-data"[^>]*>([^<]+)/)[1]);
  assert.ok(data.walkSurfaces.length && data.life.version === 1);
});

test('--split-assets 输出轻量 HTML、外置资源和可校验的室内 URL', async t => {
  const dir = await mkdtemp(join(tmpdir(), 'atlas-split-'));
  t.after(() => rm(dir, {recursive:true, force:true}));
  const output = join(dir, 'index.html');
  const split = await assembleHtml({output, movies:false, splitAssets:true});
  const html = await readFile(output, 'utf8');
  const atlas = JSON.parse(html.match(/id="atlas-data"[^>]*>([^<]+)<\/script>/)[1]);
  const assetDir = join(dir, 'assets');

  assert.ok(split.bytes < 2_000_000, `拆包 HTML 仍然过大：${split.bytes}`);
  assert.match(html, /data-scene-url="\.\/assets\/scene\.json\?v=[0-9a-f]{12}"/);
  assert.match(html, /data-details-url="\.\/assets\/atlas-details\.json\?v=[0-9a-f]{12}"/);
  assert.doesNotMatch(html, /https:\/\/haoog\.github\.io/);
  assert.equal(html.match(/id="scene-data"[^>]*>([^<]*)<\/script>/)[1], '');
  assert.doesNotMatch(html, /id="atlas-details"/);
  assert.doesNotMatch(html, /id="room-(?:reading|lecture)-data"/);
  assert.ok(atlas.assets?.scene?.sha256 && atlas.assets?.details?.sha256);
  assert.equal(atlas.rooms.length, 2);
  for (const room of atlas.rooms) {
    assert.match(room.url, new RegExp(`^\\.\\/assets\\/${room.id}\\.json\\?v=[0-9a-f]{12}$`));
    const packed = await readFile(join(dir, room.url.slice('./'.length).split('?')[0]));
    assert.equal(createHash('sha256').update(packed).digest('hex'), room.sha256);
  }

  for (const file of ['scene.json','atlas-details.json','reading.json','lecture.json']) {
    const packed = await readFile(join(assetDir, file));
    assert.ok(packed.length > 0, file);
  }
  const scene = await readFile(join(assetDir, 'scene.json'));
  assert.equal(createHash('sha256').update(scene).digest('hex'), atlas.assets.scene.sha256);
  const layers = JSON.parse(gunzipSync(await readFile(join(assetDir, 'atlas-details.json'))));
  assert.ok(layers.walkSurfaces.length && layers.life.version === 1);

  const single = await assembleHtml({output:join(dir, 'single.html'), movies:false});
  assert.ok(split.bytes < single.bytes / 4,
    `拆包未显著减小 HTML：${split.bytes} / ${single.bytes}`);

  const cdnOutput = join(dir, 'cdn.html');
  const cdnBase = 'https://cdn.jsdelivr.net/gh/Haoog/SWUN-3D@main/site/assets/';
  await assembleHtml({output:cdnOutput, movies:false, splitAssets:true, assetBase:cdnBase, assetVersion:'test-version'});
  const cdnHtml = await readFile(cdnOutput, 'utf8');
  const cdnAtlas = JSON.parse(cdnHtml.match(/id="atlas-data"[^>]*>([^<]+)<\/script>/)[1]);
  assert.match(cdnHtml, new RegExp(`data-scene-url="${cdnBase}scene\\.json\\?v=test-version"`));
  assert.match(cdnHtml, /connect-src 'self' https:\/\/cdn\.jsdelivr\.net;/);
  assert.match(cdnHtml, /img-src 'self' https:\/\/cdn\.jsdelivr\.net data: blob:;/);
  assert.equal(cdnAtlas.assets.scene.url, `${cdnBase}scene.json?v=test-version`);
  assert.ok(cdnAtlas.rooms.every((room) => room.url === `${cdnBase}${room.id}.json?v=test-version`));
});

test('preview.mjs 支持拆分资源预览并拦截路径穿越', async t => {
  const dir = await mkdtemp(join(tmpdir(), 'atlas-preview-'));
  t.after(() => rm(dir, {recursive:true, force:true}));
  const output = join(dir, 'index.html');
  await assembleHtml({output, movies:false, splitAssets:true});
  const srv = serverFor(output);
  t.after(() => new Promise(resolve => srv.close(resolve)));
  await new Promise(resolve => srv.listen(0, '127.0.0.1', resolve));
  const origin = `http://127.0.0.1:${srv.address().port}`;
  for (const path of ['/', '/assets/scene.json?v=test', '/assets/atlas-details.json', '/assets/sky.jpg']) {
    const res = await fetch(origin + path);
    assert.equal(res.status, 200, path);
    await res.arrayBuffer();
  }
  const blocked = await fetch(origin + '/assets/%2e%2e/index.html');
  assert.equal(blocked.status, 404);
});

test('测试机位接口受 qa 查询参数保护且自动隐藏界面', async t => {
  const output = await outputPath(t);
  await assembleHtml({output, movies:false});
  const html = await readFile(output, 'utf8');
  const js = script(html);
  assert.match(html, /html\[data-qa="1"\] #atlas>:not\(#scene\)/);
  assert.match(js, /__atlasQA/);
  assert.match(js, /has\("qa"\)/);
  assert.match(js, /setQaPose/);
});

test('720yun 对照机位表覆盖全部 65 个场景且字段完整', async () => {
  const cameras = JSON.parse(await readFile(new URL('../../references/720yun/cameras.json', import.meta.url), 'utf8'));
  const index = JSON.parse(await readFile(new URL('../../references/720yun/index.json', import.meta.url), 'utf8'));
  assert.deepEqual(cameras.directionOrder, [0, 90, 180, 270]);
  assert.equal(cameras.cameras.length, index.length);
  const byId = new Map(cameras.cameras.map((camera) => [camera.scene, camera]));
  assert.equal(byId.size, index.length);
  const allowed = new Set(['anchor', 'anchor+hotspot', 'estimated', 'unresolved']);
  for (const item of index) {
    const camera = byId.get(String(item.id));
    assert.ok(camera, `缺少场景 ${item.id}`);
    assert.equal(camera.name, item.name);
    assert.equal(camera.zone, item.zone);
    assert.ok(Array.isArray(camera.position) && camera.position.length === 3);
    assert.ok(camera.position.every(Number.isFinite));
    assert.ok(camera.position[0] > -400 && camera.position[0] < 1100);
    assert.ok(camera.position[1] > -350 && camera.position[1] < 900);
    assert.ok(Number.isFinite(camera.yawBase) && camera.yawBase >= 0 && camera.yawBase < 360);
    assert.ok(allowed.has(camera.confidence), camera.confidence);
    assert.ok(camera.note.trim().length >= 8);
  }
  const monument = byId.get('16365862');
  assert.equal((monument.yawBase + 180) % 360, 270,
    '民族团结碑 180° 方向应朝西正对碑身');
  const lake = byId.get('16401761');
  assert.ok(lake.position[1] > -100,
    '梦云湖机位应位于南栈桥桥面而不是南岸道路外侧');
  assert.equal((lake.yawBase + 180) % 360, 0,
    '梦云湖 180° 方向应朝北越过湖面');
});

test('720yun 对照机位不会落入已建建筑体量内部', async () => {
  const cameras = JSON.parse(await readFile(new URL('../../references/720yun/cameras.json', import.meta.url), 'utf8'));
  const report = JSON.parse(await readFile(new URL('../../work/report.json', import.meta.url), 'utf8'));
  const buildings = report.components.filter(({floors=0,width=0,depth=0}) =>
    floors>0 && width>0 && depth>0);
  for (const camera of cameras.cameras) {
    const [x,y]=camera.position;
    for (const building of buildings) {
      const [cx,cy]=building.center;
      const angle=building.orientation ?? 0, c=Math.cos(angle), s=Math.sin(angle);
      const u=(x-cx)*c+(y-cy)*s, v=-(x-cx)*s+(y-cy)*c;
      assert.equal(Math.abs(u)<building.width/2 && Math.abs(v)<building.depth/2,false,
        `${camera.scene} ${camera.name} 的机位落在 ${building.name} 内部`);
    }
  }
});
